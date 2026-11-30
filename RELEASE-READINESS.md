# Public release readiness review

**Implementation update:** security, spending controls and UI/persistence fixes were implemented after this audit. See [RELEASE-IMPLEMENTATION.md](RELEASE-IMPLEMENTATION.md) for current changes, validation and remaining release requirements. The findings below describe the November 14 snapshot.

Reviewed: 2026-11-14. Scope: current working tree, including uncommitted changes.

**Decision: NO-GO for a public release.** The frontend builds, and the core ingestion/translation/PDF code exists, but security, data persistence, account recovery, background jobs, and production deployment need work. A paid launch additionally requires billing implementation.

This is an evidence-based repository review and local validation, not a completed production penetration test or browser acceptance run. Application code was not changed. Existing work was preserved.

## Checks actually run

| Check | Result |
|---|---|
| Frontend `npm run type-check` | Passed |
| Frontend `npm run lint` | Passed with two warnings: crawler timer cleanup and report `<img>` usage |
| Frontend `npm run build` | Passed; Next.js 14.2.35; all 17 static pages generated |
| Frontend `npm audit --json` | 21 affected packages: 1 critical, 15 high, 5 moderate; includes development and production dependencies, not 21 demonstrated exploits |
| Backend `pip-audit --path .venv/Lib/site-packages --format json` | 331 vulnerability records across 41 installed packages; includes tooling/extra installed packages and potentially overlapping advisory aliases; not 331 proven exploits or necessarily unique CVEs |
| Backend `pytest tests/ -q --disable-warnings --maxfail=5` | 5 passed, 5 setup errors; stopped at configured limit; async fixtures incompatible with default strict mode |
| Backend selected tests with `--asyncio-mode=auto` | 15 passed, 3 failed, 35 deselected; cache tests patch nonexistent `CacheService._redis` |
| Python compilation: app, crawler, scripts, migrations | Passed |
| Backend `pip check` | Failed: Playwright 1.49.1 requires greenlet 3.1.1; installed greenlet is 3.3.2 |
| Alembic heads | Single head: 0003 |
| Alembic `upgrade head --sql` | Passed offline SQL generation; actual database migration NOT verified |
| ASGI smoke checks without startup/DB | `/` and `/health`: 200; `/api/v1/reports/not-a-uuid`: 500 |
| Parser import/registration | 26 parsers register successfully; this does not demonstrate successful live extraction |
| Celery schedule vs imported task registry | Four scheduled tasks missing (digests, quota reset, cleanup) |
| Redis security probes with isolated unavailable client | Revoked refresh token still accepted; fresh rate limiter permits request without initializing Redis |
| Docker services | Docker Desktop Linux engine unavailable; no containers started |

Local runtime: Windows, Python 3.13.5, Node 24.9.0, npm 11.6.0. Dockerfile targets Python 3.11; Linux/container compatibility remains unverified.

## P0: resolve before exposing the service publicly

### R01. Upgrade vulnerable frontend and backend dependencies

`frontend/package-lock.json`, `frontend/package.json`, `frontend/next.config.js`.

The build resolves Next.js 14.2.35. The audit flags Next as critical and also flags Axios, Zod, PostCSS and multiple transitive/build dependencies. Next.js 14 is unsupported under the vendor's current support policy. The vendor confirms an AVIF image optimization RCE advisory covering this version. Exploitability depends on enabled features and deployment; it was not tested here.

Action: migrate to a supported, currently patched Next.js release, update compatible React/lint tooling and affected packages, then rerun build, tests, full audit and production-only audit. Do not apply `npm audit fix --force` without reviewing breaking changes. The patch for any single advisory is not proof that all later advisories are fixed.

Sources: [Next.js support policy](https://nextjs.org/support-policy), [vendor AVIF advisory](https://github.com/vercel/next.js/security/advisories/GHSA-2xp9-vwfh-vxw4).

The installed backend environment also produced 331 vulnerability records across 41 packages. Affected application dependencies include Starlette 0.50.0, python-multipart 0.0.21, WeasyPrint 67.0, Scrapy 2.12.0, requests 2.31.0, urllib3 2.6.2, cryptography 46.0.3 and python-jose 3.5.0. The scan also includes development tools and extra installed packages such as NLTK; it is not a scan of a reproducibly locked production image. Triage reachability and advisory aliases, remove unused packages, resolve compatible fixes and scan the final image. The scan reports no fix version for its python-jose finding, so that dependency needs an explicit mitigation/replacement review. The audit tool was installed into a temporary directory, not the project's virtual environment.

### R02. Restrict and budget user-triggered AI work

`backend/app/api/v1/reports.py`, `backend/app/services/report.py:493`, `backend/app/services/translation.py:104`.

Any active account can submit an arbitrary model string and reset any report to pending; the service queues it with tier `pro`. There is no enabled-model allowlist, tier entitlement check, translation quota, or atomic claim preventing repeated/concurrent requests. Content refetch can also trigger translation. AI budget settings exist in configuration, but the translation execution path does not enforce them. Report cost is overwritten on retranslation rather than retaining an append-only spend ledger.

Action: validate model against enabled DB models and user tier; reserve per-user/global budget atomically; deduplicate jobs; prevent ordinary users from overwriting shared translations arbitrarily; record every attempt's actual usage, including failures. Verify disabled/expensive model rejection and concurrent duplicate submission behavior.

### R03. Make token revocation reliable during Redis failure

`backend/app/services/auth.py:107`, `backend/app/services/auth.py:254`, `backend/app/utils/redis_client.py`.

The unavailable Redis wrapper returns false/empty values and silently discards writes. Refresh verification checks only a revocation key, not the stored refresh-session allowlist. Reproduction: revoke a freshly issued token with the unavailable wrapper, then verify it; verification still succeeds. Redis failure remains latched until process restart. Concurrent refreshes can also race between checking and revoking.

Action: require a valid stored session, fail securely when the session store is unavailable, implement atomic token rotation/reuse handling, and reconnect safely. Password reset should invalidate existing sessions; refresh should load current account state. Verify logout, reset, account ban, Redis restart and parallel refresh behavior.

### R04. Repair rate limiting and trusted proxy handling

`backend/app/middleware/rate_limit.py:78`, `backend/app/middleware/rate_limit.py:106`.

`if not redis_client._available` treats the initial `None` state as unavailable, returning before connecting. A fresh limiter therefore allows requests until something else initializes Redis. Anonymous identity trusts arbitrary `X-Forwarded-For`; direct callers can change that header. Redis outage permits all requests. These gaps are particularly serious for login, registration, recovery and AI endpoints.

Action: initialize/reconnect correctly; accept forwarded identity only from a trusted proxy; add endpoint-specific abuse controls and a deliberate outage policy. Check that 429 responses retain CORS/security headers (rate limiting currently wraps those middleware).

### R05. Package secrets safely and create a production deployment

`backend/Dockerfile`, `backend/docker-compose.yml`; no `.dockerignore` exists.

`COPY . .` includes the local `.env`, virtual environment, exports and other local files in the image context. The only Compose configuration is development-oriented: source mounts, `--reload`, default PostgreSQL/MinIO passwords, published database/cache/storage ports, no health checks/restart policies, no TLS/reverse proxy configuration, and no frontend service. Its API port is 8001 while frontend examples default to 8000. The Dockerfile comment mentions migrations, but the command does not execute them.

Action: add `.dockerignore`; inject secrets at runtime; create a production configuration; run non-root containers; keep data services private; configure domains, HTTPS, API/CORS/MinIO endpoints, migration/seed steps, worker health and exactly one scheduler. Build from a clean checkout and verify image contents. Replace development credentials. Environment files are ignored by Git and not tracked; complete history/secret scanning is still required before distributing source/images.

## P1: product correctness and launch functionality

| ID | Finding and evidence | Required outcome |
|---|---|---|
| R06 | Report detail uses optional auth; `get_report` applies quota only when a user exists and returns full content anonymously (`api/v1/reports.py`, `services/report.py:241`). Some source/tag service responses also use the full report schema. | Define public preview versus protected full content centrally. Verify anonymous, free, paid and expired-subscription access across every content endpoint. |
| R07 | Every detail GET increments quota, including repeated fetches. Frontend `pollReport` invalidates the same report every five seconds for 30/60 attempts (`frontend/src/lib/hooks/useReports.ts:198`). | Status polling must not consume reading allowance. Choose unique-report or explicit-view accounting; enforce limits atomically. Test a complete translation wait on a free account. |
| R08 | `reset_quotas` is a `pass`; scheduled maintenance task does not exist. Counters use read/modify/write and can lose concurrent increments (`services/quota.py`). | Implement billing-period resets and atomic quota reservation/increment. Reconcile spec's daily versus implementation's monthly report limit. |
| R09 | Saved-report creation only increases a global counter; unsave decreases it; user saved list always returns empty (`services/report.py:403`, `:549`, `services/user.py:141`). A join-table model already exists. | Persist user/report associations, notes and any supported folders; make save/unsave idempotent and scoped to the current user. Refresh/relogin must preserve saved items. |
| R10 | Alert CRUD is placeholder code that returns success without persistence (`services/alert.py`); notification list/read methods are also stubs (`services/notification.py`). | Implement scoped storage, alert quotas, matching and delivery; or hide these features for the initial beta. Never return success for an operation that was not saved. |
| R11 | `tasks/notification.py` and `tasks/maintenance.py` are empty. Beat references missing `send_daily_digests`, `send_weekly_digests`, `reset_monthly_quotas`, `cleanup_old_data`. Confirmed after loading default task modules. | Implement/register the jobs or remove schedules for deliberately deferred features. Demonstrate execution and retry behavior with workers. |
| R12 | Forgot-password frontend has no submit handler/API call. Reset page is absent. Backend logs a localhost reset link instead of sending email; `services/email.py` also only logs and returns true. Reset token and new password are query parameters. | Build real recovery UI/email, use production links and validated JSON request bodies, remove token logging, enforce password policy, test one-time expiry and session revocation. |
| R13 | Registration sets `is_verified=False`; no complete public verification flow exists. Google OAuth endpoints explicitly return 501 (`api/v1/auth.py`). | Decide verified-account requirements and implement verification delivery/consumption. Keep OAuth controls hidden until working. Add abuse protection for public signup. |
| R14 | `User.user_interests` is referenced throughout user/recommendation services but is absent from the mapped model and migrations. A Python assignment would not persist it (`services/user.py:95`, `:130`, `services/report.py:206`). | Add a real field/association and migration, then implement/filter recommendations using persisted interests. Test across fresh sessions. |
| R15 | Report listing silently ignores `tag_slug`; personalization is largely a fallback. Search frontend sends filters that the `/reports/search` route does not accept (`services/report.py:48`, `api/v1/reports.py`). | Wire and test filters end to end; query results must honor the visible UI selections. |
| R16 | Subscription checkout, portal, cancellation and webhook all raise `NotImplementedError` (`services/subscription.py`). Local Stripe settings remain placeholders (values not disclosed). | Required for paid launch: real checkout/portal, signed idempotent webhooks, cancellation/payment failure/downgrade reconciliation, tier checks and sandbox end-to-end tests. For a free beta, remove paid claims/actions. |
| R17 | Subscription UI displays hardcoded usage (7 reports, 3 PDFs, 2 alerts). Notification settings show a save success message without making an API call (`components/settings/SubscriptionInfo.tsx`, `NotificationSettings.tsx:39`). Source favorite/mute preferences likewise log and return success without persistence (`services/source.py`). | Display real usage and persist settings/preferences, or hide unsupported settings. Verify after refresh and a new login. |
| R18 | Malformed report UUID returns HTTP 500 (reproduced). UUID/date strings are parsed inside services; some pagination inputs lack bounds (`api/v1/users.py`, `services/report.py`). | Use typed UUID/datetime inputs and bounded pagination; return 422/404 for malformed/missing resources. Test bad IDs, invalid dates and oversized inputs. |
| R19 | Password schemas have no byte-length upper bound; reset has no minimum-length schema (`schemas/user.py`, `services/auth.py`). Bcrypt has input-length constraints. | Apply a consistent documented password policy to signup/login/reset and handle multibyte/long inputs without server errors. |
| R20 | Header links to `/search`, which does not exist; route constants still point to `/reports`, `/sources`, `/settings` instead of actual `/dashboard/...` pages. | Audit all navigation links and use consistent route constants. Add real not-found/error/loading behavior for public flows. |

## P1/P2: pipeline, data quality and operations

| ID | Finding and evidence | Required outcome |
|---|---|---|
| R21 | Admin batch translation starts a daemon thread and marks reports processing before execution (`api/v1/admin.py:246`). Process restart can lose work with no durable recovery. | Route through durable Celery jobs; use atomic job claims, retry limits, cancellation and recovery for stale processing states. |
| R22 | Task `run_async` helpers swap `app.database.AsyncSessionLocal`, while task modules imported the original factory directly (`tasks/translation.py:21`, `tasks/pdf.py`, `tasks/crawler.py`). | Validate/fix per-worker engine ownership. Test multiple sequential tasks and production worker concurrency on Linux; avoid cross-loop/global shared-client problems. Code review risk; not demonstrated against running workers. |
| R23 | Translation chunks can contain 50,000 words; overlaps are concatenated without deduplication (`services/translation.py:84`, `:249`, `:273`). | Size by the selected model's token/output budget, detect truncation, preserve paragraph structure and remove overlap duplicates. Validate terminology, names, numbers and long reports with Persian reviewers. |
| R24 | PDF generation and MinIO calls execute synchronously inside async request handling (`services/report.py:299`, `:372`). Unavailable storage can add blocking retries. | Serve cached assets or queue/offload generation with bounded concurrency/timeouts. Load-test concurrent PDF requests and storage failure. |
| R25 | Markdown image URLs flow to WeasyPrint without a custom restricted fetcher (`services/pdf_generator.py:37`, `:189`). Crawlers follow redirects; no general destination restriction/robots enforcement was found in the shared base. | Restrict fetched schemes/destinations, including redirects/private networks and local files; bound resource sizes/time. Verify network isolation. This is a source-content/LLM-output trust risk, not a demonstrated public arbitrary-URL exploit. |
| R26 | Font source files exist, but conversion to TTF occurs at API startup and failures are swallowed. Workers do not run the API startup hook (`scripts/install_fonts.py`, `main.py`). | Install fonts and native rendering prerequisites in the image build. Visually verify multi-page Persian PDFs, embedded figures, dates, line breaks and fonts from both API and worker paths. |
| R27 | 26 parser modules import, but no live source quality run was performed. Manager suppresses import errors; an empty crawl still records success (`crawler/manager.py:32`, `:204`). Two crawler implementations coexist (`backend/crawler`, `backend/app/crawler`). | Choose the authoritative implementation; fail visibly for missing parsers/unexpected empty extraction; run bounded live checks and fixture tests for each enabled source. Record fresh URL/date/body/author/duplicate coverage. |
| R28 | Concurrent crawling uses check-then-insert URL deduplication; pipeline status transitions lack a general atomic claim. | Test overlapping crawls/translations and unique-key conflicts; rollback cleanly, deduplicate jobs and avoid charging twice. |
| R29 | `/health` reports healthy even with dependencies down (observed); Sentry DSN is configured but no initialization was found. | Separate liveness/readiness, monitor DB/Redis/storage/workers/queue age/crawler freshness/AI spend, add structured request IDs, scrub secrets/PII and test alerts. |
| R30 | Most Python dependencies are unpinned or lower-bound only; environment already fails `pip check`. No CI workflow or frontend automated-test script exists. | Lock a tested runtime/dependency set; resolve conflicts; add CI build/lint/type checks, meaningful API integration tests and browser critical-path tests. |
| R31 | Test fixtures assume async auto mode, use legacy `AsyncClient(app=...)`, and derive a destructive test DB URL by string replacement before `drop_all` (`tests/conftest.py`). Some example tests have assertions commented out; pending-visibility test disagrees with current listing behavior. | Use explicit disposable test DB/Redis settings with guards, modern ASGI transport and correct fixtures. Update stale tests and make the full suite green before trusting coverage. |
| R32 | Migration SQL renders, but fresh DB setup, upgrade from existing dev data, search triggers/indexes and restore have not been exercised. Development startup uses `create_all`, which does not replace migrations. | Test migrations on empty and representative existing databases, verify search, take backups and demonstrate a restore/rollback procedure. |
| R33 | No production backup/restore, incident/rollback runbook, retention policy or resource sizing is present in this repository. | Set owners, recovery targets, backup schedules, restore drills, storage/DB limits and external provider spend limits before launch. |
| R34 | No implemented terms/privacy/support pages were found; API metadata points at placeholder product URLs. Full articles/translations are redistributed. | Confirm source-specific permission/licensing and attribution, document AI translation limitations and correction/takedown requests, publish appropriate terms/privacy/contact information. These are outstanding owner reviews, not a legal conclusion. |
| R35 | Existing TODO/phase documents describe completed infrastructure as missing and some unfinished UI as complete. 17 tracked files were modified and 25 paths untracked at audit start; new crawlers/admin translations are among untracked work. No Git remote is configured. | Review and commit intended changes, choose how to handle exports/test PDFs/`nul`, add ignore rules and remote backup, update setup/release docs, tag a reproducible release commit. Do not delete existing work blindly. |

## Suggested launch sequence

1. **Secure the base:** R01-R05, access rules, quota accounting and real account recovery. Disable public expensive mutations until bounded.
2. **Choose the first release promise:** a free research-reader beta can defer billing, alerts and digests if their UI/API claims are removed. It still needs secure accounts, reliable browsing/search, honest saving behavior and tested PDF delivery if offered.
3. **Finish persistence and jobs:** saved reports/interests, working filters, durable task execution, real quota reset and validated content.
4. **Rehearse deployment:** clean Linux build; fresh/upgrade migrations; private data services; HTTPS; working readiness, backups and monitoring; no secrets in the image.
5. **Run a staging acceptance pass:** full automated suite, browser/mobile/RTL/accessibility checks, realistic concurrent load, restore drill, failure injection, and a complete end-to-end ingest-to-PDF run with bounded provider spend.
6. **Paid launch only:** implement and test the full billing lifecycle before accepting money or promising paid entitlements.

## Release acceptance checklist

- [ ] All P0 findings fixed and independently rechecked; dependency findings triaged for actual production reachability.
- [ ] Full backend suite and frontend build/lint/type checks pass in CI from a clean checkout.
- [ ] Register, login, logout, refresh rotation/replay, ban and password reset work; Redis outage does not invalidate security guarantees.
- [ ] Anonymous/free/paid content access and quotas behave consistently; polling does not consume views.
- [ ] Advertised saved reports/settings/alerts survive refresh and new sessions; deferred features are hidden.
- [ ] Every enabled source has recent verified publications with representative extraction/translation checks.
- [ ] Translation duplicate prevention, spend caps, failed jobs and worker restart recovery are demonstrated.
- [ ] Persian PDF renders correctly from the production image; external resource fetching is constrained.
- [ ] Fresh/upgrade migrations, search indexes, backup restore and rollback are demonstrated.
- [ ] Production domains/TLS/CORS/storage links, readiness, monitoring and on-call ownership are configured.
- [ ] Mobile, keyboard, screen-reader, RTL and actual browser end-to-end acceptance pass completed.
- [ ] Privacy/terms/support, content-use approval and provider account/region availability reviewed by the owner.
- [ ] Release commit/tag includes intended untracked work and excludes local secrets/generated/private exports.

## Limits of this review

No application data was modified, no live crawl/paid AI call/email/payment was triggered, and nothing was deployed. Docker was unavailable, so actual PostgreSQL/Redis/MinIO operations, Linux container builds, worker execution, live source freshness, real provider compatibility, visual PDF/browser rendering, accessibility and performance remain unverified. Secret files were not printed; no comprehensive Git-history secret scan was performed. Dependency audit results are a point-in-time snapshot; repeat them on the release artifact.
