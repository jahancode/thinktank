# Think Tank Intelligence Platform - Backend

AI-powered platform for monitoring and translating think tank publications.

## Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL 16
- Redis 7
- MinIO (for file storage)

### Installation

1. Clone the repository:
```bash
cd backend
```

2. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Install Playwright browsers:
```bash
playwright install chromium
```

5. Copy environment file:
```bash
cp .env.example .env
```

6. Edit `.env` with your configuration

### Database Setup

1. Create PostgreSQL database:
```bash
createdb thinktank
```

2. Run migrations:
```bash
alembic upgrade head
```

3. Seed initial data (optional):
```bash
python scripts/seed_sources.py
python scripts/seed_tags.py
```

### Running the Application

#### Development Mode

Start the API server:
```bash
uvicorn app.main:app --reload
```

Start Celery worker:
```bash
celery -A app.tasks.celery worker --loglevel=info
```

Start Celery Beat scheduler:
```bash
celery -A app.tasks.celery beat --loglevel=info
```

#### Using Docker Compose

```bash
docker-compose up -d
```

## Project Structure

See `CLAUDE.md` in the root directory for detailed architecture documentation.

## API Documentation

Once running, visit:
- Swagger UI: http://localhost:8000/api/docs
- ReDoc: http://localhost:8000/api/redoc

## Testing

Run tests:
```bash
pytest tests/ -v
```

With coverage:
```bash
pytest tests/ -v --cov=app --cov-report=html
```

## Development

### Code Quality

Format code:
```bash
black app/ tests/
```

Lint code:
```bash
ruff check app/ tests/
```

Type checking:
```bash
mypy app/
```

### Database Migrations

Create new migration:
```bash
alembic revision --autogenerate -m "description"
```

Apply migrations:
```bash
alembic upgrade head
```

Rollback migration:
```bash
alembic downgrade -1
```

## License

Proprietary
