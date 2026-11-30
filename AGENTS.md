# Repository Guidelines

## Project Structure

The Think Tank Intelligence Platform collects think tank publications and presents them in Persian and English.

- `backend/app/` contains the FastAPI application. Put versioned endpoints in `api/v1/`, business logic in `services/`, active source parsers in `crawler/parsers/`, and Celery jobs in `tasks/`.
- `backend/migrations/versions/` contains Alembic migrations. Backend tests live in `backend/tests/`. PDF templates and fonts live in `backend/templates/pdf/` and `backend/static/fonts/`.
- `frontend/src/app/` contains Next.js App Router pages. Shared components live in `frontend/src/components/`, API clients and hooks in `frontend/src/lib/`, and bundled fonts in `frontend/public/fonts/`.

## Local Development

- In `backend/`, use Python 3.13 and set up `.env` from `.env.example`. Run `docker compose up -d` to start the backend stack. For a native API process, install `requirements.lock.txt` in a virtual environment, run `alembic upgrade head` against local PostgreSQL, then run `uvicorn app.main:app --reload`.
- In `frontend/`, use Node.js 24 to match CI. Set up `.env.local` from `.env.example`, run `npm ci`, then use `npm run dev` for local development or `npm run build` for a production build.

## Coding Style

Use four spaces and `snake_case` for Python modules and functions. Run `ruff check app/ tests/` from `backend/`. Follow the frontend Prettier configuration with two spaces, single quotes, and semicolons. Use PascalCase for React components and `use`-prefixed names for hooks. Run `npm run lint` and `npm run type-check` from `frontend/`. Preserve Persian right-to-left layout when changing UI or PDF templates.

## Testing

From `backend/`, install development dependencies with `pip install -r requirements-dev.txt -c requirements.lock.txt` and run `pytest tests -q`. Use `test_*.py` files and `test_*` functions with pytest and pytest-asyncio. Set `TEST_DATABASE_URL` to a migrated, disposable PostgreSQL database whose name ends in `_test`. Fixtures truncate its tables. Use `pytest tests --cov=app` to inspect coverage.

## Commits and Pull Requests

Follow recent commit history with short, imperative subjects such as “Fix Brookings parser to capture full content and embedded charts.” In pull requests, describe the behavior change and checks run. Link a related issue when available and include screenshots for visible UI changes.
