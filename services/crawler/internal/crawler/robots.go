package crawler

import (
	"fmt"
	"net/http"
	"net/url"
	"time"

	"github.com/temoto/robotstxt"
)

// RobotsChecker handles downloading and parsing robots.txt for a given domain
type RobotsChecker struct {
	client    *http.Client
	userAgent string
}

// NewRobotsChecker creates a new RobotsChecker instance
func NewRobotsChecker(userAgent string) *RobotsChecker {
	return &RobotsChecker{
		client: &http.Client{
			Timeout: 10 * time.Second,
		},
		userAgent: userAgent,
	}
}

// FetchAndParse downloads and parses the robots.txt for a given domain URL.
// Returns a parsed *robotstxt.RobotsData or an error if fetch/parse failed.
func (rc *RobotsChecker) FetchAndParse(domainURL string) (*robotstxt.RobotsData, error) {
	parsedURL, err := url.Parse(domainURL)
	if err != nil {
		return nil, fmt.Errorf("invalid domain URL: %w", err)
	}

	robotsURL := fmt.Sprintf("%s://%s/robots.txt", parsedURL.Scheme, parsedURL.Host)

	req, err := http.NewRequest("GET", robotsURL, nil)
	if err != nil {
		return nil, fmt.Errorf("failed to create request: %w", err)
	}
	req.Header.Set("User-Agent", rc.userAgent)

	resp, err := rc.client.Do(req)
	if err != nil {
		return nil, fmt.Errorf("failed to fetch robots.txt: %w", err)
	}
	defer resp.Body.Close()

	if resp.StatusCode >= 400 {
		// If robots.txt doesn't exist (e.g. 404), crawling is generally allowed
		// We return empty data that permits everything
		robotsData, _ := robotstxt.FromBytes([]byte(""))
		return robotsData, nil
	}

	robotsData, err := robotstxt.FromResponse(resp)
	if err != nil {
		return nil, fmt.Errorf("failed to parse robots.txt: %w", err)
	}

	return robotsData, nil
}

// IsAllowed checks if the given URL path is allowed to be crawled based on the robots data
func (rc *RobotsChecker) IsAllowed(robotsData *robotstxt.RobotsData, path string) bool {
	if robotsData == nil {
		return true // Default allow if absolutely no data
	}

	group := robotsData.FindGroup(rc.userAgent)
	return group.Test(path)
}
