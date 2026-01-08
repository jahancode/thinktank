# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Think Tank Intelligence Platform** - An AI-powered platform that monitors 26+ international think tanks, crawls their publications, translates content to Persian using AI (GPT-4o/Claude), and delivers personalized research feeds through web, API, and PDF formats.

**Core Value:**
- Automated aggregation of think tank publications from US, European, and Israeli sources
- AI-powered Persian translation preserving academic tone
- Subscription-based business model (Free/Pro/Enterprise)
- Personalized content delivery via interests and keyword alerts
- PDF export with proper RTL formatting

## Technology Stack

**Backend (Python 3.11+):**
- FastAPI with async/await for all operations
- SQLAlchemy 2.0 (async) with Alembic for migrations
- Celery 5.x + Redis for distributed task queue
- PostgreSQL 16 (JSONB, full-text search, tsvector)
- Redis 7 (cache, sessions, Celery broker)
- Elasticsearch 8 or Meilisearch (full-text search)
- Scrapy + Playwright for web crawling
- WeasyPrint for RTL PDF generation

**Frontend (Next.js 14):**
- App Router with SSR
- Tailwind CSS + shadcn/ui components
- Zustand (state) + TanStack Query (server state)
- next-intl for RTL and Persian/English support

**Infrastructure:**
- MinIO (S3-compatible storage for PDFs)
- Docker + Docker Compose (dev) / Kubernetes (prod)
- Nginx (reverse proxy, SSL, load balancing)

**External Services:**
- OpenAI GPT-4o (primary translation), Claude 3.5 Sonnet (fallback)
- Stripe (subscription billing)
- Resend or AWS SES (email)
- Sentry (error tracking)

## Development Commands

### Backend Setup

```bash
# Start all services (recommended for development)
docker-compose up -d

# Or run backend services individually:
cd backend

# Run API server with hot reload
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Run Celery worker
celery -A app.tasks.celery worker --loglevel=info

# Run Celery Beat scheduler
celery -A app.tasks.celery beat --loglevel=info

# Database migrations
alembic revision --autogenerate -m "description"
alembic upgrade head
alembic downgrade -1
alembic history

# Seed initial data
python scripts/seed_sources.py
python scripts/seed_tags.py

# Testing
pytest tests/ -v
pytest tests/unit/ -v                              # Fast unit tests
pytest tests/integration/ -v --asyncio-mode=auto   # Integration tests
pytest tests/unit/test_translation_service.py -v   # Single file
pytest tests/ -v --cov=app --cov-report=html       # With coverage
```

### Frontend Setup

```bash
cd frontend

npm install
npm run dev          # Start development server on :3000
npm run build        # Production build
npm run start        # Start production server
npm run lint         # Run ESLint
```

### Docker Operations

```bash
# Development
docker-compose up -d
docker-compose down
docker-compose logs -f api
docker-compose logs -f celery-worker
docker-compose restart api

# Rebuild specific service
docker-compose up -d --build api

# Full rebuild
docker-compose down
docker-compose up -d --build

# Production builds
docker build -t thinktank-api:latest ./backend
docker build -t thinktank-web:latest ./frontend
```

## Architecture Overview

### High-Level Design

The platform uses a **service-oriented monolith** architecture with clear separation of concerns:

1. **API Gateway (Nginx)** → Routes requests, SSL termination, rate limiting
2. **FastAPI Backend** → RESTful API with async handlers
3. **Celery Workers** → Distributed processing (crawling, translation, PDF generation)
4. **PostgreSQL** → Primary data store with JSONB and full-text search
5. **Redis** → Cache, sessions, Celery broker/results
6. **Elasticsearch** → Advanced search capabilities
7. **MinIO** → S3-compatible object storage for PDFs

### Backend Structure

```
backend/app/
├── main.py                    # FastAPI app entry, middleware setup
├── config.py                  # Environment-based settings (Pydantic BaseSettings)
├── database.py                # Async SQLAlchemy session management
├── dependencies.py            # FastAPI dependency injection
│
├── api/v1/                    # REST API endpoints
│   ├── router.py              # Aggregate all routers
│   ├── auth.py                # POST /auth/login, /auth/refresh, OAuth
│   ├── users.py               # GET/PATCH /users/me, interests, quotas
│   ├── reports.py             # GET /reports, /reports/:id, /reports/:id/pdf
│   ├── sources.py             # GET /sources, source preferences
│   ├── tags.py                # GET /tags, tag-based filtering
│   ├── alerts.py              # CRUD for keyword alerts
│   ├── notifications.py       # List/read notifications
│   ├── subscription.py        # Stripe checkout, portal, cancel
│   └── admin.py               # Admin dashboard, crawler control, user management
│
├── models/                    # SQLAlchemy ORM models
│   ├── user.py                # Users table with quotas, subscription, OAuth
│   ├── report.py              # Reports with status, translations, analytics
│   ├── source.py              # Sources with crawler_config JSONB
│   ├── tag.py                 # Tags with hierarchical categories
│   ├── alert.py               # User keyword alerts
│   └── notification.py        # Notification history
│
├── schemas/                   # Pydantic request/response schemas
│   ├── user.py                # UserCreate, UserUpdate, UserResponse
│   ├── report.py              # ReportCreate, ReportResponse, SearchFilters
│   ├── source.py              # SourceResponse, SourcePreference
│   └── common.py              # PaginationParams, SuccessResponse
│
├── services/                  # Business logic layer (pure functions where possible)
│   ├── auth.py                # JWT creation, password hashing (bcrypt), OAuth
│   ├── user.py                # User CRUD, interest management
│   ├── report.py              # Report CRUD, personalization logic
│   ├── translation.py         # AI translation with chunking, fallback, cost tracking
│   ├── pdf_generator.py       # WeasyPrint with RTL fonts, Jinja2 templates
│   ├── search.py              # PostgreSQL FTS + Elasticsearch integration
│   ├── notification.py        # Email, Telegram, in-app notification dispatch
│   ├── subscription.py        # Stripe integration, quota enforcement
│   ├── quota.py               # Monthly quota tracking and reset
│   └── cache.py               # Redis caching patterns and invalidation
│
├── crawler/
│   ├── base.py                # BaseCrawler abstract class
│   ├── manager.py             # Crawler orchestration, scheduling logic
│   ├── parsers/               # One parser per source (26 total)
│   │   ├── brookings.py       # Custom selectors and pagination logic
│   │   ├── csis.py
│   │   ├── atlantic_council.py # Requires Playwright for JS rendering
│   │   └── ...
│   └── utils.py               # Common extraction utilities, date parsing
│
├── tasks/
│   ├── celery.py              # Celery app configuration, beat schedule
│   ├── crawler.py             # crawl_source(source_id), schedule_all_crawlers()
│   ├── translation.py         # translate_report_task(report_id)
│   ├── pdf.py                 # generate_pdf_task(report_id)
│   ├── notification.py        # send_email_task(), send_telegram_task()
│   └── maintenance.py         # cleanup_failed_crawls(), reset_quotas()
│
├── middleware/
│   ├── auth.py                # JWT token validation
│   ├── rate_limit.py          # Per-user, per-endpoint rate limiting
│   └── security.py            # Security headers (CSP, HSTS, etc.)
│
└── utils/
    ├── text.py                # Text processing, sanitization
    ├── date.py                # Gregorian ↔ Jalali conversion
    └── logger.py              # Structured logging configuration
```

### Frontend Structure

```
frontend/src/
├── app/                       # Next.js 14 App Router
│   ├── layout.tsx             # Root layout with RTL support
│   ├── page.tsx               # Landing/marketing page
│   ├── (auth)/
│   │   ├── login/page.tsx
│   │   └── register/page.tsx
│   ├── (dashboard)/           # Protected routes
│   │   ├── layout.tsx         # Dashboard layout with sidebar
│   │   ├── page.tsx           # Personalized feed
│   │   ├── reports/           # Browse all reports
│   │   ├── sources/           # Browse by source
│   │   ├── saved/             # Saved reports
│   │   ├── alerts/            # Manage alerts
│   │   └── settings/          # User settings, subscription
│   └── (admin)/               # Admin panel
│       └── ...
│
├── components/
│   ├── layout/
│   │   ├── Header.tsx         # Navigation, user menu, language toggle
│   │   ├── Sidebar.tsx        # Source filters, tags
│   │   └── MobileNav.tsx
│   ├── reports/
│   │   ├── ReportCard.tsx     # Card in list view
│   │   ├── ReportDetail.tsx   # Full report viewer with EN/FA toggle
│   │   ├── ReportActions.tsx  # Save, share, download PDF buttons
│   │   └── BilingualText.tsx  # Expandable EN/FA content display
│   ├── search/
│   │   ├── SearchBar.tsx
│   │   └── SearchFilters.tsx  # Advanced filters
│   └── ui/                    # shadcn/ui components
│
├── lib/
│   ├── api.ts                 # Axios client with auth interceptors
│   ├── auth.ts                # JWT storage, refresh logic
│   └── utils.ts               # Common utilities
│
├── stores/                    # Zustand stores
│   ├── userStore.ts           # User, subscription, interests
│   └── uiStore.ts             # UI state
│
└── hooks/
    ├── useReports.ts          # TanStack Query for reports (infinite scroll)
    ├── useSearch.ts           # Search with filters
    └── useAuth.ts             # Auth state and actions
```

## Database Design

### Core Tables

**users** - Authentication, subscriptions, quotas
- Subscription tier stored in `subscription_tier` enum (free/pro/enterprise)
- Monthly quotas: `reports_viewed_this_month`, `pdfs_downloaded_this_month`, `api_calls_this_month`
- Quota reset date: `quota_reset_at`
- OAuth support: `google_id`
- Telegram: `telegram_chat_id`, `telegram_verified`

**sources** - Think tanks with crawler configuration
- `crawler_config` (JSONB) stores per-source crawling logic:
  - Selectors (CSS/XPath)
  - Pagination strategy (click/url/scroll)
  - JS rendering requirement
  - Rate limiting delays
- `consecutive_failures` for circuit breaker pattern
- `last_crawled_at`, `last_success_at` for monitoring

**reports** - Publications with translations
- Original: `title_en`, `content_en`, `summary_en`, `authors` (array)
- Translated: `title_fa`, `content_fa`, `summary_fa`
- Status tracking: `status` enum (pending/processing/translated/failed)
- Translation metadata: `translation_model`, `translation_cost`
- Analytics: `view_count`, `save_count`, `share_count`
- Search: `search_vector` (tsvector for PostgreSQL FTS)

**tags** - Hierarchical categorization
- Categories: 'region', 'topic', 'policy_area'
- `parent_id` for hierarchy
- Bilingual: `name_en`, `name_fa`

**report_tags** - Many-to-many with AI confidence
- `confidence` (float) for AI-assigned tags
- `is_manual` for admin overrides

**user_interests** - Personalization weights
- `weight` (float) indicates interest strength

**user_alerts** - Keyword monitoring
- `keyword`, `keyword_fa` (optional Persian translation)
- `source_ids` (array) for filtering
- `notification_channels` (array of enums: email/telegram/push/in_app)

### Important JSONB Fields

**sources.crawler_config** example:
```json
{
  "type": "scrapy" | "playwright" | "rss",
  "list_selector": "div.publication-item",
  "title_selector": "h2.title a",
  "content_selector": "div.article-body",
  "pagination": {
    "type": "click" | "url" | "scroll",
    "max_pages": 5
  },
  "requires_js": false,
  "delay_seconds": 2
}
```

**user_saved_reports.highlights** - Text annotation positions

## Critical Implementation Details

### Crawler System

**Per-Source Custom Parsers:**
Each think tank requires a custom parser in `backend/app/crawler/parsers/`. Example structure:

```python
# crawler/parsers/brookings.py
from crawler.base import BaseCrawler

class BrookingsParser(BaseCrawler):
    def get_list_urls(self) -> list[str]:
        """Return URLs to scrape for publication lists"""
        return ["https://www.brookings.edu/research/?page={i}" for i in range(1, 6)]

    def parse_list_page(self, html: str) -> list[str]:
        """Extract publication URLs from listing page"""
        # CSS selector extraction

    def parse_detail_page(self, html: str) -> dict:
        """Extract title, content, authors, date, etc."""
        # Return structured data
```

**Crawler Configuration:**
Stored in database `sources.crawler_config` (JSONB), loaded dynamically per source.

**Scheduling:**
- Celery Beat schedules `schedule_all_crawlers()` every 6 hours
- High-priority sources crawled more frequently
- Staggered delays to avoid overwhelming any single source

**Error Handling:**
- Exponential backoff on failures
- Circuit breaker: disable source after 5 `consecutive_failures`
- Admin alert via Telegram on critical failures

**Anti-Bot Measures:**
- User-Agent rotation
- Random delays (2-5 seconds)
- Playwright with stealth plugin for JS-heavy sites
- Respect robots.txt (configurable override)

### AI Translation Pipeline

**Translation Service** (`services/translation.py`):

**Chunking Strategy:**
- Max 2000 words per chunk (to stay within token limits)
- 100-word overlap between chunks for context continuity
- Preserve paragraph boundaries when splitting

**Model Selection:**
- Free tier: `gpt-4o-mini`
- Pro tier: `gpt-4o` (primary)
- Fallback: `claude-3-5-sonnet-20241022` on rate limits or errors

**Translation Prompt:**
System message emphasizes:
1. Preserve formal academic tone
2. Keep technical terms accurate (provide English in parentheses if needed)
3. Maintain paragraph structure
4. Translate organization names; keep person names in original form
5. Convert dates to Persian calendar where appropriate

**Cost Tracking:**
- Store `translation_cost` per report
- Monthly budget alerts at $500 (warning), $800 (critical), $1000 (hard limit)
- Track usage by model for cost optimization

**Celery Task Flow:**
```
New Report Scraped
  → tasks/translation.py:translate_report_task(report_id)
  → Chunk content
  → Parallel API calls (one per chunk)
  → Reassemble translation
  → Update report status → 'translated'
  → Trigger tasks/pdf.py:generate_pdf_task() (if user has quota)
```

### PDF Generation

**RTL Persian PDF** (`services/pdf_generator.py`):
- WeasyPrint with **Vazir font** (must be in `backend/static/fonts/`)
- Jinja2 templates in `backend/templates/pdf/`
- CSS: `direction: rtl; text-align: right; font-family: 'Vazir';`
- Page headers: Source logo, Persian date (Jalali)
- Page footers: Original URL, page numbers, platform branding

**PDF Structure:**
```
┌──────────────────────────────────┐
│ Header: Logo | Date (Jalali)    │
├──────────────────────────────────┤
│ Title (Persian, 24px bold)       │
│ Title (English, 14px gray)       │
├──────────────────────────────────┤
│ Authors                          │
├──────────────────────────────────┤
│ Summary Box (highlighted)        │
├──────────────────────────────────┤
│ Main Content (RTL justified)     │
├──────────────────────────────────┤
│ Footer: URL | Page X/Y | Logo   │
└──────────────────────────────────┘
```

**Storage:**
- Generated PDFs uploaded to MinIO
- `pdf_path` stored in reports table
- Presigned URLs for downloads (1-hour expiry)

### Subscription & Quotas

**Quota Enforcement** (`services/quota.py`):
- Middleware checks quotas before serving reports/PDFs
- Increment after successful delivery
- Monthly reset via Celery Beat on `quota_reset_at`

**Stripe Integration** (`services/subscription.py`):
1. Checkout session creation → redirect to Stripe
2. Webhook handling: `checkout.session.completed`, `customer.subscription.updated`, `invoice.payment_failed`
3. Update `users.subscription_tier`, `subscription_status`

**Tier Limits:**
| Feature | Free | Pro | Enterprise |
|---------|------|-----|-----------|
| Reports/month | 10 | Unlimited | Unlimited |
| PDFs/month | 5 | Unlimited | Unlimited |
| Alerts | 3 | 20 | Unlimited |
| API calls/month | 0 | 1000 | Unlimited |
| Translation | gpt-4o-mini | gpt-4o | gpt-4o + human review |

### Search Implementation

**Two-Tier Strategy:**

1. **PostgreSQL FTS** (always available):
   - `search_vector` tsvector column on reports
   - Trigger automatically updates on INSERT/UPDATE
   - Trigram similarity (`pg_trgm`) for fuzzy matching

2. **Elasticsearch** (production):
   - Persian analyzer for `content_fa`, `title_fa`
   - English analyzer for `content_en`, `title_en`
   - Faceted search: filter by source, tags, date range
   - Aggregations for trending/analytics

### Authentication Flow

**JWT-Based with Refresh Tokens:**
1. POST `/auth/login` → `access_token` (15 min) + `refresh_token` (7 days)
2. Access token in `Authorization: Bearer <token>` header
3. On 401, POST `/auth/refresh` with refresh token → new access token
4. Refresh token rotation on use (invalidate old, issue new)

**OAuth (Google):**
- GET `/auth/google` → redirect to Google consent
- GET `/auth/google/callback` → exchange code, create/link user, return tokens

**Telegram Integration:**
- Bot command `/start` → generates verification code
- User enters code in web app
- Links `telegram_chat_id` to user account

### Notification System

**Multi-Channel Delivery** (`services/notification.py`):

**Email:**
- MJML templates in `backend/templates/email/`
- Sent via Resend or AWS SES
- Daily/weekly digests scheduled by Celery Beat

**Telegram:**
- Bot sends formatted messages with inline buttons
- Real-time alerts on keyword matches
- Commands: `/start`, `/subscribe`, `/search`, `/latest`, `/alert`

**In-App:**
- Stored in `notifications` table
- Real-time via WebSocket (optional) or polling
- Unread badge in UI

**Alert Matching Engine:**
When new report is published:
1. Load all active `user_alerts`
2. Match `keyword` (case-insensitive substring) in `title_en`, `content_en`
3. Filter by `source_ids`, `tag_ids` if specified
4. Queue notification tasks for each match

### Caching Strategy

**Redis Cache Layers:**

```python
CACHE_CONFIG = {
    "reports:list:{filters_hash}": 300,     # 5 min
    "reports:detail:{report_id}": 3600,     # 1 hour
    "users:session:{user_id}": 900,         # 15 min
    "sources:list": 86400,                  # 24 hours
    "tags:list": 86400,                     # 24 hours
    "reports:trending:{period}": 1800,      # 30 min
}
```

**Invalidation Patterns:**
- Report created/updated → invalidate `reports:list:*`, `reports:detail:{id}`
- Source updated → invalidate `sources:list`
- User subscription changed → invalidate `users:session:{id}`

## Testing Strategy

**Test Structure:**
```
backend/tests/
├── unit/                      # Fast, isolated tests
│   ├── test_translation_service.py
│   ├── test_pdf_generator.py
│   ├── test_quota_service.py
│   └── test_tag_extraction.py
├── integration/               # Database + API tests
│   ├── test_auth_flow.py
│   ├── test_report_crud.py
│   └── test_subscription_flow.py
└── fixtures/
    ├── sample_reports.json
    └── mock_responses.py
```

**Running Tests:**
- Unit tests should mock external dependencies (OpenAI, Stripe, etc.)
- Integration tests use test database (separate from dev)
- Use `pytest-asyncio` for async test functions
- Coverage target: >80%

## Environment Variables

See `.env.example`. Critical variables:

```bash
# Database
DATABASE_URL=postgresql://user:pass@localhost:5432/thinktank

# Redis
REDIS_URL=redis://localhost:6379/0

# AI Services
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...

# Auth
JWT_SECRET_KEY=<256-bit-secret>
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7

# Stripe
STRIPE_SECRET_KEY=sk_...
STRIPE_WEBHOOK_SECRET=whsec_...

# Email
RESEND_API_KEY=re_...

# Telegram
TELEGRAM_BOT_TOKEN=...

# MinIO
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=...
MINIO_SECRET_KEY=...
MINIO_BUCKET=thinktank

# Monitoring
SENTRY_DSN=https://...
```

## Common Development Patterns

### Async SQLAlchemy Query

```python
from sqlalchemy import select
from app.database import get_db

async def get_report(report_id: UUID):
    async with get_db() as db:
        result = await db.execute(select(Report).where(Report.id == report_id))
        return result.scalar_one_or_none()
```

### Celery Task Definition

```python
from app.tasks.celery import celery_app

@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def translate_report_task(self, report_id: str):
    try:
        # Translation logic
        pass
    except Exception as exc:
        raise self.retry(exc=exc, countdown=60)
```

### Quota Check

```python
from app.services.quota import check_quota, increment_quota

async def view_report(user: User, report_id: UUID):
    await check_quota(user, "reports_viewed")  # Raises 429 if exceeded
    # ... serve report ...
    await increment_quota(user, "reports_viewed")
```

### Redis Caching

```python
from app.services.cache import cache_get, cache_set

async def get_trending_reports():
    cached = await cache_get("trending:reports")
    if cached:
        return cached

    reports = await db_query_trending()
    await cache_set("trending:reports", reports, ttl=3600)
    return reports
```

## Implementation Priorities

**Phase 1 (Weeks 1-3): Foundation**
- PostgreSQL schema + Alembic migrations
- JWT auth + user registration
- Basic FastAPI endpoints (users, sources, reports listing)
- Next.js setup with RTL support

**Phase 2 (Weeks 4-6): Crawlers**
- Base crawler class + Celery setup
- Implement 5 priority parsers (Brookings, CSIS, CFR, RAND, Carnegie)
- Remaining 21 parsers
- Crawler health monitoring

**Phase 3 (Weeks 7-9): AI Integration**
- OpenAI translation with chunking
- Tag extraction
- WeasyPrint PDF generation
- MinIO storage

**Phase 4 (Weeks 10-12): User Features**
- Personalized dashboard
- PostgreSQL FTS search
- Saved reports + folders
- Keyword alerts

**Phase 5 (Weeks 13-15): Monetization**
- Stripe integration + quotas
- Email digests (MJML templates)
- Telegram bot
- Admin panel

**Phase 6 (Weeks 16-18): Production**
- Testing (unit + integration)
- Monitoring (Prometheus, Grafana, Sentry)
- CI/CD pipeline
- Kubernetes deployment

## Critical Gotchas

1. **RTL Support Everywhere**: All Persian text must use `direction: rtl` in CSS. PDFs require Vazir font. Next.js needs `dir="rtl"` on HTML element.

2. **Translation Costs**: Track `translation_cost` per report. Monitor monthly spend closely. gpt-4o is expensive (~$10/1M output tokens).

3. **Crawler Resilience**: Handle `consecutive_failures` to prevent infinite retries. Disable source after 5 failures.

4. **Quota Enforcement**: ALWAYS check quotas before serving premium content. Increment after delivery, not before.

5. **Async Everything**: Use `async`/`await` throughout backend. SQLAlchemy queries, HTTP clients, Celery tasks should all be async.

6. **Security**:
   - Parameterized queries (SQLAlchemy ORM prevents SQL injection)
   - Input validation with Pydantic
   - Rate limiting per user + per endpoint
   - HTTPS only (HSTS headers)

7. **Celery Beat Schedule**: Ensure only ONE beat instance runs (use Redis lock or Kubernetes single replica).

8. **PDF Generation**: WeasyPrint is CPU-intensive. Run PDF workers separately, scale horizontally.

9. **Search Vector Updates**: PostgreSQL trigger auto-updates `search_vector` on report INSERT/UPDATE. Don't update manually.

10. **JWT Refresh**: Rotate refresh tokens on use to prevent replay attacks. Store `jti` for revocation.
