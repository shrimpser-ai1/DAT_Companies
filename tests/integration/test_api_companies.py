"""Integration tests for companies API."""
import pytest
from fastapi.testclient import TestClient

from dat_companies.main import app


class TestCompaniesAPI:
    """Tests for /api/v1/companies endpoints."""
    
    @pytest.fixture
    def client(self):
        """Create test client."""
        return TestClient(app)
    
    def test_health_check(self, client):
        """Test health check endpoint."""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
    
    @pytest.mark.skip(reason="Requires database")
    def test_list_companies(self, client):
        """Test listing companies."""
        response = client.get("/api/v1/companies")
        assert response.status_code == 200
        assert isinstance(response.json(), list)
    
    @pytest.mark.skip(reason="Requires database")
    def test_get_company_not_found(self, client):
        """Test getting non-existent company."""
        response = client.get("/api/v1/companies/99999")
        assert response.status_code == 404
    
    @pytest.mark.skip(reason="Requires database")
    def test_get_company_pnl(self, client):
        """Test getting company P/L."""
        response = client.get("/api/v1/companies/1/pnl")
        # Will be 404 without test data
        assert response.status_code in [200, 404]
