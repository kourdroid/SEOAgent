# Service Contract: AI Orchestrator

**Service**: `services/ai-orchestrator`
**Language**: Python 3.12+ (LangGraph)
**Communication**: Consumes tasks from Redis Streams, reads/writes PostgreSQL and Qdrant, uses AsyncPostgresSaver for LangGraph state persistence

## Interface

The AI orchestrator consumes events from Redis Streams. It reads crawl
data from PostgreSQL, performs AI analysis, writes action items back to
PostgreSQL, and generates PDFs in an isolated worker process.

**Celery is NOT used for cross-language communication.** Within the
Python ecosystem, the orchestrator may use `arq` for internal subtask
scheduling, but all inbound work arrives via Redis Streams.

## Stream Consumption

| Stream | Consumer Group | Purpose |
|---|---|---|
| `crawl_complete` | `analysis_workers` | Triggers competitor analysis + gap analysis + content drafting |
| `pdf_requests` | `pdf_workers` | Triggers isolated PDF generation (WeasyPrint) |
| `reaudit_signals` | `monitor_workers` | Triggers system-determined re-audit checks |

## Task Schemas (Redis Stream Input)

### Crawl Complete Event (from `crawl_complete` stream)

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

### PDF Request Event (from `pdf_requests` stream)

```json
{
  "report_id": "uuid",
  "audit_id": "uuid",
  "tenant_id": "uuid",
  "requested_by": "uuid"
}
```

## Output Schemas

### Competitor Snapshots (PostgreSQL + Qdrant)

Written to `competitor_snapshots` table and `competitor_embeddings_{tenant_id}` Qdrant collection.

```json
{
  "id": "uuid",
  "audit_id": "uuid",
  "keyword": "string",
  "serp_rank": 3,
  "source_url": "https://competitor.com/page",
  "content_text": "string (truncated)",
  "qdrant_point_id": "uuid",
  "fetched_at": "ISO8601"
}
```

### Action Items (PostgreSQL Write)

```json
{
  "id": "uuid",
  "audit_id": "uuid",
  "url": "string",
  "issue_type": "CONTENT_GAP",
  "severity": "HIGH",
  "diagnosis": "Competitor pages covering 'material durability' topic; client page has no mention.",
  "ai_recommendation": "Add a 150-word section on material durability after the product description.",
  "ai_alternatives": [
    "Alternative title option 1",
    "Alternative title option 2"
  ],
  "estimated_traffic_impact": 85.5
}
```

### Token Usage Updates (PostgreSQL)

After each LLM call, update audit record:

```json
{
  "audit_id": "uuid",
  "tokens_used": 12500,
  "token_budget": 50000
}
```

### Analysis Complete Event (Redis Stream `analysis_complete` — XADD)

Published when all analysis workflows finish for an audit:

```json
{
  "audit_id": "uuid",
  "tenant_id": "uuid",
  "action_items_count": 47,
  "health_score": 62,
  "status": "COMPLETED"
}
```

### PDF Complete Event (Redis Stream `analysis_complete` — XADD)

Published when PDF generation finishes:

```json
{
  "report_id": "uuid",
  "audit_id": "uuid",
  "status": "READY",
  "file_path": "/reports/{tenant_id}/{report_id}.pdf"
}
```

## LangGraph Workflows

### `technical_audit` (No LLM — Rule-based)

**Input**: Crawl pages from PostgreSQL
**Logic**: Pure Python rules (title > 60 chars, missing H1, word count < 300, missing meta)
**Output**: Action items with `issue_type` in `[TITLE_TOO_LONG, MISSING_H1, THIN_CONTENT, MISSING_META, MISSING_SCHEMA]`
**Checkpointer**: Not required (stateless, no human-in-the-loop)

### `gap_analysis` (LLM — Entity Extraction)

**Input**: Client crawl pages + competitor embeddings from Qdrant
**Logic**: Vector similarity → identify gaps → LLM extracts topical entities
**Output**: Action items with `issue_type = CONTENT_GAP`
**Checkpointer**: `AsyncPostgresSaver` — persists state between entity extraction and gap scoring steps

### `cannibalization_detection` (No LLM — Keyword Overlap)

**Input**: Crawl pages with extracted keywords
**Logic**: Group pages by target keyword → identify overlap → rank by signal strength
**Output**: Action items with `issue_type = KEYWORD_CANNIBALIZATION`
**Checkpointer**: Not required (stateless)

### `content_drafter` (LLM — Content Generation)

**Input**: Action items from previous workflows
**Logic**: For each action item → draft fix → validate constraints → retry if invalid
**Output**: Updated action items with `ai_recommendation` and `ai_alternatives` populated
**Checkpointer**: `AsyncPostgresSaver` — **CRITICAL** for human-in-the-loop approval.
Graph suspends after drafting and resumes when the client approves/rejects via the dashboard.

## LangGraph State Persistence (AsyncPostgresSaver)

```python
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

async def create_checkpointer(pool: asyncpg.Pool) -> AsyncPostgresSaver:
    checkpointer = AsyncPostgresSaver(pool)
    await checkpointer.setup()  # Creates checkpoint tables if not exist
    return checkpointer
```

- **Thread ID**: `{audit_id}:{workflow_name}` (e.g., `a1b2c3:content_drafter`)
- **Storage**: PostgreSQL (NOT Redis — Redis evicts under memory pressure)
- **Cleanup**: Checkpoints purged with audit retention via thread ID prefix match

## PDF Generation (Isolated Worker)

> **Why isolated?** WeasyPrint uses Pango/Cairo for HTML→PDF rendering.
> This is CPU-bound and will hijack the Python GIL. If run inside the
> async event loop (FastAPI or even a shared async worker), it blocks
> all concurrent coroutines. The PDF worker runs as a separate OS
> process with its own consumer group on the `pdf_requests` stream.

- Consumes from `pdf_requests` stream (consumer group: `pdf_workers`)
- Renders HTML template with audit data → WeasyPrint → PDF file
- Writes PDF to disk (or object storage)
- Updates `reports` table with `status=READY` and `file_path`
- Publishes completion event to `analysis_complete` stream

## Behavioral Contracts

1. **Token Budget**: MUST check remaining budget before each LLM call. MUST halt gracefully at budget limit.
2. **Qdrant Isolation**: MUST use tenant-scoped collection names. MUST NOT read from other tenants' collections.
3. **Stream Acknowledgment**: MUST `XACK` messages after successful processing. Failed messages retry 3× then move to DLQ.
4. **Model Selection**: Classification tasks use smallest viable model. Generation tasks use frontier model.
5. **Error Handling**: LLM API errors retry 3× with exponential backoff. DataForSEO errors skip keyword and continue.
6. **Checkpoint Durability**: All LangGraph workflows with human-in-the-loop steps MUST use `AsyncPostgresSaver`. Redis-based checkpointing is prohibited.
7. **PDF Isolation**: PDF generation MUST run in a separate process. It MUST NOT share an event loop with analysis workflows.
