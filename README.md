# SEO Audit Pipeline

The Intelligent SEO Audit System. A highly concurrent, distributed pipeline that analyzes websites, compares them against competitors, performs semantic gap analysis, and drafts action items fully autonomously.

## Architecture

This system follows **Clean Architecture** patterns, rigidly enforcing computational boundaries to achieve high performance:

1. **The Kinetic Layer (Go 1.22+)**
   - High-throughput web crawling.
   - Built to handle massive I/O concurrency without blocking.
   - Communicates via Redis Streams.

2. **The Cognitive Layer (Python / FastAPI / LangGraph)**
   - Orchestrates AI tools, handles semantic embeddings (Qdrant), and LLM generation.
   - Manages stateful agent graphs to perform deep technical audits and gap analysis.

3. **The Gateway Layer (Python / FastAPI)**
   - Exposes REST endpoints to the Frontend.
   - Handles tenant isolation, authentication, access control (RBAC).

4. **The UI Layer (Next.js 14 / React)**
   - Multi-tenant client dashboard.

## Infrastructure Dependencies

- **PostgreSQL 15+**: Primary relational store (Tenants, Users, Audits, Action Items).
- **Redis 7+**: Used for distributed locking and message queues (Redis Streams).
- **Qdrant**: Vector database for semantic analysis (Competitor drift, Keyword mappings).

## Quickstart (Development)

1. Clone the repository.
2. Spin up infrastructure:
```bash
docker-compose up -d postgres redis qdrant
```

3. Run migrations:
```bash
cd services/gateway
alembic upgrade head
```

4. Start the Gateway API:
```bash
cd services/gateway
uvicorn app.main:app --reload --port 8000
```

5. Start the AI Orchestrator:
```bash
cd services/ai-orchestrator
uvicorn app.main:app --reload --port 8001
```

6. Start the Dashboard:
```bash
cd services/dashboard
npm install && npm run dev
```

7. Access the dashboard at `http://localhost:3000`. API Docs are at `http://localhost:8000/docs`.
