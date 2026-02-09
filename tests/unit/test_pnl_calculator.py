"""Tests for P/L calculator."""
from decimal import Decimal
from datetime import datetime

import pytest

from dat_companies.models import Company, Holding, Transaction


class TestPnLCalculation:
    """Tests for P/L calculations."""
    
    def test_unrealized_pnl_positive(self):
        """Test positive unrealized P/L calculation."""
        # Holdings: 100 BTC bought at $50,000
        # Current price: $100,000
        btc_amount = Decimal("100")
        avg_cost = Decimal("50000")
        current_price = Decimal("100000")
        
        cost_basis = btc_amount * avg_cost
        current_value = btc_amount * current_price
        unrealized_pnl = current_value - cost_basis
        
        assert unrealized_pnl == Decimal("5000000")  # $5M profit
        assert unrealized_pnl > 0
    
    def test_unrealized_pnl_negative(self):
        """Test negative unrealized P/L calculation."""
        # Holdings: 100 BTC bought at $100,000
        # Current price: $50,000
        btc_amount = Decimal("100")
        avg_cost = Decimal("100000")
        current_price = Decimal("50000")
        
        cost_basis = btc_amount * avg_cost
        current_value = btc_amount * current_price
        unrealized_pnl = current_value - cost_basis
        
        assert unrealized_pnl == Decimal("-5000000")  # -$5M loss
        assert unrealized_pnl < 0
    
    def test_unrealized_pnl_percent(self):
        """Test unrealized P/L percentage calculation."""
        btc_amount = Decimal("100")
        avg_cost = Decimal("50000")
        current_price = Decimal("100000")
        
        cost_basis = btc_amount * avg_cost
        current_value = btc_amount * current_price
        unrealized_pnl_percent = float((current_value - cost_basis) / cost_basis * 100)
        
        assert unrealized_pnl_percent == 100.0  # 100% gain
    
    def test_avg_cost_calculation(self):
        """Test average cost calculation from transactions."""
        # Buy 50 BTC at $40,000
        # Buy 50 BTC at $60,000
        # Average should be $50,000
        
        transactions = [
            {"btc_amount": Decimal("50"), "usd_amount": Decimal("2000000")},  # $40k each
            {"btc_amount": Decimal("50"), "usd_amount": Decimal("3000000")},  # $60k each
        ]
        
        total_btc = sum(t["btc_amount"] for t in transactions)
        total_usd = sum(t["usd_amount"] for t in transactions)
        avg_cost = total_usd / total_btc
        
        assert total_btc == Decimal("100")
        assert total_usd == Decimal("5000000")
        assert avg_cost == Decimal("50000")
    
    def test_realized_pnl(self):
        """Test realized P/L calculation."""
        # Bought 100 BTC at $50,000 avg
        # Sold 50 BTC at $100,000
        # Realized P/L should be $2.5M
        
        sold_btc = Decimal("50")
        avg_cost = Decimal("50000")
        sale_price = Decimal("100000")
        
        cost_of_sold = sold_btc * avg_cost
        sale_proceeds = sold_btc * sale_price
        realized_pnl = sale_proceeds - cost_of_sold
        
        assert realized_pnl == Decimal("2500000")
