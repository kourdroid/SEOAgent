package store

import (
	"context"
	"fmt"
	"log"

	"github.com/jackc/pgx/v5"
)

// CrawlPage represents a single crawled page record to be inserted into the database
type CrawlPage struct {
	AuditID          string   `json:"audit_id"`
	URL              string   `json:"url"`
	TitleTag         *string  `json:"title_tag"`
	MetaDescription  *string  `json:"meta_description"`
	HTags            []byte   `json:"h_tags"` // JSONB encoded
	WordCount        int      `json:"word_count"`
	InternalLinks    []string `json:"internal_links"` // text array
	ExternalLinks    []string `json:"external_links"` // text array
	HTTPStatus       *int     `json:"http_status"`
	LoadTimeMs       *int     `json:"load_time_ms"`
	IsCrawlable      bool     `json:"is_crawlable"`
	CrawlBlockReason *string  `json:"crawl_block_reason"`
}

// BatchInsertCrawlPages inserts a batch of CrawlPage records into the PostgreSQL database.
func (s *PostgresStore) BatchInsertCrawlPages(ctx context.Context, pages []CrawlPage) error {
	if len(pages) == 0 {
		return nil
	}

	batch := &pgx.Batch{}

	query := `
		INSERT INTO crawl_pages (
			audit_id, url, title_tag, meta_description, h_tags, 
			word_count, internal_links, external_links, http_status, 
			load_time_ms, is_crawlable, crawl_block_reason
		) VALUES (
			$1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12
		)
	`

	for _, p := range pages {
		batch.Queue(
			query,
			p.AuditID, p.URL, p.TitleTag, p.MetaDescription, p.HTags,
			p.WordCount, p.InternalLinks, p.ExternalLinks, p.HTTPStatus,
			p.LoadTimeMs, p.IsCrawlable, p.CrawlBlockReason,
		)
	}

	br := s.pool.SendBatch(ctx, batch)
	defer func() {
		if err := br.Close(); err != nil {
			log.Printf("Error closing batch: %v", err)
		}
	}()

	// Read all results to ensure the batch was processed successfully
	for i := 0; i < len(pages); i++ {
		_, err := br.Exec()
		if err != nil {
			return fmt.Errorf("failed to execute batch insert at row %d: %w", i, err)
		}
	}

	return nil
}

// UpdateAuditProgress updates the pages_crawled count and optionally changes the status
// F-04: Using an optimistic update instead of full blown state machine for crawler progress
func (s *PostgresStore) UpdateAuditProgress(ctx context.Context, auditID string, pagesCrawled int, pagesTotal int, status string, errorMsg *string) error {
	query := `
		UPDATE audits 
		SET pages_crawled = $1, pages_total = $2, status = $3, error_message = $4, updated_at = NOW()
		WHERE id = $5
	`
	_, err := s.pool.Exec(ctx, query, pagesCrawled, pagesTotal, status, errorMsg, auditID)
	if err != nil {
		return fmt.Errorf("failed to update audit progress: %w", err)
	}

	return nil
}
