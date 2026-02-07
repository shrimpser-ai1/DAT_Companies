# DAT_Companies Architecture

**BlockLens Module: Corporate BTC Holdings Tracker**

## System Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              DAT_Companies                                   │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌─────────────┐   ┌─────────────┐   ┌─────────────┐   ┌─────────────┐      │
│  │   SEC API   │   │ CoinGecko   │   │  Blockchain │   │   Manual    │      │
│  │   EDGAR     │   │   Prices    │   │  Explorers  │   │   Sources   │      │
│  └──────┬──────┘   └──────┬──────┘   └──────┬──────┘   └──────┬──────┘      │
│         │                 │                 │                 │              │
│         └────────────────┬┴─────────────────┴─────────────────┘              │
│                          ▼                                                   │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                         ETL Pipeline (Celery)                          │  │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐   │  │
│  │  │  Collector  │  │   Parser    │  │ Transformer │  │   Loader    │   │  │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘   │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                          │                                                   │
│                          ▼                                                   │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                    PostgreSQL + TimescaleDB                            │  │
│  │  ┌───────────┐ ┌───────────┐ ┌───────────┐ ┌───────────┐ ┌─────────┐  │  │
│  │  │ companies │ │ holdings  │ │transactions│ │  filings  │ │btc_price│  │  │
│  │  └───────────┘ └───────────┘ └───────────┘ └───────────┘ └─────────┘  │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                          │                                                   │
│                          ▼                                                   │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                         FastAPI REST API                               │  │
│  │         /companies  /holdings  /transactions  /pnl  /stats            │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                          │                                                   │
│                          ▼                                                   │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                    BlockLens Integration Layer                         │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 1. Data Sources

### Primary Sources

| Source | Purpose | Update Frequency | Priority |
|--------|---------|------------------|----------|
| **SEC EDGAR API** | 10-K, 10-Q, 8-K filings | On filing | HIGH |
| **CoinGecko API** | BTC price history | 5 min | HIGH |
| **Bitcoin Treasuries** | Corporate holdings data | Daily | HIGH |
| **Blockchain Explorers** | On-chain verification | On demand | MEDIUM |

### Company-Specific Sources

| Company | Data Source | Notes |
|---------|-------------|-------|
| Strategy (MSTR) | SEC EDGAR + IR | Largest holder, frequent 8-K filings |
| Marathon Digital (MARA) | SEC EDGAR + IR | Mining operations + treasury |
| Tesla (TSLA) | SEC EDGAR | Quarterly updates only |
| Coinbase (COIN) | SEC EDGAR | Exchange + treasury |
| Block (SQ) | SEC EDGAR | Bitcoin segment in 10-K |
| Galaxy Digital | TSX + public reports | Canadian filings |
| El Salvador | Government press releases | Manual verification |
| Bhutan (DHI) | Mining reports | Manual updates |
| USA (Seized) | DOJ reports | Auction announcements |

### API Endpoints Used

```yaml
SEC EDGAR:
  base_url: https://data.sec.gov
  endpoints:
    - /submissions/CIK{cik}.json  # Company filings list
    - /Archives/edgar/data/{cik}/{accession}/  # Filing content

CoinGecko:
  base_url: https://api.coingecko.com/api/v3
  endpoints:
    - /simple/price  # Current price
    - /coins/bitcoin/market_chart/range  # Historical prices

Bitcoin Treasuries:
  base_url: https://bitcointreasuries.net/api
  endpoints:
    - /entities  # All entities with BTC holdings
```

---

## 2. Database Schema (PostgreSQL + TimescaleDB)

### Entity-Relationship Diagram

```
┌─────────────────┐       ┌─────────────────┐       ┌─────────────────┐
│    companies    │       │    holdings     │       │  transactions   │
├─────────────────┤       ├─────────────────┤       ├─────────────────┤
│ id (PK)         │──┐    │ id (PK)         │   ┌───│ id (PK)         │
│ name            │  │    │ company_id (FK) │───┤   │ holding_id (FK) │
│ ticker          │  └────│ timestamp       │   │   │ tx_date         │
│ entity_type     │       │ btc_amount      │   │   │ btc_amount      │
│ cik             │       │ source          │   └──►│ usd_amount      │
│ country         │       │ verified        │       │ price_per_btc   │
│ created_at      │       └────────┬────────┘       │ tx_type         │
└─────────────────┘                │                │ filing_id (FK)  │
                                   │                └─────────────────┘
                                   │
┌─────────────────┐       ┌────────┴────────┐       ┌─────────────────┐
│    filings      │       │   btc_prices    │       │   data_sources  │
├─────────────────┤       ├─────────────────┤       ├─────────────────┤
│ id (PK)         │       │ timestamp (PK)  │       │ id (PK)         │
│ company_id (FK) │       │ price_usd       │       │ name            │
│ filing_type     │       │ market_cap      │       │ base_url        │
│ filing_date     │       │ volume_24h      │       │ rate_limit      │
│ accession_num   │       └─────────────────┘       │ last_fetch      │
│ url             │           (TimescaleDB          └─────────────────┘
│ parsed_data     │            hypertable)
└─────────────────┘
```

### SQL Schema

```sql
-- Enable TimescaleDB
CREATE EXTENSION IF NOT EXISTS timescaledb;

-- Companies table
CREATE TABLE companies (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    ticker VARCHAR(20),
    entity_type VARCHAR(50) NOT NULL CHECK (entity_type IN ('public_company', 'private_company', 'government', 'etf', 'other')),
    cik VARCHAR(20),  -- SEC CIK number
    country VARCHAR(3) NOT NULL,  -- ISO 3166-1 alpha-3
    website VARCHAR(255),
    ir_url VARCHAR(255),  -- Investor Relations URL
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Holdings (point-in-time snapshots)
CREATE TABLE holdings (
    id SERIAL PRIMARY KEY,
    company_id INTEGER NOT NULL REFERENCES companies(id),
    timestamp TIMESTAMPTZ NOT NULL,
    btc_amount NUMERIC(18, 8) NOT NULL,
    source VARCHAR(100) NOT NULL,  -- 'sec_filing', 'company_announcement', 'estimated'
    source_url VARCHAR(500),
    verified BOOLEAN DEFAULT FALSE,
    notes TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_holdings_company_time ON holdings(company_id, timestamp DESC);

-- Transactions (individual BTC purchases/sales)
CREATE TABLE transactions (
    id SERIAL PRIMARY KEY,
    company_id INTEGER NOT NULL REFERENCES companies(id),
    tx_date DATE NOT NULL,
    tx_type VARCHAR(20) NOT NULL CHECK (tx_type IN ('buy', 'sell', 'transfer_in', 'transfer_out', 'mining')),
    btc_amount NUMERIC(18, 8) NOT NULL,
    usd_amount NUMERIC(18, 2),
    price_per_btc NUMERIC(18, 2),
    filing_id INTEGER REFERENCES filings(id),
    source VARCHAR(100) NOT NULL,
    verified BOOLEAN DEFAULT FALSE,
    notes TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_transactions_company_date ON transactions(company_id, tx_date DESC);

-- SEC Filings
CREATE TABLE filings (
    id SERIAL PRIMARY KEY,
    company_id INTEGER NOT NULL REFERENCES companies(id),
    filing_type VARCHAR(20) NOT NULL,  -- '10-K', '10-Q', '8-K', etc.
    filing_date DATE NOT NULL,
    accession_number VARCHAR(50) UNIQUE,
    url VARCHAR(500),
    raw_content TEXT,
    parsed_data JSONB,
    btc_mentioned BOOLEAN DEFAULT FALSE,
    processing_status VARCHAR(20) DEFAULT 'pending',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_filings_company_date ON filings(company_id, filing_date DESC);
CREATE INDEX idx_filings_btc ON filings(btc_mentioned) WHERE btc_mentioned = TRUE;

-- BTC Price history (TimescaleDB hypertable)
CREATE TABLE btc_prices (
    timestamp TIMESTAMPTZ NOT NULL,
    price_usd NUMERIC(18, 2) NOT NULL,
    market_cap NUMERIC(24, 2),
    volume_24h NUMERIC(24, 2),
    source VARCHAR(50) DEFAULT 'coingecko'
);

SELECT create_hypertable('btc_prices', 'timestamp');
CREATE INDEX idx_btc_prices_time ON btc_prices(timestamp DESC);

-- Data source tracking
CREATE TABLE data_sources (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL,
    base_url VARCHAR(255),
    api_key_required BOOLEAN DEFAULT FALSE,
    rate_limit_per_min INTEGER,
    last_successful_fetch TIMESTAMPTZ,
    error_count INTEGER DEFAULT 0,
    metadata JSONB DEFAULT '{}'
);

-- ETL job tracking
CREATE TABLE etl_jobs (
    id SERIAL PRIMARY KEY,
    job_type VARCHAR(50) NOT NULL,
    company_id INTEGER REFERENCES companies(id),
    status VARCHAR(20) DEFAULT 'pending',
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    error_message TEXT,
    metadata JSONB DEFAULT '{}'
);

-- Materialized view for company P/L summary
CREATE MATERIALIZED VIEW company_pnl_summary AS
SELECT 
    c.id AS company_id,
    c.name,
    c.ticker,
    h.btc_amount AS current_holdings,
    h.timestamp AS holdings_as_of,
    COALESCE(t.total_cost, 0) AS total_cost_basis,
    CASE 
        WHEN t.total_btc > 0 THEN t.total_cost / t.total_btc 
        ELSE 0 
    END AS avg_cost_per_btc,
    (SELECT price_usd FROM btc_prices ORDER BY timestamp DESC LIMIT 1) AS current_btc_price,
    h.btc_amount * (SELECT price_usd FROM btc_prices ORDER BY timestamp DESC LIMIT 1) AS current_value,
    h.btc_amount * (SELECT price_usd FROM btc_prices ORDER BY timestamp DESC LIMIT 1) - COALESCE(t.total_cost, 0) AS unrealized_pnl
FROM companies c
LEFT JOIN LATERAL (
    SELECT btc_amount, timestamp 
    FROM holdings 
    WHERE company_id = c.id 
    ORDER BY timestamp DESC 
    LIMIT 1
) h ON TRUE
LEFT JOIN LATERAL (
    SELECT 
        SUM(CASE WHEN tx_type = 'buy' THEN btc_amount ELSE -btc_amount END) AS total_btc,
        SUM(CASE WHEN tx_type = 'buy' THEN usd_amount ELSE -usd_amount END) AS total_cost
    FROM transactions 
    WHERE company_id = c.id
) t ON TRUE;

CREATE UNIQUE INDEX idx_pnl_summary_company ON company_pnl_summary(company_id);
```

---

## 3. API Endpoints (FastAPI)

### Base URL: `/api/v1`

### Companies

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/companies` | List all tracked companies |
| GET | `/companies/{id}` | Get company details |
| GET | `/companies/{id}/holdings` | Holdings history |
| GET | `/companies/{id}/holdings/latest` | Current holdings |
| GET | `/companies/{id}/transactions` | Transaction history |
| GET | `/companies/{id}/filings` | SEC filings list |
| GET | `/companies/{id}/pnl` | P/L analysis |

### Holdings

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/holdings` | All holdings (paginated) |
| GET | `/holdings/snapshot` | Point-in-time all companies |
| GET | `/holdings/history` | Time series aggregates |

### Analytics

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/stats/summary` | Global BTC treasury stats |
| GET | `/stats/by-country` | Holdings by country |
| GET | `/stats/by-type` | Holdings by entity type |
| GET | `/stats/top-holders` | Top N holders ranking |
| GET | `/stats/market-cap-ratio` | BTC holdings vs market cap |

### Prices

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/prices/current` | Current BTC price |
| GET | `/prices/history` | Historical prices |

### Admin (Internal)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/admin/refresh/{company_id}` | Trigger data refresh |
| POST | `/admin/etl/run` | Trigger ETL pipeline |
| GET | `/admin/etl/status` | ETL job status |

### API Response Examples

```json
// GET /api/v1/companies/1
{
  "id": 1,
  "name": "Strategy",
  "ticker": "MSTR",
  "entity_type": "public_company",
  "country": "USA",
  "current_holdings": {
    "btc_amount": 478740,
    "usd_value": 47874000000,
    "as_of": "2026-02-05T00:00:00Z"
  },
  "avg_cost_basis": 66357.42,
  "unrealized_pnl": 15234000000,
  "unrealized_pnl_percent": 47.8
}

// GET /api/v1/companies/1/holdings?start=2024-01-01&end=2026-02-01
{
  "company_id": 1,
  "company_name": "Strategy",
  "holdings": [
    {"timestamp": "2026-02-05T00:00:00Z", "btc_amount": 478740, "source": "8-K"},
    {"timestamp": "2026-01-27T00:00:00Z", "btc_amount": 471107, "source": "8-K"},
    // ...
  ],
  "total_records": 45
}

// GET /api/v1/stats/summary
{
  "total_btc_tracked": 892450,
  "total_usd_value": 89245000000,
  "companies_count": 12,
  "governments_count": 3,
  "btc_price": 100000,
  "last_updated": "2026-02-07T12:00:00Z"
}
```

---

## 4. ETL Pipeline

### Pipeline Architecture

```
┌───────────────┐     ┌───────────────┐     ┌───────────────┐     ┌───────────────┐
│   Scheduler   │────►│   Collector   │────►│    Parser     │────►│    Loader     │
│   (Celery     │     │   Workers     │     │   Workers     │     │   Workers     │
│    Beat)      │     │               │     │               │     │               │
└───────────────┘     └───────────────┘     └───────────────┘     └───────────────┘
       │                     │                     │                     │
       │                     ▼                     ▼                     ▼
       │              ┌─────────────┐       ┌─────────────┐       ┌─────────────┐
       │              │    Redis    │       │    Redis    │       │  PostgreSQL │
       │              │   (Queue)   │       │   (Cache)   │       │             │
       │              └─────────────┘       └─────────────┘       └─────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                           Schedule Configuration                         │
├─────────────────────────────────────────────────────────────────────────┤
│  Task                        │ Schedule        │ Priority               │
├─────────────────────────────────────────────────────────────────────────┤
│  fetch_btc_prices            │ Every 5 min     │ HIGH                   │
│  check_sec_filings           │ Every 15 min    │ HIGH (market hours)    │
│  refresh_holdings_all        │ Daily 00:00 UTC │ MEDIUM                 │
│  verify_on_chain             │ Weekly          │ LOW                    │
│  refresh_pnl_views           │ Every 30 min    │ MEDIUM                 │
└─────────────────────────────────────────────────────────────────────────┘
```

### ETL Tasks

```python
# tasks/collectors.py

@celery.task(bind=True, max_retries=3)
def fetch_sec_filing(self, company_id: int, filing_type: str):
    """Fetch new SEC filings for a company."""
    pass

@celery.task(bind=True, max_retries=3)
def fetch_btc_price(self):
    """Fetch current BTC price from CoinGecko."""
    pass

@celery.task(bind=True)
def collect_holdings_update(self, company_id: int):
    """Orchestrate holdings update for a company."""
    chain(
        fetch_sec_filing.s(company_id, '8-K'),
        parse_filing.s(),
        extract_btc_data.s(),
        update_holdings.s(company_id)
    ).apply_async()

# tasks/parsers.py

@celery.task
def parse_sec_filing(filing_content: str, filing_type: str):
    """Parse SEC filing and extract relevant data."""
    pass

@celery.task
def extract_btc_data(parsed_data: dict):
    """Extract BTC holdings/transactions from parsed filing."""
    pass

# tasks/loaders.py

@celery.task
def update_holdings(btc_data: dict, company_id: int):
    """Update holdings in database."""
    pass

@celery.task
def refresh_materialized_views():
    """Refresh P/L summary and other materialized views."""
    pass
```

### SEC Filing Parser

```python
# parsers/sec_parser.py

class SECFilingParser:
    """Parse SEC EDGAR filings for BTC-related data."""
    
    BTC_KEYWORDS = [
        'bitcoin', 'btc', 'digital asset', 'cryptocurrency',
        'crypto asset', 'virtual currency'
    ]
    
    def parse_8k(self, content: str) -> dict:
        """Parse 8-K filing for BTC transactions."""
        # Look for Item 8.01 (Other Events) or Item 7.01 (Reg FD)
        pass
    
    def parse_10k(self, content: str) -> dict:
        """Parse 10-K annual report for BTC holdings."""
        # Extract from Notes to Financial Statements
        pass
    
    def parse_10q(self, content: str) -> dict:
        """Parse 10-Q quarterly report for BTC holdings."""
        pass
    
    def extract_amounts(self, text: str) -> list[dict]:
        """Extract BTC amounts and USD values from text."""
        # Regex patterns for common formats
        pass
```

---

## 5. Project Structure

```
DAT_Companies/
├── README.md
├── ARCHITECTURE.md
├── pyproject.toml
├── docker-compose.yml
├── Dockerfile
├── .env.example
├── .github/
│   └── workflows/
│       ├── ci.yml
│       ├── cd.yml
│       └── tests.yml
│
├── alembic/
│   ├── alembic.ini
│   └── versions/
│       └── 001_initial_schema.py
│
├── src/
│   └── dat_companies/
│       ├── __init__.py
│       ├── main.py                 # FastAPI app entry
│       ├── config.py               # Settings & env vars
│       │
│       ├── api/
│       │   ├── __init__.py
│       │   ├── deps.py             # Dependency injection
│       │   ├── router.py           # Main router
│       │   └── routes/
│       │       ├── companies.py
│       │       ├── holdings.py
│       │       ├── transactions.py
│       │       ├── stats.py
│       │       └── admin.py
│       │
│       ├── models/
│       │   ├── __init__.py
│       │   ├── company.py
│       │   ├── holding.py
│       │   ├── transaction.py
│       │   ├── filing.py
│       │   └── btc_price.py
│       │
│       ├── schemas/
│       │   ├── __init__.py
│       │   ├── company.py          # Pydantic schemas
│       │   ├── holding.py
│       │   └── stats.py
│       │
│       ├── services/
│       │   ├── __init__.py
│       │   ├── company_service.py
│       │   ├── holdings_service.py
│       │   ├── pnl_calculator.py
│       │   └── stats_service.py
│       │
│       ├── etl/
│       │   ├── __init__.py
│       │   ├── celery_app.py
│       │   ├── tasks/
│       │   │   ├── collectors.py
│       │   │   ├── parsers.py
│       │   │   └── loaders.py
│       │   └── sources/
│       │       ├── sec_edgar.py
│       │       ├── coingecko.py
│       │       ├── bitcoin_treasuries.py
│       │       └── blockchain_explorer.py
│       │
│       ├── parsers/
│       │   ├── __init__.py
│       │   ├── sec_parser.py
│       │   └── filing_extractor.py
│       │
│       └── db/
│           ├── __init__.py
│           ├── session.py
│           └── repositories/
│               ├── company_repo.py
│               ├── holding_repo.py
│               └── transaction_repo.py
│
├── tests/
│   ├── conftest.py
│   ├── unit/
│   │   ├── test_pnl_calculator.py
│   │   ├── test_sec_parser.py
│   │   └── test_holdings_service.py
│   ├── integration/
│   │   ├── test_api_companies.py
│   │   ├── test_api_holdings.py
│   │   └── test_etl_pipeline.py
│   └── fixtures/
│       ├── sec_filings/
│       │   ├── mstr_8k_sample.html
│       │   └── mstr_10k_sample.html
│       └── sample_data.json
│
├── scripts/
│   ├── seed_companies.py
│   ├── backfill_prices.py
│   └── verify_holdings.py
│
└── docs/
    ├── api.md
    ├── etl.md
    └── deployment.md
```

---

## 6. Docker Setup

### docker-compose.yml

```yaml
version: '3.8'

services:
  api:
    build:
      context: .
      dockerfile: Dockerfile
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://dat:dat@db:5432/dat_companies
      - REDIS_URL=redis://redis:6379/0
      - SEC_USER_AGENT=${SEC_USER_AGENT}
      - COINGECKO_API_KEY=${COINGECKO_API_KEY}
    depends_on:
      - db
      - redis
    restart: unless-stopped

  celery-worker:
    build:
      context: .
      dockerfile: Dockerfile
    command: celery -A dat_companies.etl.celery_app worker --loglevel=info
    environment:
      - DATABASE_URL=postgresql://dat:dat@db:5432/dat_companies
      - REDIS_URL=redis://redis:6379/0
      - SEC_USER_AGENT=${SEC_USER_AGENT}
      - COINGECKO_API_KEY=${COINGECKO_API_KEY}
    depends_on:
      - db
      - redis
    restart: unless-stopped

  celery-beat:
    build:
      context: .
      dockerfile: Dockerfile
    command: celery -A dat_companies.etl.celery_app beat --loglevel=info
    environment:
      - DATABASE_URL=postgresql://dat:dat@db:5432/dat_companies
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - redis
    restart: unless-stopped

  db:
    image: timescale/timescaledb:latest-pg15
    environment:
      - POSTGRES_USER=dat
      - POSTGRES_PASSWORD=dat
      - POSTGRES_DB=dat_companies
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    restart: unless-stopped

volumes:
  postgres_data:
```

### Dockerfile

```dockerfile
FROM python:3.12-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY pyproject.toml ./
RUN pip install --no-cache-dir .

# Copy application code
COPY src/ ./src/
COPY alembic/ ./alembic/

# Run migrations and start
CMD ["sh", "-c", "alembic upgrade head && uvicorn dat_companies.main:app --host 0.0.0.0 --port 8000"]
```

---

## 7. CI/CD Pipeline

### GitHub Actions: `.github/workflows/ci.yml`

```yaml
name: CI

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    
    services:
      postgres:
        image: timescale/timescaledb:latest-pg15
        env:
          POSTGRES_USER: test
          POSTGRES_PASSWORD: test
          POSTGRES_DB: test_db
        ports:
          - 5432:5432
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
      
      redis:
        image: redis:7-alpine
        ports:
          - 6379:6379

    steps:
      - uses: actions/checkout@v4
      
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      
      - name: Install dependencies
        run: |
          pip install -e ".[dev]"
      
      - name: Run linting
        run: |
          ruff check src/
          ruff format --check src/
      
      - name: Run type checking
        run: mypy src/
      
      - name: Run tests
        env:
          DATABASE_URL: postgresql://test:test@localhost:5432/test_db
          REDIS_URL: redis://localhost:6379/0
        run: |
          pytest tests/ -v --cov=dat_companies --cov-report=xml
      
      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          file: ./coverage.xml

  build:
    needs: test
    runs-on: ubuntu-latest
    
    steps:
      - uses: actions/checkout@v4
      
      - name: Build Docker image
        run: docker build -t dat-companies:${{ github.sha }} .
      
      - name: Push to registry
        if: github.ref == 'refs/heads/main'
        run: |
          # Push to container registry
          echo "Push to registry here"
```

---

## 8. Tech Stack Summary

| Component | Technology |
|-----------|------------|
| **API Framework** | FastAPI 0.110+ |
| **Database** | PostgreSQL 15 + TimescaleDB |
| **ORM** | SQLAlchemy 2.0 |
| **Migrations** | Alembic |
| **Task Queue** | Celery + Redis |
| **HTTP Client** | httpx (async) |
| **Validation** | Pydantic v2 |
| **Testing** | pytest + pytest-asyncio |
| **Linting** | Ruff |
| **Type Checking** | mypy |
| **Containerization** | Docker + docker-compose |
| **CI/CD** | GitHub Actions |

---

## 9. Security Considerations

- **Rate limiting** on all external API calls (SEC: 10/sec, CoinGecko: 50/min)
- **API keys** stored in environment variables, never in code
- **Input validation** via Pydantic schemas
- **SQL injection protection** via SQLAlchemy ORM
- **CORS** configuration for API endpoints
- **Health checks** and monitoring endpoints

---

## 10. Future Enhancements

- [ ] WebSocket support for real-time price updates
- [ ] GraphQL API alternative
- [ ] ML-based filing parser for improved accuracy
- [ ] Alert system for significant holdings changes
- [ ] Integration with blockchain analytics (Glassnode, Chainalysis)
- [ ] Historical backtesting for P/L scenarios
