# Data Model: Autonomous SEO Audit Pipeline

**Feature**: `001-seo-audit-pipeline`
**Date**: 2026-03-13
**Storage**: PostgreSQL 16 (relational) + Qdrant (vectors)

## Entity Relationship Diagram

```mermaid
erDiagram
    TENANT ||--o{ USER : "has members"
    TENANT ||--o{ WEBSITE : "owns"
    WEBSITE ||--o{ AUDIT : "has audits"
    AUDIT ||--o{ CRAWL_PAGE : "crawled pages"
    AUDIT ||--o{ ACTION_ITEM : "generated findings"
    AUDIT ||--o{ COMPETITOR_SNAPSHOT : "competitor data"
    AUDIT ||--o{ REPORT : "has reports"

    TENANT {
        uuid id PK
        varchar company_name
        varchar billing_tier
        int retention_days
        text gsc_refresh_token
        timestamp created_at
        timestamp updated_at
    }

    USER {
        uuid id PK
        uuid tenant_id FK
        varchar email
        varchar display_name
        varchar google_id
        varchar avatar_url
        enum role "ADMIN | EDITOR | VIEWER"
        timestamp last_login_at
        timestamp created_at
    }

    WEBSITE {
        uuid id PK
        uuid tenant_id FK
        varchar domain
        text[] target_keywords
        int max_crawl_pages
        timestamp last_audit_at
        timestamp created_at
    }

    AUDIT {
        uuid id PK
        uuid website_id FK
        enum status "PENDING | RUNNING | COMPLETED | FAILED"
        enum trigger_type "MANUAL | AUTOMATIC"
        int health_score
        int pages_crawled
        int pages_total
        int tokens_used
        int token_budget
        timestamp started_at
        timestamp completed_at
    }

    CRAWL_PAGE {
        uuid id PK
        uuid audit_id FK
        varchar url
        varchar title_tag
        text meta_description
        jsonb h_tags
        int word_count
        jsonb internal_links
        jsonb external_links
        int http_status
        int load_time_ms
        boolean is_crawlable
        varchar crawl_block_reason
        timestamp crawled_at
    }

    ACTION_ITEM {
        uuid id PK
        uuid audit_id FK
        varchar url
        enum issue_type "TITLE_TOO_LONG | MISSING_H1 | THIN_CONTENT | MISSING_META | MISSING_SCHEMA | CONTENT_GAP | KEYWORD_CANNIBALIZATION"
        enum severity "HIGH | MEDIUM | LOW"
        text diagnosis
        text ai_recommendation
        jsonb ai_alternatives
        float estimated_traffic_impact
        enum approval_status "PENDING | APPROVED | REJECTED"
        uuid approved_by FK
        timestamp approved_at
        jsonb baseline_metrics
        jsonb impact_metrics
        timestamp impact_measured_at
    }

    COMPETITOR_SNAPSHOT {
        uuid id PK
        uuid audit_id FK
        varchar keyword
        int serp_rank
        varchar source_url
        text content_text
        varchar qdrant_point_id
        timestamp fetched_at
    }

    NOTIFICATION {
        uuid id PK
        uuid user_id FK
        uuid audit_id FK
        enum type "AUDIT_COMPLETE | BUDGET_EXCEEDED | RE_AUDIT_TRIGGERED"
        boolean read
        timestamp created_at
    }

    REPORT {
        uuid id PK
        uuid audit_id FK
        uuid requested_by FK
        enum status "PENDING | GENERATING | READY | FAILED"
        varchar file_path
        timestamp requested_at
        timestamp completed_at
    }
```

## State Transitions

### Audit Lifecycle

```mermaid
stateDiagram-v2
    [*] --> PENDING : Audit triggered (manual or automatic)
    PENDING --> RUNNING : Worker picks up job
    RUNNING --> COMPLETED : All pipeline stages finish
    RUNNING --> FAILED : Unrecoverable error
    COMPLETED --> [*]
    FAILED --> [*]
```

### Action Item Lifecycle

```mermaid
stateDiagram-v2
    [*] --> PENDING : Created by gap analysis / technical audit
    PENDING --> APPROVED : Editor/Admin approves
    PENDING --> REJECTED : Editor/Admin rejects
    APPROVED --> APPROVED : Impact metrics updated (30-day window)
    APPROVED --> [*]
    REJECTED --> [*]
```

## Validation Rules

| Entity | Field | Rule |
|---|---|---|
| Tenant | `company_name` | NOT NULL, 1–255 chars |
| Tenant | `billing_tier` | NOT NULL, one of: `free`, `pro`, `enterprise` |
| Tenant | `retention_days` | NOT NULL, derived from billing tier (free=90, pro=365, enterprise=unlimited) |
| User | `email` | NOT NULL, UNIQUE per tenant, valid email format |
| User | `role` | NOT NULL, one of: `ADMIN`, `EDITOR`, `VIEWER` |
| User | `google_id` | NOT NULL, UNIQUE globally |
| Website | `domain` | NOT NULL, valid domain format, UNIQUE per tenant |
| Website | `target_keywords` | NOT NULL, 1–50 keywords per website |
| Website | `max_crawl_pages` | NOT NULL, default 10000, max 100000 |
| Audit | `status` | NOT NULL, valid state transition only |
| Audit | `token_budget` | NOT NULL, default from tenant billing tier |
| Action Item | `issue_type` | NOT NULL, valid enum value |
| Action Item | `approval_status` | NOT NULL, valid state transition only |
| Action Item | `approved_by` | Required when status = APPROVED, must reference User with Editor or Admin role |

## Indexes

| Table | Index | Type | Rationale |
|---|---|---|---|
| `users` | `(tenant_id)` | B-tree | Tenant-scoped user lookups |
| `users` | `(google_id)` | B-tree UNIQUE | OAuth login lookup |
| `websites` | `(tenant_id)` | B-tree | Tenant-scoped website listing |
| `websites` | `(tenant_id, domain)` | B-tree UNIQUE | Prevent duplicate domains per tenant |
| `audits` | `(website_id, status)` | B-tree | Concurrent audit prevention check |
| `audits` | `(website_id, started_at DESC)` | B-tree | Latest audit lookup |
| `crawl_pages` | `(audit_id)` | B-tree | Audit-scoped page listing |
| `crawl_pages` | `(audit_id, http_status)` | B-tree | Broken link queries |
| `action_items` | `(audit_id, estimated_traffic_impact DESC)` | B-tree | Priority-sorted action listing |
| `action_items` | `(audit_id, issue_type)` | B-tree | Issue type filtering |
| `action_items` | `(approval_status, approved_at)` | B-tree | Impact monitoring window queries |
| `competitor_snapshots` | `(audit_id, keyword)` | B-tree | Keyword-scoped competitor lookup |
| `notifications` | `(user_id, read)` | B-tree | Unread notification badge count |

## Qdrant Vector Collections

| Collection | Dimensions | Distance | Payload Fields | Purpose |
|---|---|---|---|---|
| `competitor_embeddings_{tenant_id}` | 384 | Cosine | `keyword`, `serp_rank`, `source_url`, `audit_id`, `chunk_index` | Semantic gap analysis — compare client content against competitor vectors |

**Isolation**: One collection per tenant to enforce data boundaries.
Collections are created on first audit and deleted when tenant is
deactivated.

## Data Volume Estimates

| Entity | Volume / Audit (10k pages, 10 keywords) | Retention Impact |
|---|---|---|
| Crawl Pages | ~10,000 rows | Largest table; purged with audit retention |
| Action Items | ~100–500 rows | Small; purged with audit |
| Competitor Snapshots | ~100 rows (10 keywords × 10 results) | Small; purged with audit |
| Vector Points | ~1,000 points (100 pages × 10 chunks avg) | Purged from Qdrant with audit |
| Notifications | ~5–10 per audit | Purged after 90 days regardless of tier |
| Reports | ~1 per audit | Purged with audit; PDF files on disk |
| LangGraph Checkpoints | ~50–200 per audit | Purged during audit retention cleanup |

## LangGraph Checkpoint Tables (AsyncPostgresSaver)

LangGraph's `AsyncPostgresSaver` requires dedicated PostgreSQL tables for
graph state persistence. These are provisioned via Alembic migration and
managed by the LangGraph library.

### Tables (auto-created by AsyncPostgresSaver.setup())

| Table | Purpose |
|---|---|
| `checkpoints` | Serialized graph state at each node execution step |
| `checkpoint_blobs` | Binary blobs for large state payloads |
| `checkpoint_writes` | Write-ahead log for pending checkpoint writes |
| `checkpoint_migrations` | Schema version tracking for checkpointer upgrades |

### Integration Design

- **Thread ID convention**: `{audit_id}:{workflow_name}` (e.g.,
  `a1b2c3:content_drafter`) — ensures unique graph sessions per audit
  per workflow.
- **Connection pool**: Shares the application's PostgreSQL connection
  pool. `AsyncPostgresSaver` is initialized with the same `asyncpg`
  pool used by SQLAlchemy.
- **Cleanup**: Checkpoint data is purged alongside audit data during
  retention enforcement. The retention worker deletes checkpoints
  matching the audit's thread ID prefix.

> **Why not Redis?** Redis uses `maxmemory-policy` eviction under memory
> pressure. If Redis evicts a checkpoint, a client's pending AI approval
> silently vanishes — the LangGraph workflow cannot resume, and the
> drafted content is lost. PostgreSQL guarantees durability.
