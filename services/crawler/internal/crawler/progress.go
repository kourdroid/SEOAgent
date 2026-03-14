package crawler

import (
	"context"
	"fmt"
	"log"

	"github.com/redis/go-redis/v9"
)

// ProgressTracker handles publishing crawl progress updates to Redis Pub/Sub
type ProgressTracker struct {
	client *redis.Client
}

// NewProgressTracker creates a new ProgressTracker
func NewProgressTracker(client *redis.Client) *ProgressTracker {
	return &ProgressTracker{
		client: client,
	}
}

// PublishProgress sends a lightweight pub/sub message indicating the current crawl state.
// The frontend can subscribe to the channel `audit:{id}:progress` to display real-time numbers.
func (pt *ProgressTracker) PublishProgress(ctx context.Context, auditID string, pagesCrawled int, pagesTotal int, status string) error {
	channel := fmt.Sprintf("audit:%s:progress", auditID)
	
	// Create JSON payload
	payload := map[string]interface{}{
		"audit_id":      auditID,
		"pages_crawled": pagesCrawled,
		"pages_total":   pagesTotal,
		"status":        status,
	}

	err := pt.client.Publish(ctx, channel, payload).Err()
	if err != nil {
		log.Printf("Failed to publish progress for audit %s: %v\n", auditID, err)
		return err
	}

	return nil
}

// PublishAuditComplete publishes an event specifically when the crawl finishes successfully or fails.
// This is separate from progress updates as it triggers the AI Orchestrator workflow via a formal Redis Stream.
func (pt *ProgressTracker) PublishAuditComplete(ctx context.Context, auditID, websiteID, tenantID, status string) error {
	payload := map[string]interface{}{
		"audit_id":   auditID,
		"website_id": websiteID,
		"tenant_id":  tenantID,
		"status":     status,
	}

	// XAdd to the analysis stream for the AI Orchestrator to pick up
	err := pt.client.XAdd(ctx, &redis.XAddArgs{
		Stream: "analysis_jobs",
		Values: payload,
	}).Err()

	if err != nil {
		log.Printf("Failed to publish audit complete event for %s: %v\n", auditID, err)
		return err
	}

	return nil
}
