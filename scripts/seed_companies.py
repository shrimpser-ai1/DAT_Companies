#!/usr/bin/env python3
"""Seed initial company data."""
import asyncio
from datetime import datetime, timezone
from decimal import Decimal

from dat_companies.db.session import async_session_maker
from dat_companies.models import Company, Holding


SEED_COMPANIES = [
    {
        "name": "Strategy",
        "ticker": "MSTR",
        "entity_type": "public_company",
        "cik": "0001050446",
        "country": "USA",
        "website": "https://www.strategy.com",
        "btc_holdings": Decimal("478740"),
    },
    {
        "name": "Marathon Digital Holdings",
        "ticker": "MARA",
        "entity_type": "public_company",
        "cik": "0001507605",
        "country": "USA",
        "website": "https://marathondh.com",
        "btc_holdings": Decimal("44893"),
    },
    {
        "name": "Tesla",
        "ticker": "TSLA",
        "entity_type": "public_company",
        "cik": "0001318605",
        "country": "USA",
        "website": "https://www.tesla.com",
        "btc_holdings": Decimal("9720"),
    },
    {
        "name": "Coinbase Global",
        "ticker": "COIN",
        "entity_type": "public_company",
        "cik": "0001679788",
        "country": "USA",
        "website": "https://www.coinbase.com",
        "btc_holdings": Decimal("9480"),
    },
    {
        "name": "Block Inc",
        "ticker": "SQ",
        "entity_type": "public_company",
        "cik": "0001512673",
        "country": "USA",
        "website": "https://block.xyz",
        "btc_holdings": Decimal("8027"),
    },
    {
        "name": "Hut 8 Corp",
        "ticker": "HUT",
        "entity_type": "public_company",
        "cik": "0001964789",
        "country": "CAN",
        "website": "https://hut8.com",
        "btc_holdings": Decimal("10096"),
    },
    {
        "name": "El Salvador",
        "ticker": None,
        "entity_type": "government",
        "cik": None,
        "country": "SLV",
        "website": None,
        "btc_holdings": Decimal("6102"),
    },
]


async def seed_companies():
    """Seed the database with initial company data."""
    print("Seeding companies...")
    
    async with async_session_maker() as session:
        for company_data in SEED_COMPANIES:
            btc_holdings = company_data.pop("btc_holdings")
            
            # Create company
            company = Company(**company_data)
            session.add(company)
            await session.flush()  # Get ID
            
            # Create initial holding
            holding = Holding(
                company_id=company.id,
                timestamp=datetime.now(timezone.utc),
                btc_amount=btc_holdings,
                source="seed_data",
                verified=True,
                notes="Initial seed data",
            )
            session.add(holding)
            
            print(f"  Added: {company.name} ({btc_holdings} BTC)")
        
        await session.commit()
    
    print(f"Seeded {len(SEED_COMPANIES)} companies.")


if __name__ == "__main__":
    asyncio.run(seed_companies())
