package crawler

import (
	"context"
	"encoding/json"
	"fmt"
	"io"
	"log"
	"net/http"
	"net/url"
	"strings"
	"sync"
	"time"

	"seo-crawler/internal/extractor"
	"seo-crawler/internal/store"
	"golang.org/x/time/rate"
	"github.com/temoto/robotstxt"
)

// CrawlJob represents the instructions for a single audit execution
type CrawlJob struct {
	AuditID         string
	WebsiteID       string
	TenantID        string
	Domain          string
	TargetKeywords  []string
	MaxPages        int
}

// Engine manages the concurrent crawling of a single website
type Engine struct {
	job        CrawlJob
	checker    *RobotsChecker
	store      *store.PostgresStore
	tracker    *ProgressTracker
	httpClient *http.Client
	rateLimiter *rate.Limiter
	
	visited    map[string]bool
	visitedMu  sync.RWMutex
	
	toCrawl    chan string
	results    chan store.CrawlPage
	
	crawledCount int
	countMu     sync.Mutex
}

// NewEngine initializes a new concurrent crawl engine for a job
func NewEngine(job CrawlJob, db *store.PostgresStore, pt *ProgressTracker) *Engine {
	// 2 requests per second to avoid completely destroying client websites
	limiter := rate.NewLimiter(rate.Every(500*time.Millisecond), 1)

	return &Engine{
		job:         job,
		checker:     NewRobotsChecker("SEOAgent-Bot/1.0"),
		store:       db,
		tracker:     pt,
		httpClient:  &http.Client{Timeout: 15 * time.Second},
		rateLimiter: limiter,
		visited:     make(map[string]bool),
		toCrawl:     make(chan string, 10000), // large buffer to prevent blocking
		results:     make(chan store.CrawlPage, 100),
	}
}

// Start begins the crawl process. It blocks until the crawl finishes or max pages is reached.
func (e *Engine) Start(ctx context.Context) error {
	log.Printf("Starting crawl for %s (AuditID: %s, Max: %d)\n", e.job.Domain, e.job.AuditID, e.job.MaxPages)
	
	if err := e.store.UpdateAuditProgress(ctx, e.job.AuditID, 0, 0, "crawling", nil); err != nil {
		log.Printf("Failed to set audit status to crawling: %v\n", err)
	}

	robotsData, err := e.checker.FetchAndParse("https://" + e.job.Domain)
	if err != nil {
		log.Printf("Warning: robots.txt error for %s: %v\n", e.job.Domain, err)
	}

	startURL := "https://" + e.job.Domain + "/"
	e.toCrawl <- startURL
	e.markVisited(startURL)

	// Single worker for now to guarantee polite crawling.
	// Can be scaled up with a WaitGroup if we switch to concurrent workers per domain.
	var wg sync.WaitGroup
	wg.Add(1)
	
	// Create a sub-context that we can cancel if we hit the max page limit
	crawlCtx, cancelCrawl := context.WithCancel(ctx)
	defer cancelCrawl()

	go e.worker(crawlCtx, &wg, robotsData)

	// Batch writer goroutine
	doneWriting := make(chan bool)
	go e.writer(ctx, doneWriting)

	// Wait for worker to finish (either channel closes or context cancelled)
	// For a real production system we'd use a more sophisticated idle detector.
	// Here we just wait for the single worker to drain the toCrawl channel.
	wg.Wait()
	close(e.results) // Tell the writer to flush and exit
	<-doneWriting    // Wait for writer

	log.Printf("Crawl completed for %s. Total pages: %d\n", e.job.Domain, e.crawledCount)

	status := "analyzing"
	errMsg := (*string)(nil)
	if e.crawledCount >= e.job.MaxPages {
		msg := fmt.Sprintf("Reached max crawl limit of %d pages", e.job.MaxPages)
		errMsg = &msg
		// T050b: Notification logic via progress publisher or direct to DB
	}

	if err := e.store.UpdateAuditProgress(ctx, e.job.AuditID, e.crawledCount, e.crawledCount, status, errMsg); err != nil {
		log.Printf("Failed to update final audit status: %v\n", err)
	}

	// T046: Publish completion event to trigger AI analysis
	e.tracker.PublishAuditComplete(ctx, e.job.AuditID, e.job.WebsiteID, e.job.TenantID, status)

	return nil
}

func (e *Engine) worker(ctx context.Context, wg *sync.WaitGroup, robotsData interface{}) {
	defer wg.Done()
	
	// Poor man's idle detection map (for when we scale to N workers)
	idleTimeout := time.After(10 * time.Second)

	for {
		select {
		case <-ctx.Done():
			return
		case urlStr, ok := <-e.toCrawl:
			if !ok {
				return
			}
			
			// Reset idle timeout
			idleTimeout = time.After(10 * time.Second)

			// 1. Check Max Pages
			e.countMu.Lock()
			currentCount := e.crawledCount
			e.countMu.Unlock()
			
			if currentCount >= e.job.MaxPages {
				// Cancel context so we stop crawling
				return 
			}

			// 2. Enforce Politeness
			err := e.rateLimiter.Wait(ctx)
			if err != nil {
				return // ctx cancelled
			}

			// 3. Check Robots.txt
			parsedURL, err := url.Parse(urlStr)
			allowed := true
			if err == nil {
				allowed = e.checker.IsAllowed(robotsData.(*robotstxt.RobotsData), parsedURL.Path)
			}

			if !allowed {
				reason := "robots_txt"
				e.results <- store.CrawlPage{
					AuditID:          e.job.AuditID,
					URL:              urlStr,
					IsCrawlable:      false,
					CrawlBlockReason: &reason,
				}
				continue
			}

			// 4. Fetch Page
			startProcess := time.Now()
			req, err := http.NewRequestWithContext(ctx, "GET", urlStr, nil)
			if err != nil {
				continue
			}
			req.Header.Set("User-Agent", e.checker.userAgent)
			
			resp, err := e.httpClient.Do(req)
			statusCode := 0
			if resp != nil {
				statusCode = resp.StatusCode
			}
			
			loadTime := int(time.Since(startProcess).Milliseconds())

			if err != nil {
				reason := "network_error"
				e.results <- store.CrawlPage{
					AuditID:          e.job.AuditID,
					URL:              urlStr,
					HTTPStatus:       nil,
					IsCrawlable:      false,
					CrawlBlockReason: &reason,
				}
				continue
			}

			// T050a: Login Wall Detection (HTTP 401 or 403, or redirect to /login)
			if statusCode == 401 || statusCode == 403 || strings.Contains(strings.ToLower(resp.Request.URL.Path), "login") {
				resp.Body.Close()
				reason := "login_wall"
				e.results <- store.CrawlPage{
					AuditID:          e.job.AuditID,
					URL:              urlStr,
					HTTPStatus:       &statusCode,
					LoadTimeMs:       &loadTime,
					IsCrawlable:      false,
					CrawlBlockReason: &reason,
				}
				continue
			}

			// 5. Extract Metadata
			var title, metaDesc *string
			var wordCount int
			var internalLinks, externalLinks []string
			var hTagsJSON []byte

			if statusCode == 200 && strings.Contains(resp.Header.Get("Content-Type"), "text/html") {
				// Use a limit reader to avoid OOM killer on insane pages
				limitReader := io.LimitReader(resp.Body, 10*1024*1024) // 10MB limit
				metadata, metaErr := extractor.ExtractMetadata(limitReader, urlStr)
				if metaErr == nil {
					t := metadata.TitleTag
					m := metadata.MetaDescription
					title = &t
					if m != "" {
						metaDesc = &m
					}
					wordCount = metadata.WordCount
					internalLinks = metadata.InternalLinks
					externalLinks = metadata.ExternalLinks
					
					// Marshal HTags to JSONB []byte
					hTagsJSON, _ = json.Marshal(metadata.HTags)
					
					// Queue discovered internal links for crawling
					e.enqueueLinks(internalLinks, parsedURL.Host)
				}
			}
			resp.Body.Close()

			e.results <- store.CrawlPage{
				AuditID:         e.job.AuditID,
				URL:             urlStr,
				TitleTag:        title,
				MetaDescription: metaDesc,
				HTags:           hTagsJSON,
				WordCount:       wordCount,
				InternalLinks:   internalLinks,
				ExternalLinks:   externalLinks,
				HTTPStatus:      &statusCode,
				LoadTimeMs:      &loadTime,
				IsCrawlable:     true,
			}

			// Increment and notify frontend
			e.countMu.Lock()
			e.crawledCount++
			crawled := e.crawledCount
			e.countMu.Unlock()
			
			// T046: Update progress via PubSub every 5 pages
			if crawled % 5 == 0 {
				e.tracker.PublishProgress(ctx, e.job.AuditID, crawled, e.job.MaxPages, "crawling")
			}

		case <-idleTimeout:
			// Queue is empty for 10 seconds, we are done
			return
		}
	}
}

func (e *Engine) enqueueLinks(links []string, allowedHost string) {
	for _, link := range links {
		parsed, err := url.Parse(link)
		if err != nil {
			continue
		}
		
		// Enforce same-origin policy
		if parsed.Host != allowedHost {
			continue
		}
		
		// Remove query strings and fragments for de-duplication
		cleanURL := fmt.Sprintf("%s://%s%s", parsed.Scheme, parsed.Host, parsed.Path)
		
		if !e.isVisited(cleanURL) {
			e.markVisited(cleanURL)
			select {
			case e.toCrawl <- cleanURL:
			default:
				// Buffer full, skip link
			}
		}
	}
}

func (e *Engine) isVisited(url string) bool {
	e.visitedMu.RLock()
	defer e.visitedMu.RUnlock()
	return e.visited[url]
}

func (e *Engine) markVisited(url string) {
	e.visitedMu.Lock()
	defer e.visitedMu.Unlock()
	e.visited[url] = true
}

func (e *Engine) writer(ctx context.Context, done chan bool) {
	var batch []store.CrawlPage
	ticker := time.NewTicker(2 * time.Second)
	defer ticker.Stop()

	flush := func() {
		if len(batch) > 0 {
			if err := e.store.BatchInsertCrawlPages(ctx, batch); err != nil {
				log.Printf("Failed to batch insert pages: %v\n", err)
			}
			batch = nil
		}
	}

	for {
		select {
		case <-ctx.Done():
			flush()
			done <- true
			return
		case <-ticker.C:
			flush()
		case page, ok := <-e.results:
			if !ok {
				flush() // Channel closed
				done <- true
				return
			}
			batch = append(batch, page)
			if len(batch) >= 50 {
				flush()
			}
		}
	}
}
