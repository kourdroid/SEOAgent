# API Contract: Gateway Service

**Service**: `services/gateway`
**Framework**: FastAPI (Python 3.12+)
**Base URL**: `/api/v1`

## Authentication

All endpoints (except `/auth/*`) require a valid JWT in the
`Authorization: Bearer <token>` header. JWT is issued after Google
OAuth callback.

---

## Auth Endpoints

### `GET /auth/google/login`

Redirects user to Google OAuth consent screen.

**Query Parameters**: `redirect_uri` (optional, defaults to dashboard)

**Response**: `302 Redirect` to Google OAuth URL

---

### `GET /auth/google/callback`

Handles Google OAuth callback. Creates tenant + user on first login.
Issues JWT access + refresh tokens.

**Query Parameters**: `code`, `state`

**Response** `200`:
```json
{
  "access_token": "string",
  "refresh_token": "string",
  "token_type": "bearer",
  "expires_in": 900,
  "user": {
    "id": "uuid",
    "email": "string",
    "display_name": "string",
    "role": "ADMIN | EDITOR | VIEWER",
    "tenant_id": "uuid"
  }
}
```

---

## Tenant Endpoints

### `GET /tenants/me`

Returns current user's tenant details. **Roles**: Any authenticated.

**Response** `200`:
```json
{
  "id": "uuid",
  "company_name": "string",
  "billing_tier": "free | pro | enterprise",
  "retention_days": 90,
  "created_at": "ISO8601"
}
```

### `PATCH /tenants/me`

Update tenant details. **Roles**: Admin only.

**Request**:
```json
{
  "company_name": "string (optional)"
}
```

---

## User Management Endpoints

### `GET /tenants/me/users`

List all users in tenant. **Roles**: Admin.

### `POST /tenants/me/users/invite`

Invite a new user. **Roles**: Admin.

**Request**:
```json
{
  "email": "string",
  "role": "ADMIN | EDITOR | VIEWER"
}
```

### `PATCH /tenants/me/users/{user_id}/role`

Change user role. **Roles**: Admin.

**Request**:
```json
{
  "role": "ADMIN | EDITOR | VIEWER"
}
```

---

## Website Endpoints

### `POST /websites`

Add a website. **Roles**: Admin, Editor.

**Request**:
```json
{
  "domain": "string",
  "target_keywords": ["string"],
  "max_crawl_pages": 10000
}
```

**Response** `201`:
```json
{
  "id": "uuid",
  "domain": "string",
  "target_keywords": ["string"],
  "max_crawl_pages": 10000,
  "created_at": "ISO8601"
}
```

### `GET /websites`

List tenant's websites. **Roles**: Any authenticated.

### `GET /websites/{website_id}`

Get website details. **Roles**: Any authenticated.

### `PATCH /websites/{website_id}`

Update website. **Roles**: Admin, Editor.

### `DELETE /websites/{website_id}`

Remove website. **Roles**: Admin.

---

## GSC Endpoints

### `GET /websites/{website_id}/gsc/connect`

Initiate GSC OAuth flow for a website. Redirects to Google OAuth with
webmasters scope. **Roles**: Admin.

### `GET /websites/{website_id}/gsc/callback`

Handle GSC OAuth callback. Stores refresh token. **Roles**: Admin.

### `GET /websites/{website_id}/gsc/baseline`

Fetch and return baseline GSC metrics. **Roles**: Any authenticated.

**Response** `200`:
```json
{
  "total_impressions": 12500,
  "total_clicks": 850,
  "keywords": [
    {
      "keyword": "string",
      "impressions": 500,
      "clicks": 35,
      "avg_position": 12.3
    }
  ]
}
```

---

## Audit Endpoints

### `POST /websites/{website_id}/audits`

Trigger a new audit. Publishes `audit_job` JSON to Redis Stream
`audit_jobs` via `XADD`. **Roles**: Admin, Editor.

**Response** `202`:
```json
{
  "id": "uuid",
  "status": "PENDING",
  "started_at": "ISO8601"
}
```

**Error** `409`: Concurrent audit already running for this website.

### `GET /websites/{website_id}/audits`

List audits for a website. **Roles**: Any authenticated.

**Query Parameters**: `status`, `page`, `per_page`

### `GET /audits/{audit_id}`

Get audit details including progress. **Roles**: Any authenticated.

**Response** `200`:
```json
{
  "id": "uuid",
  "website_id": "uuid",
  "status": "RUNNING",
  "trigger_type": "MANUAL | AUTOMATIC",
  "health_score": null,
  "pages_crawled": 3500,
  "pages_total": 10000,
  "tokens_used": 12000,
  "token_budget": 50000,
  "started_at": "ISO8601",
  "completed_at": null
}
```

---

## Action Item Endpoints

### `GET /audits/{audit_id}/actions`

List action items sorted by `estimated_traffic_impact` DESC.
**Roles**: Any authenticated.

**Query Parameters**: `issue_type`, `approval_status`, `page`, `per_page`

**Response** `200`:
```json
{
  "items": [
    {
      "id": "uuid",
      "url": "string",
      "issue_type": "CONTENT_GAP",
      "severity": "HIGH",
      "diagnosis": "string",
      "ai_recommendation": "string",
      "ai_alternatives": ["string"],
      "estimated_traffic_impact": 85.5,
      "approval_status": "PENDING",
      "baseline_metrics": {},
      "impact_metrics": null
    }
  ],
  "total": 150,
  "page": 1
}
```

### `POST /actions/{action_id}/approve`

Approve an action item. **Roles**: Admin, Editor.

**Response** `200`:
```json
{
  "id": "uuid",
  "approval_status": "APPROVED",
  "approved_by": "uuid",
  "approved_at": "ISO8601"
}
```

### `POST /actions/{action_id}/reject`

Reject an action item. **Roles**: Admin, Editor.

---

## Report Endpoints

### `POST /audits/{audit_id}/report`

Request PDF report generation. Publishes a `pdf_request` to Redis
Stream `pdf_requests`. Returns `202 Accepted` immediately — the PDF is
generated asynchronously by an isolated worker (NOT in the gateway
process). **Roles**: Any authenticated.

**Response** `202`:
```json
{
  "report_id": "uuid",
  "status": "PENDING",
  "poll_url": "/api/v1/reports/{report_id}"
}
```

### `GET /reports/{report_id}`

Check report generation status. **Roles**: Any authenticated.

**Response** `200` (generating):
```json
{
  "report_id": "uuid",
  "status": "GENERATING"
}
```

**Response** `200` (ready):
```json
{
  "report_id": "uuid",
  "status": "READY",
  "download_url": "/api/v1/reports/{report_id}/download"
}
```

### `GET /reports/{report_id}/download`

Download the generated PDF. **Roles**: Any authenticated.

**Response**: `200` with `Content-Type: application/pdf`

> **Why async?** WeasyPrint (Pango/Cairo) is CPU-bound. Running it
> inside the async FastAPI gateway hijacks the GIL and blocks the event
> loop. With 50 concurrent requests, the gateway would freeze.

---

## Notification Endpoints

### `GET /notifications`

List current user's notifications. **Roles**: Any authenticated.

**Query Parameters**: `read` (boolean filter)

### `GET /notifications/unread-count`

Return unread notification count (for badge). **Roles**: Any authenticated.

**Response** `200`:
```json
{
  "count": 3
}
```

### `POST /notifications/{notification_id}/read`

Mark notification as read. **Roles**: Any authenticated.
