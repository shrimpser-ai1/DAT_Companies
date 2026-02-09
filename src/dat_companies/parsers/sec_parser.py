"""SEC filing parser for extracting BTC-related data."""
import re
from decimal import Decimal
from typing import Any

import structlog

logger = structlog.get_logger()


class SECFilingParser:
    """Parse SEC EDGAR filings for BTC-related data."""
    
    BTC_KEYWORDS = [
        r"\bbitcoin\b",
        r"\bbtc\b",
        r"\bdigital\s+asset[s]?\b",
        r"\bcryptocurrenc(?:y|ies)\b",
        r"\bcrypto\s+asset[s]?\b",
        r"\bvirtual\s+currenc(?:y|ies)\b",
    ]
    
    # Regex patterns for extracting BTC amounts
    BTC_AMOUNT_PATTERNS = [
        # "approximately 478,740 bitcoins"
        r"(?:approximately|about|around|roughly)?\s*([\d,]+(?:\.\d+)?)\s*(?:btc|bitcoin[s]?)",
        # "478,740 BTC"
        r"([\d,]+(?:\.\d+)?)\s*(?:btc|bitcoin[s]?)",
        # "acquired 7,390 bitcoins"
        r"(?:acquired|purchased|bought|sold|hold[s]?|holding[s]?)\s*([\d,]+(?:\.\d+)?)\s*(?:btc|bitcoin[s]?)",
    ]
    
    # USD amount patterns
    USD_AMOUNT_PATTERNS = [
        r"\$\s*([\d,]+(?:\.\d+)?)\s*(?:million|M)",
        r"\$\s*([\d,]+(?:\.\d+)?)\s*(?:billion|B)",
        r"\$\s*([\d,]+(?:\.\d+)?)",
    ]
    
    def __init__(self) -> None:
        """Initialize parser."""
        self._btc_pattern = re.compile(
            "|".join(self.BTC_KEYWORDS),
            re.IGNORECASE,
        )
    
    def contains_btc_keywords(self, content: str) -> bool:
        """Check if content contains BTC-related keywords."""
        return bool(self._btc_pattern.search(content))
    
    def extract_btc_amounts(self, text: str) -> list[dict]:
        """Extract BTC amounts from text."""
        amounts = []
        
        for pattern in self.BTC_AMOUNT_PATTERNS:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                try:
                    amount_str = match.group(1).replace(",", "")
                    amount = Decimal(amount_str)
                    
                    # Sanity check - BTC amounts should be reasonable
                    if 0 < amount < 10_000_000:
                        amounts.append({
                            "btc_amount": amount,
                            "context": text[max(0, match.start() - 50):match.end() + 50],
                        })
                except (ValueError, IndexError):
                    continue
        
        return amounts
    
    def extract_usd_amounts(self, text: str) -> list[dict]:
        """Extract USD amounts from text."""
        amounts = []
        
        for pattern in self.USD_AMOUNT_PATTERNS:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                try:
                    amount_str = match.group(1).replace(",", "")
                    amount = Decimal(amount_str)
                    
                    # Check for million/billion multiplier
                    if "million" in match.group(0).lower() or "M" in match.group(0):
                        amount *= Decimal("1000000")
                    elif "billion" in match.group(0).lower() or "B" in match.group(0):
                        amount *= Decimal("1000000000")
                    
                    amounts.append({
                        "usd_amount": amount,
                        "context": text[max(0, match.start() - 50):match.end() + 50],
                    })
                except (ValueError, IndexError):
                    continue
        
        return amounts
    
    def parse_8k(self, content: str) -> dict[str, Any]:
        """Parse 8-K filing for BTC transactions."""
        logger.info("Parsing 8-K filing")
        
        result = {
            "filing_type": "8-K",
            "btc_mentioned": self.contains_btc_keywords(content),
            "btc_amounts": [],
            "usd_amounts": [],
            "transactions": [],
        }
        
        if not result["btc_mentioned"]:
            return result
        
        # Extract amounts
        result["btc_amounts"] = self.extract_btc_amounts(content)
        result["usd_amounts"] = self.extract_usd_amounts(content)
        
        # Try to identify transaction type from context
        for btc_data in result["btc_amounts"]:
            context = btc_data.get("context", "").lower()
            
            tx_type = "holding"  # default
            if any(word in context for word in ["purchased", "acquired", "bought", "purchase"]):
                tx_type = "buy"
            elif any(word in context for word in ["sold", "sale", "disposed"]):
                tx_type = "sell"
            
            btc_data["type"] = tx_type
        
        return result
    
    def parse_10k(self, content: str) -> dict[str, Any]:
        """Parse 10-K annual report for BTC holdings."""
        logger.info("Parsing 10-K filing")
        
        result = {
            "filing_type": "10-K",
            "btc_mentioned": self.contains_btc_keywords(content),
            "btc_amounts": [],
            "holdings": [],
        }
        
        if not result["btc_mentioned"]:
            return result
        
        # Extract holdings from Notes to Financial Statements
        result["btc_amounts"] = self.extract_btc_amounts(content)
        
        for btc_data in result["btc_amounts"]:
            btc_data["type"] = "holding"
            result["holdings"].append(btc_data)
        
        return result
    
    def parse_10q(self, content: str) -> dict[str, Any]:
        """Parse 10-Q quarterly report for BTC holdings."""
        logger.info("Parsing 10-Q filing")
        
        # Similar to 10-K but for quarterly
        result = self.parse_10k(content)
        result["filing_type"] = "10-Q"
        
        return result
    
    def extract_btc_data(self, content: str) -> dict[str, Any]:
        """Generic extraction of BTC data from any filing."""
        return {
            "filing_type": "unknown",
            "btc_mentioned": self.contains_btc_keywords(content),
            "btc_amounts": self.extract_btc_amounts(content),
            "usd_amounts": self.extract_usd_amounts(content),
        }
