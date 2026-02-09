"""SEC filing parsing tasks."""
import re
import structlog
from celery import shared_task
from decimal import Decimal

logger = structlog.get_logger()


@shared_task(bind=True, max_retries=3)
def parse_sec_filing(self, company_id: int, accession_number: str, content: str):
    """Parse SEC filing and extract BTC-related data."""
    try:
        logger.info("Parsing SEC filing", company_id=company_id, accession=accession_number)
        
        from dat_companies.parsers.sec_parser import SECFilingParser
        
        parser = SECFilingParser()
        
        # Determine filing type from accession number or content
        if "8-K" in content or "CURRENT REPORT" in content:
            parsed_data = parser.parse_8k(content)
        elif "10-K" in content or "ANNUAL REPORT" in content:
            parsed_data = parser.parse_10k(content)
        elif "10-Q" in content or "QUARTERLY REPORT" in content:
            parsed_data = parser.parse_10q(content)
        else:
            parsed_data = parser.extract_btc_data(content)
        
        # Check if BTC was mentioned
        btc_mentioned = parser.contains_btc_keywords(content)
        
        # Save filing to database
        from dat_companies.db.session import async_session_maker
        from dat_companies.models import Filing
        from sqlalchemy import select
        from datetime import date
        import asyncio
        
        async def save_filing():
            async with async_session_maker() as session:
                # Check if filing already exists
                stmt = select(Filing).where(Filing.accession_number == accession_number)
                result = await session.execute(stmt)
                existing = result.scalar_one_or_none()
                
                if existing:
                    existing.parsed_data = parsed_data
                    existing.btc_mentioned = btc_mentioned
                    existing.processing_status = "completed"
                else:
                    filing = Filing(
                        company_id=company_id,
                        filing_type=parsed_data.get("filing_type", "unknown"),
                        filing_date=date.today(),
                        accession_number=accession_number,
                        parsed_data=parsed_data,
                        btc_mentioned=btc_mentioned,
                        processing_status="completed",
                    )
                    session.add(filing)
                
                await session.commit()
        
        asyncio.run(save_filing())
        
        # If BTC data was found, queue for loading
        if parsed_data.get("btc_amounts"):
            from dat_companies.etl.tasks.loaders import update_holdings
            update_holdings.delay(company_id, parsed_data)
        
        logger.info("Filing parsed", company_id=company_id, btc_mentioned=btc_mentioned)
        return {"status": "success", "btc_mentioned": btc_mentioned}
        
    except Exception as e:
        logger.error("Failed to parse filing", error=str(e))
        raise self.retry(exc=e)


@shared_task
def extract_btc_data(parsed_data: dict) -> dict:
    """Extract BTC holdings/transactions from parsed filing."""
    btc_data = {
        "holdings": [],
        "transactions": [],
    }
    
    # Extract from parsed sections
    if "btc_amounts" in parsed_data:
        for amount in parsed_data["btc_amounts"]:
            if amount.get("type") == "holding":
                btc_data["holdings"].append(amount)
            elif amount.get("type") in ("buy", "sell"):
                btc_data["transactions"].append(amount)
    
    return btc_data
