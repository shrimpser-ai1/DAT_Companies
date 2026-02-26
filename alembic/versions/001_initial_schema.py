"""Initial schema with TimescaleDB

Revision ID: 001
Revises: 
Create Date: 2026-02-09

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SCHEMA = "dat"


def upgrade() -> None:
    # Create schema
    op.execute(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}")

    # Enable TimescaleDB extension
    op.execute("CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE")
    
    # Companies table
    op.create_table(
        'companies',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('ticker', sa.String(20), nullable=True),
        sa.Column('entity_type', sa.String(50), nullable=False),
        sa.Column('cik', sa.String(20), nullable=True),
        sa.Column('country', sa.String(3), nullable=False),
        sa.Column('website', sa.String(255), nullable=True),
        sa.Column('ir_url', sa.String(255), nullable=True),
        sa.Column('metadata', postgresql.JSONB(), server_default='{}', nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()'), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint("entity_type IN ('public_company', 'private_company', 'government', 'etf', 'other')"),
        schema=SCHEMA,
    )
    op.create_index('idx_companies_ticker', 'companies', ['ticker'], schema=SCHEMA)
    
    # Holdings table
    op.create_table(
        'holdings',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('company_id', sa.Integer(), nullable=False),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
        sa.Column('btc_amount', sa.Numeric(18, 8), nullable=False),
        sa.Column('source', sa.String(100), nullable=False),
        sa.Column('source_url', sa.String(500), nullable=True),
        sa.Column('verified', sa.Boolean(), server_default='false', nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()'), nullable=True),
        sa.ForeignKeyConstraint(['company_id'], [f'{SCHEMA}.companies.id']),
        sa.PrimaryKeyConstraint('id'),
        schema=SCHEMA,
    )
    op.create_index('idx_holdings_company_time', 'holdings', ['company_id', sa.text('timestamp DESC')], schema=SCHEMA)
    
    # Filings table
    op.create_table(
        'filings',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('company_id', sa.Integer(), nullable=False),
        sa.Column('filing_type', sa.String(20), nullable=False),
        sa.Column('filing_date', sa.Date(), nullable=False),
        sa.Column('accession_number', sa.String(50), nullable=True),
        sa.Column('url', sa.String(500), nullable=True),
        sa.Column('raw_content', sa.Text(), nullable=True),
        sa.Column('parsed_data', postgresql.JSONB(), nullable=True),
        sa.Column('btc_mentioned', sa.Boolean(), server_default='false', nullable=True),
        sa.Column('processing_status', sa.String(20), server_default='pending', nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()'), nullable=True),
        sa.ForeignKeyConstraint(['company_id'], [f'{SCHEMA}.companies.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('accession_number'),
        schema=SCHEMA,
    )
    op.create_index('idx_filings_company_date', 'filings', ['company_id', sa.text('filing_date DESC')], schema=SCHEMA)
    
    # Transactions table
    op.create_table(
        'transactions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('company_id', sa.Integer(), nullable=False),
        sa.Column('tx_date', sa.Date(), nullable=False),
        sa.Column('tx_type', sa.String(20), nullable=False),
        sa.Column('btc_amount', sa.Numeric(18, 8), nullable=False),
        sa.Column('usd_amount', sa.Numeric(18, 2), nullable=True),
        sa.Column('price_per_btc', sa.Numeric(18, 2), nullable=True),
        sa.Column('filing_id', sa.Integer(), nullable=True),
        sa.Column('source', sa.String(100), nullable=False),
        sa.Column('verified', sa.Boolean(), server_default='false', nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()'), nullable=True),
        sa.ForeignKeyConstraint(['company_id'], [f'{SCHEMA}.companies.id']),
        sa.ForeignKeyConstraint(['filing_id'], [f'{SCHEMA}.filings.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint("tx_type IN ('buy', 'sell', 'transfer_in', 'transfer_out', 'mining')"),
        schema=SCHEMA,
    )
    op.create_index('idx_transactions_company_date', 'transactions', ['company_id', sa.text('tx_date DESC')], schema=SCHEMA)
    
    # BTC Prices table (TimescaleDB hypertable)
    op.create_table(
        'btc_prices',
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
        sa.Column('price_usd', sa.Numeric(18, 2), nullable=False),
        sa.Column('market_cap', sa.Numeric(24, 2), nullable=True),
        sa.Column('volume_24h', sa.Numeric(24, 2), nullable=True),
        sa.Column('source', sa.String(50), server_default='coingecko', nullable=True),
        sa.PrimaryKeyConstraint('timestamp'),
        schema=SCHEMA,
    )
    op.execute(f"SELECT create_hypertable('{SCHEMA}.btc_prices', 'timestamp', if_not_exists => TRUE)")
    
    # Data sources table
    op.create_table(
        'data_sources',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('base_url', sa.String(255), nullable=True),
        sa.Column('api_key_required', sa.Boolean(), server_default='false', nullable=True),
        sa.Column('rate_limit_per_min', sa.Integer(), nullable=True),
        sa.Column('last_successful_fetch', sa.DateTime(timezone=True), nullable=True),
        sa.Column('error_count', sa.Integer(), server_default='0', nullable=True),
        sa.Column('metadata', postgresql.JSONB(), server_default='{}', nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name'),
        schema=SCHEMA,
    )
    
    # ETL jobs table
    op.create_table(
        'etl_jobs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('job_type', sa.String(50), nullable=False),
        sa.Column('company_id', sa.Integer(), nullable=True),
        sa.Column('status', sa.String(20), server_default='pending', nullable=True),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('metadata', postgresql.JSONB(), server_default='{}', nullable=True),
        sa.ForeignKeyConstraint(['company_id'], [f'{SCHEMA}.companies.id']),
        sa.PrimaryKeyConstraint('id'),
        schema=SCHEMA,
    )

    # Set search_path to include dat schema
    op.execute(f"ALTER DATABASE current_database() SET search_path TO {SCHEMA}, public")


def downgrade() -> None:
    op.drop_table('etl_jobs', schema=SCHEMA)
    op.drop_table('data_sources', schema=SCHEMA)
    op.drop_table('btc_prices', schema=SCHEMA)
    op.drop_table('transactions', schema=SCHEMA)
    op.drop_table('filings', schema=SCHEMA)
    op.drop_table('holdings', schema=SCHEMA)
    op.drop_table('companies', schema=SCHEMA)
    op.execute(f"DROP SCHEMA IF EXISTS {SCHEMA} CASCADE")
