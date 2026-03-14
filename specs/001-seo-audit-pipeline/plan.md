# Implementation Plan: Autonomous SEO Audit Pipeline

**Branch**: `001-seo-audit-pipeline` | **Date**: 2026-03-13 | **Spec**: [spec.md](file:///c:/Users/kourd/Desktop/AIAgents/SEOAgent/specs/001-seo-audit-pipeline/spec.md)
**Input**: Feature specification from `/specs/001-seo-audit-pipeline/spec.md`

## Summary

Build an autonomous, multi-tenant SEO audit pipeline that onboards
clients via Google OAuth, crawls their websites with a Go-based
concurrent crawler, performs competitive SERP analysis with semantic
vector comparison, diagnoses content gaps / technical errors / keyword
cannibalization via a LangGraph AI orchestrator, drafts optimized
content, and presents prioritized action items on a Next.js dashboard
with approval workflows and 30-day impact monitoring. The system uses
an Event-Driven Task Queue architecture — the FastAPI gateway dispatches
jobs via **Redis Streams** (language-agnostic JSON payloads). The Go
crawler consumes from streams directly via `go-redis`. Python workers
(AI orchestrator, PDF generation) consume via `arq` or direct stream
readers. Celery is NOT used at the cross-language boundary.

## Technical Context

**Language/Version**: Go 1.22+ (crawler), Python 3.12+ (API + AI), TypeScript 5.x (frontend)
**Primary Dependencies**: FastAPI, arq, LangGraph, Next.js 14+, google-auth, DataForSEO SDK, qdrant-client, WeasyPrint (PDF), langgraph-checkpoint-postgres
**Storage**: PostgreSQL 16 (relational), Qdrant (vector), Redis 7 (broker + cache)
**Testing**: `go test` (Go), `pytest` (Python), `vitest` (TypeScript)
**Target Platform**: Linux server (Docker containers), Vercel (frontend)
**Project Type**: Multi-service web application (API gateway + workers + crawler + dashboard)
**Performance Goals**: Crawl 10,000 pages in <15 min; 50 concurrent audits; dashboard p95 <200ms
**Constraints**: $90/mo fixed infra ceiling; GSC 1,200 QPM rate limit; configurable LLM token budgets per audit
**Scale/Scope**: Multi-tenant SaaS; initial target 50 tenants, 50 concurrent audits

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | Status | Evidence |
|---|---|---|---|
| I | Event-Driven Task Queue | ✅ PASS | FastAPI gateway → Redis Streams (XADD) → Go crawler (XREADGROUP) + Python AI workers. No sync external calls in request cycle. |
| II | Right Tool for Right Constraint | ✅ PASS | Go for crawling (goroutines, rate channels), Python/LangGraph for AI, Qdrant for vectors, PostgreSQL for relational, Next.js for SSR dashboard. |
| III | Multi-Tenant Data Isolation | ✅ PASS | All queries scoped by `tenant_id`. Schema: tenants → users → websites → audits → action_items. |
| IV | Defensive API & Rate Limit Discipline | ✅ PASS | Rate limiting channels (Go) for GSC QPM. Exponential backoff on 429/503. Circuit breakers on upstream failures. Pydantic validation at API edge. |
| V | LLM Cost Containment | ✅ PASS | Per-audit and per-tenant token budgets. Token usage logging. Budget exceeded → graceful halt. Smaller models for classification. |
| VI | Test-First & Contract-Driven | ✅ PASS | Unit tests for domain entities (100% target), integration tests for cross-service boundaries, contract tests for Go→PostgreSQL and API schemas. |
| VII | Phased Delivery with Cost Gates | ✅ PASS | Phase 1 (Kinetic: $20/mo), Phase 2 (Cognitive: $50/mo + LLM), Phase 3 (Presentation: $20/mo). Sequential with acceptance criteria per phase. |

All gates pass. No violations to justify.

## Project Structure

### Documentation (this feature)

```text
specs/001-seo-audit-pipeline/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   ├── api-gateway.md
│   ├── crawler-service.md
│   └── ai-orchestrator.md
└── tasks.md             # Phase 2 output (/speckit.tasks)
```

### Source Code (repository root)

```text
services/
├── gateway/                    # FastAPI API Gateway (Python)
│   ├── app/
│   │   ├── api/                # Route handlers
│   │   │   ├── auth.py         # Google OAuth endpoints
│   │   │   ├── tenants.py      # Tenant management
│   │   │   ├── websites.py     # Website CRUD
│   │   │   ├── audits.py       # Audit lifecycle
│   │   │   ├── actions.py      # Action item approval/reject
│   │   │   ├── reports.py      # Report status endpoint (202 + poll)
│   │   │   └── notifications.py
│   │   ├── models/             # SQLAlchemy ORM models
│   │   ├── schemas/            # Pydantic request/response schemas
│   │   ├── services/           # Business logic layer
│   │   ├── streams/            # Redis Streams producer (audit dispatch)
│   │   └── core/               # Config, security, dependencies
│   ├── migrations/             # Alembic (includes LangGraph checkpoint tables)
│   └── tests/
│       ├── unit/
│       ├── integration/
│       └── contract/
│
├── crawler/                    # Go Concurrent Crawler
│   ├── cmd/
│   │   └── crawler/            # Main entry point
│   ├── internal/
│   │   ├── crawler/            # Crawl engine (goroutines, rate limiter)
│   │   ├── extractor/          # HTML parsing, metadata extraction
│   │   ├── gsc/                # Google Search Console API client
│   │   ├── store/              # PostgreSQL writer
│   │   └── streams/            # Redis Streams consumer (go-redis)
│   └── tests/
│
├── ai-orchestrator/            # Python LangGraph AI Agent
│   ├── app/
│   │   ├── graphs/             # LangGraph workflow definitions
│   │   │   ├── gap_analysis.py
│   │   │   ├── content_drafter.py
│   │   │   └── technical_audit.py
│   │   ├── tools/              # LangGraph tool functions
│   │   ├── embeddings/         # Qdrant vector operations
│   │   ├── budget/             # Token budget enforcement
│   │   ├── checkpoint/         # AsyncPostgresSaver config
│   │   ├── pdf/                # WeasyPrint PDF generation (isolated worker)
│   │   ├── streams/            # Redis Streams consumer
│   │   └── models/             # Pydantic data models
│   └── tests/
│
└── dashboard/                  # Next.js Client Dashboard
    ├── src/
    │   ├── app/                # App Router pages
    │   │   ├── (auth)/         # Login/OAuth flow
    │   │   ├── dashboard/      # Main dashboard
    │   │   ├── audits/         # Audit details & progress
    │   │   ├── actions/        # Action item review & approval
    │   │   └── reports/        # Report viewer & download
    │   ├── components/         # Reusable UI components
    │   ├── lib/                # API client, auth helpers
    │   └── types/              # TypeScript type definitions
    └── tests/

infra/
├── docker-compose.yml          # Local development stack
├── terraform/                  # Production infrastructure
└── .env.example                # Environment variable template
```

**Structure Decision**: Multi-service architecture with 4 independent
services (gateway, crawler, ai-orchestrator, dashboard) plus shared
infrastructure. **Redis Streams** is the cross-language message broker
(not Celery). The Go crawler consumes streams via `go-redis`; Python
services consume via direct stream readers or `arq`. PDF generation
(WeasyPrint) is isolated inside the ai-orchestrator worker pool to
prevent CPU-bound GIL blocking in the async gateway. LangGraph uses
`AsyncPostgresSaver` for graph state persistence across human-in-the-loop
approval steps.

## Complexity Tracking

> No Constitution Check violations detected. Table intentionally empty.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|--------------------------------------|
| (none)    | —          | —                                    |
