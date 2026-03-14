# Quickstart: SEO Audit Pipeline

**Feature**: `001-seo-audit-pipeline`

## Prerequisites

- Docker & Docker Compose
- Go 1.22+
- Python 3.12+ with `uv` or `pip`
- Node.js 20+ with `pnpm`
- Google Cloud project with OAuth 2.0 credentials
- DataForSEO API account
- Anthropic or OpenAI API key

## Environment Setup

```bash
# Clone and enter repo
cd SEOAgent

# Copy environment template
cp infra/.env.example .env

# Fill in these required values:
# GOOGLE_CLIENT_ID=<your-google-oauth-client-id>
# GOOGLE_CLIENT_SECRET=<your-google-oauth-client-secret>
# DATAFORSEO_LOGIN=<your-dataforseo-login>
# DATAFORSEO_PASSWORD=<your-dataforseo-password>
# ANTHROPIC_API_KEY=<your-anthropic-api-key>
# DATABASE_URL=postgresql://seo:seo@localhost:5432/seoagent
# REDIS_URL=redis://localhost:6379/0
# QDRANT_URL=http://localhost:6333
```

## Start Infrastructure

```bash
# Start PostgreSQL, Redis, Qdrant
docker compose -f infra/docker-compose.yml up -d

# Verify services are running
docker compose -f infra/docker-compose.yml ps
```

## Start Services

### 1. Gateway (FastAPI)

```bash
cd services/gateway
python -m venv .venv && source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate  # Windows
pip install -e ".[dev]"
alembic upgrade head          # Runs migrations (includes LangGraph checkpoint tables)
uvicorn app.main:app --reload --port 8000
```

### 2. AI Orchestrator Workers (Analysis + PDF)

```bash
# Terminal 2: Analysis stream consumer
cd services/ai-orchestrator
pip install -e ".[dev]"
python -m app.streams.analysis_worker  # Consumes from crawl_complete stream

# Terminal 3: PDF worker (isolated process — WeasyPrint is CPU-bound)
python -m app.pdf.worker               # Consumes from pdf_requests stream
```

### 3. Crawler (Go)

```bash
cd services/crawler
go mod download
go run cmd/crawler/main.go    # Consumes from audit_jobs Redis Stream
```

### 4. Dashboard (Next.js)

```bash
cd services/dashboard
pnpm install
pnpm dev  # http://localhost:3000
```

## Verify Setup

1. Open `http://localhost:3000` — should see login page
2. Click "Sign in with Google" — should redirect to Google OAuth
3. After auth, should land on onboarding wizard
4. Add a website domain and target keywords
5. Connect Google Search Console (requires GSC property access)
6. Trigger an audit — should see "PENDING" status

## Run Tests

```bash
# Go tests
cd services/crawler && go test ./...

# Python tests
cd services/gateway && pytest
cd services/ai-orchestrator && pytest

# TypeScript tests
cd services/dashboard && pnpm test
```

## Common Issues

| Issue | Fix |
|---|---|
| `RESOURCE_EXHAUSTED` from GSC | Check rate limiter config; default 1,200 QPM |
| Qdrant connection refused | Verify `docker compose ps` shows Qdrant running on port 6333 |
| Crawler not picking up jobs | Ensure Redis Stream `audit_jobs` exists and consumer group is created. Check `go-redis` XREADGROUP config |
| AI worker not starting | Ensure `crawl_complete` stream consumer group exists. Run `redis-cli XGROUP CREATE crawl_complete analysis_workers $ MKSTREAM` |
| Google OAuth redirect error | Verify `GOOGLE_CLIENT_ID` and authorized redirect URIs in Google Cloud Console |
| LangGraph state lost | Verify `alembic upgrade head` ran successfully and checkpoint tables exist in PostgreSQL |
