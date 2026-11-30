# Release implementation status

Updated 2026-11-17. This supersedes the implementation state described in the November 14 audit. Existing uncommitted project work was preserved; no production data was changed and nothing was deployed publicly.

## Implemented

- **Sessions and account security:** PostgreSQL-backed refresh sessions, atomic single-use rotation, persistent logout, password-reset invalidation of existing sessions, active-account checks and current account permissions. Passwords have a UTF-8 byte limit compatible with bcrypt. Login hashing runs outside the API event loop. Authentication forms use POST and wait for hydration, preventing pre-hydration submission of passwords into query strings. Authentication pages suppress referrers and search indexing.
- **Abuse controls:** Redis rate limiting now initializes/reconnects, rejects requests when protection is unavailable, applies tighter authentication limits, and accepts forwarded identities only from configured proxy addresses. CORS/security headers wrap rejection responses. Signed logout remains available independently of Redis. Production settings reject unsafe debug/JWT/storage defaults.
- **AI spending:** disabled by default; enabled-model and plan checks; conservative, atomic per-provider-call dollar reservations; monthly and per-call caps; actual usage settlement; retained reservations for ambiguous failures; duplicate processing claims; request quotas; smaller chunks and truncation detection. Admin translation batches use durable Celery jobs. The admin spending page exposes limits, charged/reserved amounts and recent attempts.
- **Forms and persistence:** real profile/notification settings, persisted research interests, saved reports with private notes/folders, scoped alert CRUD and quotas, notification list/read controls, password recovery and email verification screens. API response shapes now match their frontend clients. Unsupported Telegram/realtime-digest choices are not offered as working controls.
- **Content access:** anonymous previews omit full bodies; paid source content is restricted for free accounts; report polling counts one distinct monthly read instead of repeatedly consuming allowance. Source/tag list responses use lightweight schemas. Search and topic filters are connected to backend queries. Malformed IDs/dates and unbounded pagination were tightened.
- **Administration:** user tier/status forms, protected account suspension/reactivation, crawler enable/delay/page/circuit-breaker controls, durable translation queueing, model pricing validation and spend visibility.
- **Jobs and PDFs:** quota reset, abandoned-job cleanup, alert matching, digest queueing and email delivery are registered tasks. Worker database factories follow each task's event loop. PDF rendering/storage work is offloaded from API requests, storage timeouts are bounded, fonts install during image build, and resource fetching is restricted to packaged fonts and explicitly allowed HTTPS hosts.
- **Packaging:** Next.js 15.5.29, refreshed frontend dependencies and patched transitive overrides; a clean, reduced Python runtime using PyJWT and a tested 91-package lock. Unused legacy LangChain/Scrapy/Playwright/Telegram/Resend SDK dependencies were removed from the production runtime. The unsupported AEI Google News decoder is explicitly reported as unavailable instead of silently pretending to work.
- **Deployment:** non-root API/frontend Docker images, secret exclusions, production Compose/Caddy configuration, private data-service ports, trusted proxy configuration, readiness checks, CI workflows and deployment/backup instructions.

## Validation performed

| Validation | Result |
|---|---|
| Full backend suite | 73 passed; remaining warnings are deprecated `datetime.utcnow()` usage |
| Latest additional admin spending test | Passed; normal-user access denied and outstanding reservations included |
| Provider simulation | Successful calls settle actual tokens; timeouts retain reservations; no paid provider calls were made |
| Concurrency checks | One refresh winner; simultaneous reservations cannot exceed the dollar cap |
| PostgreSQL migrations | Applied 0001 through 0005 to disposable databases; `alembic check` reports no schema drift |
| Fresh Python environment | `pip check` passes; runtime `pip-audit` reports no known vulnerabilities |
| Frontend | Lint, TypeScript and production build pass; npm audit reports zero known vulnerabilities |
| Browser acceptance | 12 checks passed: registration, profile/settings persistence, alerts, saves, PDF download, private notes/folders, mobile layout, admin tier/status changes and session blocking, crawler settings; no JavaScript exceptions |
| Linux containers | API/frontend images build; API runs as non-root; no `.env`/virtual environments in the image; native PDF rendering succeeds |
| Live Celery worker | Quota reset, cleanup and alert matching executed successfully through the isolated Redis queue |
| Production Compose | Configuration validated with synthetic test values and a temporary environment file |
| Crawlers | All 26 checked; latest pass: 14 full-body samples, 1 abstract-only, 7 blocked, 4 failed |

Dependency findings are point-in-time scan results, not a security guarantee. Browser screenshots/results are available locally under `artifacts/release/`; they are intentionally ignored by Git. Detailed runtime dependency results are in `BACKEND-DEPENDENCY-AUDIT.json`.

## Crawler results

See [CRAWLER-STATUS.md](CRAWLER-STATUS.md) and [CRAWLER-STATUS.json](CRAWLER-STATUS.json) for each source, sampled URLs, HTTP status codes and previous observed statuses.

The latest full-body successes were American Progress, Brookings, Carnegie, Carnegie Europe, CFR, CNAS, ECFR, Hudson, ICT, JCPA, JISS, Mitvim, RAND and Wilson. Carnegie collection filtering and Europe discovery were repaired. PIIE currently extracts abstracts; its full papers are separate PDFs. Atlantic Council and FDD succeeded in earlier runs but failed or were blocked later, so treat them as intermittent. Other failures require source access, TLS/network investigation, or an approved alternative feed/API; they were not bypassed.

## Required before public release

1. Apply the new migrations to staging and the intended deployment database after a backup. The existing development database has **not** been migrated automatically. Use the supported lock/environment; the old `.venv` remains untouched and contains outdated packages.
2. Configure the domain, strong production credentials, approved terms/privacy URLs and support contact. Legal page routes now exist and can redirect to `PUBLIC_TERMS_URL`/`PUBLIC_PRIVACY_URL`; they explicitly state when official text has not been published. Owner-approved legal content and source redistribution rights remain outstanding.
3. Configure a verified email sender and test real verification/recovery/digest delivery. Configure Stripe prices, portal and signed webhook, then run the complete sandbox lifecycle before enabling billing. Missing provider configuration no longer produces fake success.
4. Keep `AI_ENABLED=false` until actual model pricing, context limits and independent provider spending caps are verified. Confirm translation quality and terminology with Persian reviewers using an explicit small staging budget. Unknown/zero-priced paid models are rejected before calling the provider.
5. Enable only sources with verified content quality; resolve the blocked/failing sources if they are part of the launch promise. Full PDF text extraction for PIIE is not implemented.
6. Complete a restore drill, production load/availability checks, monitor/alert routing and final accessibility/content review. The implementation was tested locally and in isolated Linux containers; the complete live production/provider environment has not been exercised.

Deployment instructions: [deploy/README.md](deploy/README.md). The original [RELEASE-READINESS.md](RELEASE-READINESS.md) remains a historical audit; do not treat its old failure counts or stub descriptions as current.
