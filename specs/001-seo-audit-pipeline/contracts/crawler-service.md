# Service Contract: Go Crawler

**Service**: `services/crawler`
**Language**: Go 1.22+
**Communication**: Consumes tasks from Redis Streams (`XREADGROUP`), writes results to PostgreSQL, publishes completion events to Redis Streams

## Interface

The crawler is NOT an HTTP service. It is a Redis Streams consumer that
reads `audit_job` messages from the `audit_jobs` stream using consumer
groups (`XREADGROUP`). It writes crawl results directly to PostgreSQL
and publishes completion events to a separate stream.

**Why not Celery?** Celery serializes tasks using a Python-specific
protocol (Pickle/JSON with Celery-internal headers). A Go binary cannot
natively consume Celery tasks. Redis Streams provide a language-agnostic
consumer group model with message acknowledgment and at-least-once
delivery — accessible via any Redis client.

## Task Schema (Redis Stream `audit_jobs` — consumed via XREADGROUP)

```json
{
  "task_id": "uuid",
  "audit_id": "uuid",
  "website_id": "uuid",
  "domain": "string",
  "max_pages": 10000,
  "politeness_delay_ms": 100,
  "gsc_config": {
    "refresh_token": "encrypted_string",
    "site_url": "string",
    "target_keywords": ["string"]
  }
}
```

## Output Schema (PostgreSQL Write)

### Crawl Pages (batch inserted)

```json
{
  "id": "uuid",
  "audit_id": "uuid",
  "url": "string",
  "title_tag": "string | null",
  "meta_description": "string | null",
  "h_tags": {
    "h1": ["string"],
    "h2": ["string"],
    "h3": ["string"],
    "h4": ["string"],
    "h5": ["string"],
    "h6": ["string"]
  },
  "word_count": 1250,
  "internal_links": [{"href": "string", "anchor": "string"}],
  "external_links": [{"href": "string", "anchor": "string"}],
  "http_status": 200,
  "load_time_ms": 350,
  "is_crawlable": true,
  "crawl_block_reason": null,
  "crawled_at": "ISO8601"
}
```

### Progress Updates (Redis PubSub)

Published to channel `audit:{audit_id}:progress`:

```json
{
  "audit_id": "uuid",
  "pages_crawled": 3500,
  "pages_total": 10000,
  "broken_links_found": 12,
  "status": "RUNNING"
}
```

### Completion Event (Redis Stream `crawl_complete` — published via XADD)

On crawl finish, the Go worker publishes to the `crawl_complete` stream
so the Python AI Orchestrator can pick up the analysis phase:

```json
{
  "audit_id": "uuid",
  "website_id": "uuid",
  "tenant_id": "uuid",
  "pages_crawled": 10000,
  "broken_links_found": 23,
  "status": "COMPLETED"
}
```

### GSC Baseline Data (PostgreSQL Write)

Written to a `gsc_metrics` table or embedded in audit metadata:

```json
{
  "audit_id": "uuid",
  "keyword": "string",
  "impressions": 500,
  "clicks": 35,
  "ctr": 0.07,
  "avg_position": 12.3,
  "date_range": {
    "start": "2026-02-13",
    "end": "2026-03-13"
  }
}
```

## Behavioral Contracts

1. **Stream Consumption**: MUST use `XREADGROUP` with consumer group `crawler_workers` and acknowledge messages via `XACK` after successful processing
2. **Rate Limiting**: MUST enforce GSC 1,200 QPM via `golang.org/x/time/rate`
3. **robots.txt**: MUST fetch and respect `/robots.txt` before crawling
4. **Politeness**: MUST wait `politeness_delay_ms` between requests to same domain
5. **Max Pages**: MUST stop crawling after `max_pages` reached
6. **Error Handling**: HTTP 4xx/5xx pages are recorded (not retried); network errors retry 3× with backoff
7. **Completion Signal**: On finish, publishes to `crawl_complete` Redis Stream via `XADD` and updates audit status in PostgreSQL
8. **Dead Letters**: If processing fails after 3 retries, move message to `audit_jobs_dlq` stream for manual inspection
