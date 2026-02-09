"""Data collection tasks."""
import structlog
from celery import shared_task
from datetime import datetime

from dat_companies.etl.sources.coingecko import CoinGeckoClient
from dat_companies.etl.sources.sec_edgar import SECEdgarClient

logger = structlog.get_logger()


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def fetch_btc_price(self):
    """Fetch current BTC price from CoinGecko."""
    try:
        logger.info("Fetching BTC price")
        
        client = CoinGeckoClient()
        price_data = client.get_current_price()
        
        # Save to database
        from dat_companies.db.session import async_session_maker
        from dat_companies.models import BTCPrice
        import asyncio
        
        async def save_price():
            async with async_session_maker() as session:
                btc_price = BTCPrice(
                    timestamp=datetime.utcnow(),
                    price_usd=price_data["price_usd"],
                    market_cap=price_data.get("market_cap"),
                    volume_24h=price_data.get("volume_24h"),
                )
                session.add(btc_price)
                await session.commit()
        
        asyncio.run(save_price())
        
        logger.info("BTC price saved", price=price_data["price_usd"])
        return {"status": "success", "price": float(price_data["price_usd"])}
        
    except Exception as e:
        logger.error("Failed to fetch BTC price", error=str(e))
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def check_sec_filings(self):
    """Check for new SEC filings for tracked companies."""
    try:
        logger.info("Checking SEC filings")
        
        from dat_companies.db.session import async_session_maker
        from dat_companies.models import Company
        from sqlalchemy import select
        import asyncio
        
        async def get_companies():
            async with async_session_maker() as session:
                stmt = select(Company).where(Company.cik.isnot(None))
                result = await session.execute(stmt)
                return list(result.scalars().all())
        
        companies = asyncio.run(get_companies())
        
        client = SECEdgarClient()
        new_filings = 0
        
        for company in companies:
            if company.cik:
                filings = client.get_recent_filings(company.cik)
                # Queue parsing for new filings
                for filing in filings:
                    fetch_sec_filing.delay(company.id, filing["accession_number"])
                    new_filings += 1
        
        logger.info("SEC check complete", new_filings=new_filings)
        return {"status": "success", "new_filings": new_filings}
        
    except Exception as e:
        logger.error("Failed to check SEC filings", error=str(e))
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def fetch_sec_filing(self, company_id: int, accession_number: str):
    """Fetch and parse a specific SEC filing."""
    try:
        logger.info("Fetching SEC filing", company_id=company_id, accession=accession_number)
        
        from dat_companies.db.session import async_session_maker
        from dat_companies.models import Company, Filing
        from sqlalchemy import select
        import asyncio
        
        async def get_company():
            async with async_session_maker() as session:
                stmt = select(Company).where(Company.id == company_id)
                result = await session.execute(stmt)
                return result.scalar_one_or_none()
        
        company = asyncio.run(get_company())
        
        if not company or not company.cik:
            logger.warning("Company not found or no CIK", company_id=company_id)
            return {"status": "skipped"}
        
        client = SECEdgarClient()
        filing_content = client.get_filing_content(company.cik, accession_number)
        
        # Queue parsing
        from dat_companies.etl.tasks.parsers import parse_sec_filing
        parse_sec_filing.delay(company_id, accession_number, filing_content)
        
        return {"status": "success", "accession": accession_number}
        
    except Exception as e:
        logger.error("Failed to fetch SEC filing", error=str(e))
        raise self.retry(exc=e)


@shared_task(bind=True)
def refresh_company(self, company_id: int):
    """Refresh all data for a specific company."""
    logger.info("Refreshing company data", company_id=company_id)
    
    # Queue sub-tasks
    check_sec_filings.delay()
    
    return {"status": "success", "company_id": company_id}


@shared_task(bind=True)
def refresh_all_holdings(self):
    """Refresh holdings data for all companies."""
    logger.info("Refreshing all holdings")
    
    from dat_companies.etl.sources.bitcoin_treasuries import BitcoinTreasuriesClient
    from dat_companies.db.session import async_session_maker
    from dat_companies.models import Company, Holding
    from sqlalchemy import select
    from datetime import datetime
    from decimal import Decimal
    import asyncio
    
    try:
        client = BitcoinTreasuriesClient()
        treasuries_data = client.get_all_entities()
        
        async def update_holdings():
            async with async_session_maker() as session:
                for entity in treasuries_data:
                    # Find or create company
                    stmt = select(Company).where(Company.name == entity["name"])
                    result = await session.execute(stmt)
                    company = result.scalar_one_or_none()
                    
                    if company:
                        # Add new holding
                        holding = Holding(
                            company_id=company.id,
                            timestamp=datetime.utcnow(),
                            btc_amount=Decimal(str(entity["btc_amount"])),
                            source="bitcoin_treasuries",
                            verified=False,
                        )
                        session.add(holding)
                
                await session.commit()
        
        asyncio.run(update_holdings())
        
        return {"status": "success", "entities": len(treasuries_data)}
        
    except Exception as e:
        logger.error("Failed to refresh holdings", error=str(e))
        return {"status": "error", "error": str(e)}


@shared_task(bind=True)
def run_full_pipeline(self):
    """Run the full ETL pipeline."""
    logger.info("Running full ETL pipeline")
    
    # Run in sequence
    fetch_btc_price.delay()
    check_sec_filings.delay()
    refresh_all_holdings.delay()
    
    return {"status": "success"}
