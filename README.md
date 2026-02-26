# DAT_Companies

**BlockLens Module:** Corporate BTC Holdings Tracker

Tracks public/private companies, governments, and ETFs that hold Bitcoin — including SEC filings, transactions, and P/L calculations.

## Architecture

- **Database:** PostgreSQL (shared `blocklens` database, `dat` schema)
- **Async ORM:** SQLAlchemy 2.0 + asyncpg
- **API:** FastAPI
- **ETL:** Celery + Redis
- **Migrations:** Alembic

All tables live in the `dat` schema within the shared `blocklens` PostgreSQL database (TimescaleDB-enabled for `btc_prices` hypertable).

## Quick Start

```bash
# 1. Copy and edit env
cp .env.example .env

# 2. Install
pip install -e ".[dev]"

# 3. Run migrations (requires PostgreSQL running)
alembic upgrade head

# 4. Start API
uvicorn dat_companies.main:app --reload --port 8010
```

### Docker

```bash
# Requires external PostgreSQL — set DATABASE_URL in .env
docker compose up -d
```

## Database

The module uses the shared BlockLens PostgreSQL server. All tables are namespaced under the `dat` schema:

- `dat.companies` — company entities
- `dat.holdings` — point-in-time BTC holding snapshots
- `dat.transactions` — individual buy/sell transactions
- `dat.filings` — SEC filings (10-K, 10-Q, 8-K)
- `dat.btc_prices` — BTC price history (TimescaleDB hypertable)
- `dat.data_sources` — external data source tracking
- `dat.etl_jobs` — ETL pipeline job tracking

### Environment

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `postgresql://dat:dat@localhost:5432/blocklens` | Sync DB URL (async derived automatically) |
| `DB_SCHEMA` | `dat` | PostgreSQL schema for all tables |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis for Celery |

## Testing

```bash
# Tests use SQLite in-memory by default (no PostgreSQL needed)
pytest

# Run against real PostgreSQL
TEST_DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/test_db pytest
```

## API Endpoints

- `GET /health` — health check
- `GET /api/v1/companies` — list companies
- `GET /api/v1/companies/{id}` — company details
- `GET /api/v1/companies/{id}/pnl` — P/L calculation
- `GET /api/v1/holdings` — holdings data
- `GET /api/v1/stats` — aggregate statistics
