"""SEC EDGAR API client."""
import time
from typing import Any

import httpx
import structlog

from dat_companies.config import get_settings

logger = structlog.get_logger()
settings = get_settings()


class SECEdgarClient:
    """Client for SEC EDGAR API."""
    
    BASE_URL = "https://data.sec.gov"
    
    def __init__(self) -> None:
        """Initialize client."""
        self.user_agent = settings.sec_user_agent
        self._last_request_time = 0.0
        self._min_interval = 1.0 / settings.sec_rate_limit  # seconds between requests
    
    def _rate_limit(self) -> None:
        """Enforce rate limiting (SEC requires max 10 req/sec)."""
        elapsed = time.time() - self._last_request_time
        if elapsed < self._min_interval:
            time.sleep(self._min_interval - elapsed)
        self._last_request_time = time.time()
    
    def _get_headers(self) -> dict[str, str]:
        """Get request headers with required User-Agent."""
        return {
            "User-Agent": self.user_agent,
            "Accept": "application/json",
        }
    
    def _request(self, endpoint: str) -> dict[str, Any]:
        """Make API request."""
        self._rate_limit()
        
        url = f"{self.BASE_URL}{endpoint}"
        
        with httpx.Client(timeout=30.0) as client:
            response = client.get(url, headers=self._get_headers())
            response.raise_for_status()
            return response.json()
    
    def _request_text(self, url: str) -> str:
        """Make request and return raw text."""
        self._rate_limit()
        
        with httpx.Client(timeout=60.0) as client:
            response = client.get(url, headers=self._get_headers())
            response.raise_for_status()
            return response.text
    
    def get_company_filings(self, cik: str) -> dict[str, Any]:
        """Get company filings list."""
        # Pad CIK to 10 digits
        cik_padded = cik.zfill(10)
        
        logger.info("Fetching company filings", cik=cik_padded)
        
        return self._request(f"/submissions/CIK{cik_padded}.json")
    
    def get_recent_filings(
        self,
        cik: str,
        filing_types: list[str] | None = None,
        limit: int = 10,
    ) -> list[dict]:
        """Get recent filings for a company."""
        if filing_types is None:
            filing_types = ["8-K", "10-K", "10-Q"]
        
        data = self.get_company_filings(cik)
        
        recent = data.get("filings", {}).get("recent", {})
        
        filings = []
        forms = recent.get("form", [])
        dates = recent.get("filingDate", [])
        accessions = recent.get("accessionNumber", [])
        
        for i, form in enumerate(forms):
            if form in filing_types:
                filings.append({
                    "form": form,
                    "filing_date": dates[i] if i < len(dates) else None,
                    "accession_number": accessions[i] if i < len(accessions) else None,
                })
                
                if len(filings) >= limit:
                    break
        
        return filings
    
    def get_filing_content(self, cik: str, accession_number: str) -> str:
        """Get the content of a specific filing."""
        # Pad CIK and format accession number
        cik_padded = cik.zfill(10)
        accession_formatted = accession_number.replace("-", "")
        
        # Get filing index
        index_url = f"{self.BASE_URL}/Archives/edgar/data/{cik_padded}/{accession_formatted}/index.json"
        
        try:
            index = self._request(f"/Archives/edgar/data/{cik_padded}/{accession_formatted}/index.json")
            
            # Find the primary document
            for item in index.get("directory", {}).get("item", []):
                name = item.get("name", "")
                if name.endswith(".htm") or name.endswith(".html"):
                    doc_url = f"{self.BASE_URL}/Archives/edgar/data/{cik_padded}/{accession_formatted}/{name}"
                    return self._request_text(doc_url)
            
            return ""
        except Exception as e:
            logger.error("Failed to get filing content", error=str(e), cik=cik, accession=accession_number)
            return ""
