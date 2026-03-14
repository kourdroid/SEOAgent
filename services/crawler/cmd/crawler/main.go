package main

import (
	"context"
	"encoding/json"
	"fmt"
	"log"
	"os"
	"os/signal"
	"strconv"
	"syscall"

	"github.com/redis/go-redis/v9"
	"seo-crawler/internal/crawler"
	"seo-crawler/internal/store"
	"seo-crawler/internal/streams"
)

func main() {
	log.Println("Starting SEO Crawler Service...")

	// 1. Load configuration
	redisURL := getEnvOrDefault("REDIS_URL", "redis://localhost:6379/0")
	dbURL := getEnvOrDefault("DATABASE_URL", "postgres://seo_user:seo_pass@localhost:5433/seo_db?sslmode=disable")
	consumerID := getEnvOrDefault("HOSTNAME", "crawler-1")

	// 2. Connect to Redis
	opts, err := redis.ParseURL(redisURL)
	if err != nil {
		log.Fatalf("Invalid REDIS_URL: %v", err)
	}
	rdb := redis.NewClient(opts)
	if err := rdb.Ping(context.Background()).Err(); err != nil {
		log.Fatalf("Failed to connect to Redis: %v", err)
	}
	log.Println("Connected to Redis successfully.")

	// 3. Connect to PostgreSQL
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()

	pgStore, err := store.NewPostgresStore(ctx, dbURL)
	if err != nil {
		log.Fatalf("Failed to connect to PostgreSQL: %v", err)
	}
	defer pgStore.Close()
	log.Println("Connected to PostgreSQL successfully.")

	// 4. Initialize dependencies
	progressTracker := crawler.NewProgressTracker(rdb)

	consumer := streams.NewConsumer(
		rdb,
		"audit_jobs",     // Stream name
		"crawler_group",  // Group name
		consumerID,       // Consumer ID
	)

	// 5. Define message handler
	handler := func(msg redis.XMessage) error {
		log.Printf("Received message %s\n", msg.ID)

		// Parse values safely
		auditID := getString(msg.Values, "audit_id")
		websiteID := getString(msg.Values, "website_id")
		tenantID := getString(msg.Values, "tenant_id")
		domain := getString(msg.Values, "domain")
		
		maxPagesStr := getString(msg.Values, "max_crawl_pages")
		maxPages := 100 // default
		if p, err := strconv.Atoi(maxPagesStr); err == nil && p > 0 {
			maxPages = p
		}

		keywordsStr := getString(msg.Values, "target_keywords")
		var keywords []string
		if keywordsStr != "" {
			_ = json.Unmarshal([]byte(keywordsStr), &keywords)
		}

		if auditID == "" || domain == "" {
			return fmt.Errorf("missing required fields in message: audit_id or domain")
		}

		job := crawler.CrawlJob{
			AuditID:        auditID,
			WebsiteID:      websiteID,
			TenantID:       tenantID,
			Domain:         domain,
			TargetKeywords: keywords,
			MaxPages:       maxPages,
		}

		engine := crawler.NewEngine(job, pgStore, progressTracker)
		
		// Run engine synchronously in this handler body.
		// The engine manages its own concurrency and worker limits internally.
		// If we want multiple concurrent jobs per crawler instance, we'd spawn goroutines here
		// or use an explicit worker pool for jobs. For MVP, serial processing per instance is safer.
		err := engine.Start(ctx)
		if err != nil {
			log.Printf("Engine error for audit %s: %v\n", auditID, err)
			return err
		}

		return nil
	}

	// 6. Start consumption in background
	go func() {
		log.Println("Starting to consume from audit_jobs stream...")
		if err := consumer.Consume(ctx, handler); err != nil && err != context.Canceled {
			log.Fatalf("Consumer error: %v", err)
		}
	}()

	// 7. Graceful shutdown
	quit := make(chan os.Signal, 1)
	signal.Notify(quit, syscall.SIGINT, syscall.SIGTERM)
	<-quit

	log.Println("Shutting down crawler gracefully...")
	cancel() // Cancels consumer context and engine contexts
}

func getEnvOrDefault(key, def string) string {
	if val := os.Getenv(key); val != "" {
		return val
	}
	return def
}

func getString(m map[string]interface{}, key string) string {
	if val, ok := m[key]; ok {
		if s, ok := val.(string); ok {
			return s
		}
	}
	return ""
}
