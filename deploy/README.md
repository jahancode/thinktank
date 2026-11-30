# Production deployment

Use `compose.production.yml`; `backend/docker-compose.yml` remains a development configuration.
Only the proxy publishes network ports. Database, Redis and object storage remain on the internal Docker network.

For an Arvan Cloud Server, use a clean Linux VM with a public IP and SSH key access. Allow inbound TCP 80 and 443, and restrict TCP 22 to your administration IP. Create a DNS-only A record for the beta hostname pointing to the VM. This setup lets Caddy obtain the certificate and preserves per-client rate limiting. Verify outbound access from the selected region to container registries, package repositories, enabled publication sources and your email provider.

1. Create an untracked root `.env` with `SITE_DOMAIN`, `POSTGRES_PASSWORD`, `MINIO_ACCESS_KEY` and `MINIO_SECRET_KEY`. Use a URL-safe database password (or URL-encode it in the database URL).
2. Copy `backend/.env.example` to the ignored `backend/.env.production`. Set a strong random `JWT_SECRET_KEY` of at least 32 characters, `FRONTEND_URL=https://your-domain`, explicit `CORS_ORIGINS`, the same MinIO credentials, and required provider credentials. Leave `AI_ENABLED=false` and `STRIPE_ENABLED=false` until configured and tested. Never commit this file.
3. Validate without printing resolved secrets: `docker compose -f compose.production.yml config --quiet`.
4. Build: `docker compose -f compose.production.yml build`.
5. Start state services: `docker compose -f compose.production.yml up -d db redis minio`.
6. Apply migrations: `docker compose -f compose.production.yml run --rm api alembic upgrade head`. Seed sources/tags if the database is new, using `python scripts/seed_sources.py` and `python scripts/seed_tags.py` in a one-off API container.
7. Start: `docker compose -f compose.production.yml up -d`. Run one Beat instance only. Check `/ready` and exercise login, reading, saved reports, alerts and PDFs from the public domain.

HTTPS certificates are handled by Caddy; the domain must point to the host. Keep host firewall access to the proxy only. Review the host and image security posture before production exposure.

The default private subnet is `172.30.240.0/24` and Caddy has the fixed address `172.30.240.10`; only that address may supply forwarded client identity. If this conflicts with an existing network, change `DEPLOY_SUBNET` and `PROXY_IP` together. Do not trust arbitrary forwarded headers or all proxy addresses.

## AI spending

AI processing is disabled by default. Before enabling it:

- Set and verify current provider model IDs, context lengths and actual input/output prices in admin model management. A free user plan does not imply zero provider cost. Zero pricing is accepted only for explicitly free provider model IDs ending in `:free`.
- Configure `AI_BUDGET_HARD_LIMIT_USD`, `AI_MAX_CALL_USD` and `AI_MAX_OUTPUT_TOKENS`, and configure an independent provider account spending cap.
- Each provider attempt reserves a conservative input/output upper bound in `ai_spend` under a PostgreSQL advisory lock. Successful responses settle actual reported tokens. Failed/ambiguous attempts retain their reservations, including across restarts. Reconcile them against provider billing before releasing any reservation manually.
- Free users may request free-plan models, with 20 requests/month; paid plans have 200 requests/month. Ordinary users cannot replace an existing shared translation. Admins can queue retranslations. All calls, including retries and fallbacks, are still subject to the global dollar cap.
- The admin cost view includes completed spend and outstanding reservations. Model prices are operator-supplied; stale prices must be corrected before enabling calls.

## Email and billing

Configure `RESEND_API_KEY` and a verified `EMAIL_FROM` sender before account recovery/verification or digest delivery. Missing configuration returns an explicit failure. No emails or payments were sent during implementation testing.

For billing, configure `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, `STRIPE_PRICE_ID_PRO`, `STRIPE_PRICE_ID_ENTERPRISE`, the billing portal and a signed webhook at `/api/v1/subscription/webhook`. Then enable `STRIPE_ENABLED`. Checkout success URLs do not grant entitlements; signed webhook reconciliation does. Run the complete Stripe sandbox lifecycle, including retries, cancellation, payment failures and delayed events, before enabling paid subscriptions publicly.

## PDFs and workers

Fonts are installed at image build time for both API and workers. External image fetching is disabled unless an HTTPS host is explicitly listed in `PDF_RESOURCE_HOSTS`. Only packaged font files can be read from the local filesystem; redirects/private addresses and oversized images are rejected.

Run Celery with prefork processes (the production default), not a thread pool. Translation and crawler helpers create one database engine per task event loop. Periodic tasks reset quotas, recover abandoned processing states, match alerts, enqueue digests and deliver pending email. Verify a complete ingestion-to-PDF run in staging with a small explicit AI budget.

## Backup and rollback

Set an owner, backup retention and recovery objectives. Before each migration, create a PostgreSQL custom-format backup inside the database container with `pg_dump -U thinktank -Fc -f /tmp/thinktank-backup.dump thinktank`, then copy it to an access-controlled backup destination with `docker compose cp`. Back up the object storage volume separately. Encrypt off-host backups and test restoration into a separate database.

Record release image digests and the Alembic revision. On a failed deployment, stop producers/Beat, restore the previous application image, and use a tested database restore or migration rollback as appropriate. Do not run downgrade/restore against production without a reviewed data recovery plan. Migrations 0004/0005 add tables and preference fields; older application versions can coexist with these additional fields, but downgrading removes session/history/spend data.

## Remaining owner checks

Configure production credentials/domain, verify source redistribution rights and attribution, publish owner-approved terms/privacy/support information, verify provider account/region availability, and test backups, alerts and realistic traffic in staging. These decisions cannot be inferred from the repository.
