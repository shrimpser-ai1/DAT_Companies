"""Tests for SEC filing parser."""
from decimal import Decimal

import pytest

from dat_companies.parsers.sec_parser import SECFilingParser


class TestSECFilingParser:
    """Tests for SECFilingParser."""
    
    @pytest.fixture
    def parser(self):
        """Create parser instance."""
        return SECFilingParser()
    
    def test_contains_btc_keywords_positive(self, parser):
        """Test keyword detection with BTC content."""
        content = "The company acquired 1,000 bitcoins as a treasury reserve asset."
        assert parser.contains_btc_keywords(content) is True
    
    def test_contains_btc_keywords_negative(self, parser):
        """Test keyword detection without BTC content."""
        content = "The company acquired new office equipment."
        assert parser.contains_btc_keywords(content) is False
    
    def test_contains_btc_keywords_variations(self, parser):
        """Test various BTC keyword variations."""
        test_cases = [
            "We hold Bitcoin as a treasury asset",
            "The company purchased BTC",
            "Our digital asset holdings",
            "Cryptocurrency investments",
            "Virtual currency reserves",
        ]
        
        for content in test_cases:
            assert parser.contains_btc_keywords(content) is True, f"Failed for: {content}"
    
    def test_extract_btc_amounts_simple(self, parser):
        """Test extracting simple BTC amounts."""
        content = "The company holds 478,740 bitcoins."
        amounts = parser.extract_btc_amounts(content)
        
        assert len(amounts) >= 1
        assert amounts[0]["btc_amount"] == Decimal("478740")
    
    def test_extract_btc_amounts_with_decimals(self, parser):
        """Test extracting BTC amounts with decimals."""
        content = "We acquired 7,390.5 BTC in Q1 2026."
        amounts = parser.extract_btc_amounts(content)
        
        assert len(amounts) >= 1
        assert amounts[0]["btc_amount"] == Decimal("7390.5")
    
    def test_extract_btc_amounts_multiple(self, parser):
        """Test extracting multiple BTC amounts."""
        content = """
        In Q1 we purchased 5,000 bitcoins.
        In Q2 we acquired an additional 3,500 BTC.
        Total holdings: 8,500 bitcoins.
        """
        amounts = parser.extract_btc_amounts(content)
        
        assert len(amounts) >= 2
    
    def test_extract_usd_amounts_millions(self, parser):
        """Test extracting USD amounts in millions."""
        content = "The company spent approximately $250 million on bitcoin purchases."
        amounts = parser.extract_usd_amounts(content)
        
        assert len(amounts) >= 1
        assert amounts[0]["usd_amount"] == Decimal("250000000")
    
    def test_extract_usd_amounts_billions(self, parser):
        """Test extracting USD amounts in billions."""
        content = "Total digital asset value: $1.5 billion"
        amounts = parser.extract_usd_amounts(content)
        
        assert len(amounts) >= 1
        assert amounts[0]["usd_amount"] == Decimal("1500000000")
    
    def test_parse_8k_with_purchase(self, parser):
        """Test parsing 8-K with BTC purchase."""
        content = """
        CURRENT REPORT PURSUANT TO SECTION 13 OR 15(d)
        Item 8.01 Other Events.
        On February 5, 2026, Strategy announced that it purchased 
        approximately 7,633 bitcoins for approximately $742.4 million.
        """
        
        result = parser.parse_8k(content)
        
        assert result["filing_type"] == "8-K"
        assert result["btc_mentioned"] is True
        assert len(result["btc_amounts"]) >= 1
        assert any(a["type"] == "buy" for a in result["btc_amounts"])
    
    def test_parse_10k_holdings(self, parser):
        """Test parsing 10-K for holdings."""
        content = """
        ANNUAL REPORT PURSUANT TO SECTION 13 OR 15(d)
        Notes to Financial Statements
        Digital Assets
        As of December 31, 2025, the Company held 478,740 bitcoins
        with a fair value of approximately $47.9 billion.
        """
        
        result = parser.parse_10k(content)
        
        assert result["filing_type"] == "10-K"
        assert result["btc_mentioned"] is True
        assert len(result["holdings"]) >= 1
    
    def test_parse_no_btc_content(self, parser):
        """Test parsing filing without BTC content."""
        content = """
        CURRENT REPORT
        The company announced a new product launch.
        Quarterly revenue increased by 15%.
        """
        
        result = parser.parse_8k(content)
        
        assert result["btc_mentioned"] is False
        assert len(result["btc_amounts"]) == 0
