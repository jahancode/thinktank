# Think Tank Intelligence Platform — Complete Technical Specification

**Version:** 2.0  
**Status:** Ready for Development  
**Target:** AI Coding Agent Implementation

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Product Vision & Business Model](#2-product-vision--business-model)
3. [System Architecture](#3-system-architecture)
4. [Technology Stack](#4-technology-stack)
5. [Database Design](#5-database-design)
6. [Authentication & Authorization](#6-authentication--authorization)
7. [Subscription & Billing System](#7-subscription--billing-system)
8. [Crawler System](#8-crawler-system)
9. [AI Processing Pipeline](#9-ai-processing-pipeline)
10. [Search & Discovery](#10-search--discovery)
11. [Notification System](#11-notification-system)
12. [API Specification](#12-api-specification)
13. [Frontend Application](#13-frontend-application)
14. [PDF Generation System](#14-pdf-generation-system)
15. [Admin Panel](#15-admin-panel)
16. [Caching Strategy](#16-caching-strategy)
17. [Security Implementation](#17-security-implementation)
18. [Monitoring & Analytics](#18-monitoring--analytics)
19. [DevOps & Deployment](#19-devops--deployment)
20. [Testing Strategy](#20-testing-strategy)
21. [Project Structure](#21-project-structure)
22. [Source List & Crawler Configurations](#22-source-list--crawler-configurations)
23. [Implementation Priorities](#23-implementation-priorities)

---

## 1. Executive Summary

### 1.1 Purpose
Build an intelligent platform that automatically monitors 26+ international think tanks, extracts their publications, translates content to Persian using AI, and delivers personalized research feeds to users through web and PDF formats.

### 1.2 Core Value Propositions
- **Aggregation:** Single dashboard for all major think tank publications
- **Translation:** AI-powered Persian translation preserving academic tone
- **Personalization:** Content filtered by user research interests
- **Accessibility:** Both free summaries and full-text for accessible content
- **Portability:** PDF export with proper RTL formatting

### 1.3 Target Users
- Policy researchers and analysts
- Academic institutions
- Government officials
- Journalists covering international affairs
- Strategic consultants

---

## 2. Product Vision & Business Model

### 2.1 Subscription Tiers

| Feature | Free | Pro ($19/mo) | Enterprise ($99/mo) |
|---------|------|--------------|---------------------|
| Daily report access | 10 reports | Unlimited | Unlimited |
| Translation quality | Standard | Premium (GPT-4o) | Premium + Human review |
| PDF downloads | 5/month | Unlimited | Unlimited |
| Custom alerts | 3 keywords | 20 keywords | Unlimited |
| Email digests | Weekly only | Daily/Weekly | Real-time + Custom |
| API access | ❌ | Limited (1000 req/mo) | Full access |
| Custom sources | ❌ | ❌ | Up to 10 custom sources |
| Team members | 1 | 1 | Up to 25 |
| Priority support | ❌ | Email | Dedicated manager |
| Data export | ❌ | CSV | CSV + JSON + API |
| Historical archive | 30 days | 1 year | Unlimited |

### 2.2 Revenue Projections (for business planning)
- Track Monthly Recurring Revenue (MRR)
- Track Customer Acquisition Cost (CAC)
- Track Lifetime Value (LTV)
- Churn rate monitoring

### 2.3 Future Monetization Options
- White-label solution for institutions
- API marketplace for developers
- Custom research reports (AI-generated deep dives)
- Sponsored content placement (clearly labeled)

---

## 3. System Architecture

### 3.1 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                            CLIENTS                                       │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐                │
│  │   Web    │  │  Mobile  │  │ Telegram │  │   API    │                │
│  │  (Next)  │  │  (PWA)   │  │   Bot    │  │ Clients  │                │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘                │
└───────┼─────────────┼─────────────┼─────────────┼───────────────────────┘
        │             │             │             │
        └─────────────┴──────┬──────┴─────────────┘
                             │
                    ┌────────▼────────┐
                    │   API Gateway   │
                    │    (Nginx)      │
                    └────────┬────────┘
                             │
        ┌────────────────────┼────────────────────┐
        │                    │                    │
┌───────▼───────┐   ┌───────▼───────┐   ┌───────▼───────┐
│   FastAPI     │   │   FastAPI     │   │   FastAPI     │
│  (Auth/User)  │   │  (Content)    │   │  (Search)     │
└───────┬───────┘   └───────┬───────┘   └───────┬───────┘
        │                   │                   │
        └───────────────────┼───────────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        │                   │                   │
┌───────▼───────┐   ┌───────▼───────┐   ┌───────▼───────┐
│  PostgreSQL   │   │    Redis      │   │ Elasticsearch │
│   (Primary)   │   │   (Cache)     │   │   (Search)    │
└───────────────┘   └───────────────┘   └───────────────┘
                            
                    ┌───────────────┐
                    │  Celery Beat  │
                    │  (Scheduler)  │
                    └───────┬───────┘
                            │
        ┌───────────────────┼───────────────────┐
        │                   │                   │
┌───────▼───────┐   ┌───────▼───────┐   ┌───────▼───────┐
│Crawler Worker │   │  AI Worker    │   │  PDF Worker   │
│  (Scrapy)     │   │ (Translation) │   │ (WeasyPrint)  │
└───────────────┘   └───────────────┘   └───────────────┘
                            │
                    ┌───────▼───────┐
                    │    MinIO      │
                    │ (File Store)  │
                    └───────────────┘
```

### 3.2 Service Components

| Service | Responsibility | Scaling Strategy |
|---------|---------------|------------------|
| API Gateway | Rate limiting, SSL, routing | Horizontal (Nginx replicas) |
| Auth Service | User management, JWT, OAuth | Horizontal |
| Content Service | Reports CRUD, translations | Horizontal |
| Search Service | Full-text search, filters | Elasticsearch cluster |
| Crawler Workers | Web scraping | Horizontal (per-source) |
| AI Workers | Translation, summarization | Horizontal (GPU optional) |
| PDF Workers | Document generation | Horizontal |
| Notification Service | Email, Telegram, Push | Queue-based |

---

## 4. Technology Stack

### 4.1 Backend

| Component | Technology | Justification |
|-----------|------------|---------------|
| Framework | FastAPI (Python 3.11+) | Async support, OpenAPI docs, type hints |
| ORM | SQLAlchemy 2.0 | Async support, migrations with Alembic |
| Task Queue | Celery 5.x + Redis | Reliable, battle-tested |
| Scheduler | Celery Beat | Integrated with task queue |
| Web Scraping | Scrapy + Playwright | Static + dynamic content |
| AI SDK | OpenAI Python SDK + LangChain | Flexibility, fallbacks |

### 4.2 Frontend

| Component | Technology | Justification |
|-----------|------------|---------------|
| Framework | Next.js 14 (App Router) | SSR, SEO, React ecosystem |
| Styling | Tailwind CSS + shadcn/ui | Rapid development, RTL support |
| State | Zustand + TanStack Query | Simple, performant |
| Charts | Recharts | React-native, responsive |
| Internationalization | next-intl | RTL + multi-language |

### 4.3 Infrastructure

| Component | Technology | Justification |
|-----------|------------|---------------|
| Database | PostgreSQL 16 | JSON support, FTS, reliability |
| Cache | Redis 7 | Session, cache, pub/sub |
| Search | Elasticsearch 8 or Meilisearch | Full-text, faceted search |
| File Storage | MinIO (S3 compatible) | Self-hosted, scalable |
| Reverse Proxy | Nginx | SSL, load balancing |
| Containers | Docker + Docker Compose | Development parity |
| Orchestration | Kubernetes (production) | Auto-scaling, self-healing |

### 4.4 External Services

| Service | Provider | Purpose |
|---------|----------|---------|
| AI Translation | OpenAI GPT-4o (primary), Claude (fallback) | Translation, summarization |
| Email | Resend or AWS SES | Transactional emails |
| Payments | Stripe | Subscriptions, invoicing |
| Error Tracking | Sentry | Error monitoring |
| Analytics | PostHog (self-hosted) | User behavior |
| CDN | Cloudflare | Static assets, DDoS protection |

---

## 5. Database Design

### 5.1 Entity Relationship Diagram

```
┌─────────────┐       ┌─────────────┐       ┌─────────────┐
│    Users    │       │   Reports   │       │   Sources   │
├─────────────┤       ├─────────────┤       ├─────────────┤
│ id (PK)     │       │ id (PK)     │       │ id (PK)     │
│ email       │       │ source_id   │───────│ name        │
│ password    │       │ title_en    │       │ slug        │
│ full_name   │       │ title_fa    │       │ base_url    │
│ avatar_url  │       │ content_en  │       │ logo_url    │
│ role        │       │ content_fa  │       │ category    │
│ subscription│       │ summary_en  │       │ country     │
│ created_at  │       │ summary_fa  │       │ is_active   │
│ updated_at  │       │ authors     │       │ crawler_cfg │
└──────┬──────┘       │ published_at│       │ created_at  │
       │              │ scraped_at  │       └─────────────┘
       │              │ content_type│
       │              │ is_paid     │       ┌─────────────┐
       │              │ original_url│       │    Tags     │
       │              │ pdf_path    │       ├─────────────┤
       │              │ word_count  │       │ id (PK)     │
       │              │ read_time   │       │ name_en     │
       │              │ status      │       │ name_fa     │
       │              │ created_at  │       │ slug        │
       │              └──────┬──────┘       │ category    │
       │                     │              └──────┬──────┘
       │                     │                     │
       │              ┌──────▼──────┐              │
       │              │ ReportTags  │◄─────────────┘
       │              ├─────────────┤
       │              │ report_id   │
       │              │ tag_id      │
       │              └─────────────┘
       │
       │              ┌─────────────┐
       ├──────────────► UserSavedReports
       │              ├─────────────┤
       │              │ user_id     │
       │              │ report_id   │
       │              │ saved_at    │
       │              │ notes       │
       │              └─────────────┘
       │
       │              ┌─────────────┐
       ├──────────────► UserInterests
       │              ├─────────────┤
       │              │ user_id     │
       │              │ tag_id      │
       │              │ weight      │
       │              └─────────────┘
       │
       │              ┌─────────────┐
       └──────────────► UserAlerts
                      ├─────────────┤
                      │ id (PK)     │
                      │ user_id     │
                      │ keyword     │
                      │ sources[]   │
                      │ is_active   │
                      │ created_at  │
                      └─────────────┘
```

### 5.2 Complete Schema Definition

```sql
-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";  -- For fuzzy search

-- Enum types
CREATE TYPE user_role AS ENUM ('user', 'admin', 'super_admin');
CREATE TYPE subscription_tier AS ENUM ('free', 'pro', 'enterprise');
CREATE TYPE subscription_status AS ENUM ('active', 'cancelled', 'past_due', 'trialing');
CREATE TYPE content_type AS ENUM ('full', 'summary', 'abstract');
CREATE TYPE report_status AS ENUM ('pending', 'processing', 'translated', 'failed', 'archived');
CREATE TYPE source_category AS ENUM ('us_domestic', 'us_foreign_policy', 'european', 'israeli', 'other');
CREATE TYPE notification_type AS ENUM ('email', 'telegram', 'push', 'in_app');
CREATE TYPE digest_frequency AS ENUM ('realtime', 'daily', 'weekly', 'none');

-- Users table
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255),  -- NULL for OAuth users
    full_name VARCHAR(255),
    avatar_url TEXT,
    role user_role DEFAULT 'user',
    
    -- Subscription
    subscription_tier subscription_tier DEFAULT 'free',
    subscription_status subscription_status DEFAULT 'active',
    subscription_started_at TIMESTAMP WITH TIME ZONE,
    subscription_ends_at TIMESTAMP WITH TIME ZONE,
    stripe_customer_id VARCHAR(255),
    stripe_subscription_id VARCHAR(255),
    
    -- Preferences
    preferred_language VARCHAR(10) DEFAULT 'fa',
    digest_frequency digest_frequency DEFAULT 'daily',
    timezone VARCHAR(50) DEFAULT 'Asia/Tehran',
    
    -- Quotas (reset monthly)
    reports_viewed_this_month INTEGER DEFAULT 0,
    pdfs_downloaded_this_month INTEGER DEFAULT 0,
    api_calls_this_month INTEGER DEFAULT 0,
    quota_reset_at TIMESTAMP WITH TIME ZONE,
    
    -- OAuth
    google_id VARCHAR(255),
    
    -- Telegram integration
    telegram_chat_id BIGINT,
    telegram_username VARCHAR(255),
    telegram_verified BOOLEAN DEFAULT FALSE,
    
    -- Metadata
    last_login_at TIMESTAMP WITH TIME ZONE,
    is_active BOOLEAN DEFAULT TRUE,
    is_verified BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Sources (Think Tanks)
CREATE TABLE sources (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    slug VARCHAR(100) UNIQUE NOT NULL,
    base_url TEXT NOT NULL,
    rss_url TEXT,
    logo_url TEXT,
    description TEXT,
    category source_category,
    country VARCHAR(100),
    
    -- Crawler configuration (JSON for flexibility)
    crawler_config JSONB DEFAULT '{}',
    /*
    Example crawler_config:
    {
        "type": "scrapy" | "playwright" | "rss",
        "list_selector": "div.publication-item",
        "title_selector": "h2.title a",
        "content_selector": "div.article-body",
        "date_selector": "span.date",
        "date_format": "%B %d, %Y",
        "pagination": {
            "type": "click" | "url" | "scroll",
            "selector": "a.next-page",
            "max_pages": 5
        },
        "requires_js": false,
        "delay_seconds": 2,
        "custom_headers": {}
    }
    */
    
    -- Status
    is_active BOOLEAN DEFAULT TRUE,
    last_crawled_at TIMESTAMP WITH TIME ZONE,
    last_success_at TIMESTAMP WITH TIME ZONE,
    consecutive_failures INTEGER DEFAULT 0,
    
    -- Metadata
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Tags for categorization
CREATE TABLE tags (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name_en VARCHAR(100) NOT NULL,
    name_fa VARCHAR(100),
    slug VARCHAR(100) UNIQUE NOT NULL,
    category VARCHAR(50),  -- 'region', 'topic', 'policy_area'
    parent_id UUID REFERENCES tags(id),
    usage_count INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Reports (Main content table)
CREATE TABLE reports (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    source_id UUID NOT NULL REFERENCES sources(id),
    
    -- Original content
    original_url TEXT UNIQUE NOT NULL,
    title_en TEXT NOT NULL,
    content_en TEXT,
    summary_en TEXT,
    authors TEXT[],  -- Array of author names
    
    -- Translated content
    title_fa TEXT,
    content_fa TEXT,
    summary_fa TEXT,
    
    -- Metadata
    content_type content_type DEFAULT 'full',
    is_paid BOOLEAN DEFAULT FALSE,
    published_at TIMESTAMP WITH TIME ZONE,
    scraped_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- Processing status
    status report_status DEFAULT 'pending',
    translation_model VARCHAR(50),  -- 'gpt-4o', 'claude-3', etc.
    translation_cost DECIMAL(10, 6),  -- Track API costs
    processing_error TEXT,
    retry_count INTEGER DEFAULT 0,
    
    -- Generated assets
    pdf_path TEXT,
    pdf_generated_at TIMESTAMP WITH TIME ZONE,
    thumbnail_url TEXT,
    
    -- Analytics
    word_count INTEGER,
    read_time_minutes INTEGER,
    view_count INTEGER DEFAULT 0,
    save_count INTEGER DEFAULT 0,
    share_count INTEGER DEFAULT 0,
    
    -- Search optimization
    search_vector tsvector,  -- PostgreSQL full-text search
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Report-Tag relationship
CREATE TABLE report_tags (
    report_id UUID REFERENCES reports(id) ON DELETE CASCADE,
    tag_id UUID REFERENCES tags(id) ON DELETE CASCADE,
    confidence FLOAT DEFAULT 1.0,  -- AI-assigned confidence
    is_manual BOOLEAN DEFAULT FALSE,
    PRIMARY KEY (report_id, tag_id)
);

-- User interests (for personalization)
CREATE TABLE user_interests (
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    tag_id UUID REFERENCES tags(id) ON DELETE CASCADE,
    weight FLOAT DEFAULT 1.0,  -- Higher = more interested
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    PRIMARY KEY (user_id, tag_id)
);

-- User source preferences
CREATE TABLE user_source_preferences (
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    source_id UUID REFERENCES sources(id) ON DELETE CASCADE,
    is_favorite BOOLEAN DEFAULT FALSE,
    is_muted BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    PRIMARY KEY (user_id, source_id)
);

-- Saved reports
CREATE TABLE user_saved_reports (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    report_id UUID NOT NULL REFERENCES reports(id) ON DELETE CASCADE,
    folder VARCHAR(100) DEFAULT 'default',
    notes TEXT,
    highlights JSONB DEFAULT '[]',  -- Array of highlighted text positions
    saved_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE (user_id, report_id)
);

-- User keyword alerts
CREATE TABLE user_alerts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    keyword VARCHAR(255) NOT NULL,
    keyword_fa VARCHAR(255),  -- Optional Persian translation
    source_ids UUID[],  -- Empty = all sources
    tag_ids UUID[],  -- Optional tag filter
    notification_channels notification_type[] DEFAULT ARRAY['email'::notification_type],
    is_active BOOLEAN DEFAULT TRUE,
    last_triggered_at TIMESTAMP WITH TIME ZONE,
    trigger_count INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Notifications
CREATE TABLE notifications (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    type notification_type NOT NULL,
    title VARCHAR(255) NOT NULL,
    body TEXT,
    data JSONB DEFAULT '{}',
    report_id UUID REFERENCES reports(id),
    is_read BOOLEAN DEFAULT FALSE,
    sent_at TIMESTAMP WITH TIME ZONE,
    read_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Reading history (for recommendations)
CREATE TABLE reading_history (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    report_id UUID NOT NULL REFERENCES reports(id) ON DELETE CASCADE,
    time_spent_seconds INTEGER,
    scroll_depth FLOAT,  -- 0.0 to 1.0
    finished BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Crawler logs
CREATE TABLE crawler_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    source_id UUID NOT NULL REFERENCES sources(id),
    started_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    finished_at TIMESTAMP WITH TIME ZONE,
    status VARCHAR(50),  -- 'success', 'partial', 'failed'
    reports_found INTEGER DEFAULT 0,
    reports_new INTEGER DEFAULT 0,
    error_message TEXT,
    error_traceback TEXT,
    duration_seconds INTEGER
);

-- API usage tracking
CREATE TABLE api_usage (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id),
    endpoint VARCHAR(255) NOT NULL,
    method VARCHAR(10) NOT NULL,
    status_code INTEGER,
    response_time_ms INTEGER,
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes for performance
CREATE INDEX idx_reports_source ON reports(source_id);
CREATE INDEX idx_reports_status ON reports(status);
CREATE INDEX idx_reports_published ON reports(published_at DESC);
CREATE INDEX idx_reports_search ON reports USING GIN(search_vector);
CREATE INDEX idx_reports_url ON reports(original_url);
CREATE INDEX idx_user_interests_user ON user_interests(user_id);
CREATE INDEX idx_notifications_user_unread ON notifications(user_id) WHERE is_read = FALSE;
CREATE INDEX idx_reading_history_user ON reading_history(user_id, created_at DESC);

-- Trigger to update search vector
CREATE OR REPLACE FUNCTION update_report_search_vector()
RETURNS TRIGGER AS $$
BEGIN
    NEW.search_vector := 
        setweight(to_tsvector('english', COALESCE(NEW.title_en, '')), 'A') ||
        setweight(to_tsvector('english', COALESCE(NEW.summary_en, '')), 'B') ||
        setweight(to_tsvector('english', COALESCE(NEW.content_en, '')), 'C');
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER report_search_vector_update
    BEFORE INSERT OR UPDATE ON reports
    FOR EACH ROW
    EXECUTE FUNCTION update_report_search_vector();

-- Trigger to update timestamps
CREATE OR REPLACE FUNCTION update_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_users_timestamp BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_timestamp();
CREATE TRIGGER update_sources_timestamp BEFORE UPDATE ON sources
    FOR EACH ROW EXECUTE FUNCTION update_timestamp();
CREATE TRIGGER update_reports_timestamp BEFORE UPDATE ON reports
    FOR EACH ROW EXECUTE FUNCTION update_timestamp();
```

---

## 6. Authentication & Authorization

### 6.1 Authentication Methods

| Method | Implementation | Use Case |
|--------|---------------|----------|
| Email/Password | bcrypt + JWT | Primary method |
| Google OAuth | OAuth 2.0 | Social login |
| Magic Link | Email token | Passwordless option |
| API Key | SHA-256 hash | API access |

### 6.2 JWT Token Structure

```python
# Access Token Payload (expires: 15 minutes)
{
    "sub": "user_uuid",
    "email": "user@example.com",
    "role": "user",
    "tier": "pro",
    "iat": 1699900000,
    "exp": 1699900900,
    "type": "access"
}

# Refresh Token Payload (expires: 7 days)
{
    "sub": "user_uuid",
    "iat": 1699900000,
    "exp": 1700504800,
    "type": "refresh",
    "jti": "unique_token_id"  # For revocation
}
```

### 6.3 Permission System

```python
# Role-based permissions
PERMISSIONS = {
    "user": [
        "reports:read",
        "reports:save",
        "profile:read",
        "profile:update",
        "alerts:manage",
    ],
    "pro": [
        *PERMISSIONS["user"],
        "reports:download_pdf",
        "api:access",
        "export:csv",
    ],
    "enterprise": [
        *PERMISSIONS["pro"],
        "team:manage",
        "custom_sources:add",
        "export:json",
        "api:unlimited",
    ],
    "admin": [
        "*",  # All permissions
    ],
}
```

### 6.4 Rate Limiting

| Tier | API Calls/Hour | Login Attempts/Hour |
|------|---------------|---------------------|
| Anonymous | 20 | 5 |
| Free | 100 | 10 |
| Pro | 500 | 20 |
| Enterprise | 5000 | 50 |

---

## 7. Subscription & Billing System

```

### 8.3 Crawler Task Implementation

```python
# tasks/crawler.py
from celery import shared_task
from datetime import datetime, timedelta

@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=300,
    rate_limit="10/m",
)
def crawl_source(self, source_id: str) -> dict:
    """
    Crawl a single source for new content.
    
    Returns:
        {
            "source_id": str,
            "started_at": datetime,
            "finished_at": datetime,
            "reports_found": int,
            "reports_new": int,
            "status": "success" | "partial" | "failed",
            "errors": list[str],
        }
    """

@shared_task
def schedule_all_crawlers():
    """
    Celery Beat task: Runs every 6 hours.
    Queues crawl tasks for all active sources with staggered delays.
    """

@shared_task
def cleanup_failed_crawls():
    """
    Celery Beat task: Runs daily.
    - Retry failed crawls
    - Alert admin if consecutive failures > 5
    - Archive stale reports
    """
```

### 8.4 Anti-Bot Handling Strategy

1. **Respectful Crawling:**
   - Obey robots.txt (configurable override per source)
   - Random delays between 2-5 seconds
   - Limit concurrent requests per domain
   
2. **Bot Detection Evasion:**
   - Rotate User-Agent strings
   - Use residential proxy pool for sensitive sources
   - Playwright with stealth plugin for JS-heavy sites
   
3. **Failure Handling:**
   - Exponential backoff on failures
   - Circuit breaker pattern (disable after 5 consecutive failures)
   - Alert admin via Telegram on critical failures

### 8.5 Content Type Detection

```python
def detect_content_type(page_content: str, config: dict) -> tuple[ContentType, str]:
    """
    Detect if content is full, summary only, or abstract.
    
    Returns:
        (content_type, extracted_text)
    """
    # Check for paywall indicators
    for indicator in config.get("paywall_indicators", []):
        if indicator in page_content:
            # Extract only abstract/summary
            summary = extract_selector(page_content, config["selectors"]["abstract"])
            return (ContentType.SUMMARY, summary)
    
    # Check content length
    full_content = extract_selector(page_content, config["selectors"]["content"])
    if len(full_content) < 500:
        return (ContentType.ABSTRACT, full_content)
    
    return (ContentType.FULL, full_content)
```

---

## 9. AI Processing Pipeline

### 9.1 Pipeline Architecture

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Reports   │────►│   Chunker   │────►│ Translator  │────►│  Assembler  │
│   (Queue)   │     │             │     │   (GPT-4o)  │     │             │
└─────────────┘     └─────────────┘     └─────────────┘     └──────┬──────┘
                                                                   │
                                                                   ▼
                    ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
                    │  Tag        │◄────│  Summarizer │◄────│  Translated │
                    │  Generator  │     │   (GPT-4o)  │     │    Text     │
                    └─────────────┘     └─────────────┘     └─────────────┘
```

### 9.2 Translation Service

```python
class TranslationService:
    # Model configuration
    MODELS = {
        "primary": "gpt-4o",
        "fallback": "claude-3-5-sonnet-20241022",
        "budget": "gpt-4o-mini",  # For free tier
    }
    
    # Chunk settings
    MAX_TOKENS_PER_CHUNK = 2000
    OVERLAP_TOKENS = 100
    
    async def translate_report(
        self,
        report_id: UUID,
        content: str,
        tier: str = "pro",
    ) -> TranslationResult:
        """
        Translate a report with appropriate model based on tier.
        
        Steps:
        1. Split content into overlapping chunks
        2. Translate each chunk with context window
        3. Merge chunks intelligently
        4. Generate summary in Persian
        5. Extract tags
        """
    
    def get_translation_prompt(self, chunk: str, context: str) -> str:
        return f"""You are an expert translator specializing in political science, 
        international relations, and policy analysis. Translate the following text 
        from English to Persian (Farsi).

        CRITICAL REQUIREMENTS:
        1. Preserve the formal academic tone
        2. Keep technical terms accurate (provide English in parentheses if needed)
        3. Maintain paragraph structure
        4. Translate names of organizations; keep person names in original form
        5. Convert dates to Persian calendar where appropriate
        
        CONTEXT FROM PREVIOUS SECTION:
        {context}
        
        TEXT TO TRANSLATE:
        {chunk}
        
        TRANSLATED TEXT (Persian only):"""
```

### 9.3 Cost Management

```python
# Track and manage AI API costs
class CostTracker:
    # Prices per 1M tokens (as of 2024)
    PRICES = {
        "gpt-4o": {"input": 2.50, "output": 10.00},
        "gpt-4o-mini": {"input": 0.15, "output": 0.60},
        "claude-3-5-sonnet": {"input": 3.00, "output": 15.00},
    }
    
    async def estimate_cost(self, text: str, model: str) -> float:
        """Estimate translation cost before processing"""
    
    async def log_usage(
        self,
        report_id: UUID,
        model: str,
        input_tokens: int,
        output_tokens: int,
    ) -> None:
        """Log actual usage for billing and analytics"""
    
    # Monthly budget alerts
    BUDGET_THRESHOLDS = {
        "warning": 500,  # USD
        "critical": 800,
        "hard_limit": 1000,
    }
```

### 9.4 Tag Generation

```python
PREDEFINED_TAGS = {
    "regions": [
        ("middle_east", "خاورمیانه"),
        ("iran", "ایران"),
        ("china", "چین"),
        ("russia", "روسیه"),
        ("europe", "اروپا"),
        ("us_domestic", "امریکا-داخلی"),
        ("israel", "اسرائیل"),
        ("gulf_states", "کشورهای خلیج"),
        # ... more
    ],
    "topics": [
        ("nuclear", "هسته‌ای"),
        ("sanctions", "تحریم‌ها"),
        ("energy", "انرژی"),
        ("security", "امنیت"),
        ("economy", "اقتصاد"),
        ("human_rights", "حقوق بشر"),
        ("technology", "فناوری"),
        ("climate", "اقلیم"),
        # ... more
    ],
    "policy_areas": [
        ("defense", "دفاع"),
        ("diplomacy", "دیپلماسی"),
        ("trade", "تجارت"),
        ("cyber", "سایبری"),
        # ... more
    ],
}

async def generate_tags(content: str, title: str) -> list[dict]:
    """
    Use AI to classify report into predefined tags.
    Returns list of {tag_slug, confidence} dicts.
    """
    prompt = f"""Analyze this policy report and classify it into the following categories.
    Return a JSON array of tags with confidence scores (0.0-1.0).
    
    AVAILABLE TAGS:
    {json.dumps(PREDEFINED_TAGS, indent=2)}
    
    TITLE: {title}
    
    CONTENT (first 2000 chars):
    {content[:2000]}
    
    Return format: [{{"tag": "tag_slug", "confidence": 0.95}}, ...]
    """
```

---

## 10. Search & Discovery

### 10.1 Search Implementation Options

| Option | Pros | Cons | Recommendation |
|--------|------|------|----------------|
| PostgreSQL FTS | Simple, no extra service | Limited relevance tuning | Good for MVP |
| Elasticsearch | Powerful, scalable | Complex, resource heavy | Production |
| Meilisearch | Easy, fast, typo-tolerant | Newer, less features | Great middle-ground |

### 10.2 Search Features

```python
class SearchService:
    async def search(
        self,
        query: str,
        filters: SearchFilters,
        user_id: Optional[UUID] = None,
    ) -> SearchResults:
        """
        Full-text search with filtering and personalization.
        
        Filters:
        - sources: list[UUID]  # Filter by think tanks
        - tags: list[str]  # Filter by topics
        - date_from: date
        - date_to: date
        - content_type: "full" | "summary"
        - is_paid: bool
        - language: "en" | "fa" | "both"
        
        Personalization (when user_id provided):
        - Boost results matching user interests
        - Consider reading history
        - Apply source preferences
        """
    
    async def get_similar_reports(
        self,
        report_id: UUID,
        limit: int = 5,
    ) -> list[Report]:
        """Find similar reports using content similarity"""
    
    async def get_trending(
        self,
        period: str = "week",
        limit: int = 10,
    ) -> list[Report]:
        """Get trending reports by view count"""
```

### 10.3 Elasticsearch Mapping

```json
{
  "mappings": {
    "properties": {
      "title_en": {
        "type": "text",
        "analyzer": "english",
        "fields": {
          "keyword": { "type": "keyword" }
        }
      },
      "title_fa": {
        "type": "text",
        "analyzer": "persian"
      },
      "content_en": {
        "type": "text",
        "analyzer": "english"
      },
      "content_fa": {
        "type": "text",
        "analyzer": "persian"
      },
      "source_id": { "type": "keyword" },
      "tags": { "type": "keyword" },
      "published_at": { "type": "date" },
      "is_paid": { "type": "boolean" },
      "popularity": { "type": "float" }
    }
  }
}
```

---

## 11. Notification System

### 11.1 Notification Channels

| Channel | Use Case | Implementation |
|---------|----------|----------------|
| Email | Digests, alerts | Resend/SES + MJML templates |
| Telegram | Real-time alerts | python-telegram-bot |
| In-App | All notifications | WebSocket + Database |
| Push | Mobile (future) | Firebase FCM |

### 11.2 Digest System

```python
class DigestService:
    async def generate_daily_digest(self, user_id: UUID) -> Digest:
        """
        Generate personalized daily digest.
        
        Contents:
        1. New reports matching user interests (top 10)
        2. Trending reports today (top 5)
        3. Alerts triggered (if any)
        4. Saved reports reminder (unread)
        """
    
    async def send_digest_email(self, user_id: UUID, digest: Digest) -> None:
        """Send formatted HTML email digest"""
    
    # Celery Beat schedule
    # Run at 8:00 AM user's local timezone
```

### 11.3 Telegram Bot Integration

```python
# Bot commands
TELEGRAM_COMMANDS = {
    "/start": "Link your account",
    "/subscribe": "Choose notification preferences",
    "/search <query>": "Search reports",
    "/latest": "Get latest 5 reports",
    "/alert <keyword>": "Create keyword alert",
    "/settings": "Manage preferences",
}

class TelegramNotificationService:
    async def send_alert(
        self,
        chat_id: int,
        report: Report,
        matched_keyword: str,
    ) -> None:
        """Send formatted report alert with inline buttons"""
        
    async def send_digest(
        self,
        chat_id: int,
        reports: list[Report],
    ) -> None:
        """Send digest as formatted message with report links"""
```

### 11.4 Alert Matching Engine

```python
@shared_task
def process_new_report_alerts(report_id: UUID) -> None:
    """
    When new report is published:
    1. Load report with tags
    2. Find all active alerts matching:
       - Keyword in title/content
       - Matching tags
       - Matching sources
    3. Queue notifications for each matched alert
    """
```

---

## 12. API Specification

### 12.1 RESTful Endpoints

```yaml
# Authentication
POST   /api/v1/auth/register          # Create account
POST   /api/v1/auth/login              # Get tokens
POST   /api/v1/auth/refresh            # Refresh access token
POST   /api/v1/auth/logout             # Revoke refresh token
POST   /api/v1/auth/forgot-password    # Send reset email
POST   /api/v1/auth/reset-password     # Set new password
GET    /api/v1/auth/google             # OAuth initiate
GET    /api/v1/auth/google/callback    # OAuth callback

# Users
GET    /api/v1/users/me                # Get current user
PATCH  /api/v1/users/me                # Update profile
GET    /api/v1/users/me/interests      # Get interests
PUT    /api/v1/users/me/interests      # Set interests
GET    /api/v1/users/me/saved          # Get saved reports
GET    /api/v1/users/me/history        # Get reading history
GET    /api/v1/users/me/usage          # Get quota usage

# Reports
GET    /api/v1/reports                 # List reports (paginated)
GET    /api/v1/reports/:id             # Get single report
GET    /api/v1/reports/:id/pdf         # Download PDF
POST   /api/v1/reports/:id/save        # Save report
DELETE /api/v1/reports/:id/save        # Unsave report
GET    /api/v1/reports/search          # Full-text search
GET    /api/v1/reports/trending        # Get trending
GET    /api/v1/reports/recommended     # Personalized recommendations

# Sources
GET    /api/v1/sources                 # List all sources
GET    /api/v1/sources/:id             # Get source details
GET    /api/v1/sources/:id/reports     # Get source's reports
PATCH  /api/v1/sources/:id/preference  # Set user preference

# Tags
GET    /api/v1/tags                    # List all tags
GET    /api/v1/tags/:slug/reports      # Get reports by tag

# Alerts
GET    /api/v1/alerts                  # List user's alerts
POST   /api/v1/alerts                  # Create alert
PATCH  /api/v1/alerts/:id              # Update alert
DELETE /api/v1/alerts/:id              # Delete alert

# Notifications
GET    /api/v1/notifications           # List notifications
PATCH  /api/v1/notifications/:id/read  # Mark as read
POST   /api/v1/notifications/read-all  # Mark all as read

# Subscription
GET    /api/v1/subscription            # Get current subscription
POST   /api/v1/subscription/checkout   # Create checkout session
POST   /api/v1/subscription/portal     # Get billing portal URL
POST   /api/v1/subscription/cancel     # Cancel subscription

# Admin (requires admin role)
GET    /api/v1/admin/stats             # Dashboard stats
GET    /api/v1/admin/users             # List users
GET    /api/v1/admin/crawler/status    # Crawler health
POST   /api/v1/admin/crawler/:id/run   # Trigger crawl
GET    /api/v1/admin/costs             # AI cost tracking
```

### 12.2 Response Formats

```python
# Standard success response
{
    "success": True,
    "data": {...},
    "meta": {
        "page": 1,
        "per_page": 20,
        "total": 150,
        "total_pages": 8,
    }
}

# Error response
{
    "success": False,
    "error": {
        "code": "VALIDATION_ERROR",
        "message": "Invalid email format",
        "details": {
            "field": "email",
            "constraint": "email",
        }
    }
}
```

### 12.3 Pagination

```python
# Query parameters
page: int = 1
per_page: int = 20  # max 100
sort: str = "-published_at"  # prefix with - for DESC
```

---

## 13. Frontend Application

### 13.1 Page Structure

```
/                           # Landing page (marketing)
/login                      # Login page
/register                   # Registration
/dashboard                  # Main dashboard (personalized feed)
/reports                    # All reports with filters
/reports/:id                # Report detail page
/sources                    # Browse by source
/sources/:slug              # Source page
/topics                     # Browse by topic/tag
/topics/:slug               # Topic page
/saved                      # Saved reports
/alerts                     # Manage alerts
/settings                   # User settings
/settings/subscription      # Billing management
/settings/notifications     # Notification preferences
/settings/interests         # Research interests

# Admin routes
/admin                      # Admin dashboard
/admin/users                # User management
/admin/sources              # Source management
/admin/crawler              # Crawler status
/admin/reports              # Report management
```

### 13.2 Key Components

```typescript
// Core UI components
components/
├── layout/
│   ├── Header.tsx           // Navigation, user menu
│   ├── Sidebar.tsx          // Filters, sources list
│   ├── Footer.tsx
│   └── MobileNav.tsx
├── reports/
│   ├── ReportCard.tsx       // Card in list view
│   ├── ReportDetail.tsx     // Full report view
│   ├── ReportContent.tsx    // Bilingual content display
│   ├── ReportActions.tsx    // Save, share, download
│   └── ReportFilters.tsx    // Filter panel
├── search/
│   ├── SearchBar.tsx        // Global search
│   ├── SearchResults.tsx
│   └── SearchFilters.tsx
├── user/
│   ├── InterestSelector.tsx // Tag multi-select
│   ├── AlertManager.tsx
│   └── ProfileForm.tsx
└── common/
    ├── BilingualText.tsx    // EN/FA toggle display
    ├── SourceLogo.tsx
    ├── TagBadge.tsx
    ├── DateDisplay.tsx      // Gregorian/Persian toggle
    └── Pagination.tsx
```

### 13.3 RTL Support Implementation

```typescript
// next.config.js
module.exports = {
  i18n: {
    locales: ['en', 'fa'],
    defaultLocale: 'fa',
    localeDetection: true,
  },
};

// tailwind.config.js
module.exports = {
  content: ['./src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['var(--font-vazir)', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [
    require('tailwindcss-rtl'),  // RTL utilities
  ],
};

// BilingualText component
interface BilingualTextProps {
  textEn: string;
  textFa: string;
  showBoth?: boolean;
  primaryLang?: 'en' | 'fa';
}

function BilingualText({ textEn, textFa, showBoth, primaryLang = 'fa' }: BilingualTextProps) {
  const [expanded, setExpanded] = useState(showBoth);
  
  return (
    <div className="space-y-4">
      {/* Persian text - RTL */}
      <div dir="rtl" lang="fa" className="font-vazir text-right">
        {textFa}
      </div>
      
      {/* English text - LTR (collapsible) */}
      {expanded && (
        <div dir="ltr" lang="en" className="text-left text-gray-600 border-t pt-4">
          {textEn}
        </div>
      )}
      
      <button onClick={() => setExpanded(!expanded)}>
        {expanded ? 'پنهان کردن متن انگلیسی' : 'نمایش متن انگلیسی'}
      </button>
    </div>
  );
}
```

### 13.4 State Management

```typescript
// stores/userStore.ts (Zustand)
interface UserStore {
  user: User | null;
  isLoading: boolean;
  subscription: Subscription | null;
  interests: Tag[];
  
  // Actions
  login: (credentials: LoginCredentials) => Promise<void>;
  logout: () => void;
  updateInterests: (tagIds: string[]) => Promise<void>;
  refreshSubscription: () => Promise<void>;
}

// hooks/useReports.ts (TanStack Query)
function useReports(filters: ReportFilters) {
  return useInfiniteQuery({
    queryKey: ['reports', filters],
    queryFn: ({ pageParam = 1 }) => api.getReports({ ...filters, page: pageParam }),
    getNextPageParam: (lastPage) => lastPage.meta.page < lastPage.meta.total_pages 
      ? lastPage.meta.page + 1 
      : undefined,
  });
}
```

---

## 14. PDF Generation System

### 14.1 PDF Template Design

```python
# PDF structure
class PDFTemplate:
    """
    PDF Layout:
    ┌────────────────────────────────────────────┐
    │  HEADER                                    │
    │  ┌──────────────────┐  ┌────────────────┐ │
    │  │   Source Logo    │  │   Date (Jalali) │ │
    │  └──────────────────┘  └────────────────┘ │
    ├────────────────────────────────────────────┤
    │  TITLE (Persian, large)                    │
    │  Title (English, smaller, gray)            │
    ├────────────────────────────────────────────┤
    │  AUTHORS                                   │
    │  [Author 1] | [Author 2]                   │
    ├────────────────────────────────────────────┤
    │  SUMMARY BOX (highlighted)                 │
    │  خلاصه: .......                            │
    ├────────────────────────────────────────────┤
    │  MAIN CONTENT                              │
    │  (RTL Persian text)                        │
    │  ................................          │
    │  ................................          │
    ├────────────────────────────────────────────┤
    │  FOOTER                                    │
    │  Original URL | Page X of Y | Platform logo│
    └────────────────────────────────────────────┘
    """
```

### 14.2 WeasyPrint Implementation

```python
# services/pdf_generator.py
from weasyprint import HTML, CSS
from weasyprint.text.fonts import FontConfiguration

class PDFGenerator:
    def __init__(self):
        self.font_config = FontConfiguration()
        self.base_css = CSS(string="""
            @font-face {
                font-family: 'Vazir';
                src: url('/fonts/Vazir.woff2') format('woff2');
            }
            
            body {
                font-family: 'Vazir', sans-serif;
                direction: rtl;
                text-align: right;
                line-height: 1.8;
            }
            
            .header {
                display: flex;
                justify-content: space-between;
                border-bottom: 2px solid #e0e0e0;
                padding-bottom: 1em;
            }
            
            .title-fa {
                font-size: 24px;
                font-weight: bold;
                margin: 1em 0 0.5em;
            }
            
            .title-en {
                font-size: 14px;
                color: #666;
                direction: ltr;
                text-align: left;
            }
            
            .summary-box {
                background: #f5f5f5;
                padding: 1em;
                border-radius: 8px;
                margin: 1em 0;
            }
            
            .content {
                text-align: justify;
            }
            
            @page {
                margin: 2cm;
                @bottom-center {
                    content: "صفحه " counter(page) " از " counter(pages);
                }
            }
        """, font_config=self.font_config)
    
    async def generate_pdf(self, report: Report) -> bytes:
        """Generate PDF from report data"""
        html_content = self.render_template(report)
        html = HTML(string=html_content)
        return html.write_pdf(stylesheets=[self.base_css], font_config=self.font_config)
    
    def render_template(self, report: Report) -> str:
        """Render Jinja2 template with report data"""
        template = self.jinja_env.get_template('report_pdf.html')
        return template.render(
            report=report,
            jalali_date=gregorian_to_jalali(report.published_at),
        )
```

### 14.3 PDF Storage & Delivery

```python
class PDFStorageService:
    def __init__(self, minio_client):
        self.bucket = "report-pdfs"
        self.client = minio_client
    
    async def store_pdf(self, report_id: UUID, pdf_bytes: bytes) -> str:
        """Store PDF in MinIO and return path"""
        path = f"reports/{report_id}/{report_id}.pdf"
        await self.client.put_object(
            self.bucket,
            path,
            io.BytesIO(pdf_bytes),
            len(pdf_bytes),
            content_type="application/pdf",
        )
        return path
    
    async def get_download_url(self, path: str, expires: int = 3600) -> str:
        """Generate presigned URL for download"""
        return await self.client.presigned_get_object(
            self.bucket,
            path,
            expires=timedelta(seconds=expires),
        )
```

---

## 15. Admin Panel

### 15.1 Admin Dashboard Metrics

```python
class AdminDashboardService:
    async def get_stats(self) -> DashboardStats:
        return {
            # User metrics
            "total_users": await self.count_users(),
            "active_users_today": await self.count_active_today(),
            "new_users_this_week": await self.count_new_this_week(),
            "users_by_tier": await self.users_by_subscription_tier(),
            
            # Content metrics
            "total_reports": await self.count_reports(),
            "reports_this_week": await self.count_reports_this_week(),
            "pending_translations": await self.count_pending_translations(),
            "failed_translations": await self.count_failed_translations(),
            
            # Crawler health
            "sources_active": await self.count_active_sources(),
            "sources_failing": await self.count_failing_sources(),
            "last_successful_crawls": await self.get_last_crawl_times(),
            
            # Costs
            "ai_cost_today": await self.sum_ai_cost_today(),
            "ai_cost_this_month": await self.sum_ai_cost_this_month(),
            "cost_by_model": await self.cost_breakdown_by_model(),
            
            # Revenue
            "mrr": await self.calculate_mrr(),
            "new_subscriptions_this_month": await self.count_new_subs(),
            "churned_this_month": await self.count_churned(),
        }
```

### 15.2 Admin Actions

```python
class AdminService:
    # Source management
    async def add_source(self, data: SourceCreate) -> Source
    async def update_source(self, source_id: UUID, data: SourceUpdate) -> Source
    async def disable_source(self, source_id: UUID) -> None
    async def trigger_crawl(self, source_id: UUID) -> CrawlJob
    async def update_crawler_config(self, source_id: UUID, config: dict) -> Source
    
    # Report management
    async def retry_translation(self, report_id: UUID) -> Report
    async def edit_translation(self, report_id: UUID, content_fa: str) -> Report
    async def regenerate_pdf(self, report_id: UUID) -> Report
    async def archive_report(self, report_id: UUID) -> None
    async def feature_report(self, report_id: UUID) -> None
    
    # User management
    async def list_users(self, filters: UserFilters) -> PaginatedList[User]
    async def update_user_tier(self, user_id: UUID, tier: str) -> User
    async def ban_user(self, user_id: UUID, reason: str) -> None
    async def impersonate_user(self, user_id: UUID) -> str  # Returns temp token
    
    # System
    async def get_system_health() -> SystemHealth
    async def clear_cache() -> None
    async def run_maintenance() -> MaintenanceReport
```

---

## 16. Caching Strategy

### 16.1 Cache Layers

```python
# Cache configuration
CACHE_CONFIG = {
    # Report list cache (invalidate on new reports)
    "reports:list:{filters_hash}": {
        "ttl": 300,  # 5 minutes
        "invalidate_on": ["report.created", "report.updated"],
    },
    
    # Single report cache
    "reports:detail:{report_id}": {
        "ttl": 3600,  # 1 hour
        "invalidate_on": ["report.updated"],
    },
    
    # User session cache
    "users:session:{user_id}": {
        "ttl": 900,  # 15 minutes
        "invalidate_on": ["user.updated", "subscription.changed"],
    },
    
    # Source list (rarely changes)
    "sources:list": {
        "ttl": 86400,  # 24 hours
        "invalidate_on": ["source.created", "source.updated"],
    },
    
    # Tag list
    "tags:list": {
        "ttl": 86400,  # 24 hours
        "invalidate_on": ["tag.created"],
    },
    
    # Trending reports (computed)
    "reports:trending:{period}": {
        "ttl": 1800,  # 30 minutes
        "recompute": True,
    },
}
```

### 16.2 Cache Implementation

```python
from functools import wraps
import redis.asyncio as redis
import hashlib
import json

class CacheService:
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
    
    def cached(self, key_template: str, ttl: int = 300):
        """Decorator for caching function results"""
        def decorator(func):
            @wraps(func)
            async def wrapper(*args, **kwargs):
                # Generate cache key
                key = self._generate_key(key_template, args, kwargs)
                
                # Try cache first
                cached = await self.redis.get(key)
                if cached:
                    return json.loads(cached)
                
                # Execute function
                result = await func(*args, **kwargs)
                
                # Store in cache
                await self.redis.setex(key, ttl, json.dumps(result, default=str))
                
                return result
            return wrapper
        return decorator
    
    async def invalidate_pattern(self, pattern: str) -> int:
        """Invalidate all keys matching pattern"""
        keys = await self.redis.keys(pattern)
        if keys:
            return await self.redis.delete(*keys)
        return 0
```

---

## 17. Security Implementation

### 17.1 Security Checklist

| Category | Measure | Implementation |
|----------|---------|----------------|
| Authentication | Password hashing | bcrypt with cost 12 |
| Authentication | JWT security | Short expiry, refresh rotation |
| Authentication | Brute force protection | Rate limiting + account lockout |
| Authorization | RBAC | Middleware permission checks |
| Data | SQL injection | Parameterized queries (SQLAlchemy) |
| Data | XSS prevention | Content Security Policy + sanitization |
| Data | Input validation | Pydantic schemas |
| Transport | HTTPS | TLS 1.3, HSTS headers |
| Transport | CORS | Whitelist origins |
| API | Rate limiting | Per-user, per-endpoint limits |
| API | API key security | SHA-256 hashed storage |
| Secrets | Key management | Environment variables + Vault |
| Logging | Audit trail | Structured logs, no PII |

### 17.2 Input Validation

```python
from pydantic import BaseModel, EmailStr, validator
import bleach

class ReportCreate(BaseModel):
    title: str
    content: str
    
    @validator('title')
    def sanitize_title(cls, v):
        return bleach.clean(v, tags=[], strip=True)[:500]
    
    @validator('content')
    def sanitize_content(cls, v):
        allowed_tags = ['p', 'br', 'b', 'i', 'u', 'h1', 'h2', 'h3', 'ul', 'ol', 'li']
        return bleach.clean(v, tags=allowed_tags, strip=True)

class UserRegistration(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    
    @validator('password')
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters')
        if not any(c.isupper() for c in v):
            raise ValueError('Password must contain uppercase letter')
        if not any(c.isdigit() for c in v):
            raise ValueError('Password must contain a digit')
        return v
```

### 17.3 Security Headers

```python
# FastAPI middleware
from fastapi import FastAPI
from starlette.middleware.base import BaseHTTPMiddleware

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self' 'unsafe-inline'"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response
```

---

## 18. Monitoring & Analytics

### 18.1 Observability Stack

```yaml
# Recommended stack
Metrics: Prometheus + Grafana
Logging: Loki + Grafana
Tracing: Jaeger (optional)
Errors: Sentry
Analytics: PostHog (self-hosted)
Uptime: UptimeRobot or Checkly
```

### 18.2 Key Metrics to Track

```python
# Application metrics
METRICS = {
    # Request metrics
    "http_requests_total": Counter("Total HTTP requests", ["method", "endpoint", "status"]),
    "http_request_duration_seconds": Histogram("Request duration", ["endpoint"]),
    
    # Business metrics
    "reports_crawled_total": Counter("Reports crawled", ["source"]),
    "reports_translated_total": Counter("Reports translated", ["model"]),
    "translations_failed_total": Counter("Failed translations", ["reason"]),
    "pdf_generated_total": Counter("PDFs generated"),
    
    # User metrics
    "active_users": Gauge("Currently active users"),
    "user_registrations_total": Counter("New registrations"),
    "subscriptions_total": Gauge("Active subscriptions", ["tier"]),
    
    # Resource metrics
    "ai_tokens_used_total": Counter("AI tokens consumed", ["model", "type"]),
    "ai_cost_usd_total": Counter("AI cost in USD", ["model"]),
    
    # Queue metrics
    "celery_queue_length": Gauge("Celery queue length", ["queue"]),
    "celery_task_duration_seconds": Histogram("Task duration", ["task"]),
}
```

### 18.3 Alerting Rules

```yaml
# Prometheus alerting rules
groups:
  - name: thinktank-alerts
    rules:
      - alert: HighErrorRate
        expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.1
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "High error rate detected"
      
      - alert: CrawlerDown
        expr: time() - source_last_success_timestamp > 86400
        for: 1h
        labels:
          severity: warning
        annotations:
          summary: "Source {{ $labels.source }} hasn't been crawled in 24h"
      
      - alert: AIBudgetExceeded
        expr: ai_cost_usd_total > 800
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Monthly AI budget exceeded"
      
      - alert: TranslationBacklog
        expr: reports_pending_translation > 100
        for: 30m
        labels:
          severity: warning
        annotations:
          summary: "Translation backlog growing"
```

---

## 19. DevOps & Deployment

### 19.1 Docker Configuration

```dockerfile
# backend/Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    # WeasyPrint dependencies
    libpango-1.0-0 \
    libpangocairo-1.0-0 \
    libgdk-pixbuf2.0-0 \
    libffi-dev \
    shared-mime-info \
    # Playwright dependencies
    libnss3 \
    libatk-bridge2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install Playwright browsers
RUN playwright install chromium

# Copy application
COPY . .

# Run
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### 19.2 Docker Compose (Development)

```yaml
# docker-compose.yml
version: '3.8'

services:
  api:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://postgres:postgres@db:5432/thinktank
      - REDIS_URL=redis://redis:6379/0
      - OPENAI_API_KEY=${OPENAI_API_KEY}
    volumes:
      - ./backend:/app
    depends_on:
      - db
      - redis
    command: uvicorn app.main:app --host 0.0.0.0 --reload

  celery-worker:
    build: ./backend
    environment:
      - DATABASE_URL=postgresql://postgres:postgres@db:5432/thinktank
      - REDIS_URL=redis://redis:6379/0
      - OPENAI_API_KEY=${OPENAI_API_KEY}
    volumes:
      - ./backend:/app
    depends_on:
      - db
      - redis
    command: celery -A app.celery worker --loglevel=info

  celery-beat:
    build: ./backend
    environment:
      - DATABASE_URL=postgresql://postgres:postgres@db:5432/thinktank
      - REDIS_URL=redis://redis:6379/0
    volumes:
      - ./backend:/app
    depends_on:
      - db
      - redis
    command: celery -A app.celery beat --loglevel=info

  frontend:
    build: ./frontend
    ports:
      - "3000:3000"
    volumes:
      - ./frontend:/app
      - /app/node_modules
    environment:
      - NEXT_PUBLIC_API_URL=http://localhost:8000
    command: npm run dev

  db:
    image: postgres:16-alpine
    environment:
      - POSTGRES_DB=thinktank
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=postgres
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

  minio:
    image: minio/minio
    ports:
      - "9000:9000"
      - "9001:9001"
    environment:
      - MINIO_ROOT_USER=minioadmin
      - MINIO_ROOT_PASSWORD=minioadmin
    volumes:
      - minio_data:/data
    command: server /data --console-address ":9001"

volumes:
  postgres_data:
  minio_data:
```

### 19.3 CI/CD Pipeline (GitHub Actions)

```yaml
# .github/workflows/deploy.yml
name: Deploy

on:
  push:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      
      - name: Install dependencies
        run: |
          cd backend
          pip install -r requirements.txt
          pip install pytest pytest-asyncio
      
      - name: Run tests
        run: |
          cd backend
          pytest tests/ -v

  build:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Build and push Docker images
        run: |
          docker build -t registry.example.com/thinktank-api:${{ github.sha }} ./backend
          docker build -t registry.example.com/thinktank-web:${{ github.sha }} ./frontend
          docker push registry.example.com/thinktank-api:${{ github.sha }}
          docker push registry.example.com/thinktank-web:${{ github.sha }}

  deploy:
    needs: build
    runs-on: ubuntu-latest
    steps:
      - name: Deploy to Kubernetes
        run: |
          kubectl set image deployment/api api=registry.example.com/thinktank-api:${{ github.sha }}
          kubectl set image deployment/web web=registry.example.com/thinktank-web:${{ github.sha }}
```

### 19.4 Environment Variables

```bash
# .env.example

# Database
DATABASE_URL=postgresql://user:pass@localhost:5432/thinktank

# Redis
REDIS_URL=redis://localhost:6379/0

# AI Services
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...

# Auth
JWT_SECRET_KEY=your-256-bit-secret
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7

# OAuth
GOOGLE_CLIENT_ID=...
GOOGLE_CLIENT_SECRET=...

# Stripe
STRIPE_SECRET_KEY=sk_...
STRIPE_WEBHOOK_SECRET=whsec_...
STRIPE_PRICE_ID_PRO=price_...
STRIPE_PRICE_ID_ENTERPRISE=price_...

# Email
RESEND_API_KEY=re_...
EMAIL_FROM=noreply@yourdomain.com

# Telegram
TELEGRAM_BOT_TOKEN=...

# Storage
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=...
MINIO_SECRET_KEY=...
MINIO_BUCKET=thinktank

# Monitoring
SENTRY_DSN=https://...
```

---

## 20. Testing Strategy

### 20.1 Test Categories

```
tests/
├── unit/
│   ├── test_translation_service.py
│   ├── test_pdf_generator.py
│   ├── test_quota_service.py
│   └── test_tag_extraction.py
├── integration/
│   ├── test_auth_flow.py
│   ├── test_report_crud.py
│   ├── test_subscription_flow.py
│   └── test_crawler_pipeline.py
├── e2e/
│   ├── test_user_journey.py
│   └── test_admin_operations.py
└── fixtures/
    ├── sample_reports.json
    └── mock_responses.py
```

### 20.2 Test Examples

```python
# tests/unit/test_translation_service.py
import pytest
from unittest.mock import AsyncMock, patch
from app.services.translation import TranslationService

@pytest.fixture
def translation_service():
    return TranslationService()

class TestTranslationService:
    @pytest.mark.asyncio
    async def test_chunking_long_content(self, translation_service):
        """Test that long content is properly chunked"""
        long_text = "word " * 5000  # ~5000 words
        chunks = translation_service.chunk_content(long_text)
        
        assert len(chunks) > 1
        assert all(len(c.split()) <= 2000 for c in chunks)
    
    @pytest.mark.asyncio
    @patch('app.services.translation.openai_client')
    async def test_translation_with_fallback(self, mock_client, translation_service):
        """Test fallback to secondary model on failure"""
        mock_client.chat.completions.create.side_effect = [
            Exception("Rate limit"),  # First call fails
            AsyncMock(choices=[{"message": {"content": "ترجمه شده"}}]),
        ]
        
        result = await translation_service.translate_text("Hello")
        
        assert result == "ترجمه شده"
        assert mock_client.chat.completions.create.call_count == 2

# tests/integration/test_report_crud.py
@pytest.mark.asyncio
async def test_create_and_translate_report(async_client, db_session, mock_openai):
    """Test full report creation and translation flow"""
    # Create source
    source = await create_test_source(db_session)
    
    # Create report
    response = await async_client.post("/api/v1/admin/reports", json={
        "source_id": str(source.id),
        "title_en": "Test Report",
        "content_en": "This is test content.",
        "original_url": "https://example.com/report",
    })
    assert response.status_code == 201
    report_id = response.json()["data"]["id"]
    
    # Wait for translation (or trigger manually in test)
    await process_report_translation(report_id)
    
    # Verify translation
    response = await async_client.get(f"/api/v1/reports/{report_id}")
    data = response.json()["data"]
    
    assert data["title_fa"] is not None
    assert data["content_fa"] is not None
    assert data["status"] == "translated"
```

---

## 21. Project Structure

```
thinktank-platform/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                    # FastAPI application entry
│   │   ├── config.py                  # Settings management
│   │   ├── database.py                # Database connection
│   │   ├── dependencies.py            # Dependency injection
│   │   │
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── v1/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── router.py          # API router aggregation
│   │   │   │   ├── auth.py            # Auth endpoints
│   │   │   │   ├── users.py           # User endpoints
│   │   │   │   ├── reports.py         # Report endpoints
│   │   │   │   ├── sources.py         # Source endpoints
│   │   │   │   ├── tags.py            # Tag endpoints
│   │   │   │   ├── alerts.py          # Alert endpoints
│   │   │   │   ├── notifications.py   # Notification endpoints
│   │   │   │   ├── subscription.py    # Billing endpoints
│   │   │   │   └── admin.py           # Admin endpoints
│   │   │   └── deps.py                # Route dependencies
│   │   │
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── user.py
│   │   │   ├── report.py
│   │   │   ├── source.py
│   │   │   ├── tag.py
│   │   │   ├── alert.py
│   │   │   └── notification.py
│   │   │
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   ├── user.py
│   │   │   ├── report.py
│   │   │   ├── source.py
│   │   │   └── common.py
│   │   │
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── auth.py                # Authentication logic
│   │   │   ├── user.py                # User management
│   │   │   ├── report.py              # Report CRUD
│   │   │   ├── translation.py         # AI translation
│   │   │   ├── pdf_generator.py       # PDF creation
│   │   │   ├── search.py              # Search functionality
│   │   │   ├── notification.py        # Notification dispatch
│   │   │   ├── subscription.py        # Stripe integration
│   │   │   ├── quota.py               # Usage tracking
│   │   │   └── cache.py               # Caching service
│   │   │
│   │   ├── crawler/
│   │   │   ├── __init__.py
│   │   │   ├── base.py                # Base crawler class
│   │   │   ├── manager.py             # Crawler orchestration
│   │   │   ├── parsers/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── brookings.py
│   │   │   │   ├── csis.py
│   │   │   │   ├── rand.py
│   │   │   │   └── ...                # One parser per source
│   │   │   └── utils.py               # Crawler utilities
│   │   │
│   │   ├── tasks/
│   │   │   ├── __init__.py
│   │   │   ├── celery.py              # Celery app config
│   │   │   ├── crawler.py             # Crawling tasks
│   │   │   ├── translation.py         # Translation tasks
│   │   │   ├── pdf.py                 # PDF generation tasks
│   │   │   ├── notification.py        # Notification tasks
│   │   │   └── maintenance.py         # Cleanup tasks
│   │   │
│   │   ├── middleware/
│   │   │   ├── __init__.py
│   │   │   ├── auth.py                # JWT validation
│   │   │   ├── rate_limit.py          # Rate limiting
│   │   │   └── security.py            # Security headers
│   │   │
│   │   └── utils/
│   │       ├── __init__.py
│   │       ├── text.py                # Text processing
│   │       ├── date.py                # Date/Jalali conversion
│   │       └── logger.py              # Logging config
│   │
│   ├── migrations/                    # Alembic migrations
│   │   ├── versions/
│   │   └── env.py
│   │
│   ├── tests/
│   │   ├── unit/
│   │   ├── integration/
│   │   └── fixtures/
│   │
│   ├── templates/
│   │   ├── email/                     # Email templates (MJML)
│   │   └── pdf/                       # PDF templates (Jinja2)
│   │
│   ├── static/
│   │   └── fonts/                     # Vazir font for PDF
│   │
│   ├── requirements.txt
│   ├── Dockerfile
│   └── alembic.ini
│
├── frontend/
│   ├── src/
│   │   ├── app/                       # Next.js App Router
│   │   │   ├── layout.tsx
│   │   │   ├── page.tsx               # Landing
│   │   │   ├── (auth)/
│   │   │   │   ├── login/
│   │   │   │   └── register/
│   │   │   ├── (dashboard)/
│   │   │   │   ├── layout.tsx
│   │   │   │   ├── page.tsx           # Dashboard
│   │   │   │   ├── reports/
│   │   │   │   ├── sources/
│   │   │   │   ├── saved/
│   │   │   │   ├── alerts/
│   │   │   │   └── settings/
│   │   │   └── (admin)/
│   │   │       ├── layout.tsx
│   │   │       └── ...
│   │   │
│   │   ├── components/
│   │   │   ├── layout/
│   │   │   ├── reports/
│   │   │   ├── search/
│   │   │   ├── user/
│   │   │   └── ui/                    # shadcn components
│   │   │
│   │   ├── lib/
│   │   │   ├── api.ts                 # API client
│   │   │   ├── auth.ts                # Auth utilities
│   │   │   └── utils.ts
│   │   │
│   │   ├── stores/
│   │   │   ├── userStore.ts
│   │   │   └── uiStore.ts
│   │   │
│   │   ├── hooks/
│   │   │   ├── useReports.ts
│   │   │   ├── useSearch.ts
│   │   │   └── useAuth.ts
│   │   │
│   │   └── styles/
│   │       └── globals.css
│   │
│   ├── public/
│   │   ├── fonts/
│   │   └── images/
│   │
│   ├── package.json
│   ├── next.config.js
│   ├── tailwind.config.js
│   └── Dockerfile
│
├── telegram-bot/                      # Optional: Separate bot service
│   ├── bot.py
│   ├── handlers/
│   └── Dockerfile
│
├── docker-compose.yml
├── docker-compose.prod.yml
├── .github/
│   └── workflows/
│       └── deploy.yml
├── docs/
│   ├── API.md
│   ├── CRAWLER_GUIDE.md
│   └── DEPLOYMENT.md
├── scripts/
│   ├── seed_sources.py
│   ├── seed_tags.py
│   └── backup_db.sh
├── .env.example
├── .gitignore
└── README.md
```

---

## 22. Source List & Crawler Configurations

### 22.1 Complete Source List

| # | Name | URL | Category | Country | JS Required |
|---|------|-----|----------|---------|-------------|
| 1 | Brookings Institution | brookings.edu | US Domestic | USA | No |
| 2 | CSIS | csis.org | US Foreign Policy | USA | No |
| 3 | Carnegie Endowment | carnegieendowment.org | US Foreign Policy | USA | No |
| 4 | CFR | cfr.org | US Foreign Policy | USA | No |
| 5 | RAND Corporation | rand.org | US Domestic | USA | No |
| 6 | Heritage Foundation | heritage.org | US Domestic | USA | No |
| 7 | Center for American Progress | americanprogress.org | US Domestic | USA | No |
| 8 | PIIE | piie.com | US Foreign Policy | USA | No |
| 9 | Wilson Center | wilsoncenter.org | US Foreign Policy | USA | No |
| 10 | CNAS | cnas.org | US Foreign Policy | USA | No |
| 11 | Atlantic Council | atlanticcouncil.org | US Foreign Policy | USA | Yes |
| 12 | AEI | aei.org | US Domestic | USA | No |
| 13 | Stimson Center | stimson.org | US Foreign Policy | USA | No |
| 14 | Hudson Institute | hudson.org | US Foreign Policy | USA | No |
| 15 | Cato Institute | cato.org | US Domestic | USA | No |
| 16 | FDD | fdd.org | US Foreign Policy | USA | No |
| 17 | ICG | crisisgroup.org | Other | Belgium | No |
| 18 | Chatham House | chathamhouse.org | European | UK | No |
| 19 | Carnegie Europe | carnegieeurope.eu | European | Belgium | No |
| 20 | IISS | iiss.org | European | UK | Yes |
| 21 | ECFR | ecfr.eu | European | EU | No |
| 22 | Mitvim Institute | mitvim.org.il | Israeli | Israel | Yes |
| 23 | JISS | jiss.org.il | Israeli | Israel | No |
| 24 | JCPA | jcpa.org | Israeli | Israel | No |
| 25 | ICFR | israelcfr.com | Israeli | Israel | No |
| 26 | ICT | ict.org.il | Israeli | Israel | No |

### 22.2 Sample Crawler Configurations

```python
# crawler/configs/brookings.py
BROOKINGS = {
    "id": "brookings",
    "name": "Brookings Institution",
    "base_url": "https://www.brookings.edu",
    "list_url": "https://www.brookings.edu/research/?_research_type=research-paper",
    
    "selectors": {
        "list_items": "article.archive-post",
        "item_link": "a.archive-post__title-link",
        "title": "h1.report-title, h1.article-title",
        "content": "div.post-body, div.article-body",
        "authors": "a.author-link",
        "date": "time[datetime]",
        "abstract": "div.report-summary",
        "topics": "a.topic-link",
    },
    
    "pagination": {
        "type": "query_param",
        "param": "page",
        "max_pages": 5,
    },
    
    "content_detection": {
        "paywall_selectors": [],
        "full_text_min_length": 1000,
    },
    
    "technical": {
        "requires_js": False,
        "delay_range": [2, 4],
        "respect_robots": True,
    },
}

# crawler/configs/atlantic_council.py
ATLANTIC_COUNCIL = {
    "id": "atlantic_council",
    "name": "Atlantic Council",
    "base_url": "https://www.atlanticcouncil.org",
    "list_url": "https://www.atlanticcouncil.org/insights/",
    
    "selectors": {
        "list_items": "article.post-card",
        "item_link": "a.post-card__link",
        "title": "h1.single-post__title",
        "content": "div.single-post__content",
        "authors": "a.author-name",
        "date": "time.post-date",
        "abstract": "div.post-excerpt",
        "topics": "a.category-link",
    },
    
    "pagination": {
        "type": "scroll",  # Infinite scroll
        "scroll_count": 5,
    },
    
    "technical": {
        "requires_js": True,  # Playwright required
        "delay_range": [3, 5],
        "user_agent_rotation": True,
    },
}
```

---

## 23. Implementation Priorities

### Phase 1: Foundation (Weeks 1-3)
**Goal:** Core infrastructure and basic functionality

1. **Database Setup**
   - [ ] Create PostgreSQL schema with all tables
   - [ ] Set up Alembic migrations
   - [ ] Seed sources and predefined tags

2. **Authentication System**
   - [ ] JWT-based auth with refresh tokens
   - [ ] User registration and login
   - [ ] Password reset flow
   - [ ] Google OAuth integration

3. **Basic API**
   - [ ] User CRUD endpoints
   - [ ] Source listing endpoint
   - [ ] Basic report listing (without crawling yet)

4. **Frontend Foundation**
   - [ ] Next.js project setup with RTL support
   - [ ] Auth pages (login, register)
   - [ ] Basic layout with header/sidebar
   - [ ] Sources browsing page

### Phase 2: Crawler System (Weeks 4-6)
**Goal:** Automated content acquisition

1. **Crawler Infrastructure**
   - [ ] Base crawler class with common logic
   - [ ] Celery setup with Redis
   - [ ] Implement 5 priority crawlers (Brookings, CSIS, CFR, RAND, Carnegie)
   - [ ] Crawler scheduling with Celery Beat

2. **Content Processing**
   - [ ] Content type detection (full/summary)
   - [ ] Text extraction and cleaning
   - [ ] Metadata extraction (authors, dates)
   - [ ] Error handling and retry logic

3. **Remaining Crawlers**
   - [ ] Implement remaining 21 source crawlers
   - [ ] Test all crawlers
   - [ ] Set up crawler health monitoring

### Phase 3: AI Integration (Weeks 7-9)
**Goal:** Translation and enrichment

1. **Translation Pipeline**
   - [ ] OpenAI API integration
   - [ ] Content chunking logic
   - [ ] Translation task queue
   - [ ] Cost tracking

2. **Content Enrichment**
   - [ ] Tag extraction with AI
   - [ ] Summary generation for long content
   - [ ] Fallback model handling

3. **PDF Generation**
   - [ ] WeasyPrint setup with RTL fonts
   - [ ] PDF template design
   - [ ] MinIO storage integration
   - [ ] Download endpoint

### Phase 4: User Features (Weeks 10-12)
**Goal:** Personalization and engagement

1. **Personalization**
   - [ ] User interests management
   - [ ] Personalized dashboard
   - [ ] Reading history tracking
   - [ ] Recommendations engine

2. **Search & Discovery**
   - [ ] PostgreSQL full-text search
   - [ ] Advanced filters
   - [ ] Trending reports
   - [ ] Similar reports

3. **Saved Reports & Alerts**
   - [ ] Save/unsave functionality
   - [ ] Folders for organization
   - [ ] Keyword alerts creation
   - [ ] Alert matching engine

### Phase 5: Notifications & Subscription (Weeks 13-15)
**Goal:** Engagement and monetization

1. **Notification System**
   - [ ] Email templates (MJML)
   - [ ] Daily/weekly digest generation
   - [ ] Telegram bot integration
   - [ ] In-app notifications

2. **Subscription System**
   - [ ] Stripe integration
   - [ ] Checkout flow
   - [ ] Webhook handling
   - [ ] Quota management

3. **Admin Panel**
   - [ ] Dashboard with metrics
   - [ ] User management
   - [ ] Crawler control panel
   - [ ] Cost monitoring

### Phase 6: Production Readiness (Weeks 16-18)
**Goal:** Stability and scalability

1. **Testing**
   - [ ] Unit tests for services
   - [ ] Integration tests for flows
   - [ ] E2E tests for critical paths
   - [ ] Load testing

2. **Monitoring**
   - [ ] Prometheus metrics
   - [ ] Grafana dashboards
   - [ ] Sentry error tracking
   - [ ] Alerting rules

3. **Deployment**
   - [ ] Docker production config
   - [ ] CI/CD pipeline
   - [ ] Kubernetes manifests (optional)
   - [ ] Documentation

---

## Agent Instructions Summary

When implementing this platform, follow these priorities:

1. **Start with the database schema** — All other components depend on it
2. **Build modular crawlers** — Each source is different; design for extensibility
3. **RTL is mandatory everywhere** — Frontend, PDFs, emails must support Persian
4. **Handle failures gracefully** — Crawlers, translations, and PDFs will fail; build retry logic
5. **Track costs** — AI translation can be expensive; monitor and budget
6. **Security first** — Proper auth, input validation, rate limiting from day one
7. **Test as you go** — Don't leave testing for the end

For any questions about specific implementations, refer to the relevant section in this document.

---

**End of Specification**
