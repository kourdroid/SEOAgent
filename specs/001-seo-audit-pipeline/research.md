# Research: Autonomous SEO Audit Pipeline

**Feature**: `001-seo-audit-pipeline`
**Date**: 2026-03-13

## Technology Decisions

### 1. Google OAuth & Search Console Integration

- **Decision**: Use `google-auth` + `google-api-python-client` for OAuth2
  and GSC data retrieval in the Python gateway.
- **Rationale**: Official Google client libraries handle token refresh,
  scope management, and error handling out of the box. GSC Search
  Analytics API supports querying by date range, dimensions (query,
  page, device, country), and returns impressions, clicks, CTR, and
  position.
- **Alternatives considered**:
  - `authlib`: More generic OAuth library, but lacks GSC-specific
    helpers. Rejected for unnecessary abstraction over the Google SDK.
  - Direct HTTP calls: Requires manual token refresh and error handling.
    Rejected for maintenance burden.
- **Key constraints**:
  - GSC API rate limit: 1,200 queries per minute per site property.
  - OAuth scopes needed: `https://www.googleapis.com/auth/webmasters.readonly`
  - Refresh tokens stored encrypted in PostgreSQL `tenants` table.

### 2. Go Crawler Architecture

- **Decision**: Custom Go crawler using `colly` or raw `net/http` with
  goroutine pool and `golang.org/x/time/rate` for rate limiting.
- **Rationale**: Go's goroutines provide lightweight concurrency ideal
  for I/O-bound crawling. A worker pool of 50–100 goroutines with a
  shared rate limiter channel can crawl 10,000 pages in ~10 minutes
  while respecting robots.txt via `robotstxt` package.
- **Alternatives considered**:
  - Python Scrapy: GIL limits true parallelism. AsyncIO helps but
    memory usage is significantly higher for 10k+ page crawls.
  - Node.js Puppeteer: Headless browser overhead is unnecessary —
    we need raw HTML, not rendered JavaScript.
- **Key design**:
  - Goroutine pool size configurable per-audit.
  - Rate limiter enforces per-domain politeness delay (default 100ms).
  - HTML parsing via `goquery` (jQuery-like selectors).
  - Output: structured JSON written to PostgreSQL via batch inserts.
  - Consumes audit jobs from Redis Streams via `go-redis` (`XREADGROUP`).
  - On completion, publishes `crawl_complete` event to a separate stream.

### 3. Cross-Language Message Broker

- **Decision**: Redis Streams (`XADD`/`XREADGROUP`) as the universal,
  language-agnostic message broker. NOT Celery.
- **Rationale**: Celery serializes tasks using a Python-specific protocol
  (Pickle/JSON with Celery-internal headers). A Go binary cannot natively
  consume Celery tasks from Redis without writing a fragile, undocumented
  protocol bridge. Redis Streams provide a consumer group model with
  message acknowledgment, dead-letter handling, and exactly-once delivery
  semantics — all accessible via any Redis client in any language.
- **Alternatives considered**:
  - Celery with Go bridge: Massive technical debt. Celery's internal
    protocol is undocumented and changes between versions.
  - RabbitMQ: Full-featured but adds operational complexity and cost.
    Redis is already in the stack; no need for a second broker.
  - Redis Lists (`LPUSH`/`BRPOP`): Simpler but lacks consumer groups,
    message acknowledgment, and dead-letter handling.
- **Key design**:
  - Stream `audit_jobs`: Gateway → Go Crawler (XADD → XREADGROUP).
  - Stream `crawl_complete`: Go Crawler → AI Orchestrator.
  - Stream `analysis_complete`: AI Orchestrator → Gateway (for notifications).
  - Stream `pdf_requests`: Gateway → AI Orchestrator PDF worker.
  - Consumer groups enable horizontal scaling of each worker type.
  - Messages are plain JSON — no language-specific serialization.

### 4. SERP Competitor Data Source

- **Decision**: DataForSEO API for SERP result retrieval.
- **Rationale**: Direct Google scraping violates ToS and is unreliable.
  DataForSEO provides structured SERP data including organic results,
  featured snippets, and People Also Ask — all via REST API with
  predictable pricing.
- **Alternatives considered**:
  - SerpAPI: Similar capability but higher price per query.
  - Brightdata: More complex proxy-based approach; overkill for
    structured SERP data.
- **Key constraints**:
  - API returns top N organic results per keyword.
  - Rate limits: varies by plan; implement exponential backoff.
  - Cost: ~$0.002 per SERP query (budget consideration for multi-tenant).

### 5. Vector Embedding & Semantic Search

- **Decision**: Qdrant for vector storage; `sentence-transformers`
  (`all-MiniLM-L6-v2`) for embedding generation.
- **Rationale**: Qdrant is purpose-built for vector similarity search
  with filtering. `all-MiniLM-L6-v2` provides good semantic quality at
  384 dimensions with fast inference (~5ms per embedding on CPU).
  Self-hosted Qdrant runs in a single Docker container.
- **Alternatives considered**:
  - Pinecone: Managed but adds SaaS cost and external dependency.
  - pgvector: Embedded in PostgreSQL but less optimized for pure
    vector workloads at scale.
  - OpenAI embeddings: Higher quality but per-token cost adds up with
    competitor content volume.
- **Key design**:
  - One Qdrant collection per tenant (isolation).
  - Payload metadata: `keyword`, `rank_position`, `source_url`, `audit_id`.
  - Cosine similarity for semantic distance measurement.

### 6. LangGraph AI Orchestration

- **Decision**: LangGraph for stateful, multi-step AI reasoning workflows.
- **Rationale**: SEO analysis requires cyclic logic — detect issue →
  generate fix → validate fix → retry if invalid. LangGraph supports
  stateful graphs with conditional edges, tool calls, and checkpointing.
  Linear prompt chains cannot handle the branching logic needed.
- **Alternatives considered**:
  - LangChain sequential chains: No loops, no conditional branching.
  - Custom state machine: Reinvents LangGraph without ecosystem benefits.
- **Key workflows**:
  - `technical_audit`: Rules-based checks (title length, H1 presence,
    thin content) — no LLM needed. Pure Python logic.
  - `gap_analysis`: Vector similarity → entity extraction → gap
    identification. Uses LLM for entity extraction.
  - `content_drafter`: Takes gap analysis output → drafts content →
    validates constraints (character limits, keyword inclusion) →
    retries if invalid. Uses frontier LLM (Claude 3.5 Sonnet).

### 7. LangGraph State Persistence

- **Decision**: Use `AsyncPostgresSaver` from
  `langgraph-checkpoint-postgres` for LangGraph state checkpointing.
- **Rationale**: LangGraph workflows (particularly `content_drafter`)
  require human-in-the-loop approval. When the AI drafts content (Step E)
  and waits for human approval (Step F), the graph execution must be
  suspended to persistent storage — not held in RAM. PostgreSQL is
  already in the stack and provides durable, transactional storage.
- **Alternatives considered**:
  - Redis-based checkpointer: Redis may evict data under memory pressure
    (`maxmemory-policy`). A client's pending AI approvals would
    silently vanish. Unacceptable for production.
  - File-based checkpointer: Not horizontally scalable; doesn't work
    across multiple worker instances.
- **Key design**:
  - LangGraph checkpoint tables provisioned via Alembic migration.
  - `AsyncPostgresSaver` configured with the application's PostgreSQL
    connection pool.
  - Thread ID = `{audit_id}:{action_item_id}` for unique graph sessions.
  - Checkpoints cleaned up during audit data retention purges.

### 8. PDF Report Generation

- **Decision**: WeasyPrint for server-side HTML-to-PDF rendering,
  **isolated in a dedicated worker process** (NOT in the API gateway).
- **Rationale**: WeasyPrint is CPU-bound (Pango/Cairo rendering). If
  executed inside the async FastAPI gateway, it hijacks the GIL and
  blocks the event loop. With 50 concurrent PDF requests, the gateway
  would freeze — dropping incoming requests, timing out logins, and
  stalling GSC webhook processing. The PDF worker runs as a separate
  process inside the ai-orchestrator service, consuming `pdf_requests`
  from Redis Streams.
- **Alternatives considered**:
  - Puppeteer PDF: Requires headless Chrome; heavy resource usage.
  - ReportLab: Lower-level API; more code for the same result.
  - wkhtmltopdf: Deprecated upstream; uses older WebKit.

### 9. Email Notification Service

- **Decision**: Transactional email via Resend or Amazon SES.
- **Rationale**: Both provide reliable delivery, template support, and
  low cost. Resend offers a simpler API for small-scale; SES scales
  better. Either integrates via a Redis Streams task triggered on audit
  completion.
- **Alternatives considered**:
  - SendGrid: Higher pricing at the scale we're targeting.
  - Self-hosted SMTP: Deliverability risk; not worth the maintenance.

### 10. Authentication & RBAC

- **Decision**: Google OAuth2 for authentication. Role-based access
  control (Admin/Editor/Viewer) enforced at the FastAPI middleware layer.
- **Rationale**: Clarification Q1 specified Google OAuth only. RBAC
  uses a simple `role` enum column on the `users` table. Permissions
  are checked via FastAPI dependency injection (decorator-based guards).
- **Key design**:
  - JWT session tokens issued after Google OAuth callback.
  - Short-lived access tokens (15 min) + refresh tokens (7 days).
  - Role checks as FastAPI `Depends()` guards on protected routes.

## Unresolved Items

None. All NEEDS CLARIFICATION items were resolved during the spec
clarification phase (5 questions answered).
