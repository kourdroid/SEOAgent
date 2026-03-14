# Tasks: Autonomous SEO Audit Pipeline

**Input**: Design documents from `/specs/001-seo-audit-pipeline/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization, monorepo structure, and shared tooling

- [x] T001 Create monorepo directory structure per plan.md: `services/gateway/`, `services/crawler/`, `services/ai-orchestrator/`, `services/dashboard/`, `infra/`
- [x] T002 [P] Initialize Python project for gateway: `services/gateway/pyproject.toml` with FastAPI, SQLAlchemy 2.0, Pydantic V2, arq, alembic dependencies
- [x] T003 [P] Initialize Go module for crawler: `services/crawler/go.mod` with go-redis, goquery, robotstxt, golang.org/x/time/rate dependencies
- [x] T004 [P] Initialize Python project for ai-orchestrator: `services/ai-orchestrator/pyproject.toml` with LangGraph, langgraph-checkpoint-postgres, qdrant-client, sentence-transformers, WeasyPrint dependencies
- [x] T005 [P] Initialize Next.js 14+ project for dashboard: `services/dashboard/package.json` with TypeScript, vitest
- [x] T006 [P] Create Docker Compose for local dev stack: `infra/docker-compose.yml` with PostgreSQL 16, Redis 7, Qdrant containers
- [x] T007 [P] Create environment variable template: `infra/.env.example` with all required secrets (GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, DATAFORSEO_LOGIN, ANTHROPIC_API_KEY, DATABASE_URL, REDIS_URL, QDRANT_URL)
- [x] T008 [P] Configure linting: Go (`golangci-lint` config), Python (`ruff.toml`, `mypy` strict), TypeScript (`eslint.config.js`, `tsconfig.json` strict)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [x] T009 Create Alembic migration environment: `services/gateway/migrations/env.py` and `alembic.ini`
- [x] T010 Create base SQLAlchemy model with UUID PK and timestamps: `services/gateway/app/models/base.py`
- [x] T011 [P] Create Tenant ORM model (id, company_name, billing_tier, retention_days, gsc_refresh_token): `services/gateway/app/models/tenant.py`
- [x] T012 [P] Create User ORM model (id, tenant_id FK, email, display_name, google_id, avatar_url, role enum, last_login_at): `services/gateway/app/models/user.py`
- [x] T013 Generate Alembic migration for tenants and users tables: `services/gateway/migrations/versions/001_tenants_users.py`
- [x] T014 Create Pydantic schemas for Tenant and User (request/response): `services/gateway/app/schemas/tenant.py`, `services/gateway/app/schemas/user.py`
- [x] T015 Implement FastAPI app factory and core config: `services/gateway/app/main.py`, `services/gateway/app/core/config.py`
- [x] T016 [P] Implement database session dependency: `services/gateway/app/core/database.py`
- [x] T017 [P] Implement Redis Streams producer utility: `services/gateway/app/streams/producer.py` (XADD wrapper for audit_jobs, pdf_requests streams)
- [x] T018 Implement Google OAuth2 authentication flow: `services/gateway/app/api/auth.py` (login redirect, callback handler, JWT issuance, tenant auto-provisioning on first login)
- [x] T019 Implement JWT security middleware and role-based dependency guards (Admin/Editor/Viewer): `services/gateway/app/core/security.py`
- [x] T020 Implement Redis Streams consumer base class for Go crawler: `services/crawler/internal/streams/consumer.go` (XREADGROUP, XACK, consumer group setup)
- [x] T021 [P] Implement Redis Streams consumer base class for Python AI orchestrator: `services/ai-orchestrator/app/streams/consumer.py` (XREADGROUP, XACK)
- [x] T022 Implement PostgreSQL connection and batch writer for Go crawler: `services/crawler/internal/store/postgres.go`

**Checkpoint**: Foundation ready — database, auth, Redis Streams plumbing, and cross-service communication in place. User story implementation can now begin.

---

## Phase 3: User Story 1 — Client Onboarding & Baseline Ingestion (Priority: P1) 🎯 MVP

**Goal**: Client signs in with Google OAuth, adds a website domain, provides target keywords, connects GSC, and sees baseline metrics.

**Independent Test**: A client can sign up, connect a domain, enter target keywords, complete GSC OAuth, and see baseline data — all without any crawl running.

### Implementation for User Story 1

- [x] T023 [P] [US1] Create Website ORM model (id, tenant_id FK, domain, target_keywords, max_crawl_pages, last_audit_at): `services/gateway/app/models/website.py`
- [x] T024 [US1] Generate Alembic migration for websites table: `services/gateway/migrations/versions/002_websites.py`
- [x] T025 [P] [US1] Create Pydantic schemas for Website (create, update, response): `services/gateway/app/schemas/website.py`
- [x] T026 [US1] Implement Tenant management endpoints (GET /tenants/me, PATCH /tenants/me): `services/gateway/app/api/tenants.py`
- [x] T027 [US1] Implement User management endpoints (GET /tenants/me/users, POST invite, PATCH role): `services/gateway/app/api/users.py`
- [x] T028 [US1] Implement Website CRUD endpoints (POST, GET list, GET detail, PATCH, DELETE): `services/gateway/app/api/websites.py`
- [x] T029 [US1] Implement GSC OAuth flow endpoints (GET connect redirect, GET callback, token storage): `services/gateway/app/api/gsc.py`
- [x] T030 [US1] Implement GSC baseline data retrieval service (pull impressions, clicks, position per keyword): `services/gateway/app/services/gsc_service.py`
- [x] T031 [US1] Implement GSC baseline endpoint (GET /websites/{id}/gsc/baseline): `services/gateway/app/api/gsc.py`
- [x] T032 [US1] Create onboarding page (Google login → domain entry → keyword input → GSC connect): `services/dashboard/src/app/(auth)/page.tsx`, `services/dashboard/src/app/dashboard/onboarding/page.tsx`
- [x] T033 [US1] Create dashboard layout with sidebar navigation and notification badge: `services/dashboard/src/components/layout/DashboardLayout.tsx`
- [x] T034 [US1] Create API client library for gateway communication: `services/dashboard/src/lib/api.ts`
- [x] T035 [US1] Create baseline metrics display component (total impressions, clicks, avg position): `services/dashboard/src/components/metrics/BaselineMetrics.tsx`

**Checkpoint**: Client onboarding is fully functional. A user can sign in with Google, add a website, connect GSC, and see their baseline metrics.

---

## Phase 4: User Story 2 — Total Reconnaissance: Deep Crawl (Priority: P1)

**Goal**: Client triggers an audit. The Go crawler crawls the entire website, extracts metadata, stores crawl data, and shows real-time progress.

**Independent Test**: A client triggers an audit and sees crawl progress. When complete, they see total pages crawled and broken links — without competitive analysis or AI recommendations.

### Implementation for User Story 2

- [x] T036 [P] [US2] Create Audit ORM model (id, website_id FK, status enum, trigger_type, health_score, pages_crawled, pages_total, tokens_used, token_budget): `services/gateway/app/models/audit.py`
- [x] T037 [P] [US2] Create CrawlPage ORM model (id, audit_id FK, url, title_tag, meta_description, h_tags jsonb, word_count, internal_links, external_links, http_status, load_time_ms, is_crawlable, crawl_block_reason): `services/gateway/app/models/crawl_page.py`
- [x] T038 [US2] Generate Alembic migration for audits and crawl_pages tables with indexes: `services/gateway/migrations/versions/003_audits_crawl_pages.py`
- [x] T039 [P] [US2] Create Pydantic schemas for Audit and CrawlPage: `services/gateway/app/schemas/audit.py`, `services/gateway/app/schemas/crawl_page.py`
- [x] T040 [US2] Implement audit lifecycle service (create audit, prevent concurrent duplicates, update status): `services/gateway/app/services/audit_service.py`
- [x] T041 [US2] Implement audit endpoints (POST trigger → XADD to audit_jobs stream, GET list, GET detail with progress): `services/gateway/app/api/audits.py`
- [x] T042 [US2] Implement robots.txt fetcher and parser: `services/crawler/internal/crawler/robots.go`
- [x] T043 [US2] Implement HTML metadata extractor (title, meta, H-tags, word count, links): `services/crawler/internal/extractor/extractor.go`
- [x] T044 [US2] Implement crawl engine with goroutine pool, rate limiter, politeness delay, max_pages enforcement (FR-019), and robots.txt integration (call T042 checker before each request): `services/crawler/internal/crawler/engine.go`
- [x] T045 [US2] Implement crawl page batch writer to PostgreSQL: `services/crawler/internal/store/crawl_pages.go`
- [x] T046 [US2] Implement crawl progress publisher (Redis PubSub to `audit:{id}:progress`): `services/crawler/internal/crawler/progress.go`
- [x] T047 [US2] Implement crawler main entry point (Redis Stream consumer → crawl engine → completion event): `services/crawler/cmd/crawler/main.go`
- [x] T048 [US2] Implement GSC data fetch within crawler (pull keyword metrics using refresh token): `services/crawler/internal/gsc/client.go`
- [x] T049 [US2] Create audit list page with status indicators: `services/dashboard/src/app/audits/page.tsx`
- [x] T050 [US2] Create real-time crawl progress component (WebSocket or SSE for progress updates): `services/dashboard/src/components/audits/CrawlProgress.tsx`
- [x] T050a [US2] Implement login wall detection in crawl engine (detect HTTP 401/403 redirects to login pages, flag as uncrawlable): `services/crawler/internal/crawler/login_detect.go`
- [x] T050b [US2] Create dashboard notification for "crawl page limit reached" (display when max_pages hit before full site crawled): `services/dashboard/src/components/audits/CrawlLimitBanner.tsx`

**Checkpoint**: Crawl pipeline is functional end-to-end. Gateway dispatches via Redis Streams, Go crawler processes, data stored in PostgreSQL, progress visible on dashboard.

---

## Phase 5: User Story 3 — Competitive Espionage: Market Analysis (Priority: P2)

**Goal**: After crawl completes, the system fetches top 10 SERP competitors per keyword, embeds content into Qdrant for semantic comparison.

**Independent Test**: After a crawl, the system fetches competitors and shows "Competitors Analyzed" count per keyword — without gap analysis recommendations.

### Phase 5: Competitive Espionage (US3)
- [x] T051 [P] [US3] Create CompetitorSnapshot ORM model (`services/gateway/app/models/competitor_snapshot.py`) with fields for `audit_id`, `keyword`, `serp_rank`, `source_url`, `content_text`, and `qdrant_point_id` (reference to vector DB).
- [x] T052 [US3] Generate Alembic migration for `competitor_snapshots`.
- [x] T053 [US3] Implement DataForSEO SERP API client (`services/ai-orchestrator/app/tools/serp_client.py`): Fetch top 10 organic results for target keywords using exponential backoff.
- [x] T054 [US3] Implement competitor content fetcher (`services/ai-orchestrator/app/tools/content_fetcher.py`): Fetch URLs, strip HTML (nav/ads/footer), extract main text content.
- [x] T055 [US3] Implement Qdrant collection manager (`services/ai-orchestrator/app/embeddings/qdrant_manager.py`): Ensure `competitor_content` collection exists with Cosine distance and 384 dimensions.
- [x] T056 [US3] Implement text embedding pipeline (`services/ai-orchestrator/app/embeddings/embedder.py`): Use `sentence-transformers` (e.g., `all-MiniLM-L6-v2`) to batch embed text chunks.
- [x] T057 [US3] Implement competitor analysis stream worker (`services/ai-orchestrator/app/workers/competitor_worker.py`): Listen to `audit:{id}:progress` or stream, trigger SERP fetch, embed, and store in Qdrant.
- [x] T058 [US3] Create competitor analysis results API endpoint: `services/gateway/app/api/competitors.py` (Returns Qdrant point IDs, source URLs, and ranks for an audit)
- [x] T059 [US3] Create competitor analysis dashboard component: `services/dashboard/src/components/audits/CompetitorAnalysis.tsx`

**Checkpoint**: Competitive analysis pipeline is functional. SERP data fetched, content embedded in Qdrant, results visible on dashboard.

---

## Phase 6: User Story 4 — Cognitive Diagnosis: Gap Analysis (Priority: P2)

**Goal**: System compares client content against competitors. Identifies content gaps, technical SEO errors, and keyword cannibalization.

**Independent Test**: After crawl and competitive data exist, the system produces categorized findings visible on the dashboard — without AI-drafted content.

### Implementation for User Story 4

- [x] T060 [P] [US4] Create ActionItem ORM model (id, audit_id FK, url, issue_type enum, severity, diagnosis, ai_recommendation, ai_alternatives jsonb, estimated_traffic_impact, approval_status enum, approved_by FK, baseline_metrics, impact_metrics): `services/gateway/app/models/action_item.py`
- [x] T061 [US4] Generate Alembic migration for action_items table with indexes: `services/gateway/migrations/versions/005_action_items.py`
- [x] T062 [P] [US4] Create Pydantic schemas for ActionItem: `services/gateway/app/schemas/action_item.py`
- [x] T063 [US4] Implement technical SEO audit LangGraph workflow (rule-based: title length, H1, thin content, missing meta — no LLM): `services/ai-orchestrator/app/graphs/technical_audit.py`
- [x] T064 [US4] Implement semantic gap analysis LangGraph workflow (vector similarity → LLM entity extraction → gap identification): `services/ai-orchestrator/app/graphs/gap_analysis.py`
- [x] T065 [US4] Implement keyword cannibalization detection (group pages by keyword, rank by signal strength — no LLM): `services/ai-orchestrator/app/graphs/cannibalization.py`
- [x] T066 [US4] Implement token budget enforcement module (check budget before each LLM call, halt gracefully): `services/ai-orchestrator/app/budget/tracker.py`
- [x] T067 [US4] Integrate all analysis workflows into the analysis stream worker (technical → gap → cannibalization → write action items): `services/ai-orchestrator/app/streams/analysis_worker.py`
- [x] T068 [US4] Implement health score calculator (aggregate findings into 0–100 score): `services/ai-orchestrator/app/tools/health_score.py`
- [x] T069 [US4] Create action items list endpoint (GET /audits/{id}/actions, sorted by traffic impact DESC): `services/gateway/app/api/actions.py`
- [x] T070 [US4] Create audit detail page with health score and categorized findings: `services/dashboard/src/app/audits/[id]/page.tsx`
- [x] T071 [US4] Create action item list component with severity indicators and issue type filters: `services/dashboard/src/components/actions/ActionItemList.tsx`

**Checkpoint**: Diagnosis pipeline is functional. Technical errors, content gaps, and cannibalization detected and displayed on dashboard.

---

## Phase 7: User Story 5 — The Prescription: Autonomous Content Drafting (Priority: P3)

**Goal**: For each finding, the AI drafts the exact solution — optimized titles, content paragraphs, schema markup — in the client's brand voice.

**Independent Test**: Each action item shows AI-generated recommendations (rewritten titles, drafted paragraphs) — without the client having approved any.

### Implementation for User Story 5

- [x] T072 [US5] Configure AsyncPostgresSaver for LangGraph checkpointing (PostgreSQL integration): `services/ai-orchestrator/app/checkpoint/saver.py`
- [x] T073 [US5] Generate Alembic migration for LangGraph checkpoint tables: `services/gateway/migrations/versions/006_langgraph_checkpoints.py`
- [x] T074 [US5] Implement content drafter LangGraph workflow (Draft → Validate → Retry): `services/ai-orchestrator/app/graphs/content_drafter.py`
- [x] T075 [US5] Implement brand voice extractor (Read historical crawled pages → Define tone): `services/ai-orchestrator/app/tools/brand_voice.py`
- [x] T076 [US5] Implement LLM provider abstraction (Anthropic/OpenAI wrapper with budget tracking): `services/ai-orchestrator/app/tools/llm_client.py`
- [x] T077 [US5] Integrate content drafter into analysis pipeline (trigger for specific action items): `services/ai-orchestrator/app/streams/analysis_worker.py`
- [x] T078 [US5] Create action item detail component with AI recommendation and alternatives display: `services/dashboard/src/components/actions/ActionItemDetail.tsx`

**Checkpoint**: AI drafting is functional. Action items now include specific, actionable recommendations.

---

## Phase 8: User Story 6 — Client Approval & Impact Monitoring (Priority: P3)

**Goal**: Client reviews prioritized action items, approves/rejects each one. System monitors traffic changes over 30 days post-approval.

**Independent Test**: Client can approve/reject items and see status update. PDF reports can be requested and downloaded.

### Implementation for User Story 6

- [x] T079 [P] [US6] Create Notification ORM model (id, user_id FK, audit_id FK, type enum, read boolean): `services/gateway/app/models/notification.py`
- [x] T080 [P] [US6] Create Report ORM model (id, audit_id FK, requested_by FK, status enum, file_path): `services/gateway/app/models/report.py`
- [x] T081 [US6] Generate Alembic migration for notifications and reports tables: `services/gateway/migrations/versions/007_notifications_reports.py`
- [x] T082 [US6] Implement action item approve/reject endpoints (POST /actions/{id}/approve, POST /actions/{id}/reject — Editor/Admin only): `services/gateway/app/api/actions.py`
- [x] T083 [US6] Implement notification service (create on audit complete, mark read, unread count): `services/gateway/app/services/notification_service.py`
- [x] T084 [US6] Implement notification endpoints (GET list, GET unread-count, POST mark-read): `services/gateway/app/api/notifications.py`
- [x] T085 [US6] Implement email notification sender (send audit completion email to all tenant users via Resend/SES): `services/gateway/app/services/email_service.py`
- [x] T086 [US6] Implement analysis_complete stream consumer in gateway (listen for completion → create notifications → send emails): `services/gateway/app/streams/event_listener.py`
- [x] T087 [US6] Implement PDF report request endpoint (POST /audits/{id}/report → XADD to pdf_requests → return 202 with poll URL): `services/gateway/app/api/reports.py`
- [x] T088 [US6] Implement report status and download endpoints (GET /reports/{id}, GET /reports/{id}/download): `services/gateway/app/api/reports.py`
- [x] T089 [US6] Implement isolated PDF worker (consume pdf_requests stream → WeasyPrint render → store file → update report status): `services/ai-orchestrator/app/pdf/worker.py`
- [x] T090 [US6] Create PDF report HTML template (findings, recommendations, approval statuses, impact data): `services/ai-orchestrator/app/pdf/templates/report.html`
- [x] T091 [US6] Implement 30-day impact monitoring service (compare post-approval GSC metrics against baseline): `services/gateway/app/services/impact_monitor.py`
- [x] T092a [US6] Implement elapsed-time re-audit detector in gateway (trigger re-audit when elapsed time since last audit exceeds threshold): `services/gateway/app/services/reaudit_detector.py`
- [x] T092b [US6] Implement content-change and ranking-drop re-audit detector in ai-orchestrator (needs Qdrant access for competitor semantic drift + GSC ranking monitoring): `services/ai-orchestrator/app/tools/reaudit_monitor.py`
- [x] T093 [US6] Create approval workflow UI (approve/reject buttons, role-gated — disabled for Viewers): `services/dashboard/src/components/actions/ApprovalControls.tsx`
- [x] T094 [US6] Create notification bell component with unread badge: `services/dashboard/src/components/layout/NotificationBell.tsx`
- [x] T095 [US6] Create report request and download UI: `services/dashboard/src/app/audits/[id]/report/page.tsx`
- [x] T096 [US6] Create impact metrics display component (30-day traffic delta): `services/dashboard/src/components/metrics/ImpactMetrics.tsx`

**Checkpoint**: Full audit pipeline is complete. Clients can review findings, approve/reject, download PDF reports, and see impact data.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories

- [x] T097 [P] Implement audit data retention enforcement worker (purge audits beyond tenant retention window, clean Qdrant collections, clean LangGraph checkpoints): `services/gateway/app/services/retention_worker.py`
- [x] T098 [P] Implement structured logging across all services with tenant_id correlation: `services/gateway/app/core/logging.py`, `services/crawler/internal/logging/logger.go`
- [x] T099 [P] Create comprehensive error handling middleware (catch specific errors, wrap with context, return structured API errors): `services/gateway/app/core/errors.py`
- [x] T100 [P] Create Terraform infrastructure definitions: `infra/terraform/main.tf` (PostgreSQL, Redis, Qdrant, compute)
- [x] T101 [P] Write README.md with architecture overview and quickstart reference: `README.md`
- [x] T102 Run quickstart.md validation — verify all services start and communicate correctly

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion — BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational — no other story dependencies
- **US2 (Phase 4)**: Depends on Foundational + US1 (needs Website entity and auth)
- **US3 (Phase 5)**: Depends on US2 (needs crawl data to analyze competitors)
- **US4 (Phase 6)**: Depends on US3 (needs competitor embeddings for gap analysis)
- **US5 (Phase 7)**: Depends on US4 (needs action items to draft content for)
- **US6 (Phase 8)**: Depends on US5 (needs AI recommendations to approve/reject)
- **Polish (Phase 9)**: Depends on all user stories being complete

### User Story Dependencies

```mermaid
graph TD
    Setup["Phase 1: Setup"] --> Foundation["Phase 2: Foundation"]
    Foundation --> US1["Phase 3: US1 Onboarding (P1) 🎯 MVP"]
    US1 --> US2["Phase 4: US2 Deep Crawl (P1)"]
    US2 --> US3["Phase 5: US3 Competitive Analysis (P2)"]
    US3 --> US4["Phase 6: US4 Gap Analysis (P2)"]
    US4 --> US5["Phase 7: US5 Content Drafting (P3)"]
    US5 --> US6["Phase 8: US6 Approval & Monitoring (P3)"]
    US6 --> Polish["Phase 9: Polish"]
```

### Within Each User Story

- Models before services
- Services before endpoints
- Endpoints before dashboard pages
- Core implementation before integration

### Parallel Opportunities

- All Setup tasks marked [P] can run in parallel (T002–T008)
- All Foundational tasks marked [P] can run in parallel (T011/T012, T016/T017, T020/T021)
- Within each story, model tasks marked [P] can run in parallel
- Dashboard pages can be built in parallel with API endpoints (if mocked)

---

## Parallel Example: User Story 2

```bash
# Launch models in parallel:
Task T036: "Create Audit ORM model in services/gateway/app/models/audit.py"
Task T037: "Create CrawlPage ORM model in services/gateway/app/models/crawl_page.py"

# Then migration (depends on models):
Task T038: "Generate Alembic migration for audits and crawl_pages"

# Then services + crawler in parallel:
Task T041: "Implement audit endpoints in services/gateway/app/api/audits.py"
Task T042: "Implement robots.txt fetcher in services/crawler/internal/crawler/robots.go"
Task T043: "Implement HTML extractor in services/crawler/internal/extractor/extractor.go"
Task T044: "Implement crawl engine in services/crawler/internal/crawler/engine.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001–T008)
2. Complete Phase 2: Foundational (T009–T022)
3. Complete Phase 3: User Story 1 — Onboarding (T023–T035)
4. **STOP and VALIDATE**: Client can sign in, add a website, connect GSC, see baseline metrics
5. Deploy/demo if ready

### Incremental Delivery

1. Setup + Foundational → Foundation ready
2. Add US1 → Test → Deploy/Demo (**MVP!**)
3. Add US2 → Test → Deploy/Demo (Crawling works)
4. Add US3 + US4 → Test → Deploy/Demo (Analysis works)
5. Add US5 + US6 → Test → Deploy/Demo (Full pipeline)
6. Polish → Production-ready

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- User stories are sequential (US1→US2→US3→US4→US5→US6) because each pipeline stage feeds the next
- Parallelism exists WITHIN phases (models, services, dashboard components)
