<!--
SYNC IMPACT REPORT
==================
Version change: 1.0.0 → 1.1.0
Modified principles:
  - I. Event-Driven Task Queue Architecture: Redis/Celery → Redis Streams
  - II. Right Tool for Right Constraint: Redis + Celery → Redis Streams
Added sections: None
Removed sections: None
Templates requiring updates:
  - plan-template.md: ✅ No updates required
  - spec-template.md: ✅ No updates required
  - tasks-template.md: ✅ No updates required
Follow-up TODOs: None
-->

# SEO Agent SaaS Constitution

## Core Principles

### I. Event-Driven Task Queue Architecture

The system MUST use an Event-Driven Task Queue architecture. The client
dashboard interacts ONLY with the database via the API gateway. All API
calls to external services (Google Search Console, DataForSEO, LLM
providers) and all AI reasoning MUST execute in background workers
dispatched through a language-agnostic message broker (Redis Streams).
Celery is NOT used at the cross-language boundary because its
Python-specific serialization protocol cannot be consumed by the Go
crawler. No long-running computation or external API call may execute
synchronously within the request-response cycle of the FastAPI gateway.

**Rationale**: Decoupling presentation from computation ensures the
dashboard remains responsive under load and allows independent scaling
of the Kinetic Layer (crawlers) and Cognitive Layer (AI agents).

### II. Right Tool for the Right Constraint

Every technology choice MUST be justified by the specific constraint it
solves, not by familiarity or trend. The canonical stack is:

- **Go (Golang)** for crawling and ingestion — goroutines handle massive
  concurrent network I/O without GIL limitations; rate-limiting channels
  enforce GSC's 1,200 QPM quota to prevent RESOURCE_EXHAUSTED (429).
- **Python (LangGraph)** for AI orchestration — stateful, cyclic
  reasoning loops enable multi-step SEO analysis (detect issue →
  generate fix → validate → retry).
- **Qdrant** for semantic storage — vector similarity search measures
  "semantic distance" between client content and competitor content.
- **PostgreSQL** for relational data — strict schema for tenants,
  websites, audits, and action items with complex joins for historical
  audit associations.
- **Next.js** for the client dashboard — server-side rendered UI for
  SEO Health Score display and action reporting.
- **Redis Streams** as the language-agnostic message broker — consumer
  groups (`XREADGROUP`) enable Go and Python workers to consume the same
  stream with acknowledgment and dead-letter handling.

Importing a library or service that duplicates a capability already
provided by the canonical stack is prohibited unless the justification
is documented and approved.

### III. Multi-Tenant Data Isolation

All data MUST be scoped to a tenant. Every query against `websites`,
`audits`, and `action_items` MUST include a tenant boundary (direct
`tenant_id` filter or join through the `websites.tenant_id` foreign
key). There MUST be no endpoint or worker path that can leak data
across tenant boundaries.

The canonical schema entities are:
- `tenants` (id, company_name, gsc_refresh_token)
- `websites` (id, tenant_id, domain, target_keywords)
- `audits` (id, website_id, status, started_at, health_score)
- `action_items` (id, audit_id, url, issue_type, ai_recommendation,
  implemented)

Schema migrations MUST be reviewed for tenant isolation compliance
before merge.

### IV. Defensive API & Rate Limit Discipline

All external API integrations MUST implement:
- **Rate limiting** — enforce provider quotas (GSC: 1,200 QPM) using
  rate-limiting channels (Go) or token bucket algorithms.
- **Retry with exponential backoff** — on transient failures (429, 503).
- **Circuit breaking** — disable calls to a failing upstream after
  repeated failures; emit alerts.
- **Input validation** — sanitize at the API gateway edge using Pydantic
  (Python) and strict struct validation (Go). Never trust the client.
- **Error context** — catch specific errors, wrap with context, never
  swallow exceptions.

### V. LLM Cost Containment

LLM inference costs are variable and unbounded without discipline. Every
call to an LLM provider (Claude 3.5 Sonnet, GPT-4o) MUST:
- Strictly limit the context window to only the data required for the
  specific reasoning step.
- Log token usage per audit, per tenant.
- Enforce a configurable per-tenant and per-audit token budget. Exceeding
  the budget MUST halt the audit gracefully, not silently truncate.
- Prefer smaller/cheaper models for classification tasks; reserve
  frontier models for generation and complex reasoning.

**Rationale**: A single uncontrolled SERP analysis pass can consume
thousands of tokens. Without strict budgets, a 100-client deployment
will produce unpredictable monthly bills.

### VI. Test-First & Contract-Driven Development

- Unit tests are MANDATORY for all domain entities and service logic
  (target: 100% coverage on domain layer).
- Integration tests MUST cover cross-service boundaries: Go crawler →
  PostgreSQL ingestion, LangGraph agent → Qdrant vector search,
  FastAPI → Redis task dispatch.
- Contract tests MUST validate API schemas between services (e.g.,
  the Go crawler's output schema matches the PostgreSQL ingestion
  worker's input schema).
- Red-Green-Refactor cycle is strictly enforced: tests written → tests
  fail → implement → tests pass → refactor.

### VII. Phased Delivery with Cost Gates

The system MUST be built in strict sequential phases. No phase may begin
until its predecessor is validated:

1. **Phase 1 — Kinetic Foundation** (Weeks 1–2): GSC OAuth integration,
   Go crawler for DOM extraction (meta tags, H-tags, word counts).
   Target cost: ~$20/mo.
2. **Phase 2 — Cognitive Agent** (Weeks 3–5): LangGraph workflow, SERP
   scraping via DataForSEO, Qdrant semantic gap analysis. Target cost:
   ~$50/mo + variable LLM.
3. **Phase 3 — Client Presentation** (Weeks 6–8): Next.js dashboard,
   PDF report generation. Target cost: ~$20/mo.

Each phase MUST define its own acceptance criteria and cost ceiling
before work begins. Total fixed infrastructure target: ~$90/month.

## Technology Stack & Constraints

| Layer | Technology | Constraint / Justification |
|---|---|---|
| Crawling & Ingestion | Go (Golang) | Goroutines for concurrent I/O; rate-limiting channels for GSC QPM |
| AI Orchestration | Python (LangGraph) | Stateful cyclic reasoning loops for multi-step SEO analysis |
| Semantic Storage | Qdrant | Vector similarity for semantic gap analysis vs. competitors |
| Relational Data | PostgreSQL | Strict schema, complex joins for multi-tenant historical data |
| Frontend | Next.js | SSR dashboard for SEO Health Score and action reporting |
| Message Broker | Redis Streams | Language-agnostic consumer groups; Go and Python workers consume JSON payloads via XREADGROUP |
| LLM Providers | Claude 3.5 Sonnet / GPT-4o | Frontier reasoning; budget-controlled per-tenant |

**Bloat Prevention**: No library may be imported if a native language
feature or an existing canonical dependency provides the same
capability. Every new dependency MUST be justified in the PR
description.

**Secrets Management**: OAuth tokens (GSC refresh tokens), LLM API
keys, and database credentials MUST be stored in environment variables.
Committing secrets to version control is a terminable offense.

## Development Workflow & Phased Delivery

### Branching & Review

- All work MUST occur on feature branches named
  `phase-{N}/{descriptive-slug}`.
- Every PR requires at least one review verifying:
  1. Tenant isolation compliance (Principle III).
  2. Rate limit discipline (Principle IV).
  3. LLM budget compliance (Principle V).
  4. Test coverage on domain logic (Principle VI).

### Quality Gates

- CI pipeline MUST run linting, type checking (strict mode), and full
  test suite before merge.
- Go: `golangci-lint`, `go vet`, `go test ./...`
- Python: `ruff`, `mypy --strict`, `pytest`
- TypeScript: `eslint`, `tsc --noEmit`, `vitest`

### Deployment

- Infrastructure MUST be defined as code (Terraform/Pulumi). Manual
  provisioning steps are prohibited for production environments.
- Each phase's deployment target MUST stay within the defined cost
  ceiling.

## Governance

This constitution is the supreme governance document for the SEO Agent
SaaS project. All design decisions, code reviews, and architectural
changes MUST demonstrate compliance with the principles defined herein.

**Amendment Procedure**:
1. Propose amendment as a PR modifying this file.
2. Document the change rationale and its impact on existing code.
3. Update all dependent artifacts (spec, plan, tasks templates) if the
   amendment alters mandatory sections or constraints.
4. Amendments require explicit approval before merge.

**Versioning Policy**: Semantic versioning (MAJOR.MINOR.PATCH).
- MAJOR: Principle removed, redefined, or backward-incompatible
  governance change.
- MINOR: New principle added or existing principle materially expanded.
- PATCH: Clarifications, wording, or non-semantic refinements.

**Compliance Review**: Every PR MUST include a Constitution Compliance
checklist verifying adherence to applicable principles.

**Version**: 1.1.0 | **Ratified**: 2026-03-13 | **Last Amended**: 2026-03-13
