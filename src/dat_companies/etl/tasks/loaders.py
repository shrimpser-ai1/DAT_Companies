"""Data loading tasks."""
import structlog
from celery import shared_task
from datetime import datetime
from decimal import Decimal

logger = structlog.get_logger()


@shared_task(bind=True)
def update_holdings(self, company_id: int, parsed_data: dict):
    """Update holdings in database from parsed data."""
    try:
        logger.info("Updating holdings", company_id=company_id)
        
        from dat_companies.db.session import async_session_maker
        from dat_companies.models import Holding, Transaction
        import asyncio
        
        async def save_data():
            async with async_session_maker() as session:
                # Add holdings
                for holding_data in parsed_data.get("holdings", []):
                    holding = Holding(
                        company_id=company_id,
                        timestamp=datetime.utcnow(),
                        btc_amount=Decimal(str(holding_data["btc_amount"])),
                        source="sec_filing",
                        source_url=holding_data.get("source_url"),
                        verified=True,
                        notes=holding_data.get("notes"),
                    )
                    session.add(holding)
                
                # Add transactions
                for tx_data in parsed_data.get("transactions", []):
                    tx = Transaction(
                        company_id=company_id,
                        tx_date=tx_data.get("date", datetime.utcnow().date()),
                        tx_type=tx_data.get("type", "buy"),
                        btc_amount=Decimal(str(tx_data["btc_amount"])),
                        usd_amount=Decimal(str(tx_data["usd_amount"])) if tx_data.get("usd_amount") else None,
                        price_per_btc=Decimal(str(tx_data["price_per_btc"])) if tx_data.get("price_per_btc") else None,
                        source="sec_filing",
                        verified=True,
                        notes=tx_data.get("notes"),
                    )
                    session.add(tx)
                
                await session.commit()
        
        asyncio.run(save_data())
        
        logger.info("Holdings updated", company_id=company_id)
        return {"status": "success", "company_id": company_id}
        
    except Exception as e:
        logger.error("Failed to update holdings", error=str(e))
        return {"status": "error", "error": str(e)}


@shared_task
def refresh_materialized_views():
    """Refresh P/L summary and other materialized views."""
    logger.info("Refreshing materialized views")
    
    from dat_companies.db.session import async_session_maker
    import asyncio
    
    async def refresh_views():
        async with async_session_maker() as session:
            # Refresh materialized view if it exists
            try:
                await session.execute("REFRESH MATERIALIZED VIEW CONCURRENTLY company_pnl_summary")
                await session.commit()
            except Exception:
                # View might not exist yet
                pass
    
    try:
        asyncio.run(refresh_views())
        return {"status": "success"}
    except Exception as e:
        logger.error("Failed to refresh views", error=str(e))
        return {"status": "error", "error": str(e)}


@shared_task
def save_btc_prices(prices: list[dict]):
    """Batch save historical BTC prices."""
    logger.info("Saving BTC prices", count=len(prices))
    
    from dat_companies.db.session import async_session_maker
    from dat_companies.models import BTCPrice
    from datetime import datetime
    from decimal import Decimal
    import asyncio
    
    async def save_prices():
        async with async_session_maker() as session:
            for price_data in prices:
                price = BTCPrice(
                    timestamp=datetime.fromisoformat(price_data["timestamp"]),
                    price_usd=Decimal(str(price_data["price_usd"])),
                    market_cap=Decimal(str(price_data["market_cap"])) if price_data.get("market_cap") else None,
                    volume_24h=Decimal(str(price_data["volume_24h"])) if price_data.get("volume_24h") else None,
                )
                session.add(price)
            
            await session.commit()
    
    try:
        asyncio.run(save_prices())
        return {"status": "success", "count": len(prices)}
    except Exception as e:
        logger.error("Failed to save prices", error=str(e))
        return {"status": "error", "error": str(e)}
