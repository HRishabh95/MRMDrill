"""
Integration tests for API endpoints.
"""
import pytest
import json
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock

from app.main import app
from app.models.model_card import ModelCard, ModelType


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


@pytest.fixture
def sample_model_card_data():
    """Sample model card data for testing."""
    return {
        "model_name": "Test Credit Model",
        "model_version": "1.0.0",
        "model_type": "credit_risk",
        "owner": "Test Owner",
        "business_unit": "Test Unit",
        "description": "Test model for unit testing",
        "intended_use": "Testing purposes",
        "methodology": "Test methodology",
        "data_sources": ["Test source 1", "Test source 2"]
    }


class TestHealthEndpoints:
    """Tests for health check endpoints."""
    
    def test_basic_health_check(self, client):
        """Test basic health check endpoint."""
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert "version" in data
    
    def test_detailed_health_check(self, client):
        """Test detailed health check endpoint."""
        response = client.get("/api/v1/health/detailed")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "healthy"
        assert "system" in data
        assert "services" in data
        assert "configuration" in data


class TestIngestEndpoints:
    """Tests for model card ingestion endpoints."""
    
    def test_ingest_model_card_json(self, client, sample_model_card_data):
        """Test ingesting model card via JSON endpoint."""
        response = client.post(
            "/api/v1/ingest/model_card/json",
            json=sample_model_card_data
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert "card_id" in data
        assert data["model_name"] == sample_model_card_data["model_name"]
    
    def test_ingest_invalid_model_card(self, client):
        """Test ingesting invalid model card data."""
        invalid_data = {
            "model_name": "Test Model"
            # Missing required fields
        }
        
        response = client.post(
            "/api/v1/ingest/model_card/json",
            json=invalid_data
        )
        
        assert response.status_code == 422
        data = response.json()
        assert "errors" in data["detail"]
    
    def test_list_model_cards_empty(self, client):
        """Test listing model cards when none exist."""
        response = client.get("/api/v1/ingest/cards")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "success"
        assert data["count"] == 0
        assert data["cards"] == []
    
    def test_get_nonexistent_model_card(self, client):
        """Test getting a model card that doesn't exist."""
        response = client.get("/api/v1/ingest/cards/nonexistent-id")
        assert response.status_code == 404


class TestSimulationEndpoints:
    """Tests for simulation endpoints."""
    
    @patch('app.services.llm_service.llm_service.generate_agent_response')
    def test_sync_simulation(self, mock_llm, client, sample_model_card_data):
        """Test synchronous simulation endpoint."""
        # First, ingest a model card
        response = client.post(
            "/api/v1/ingest/model_card/json",
            json=sample_model_card_data
        )
        card_id = response.json()["card_id"]
        
        # Mock LLM responses
        mock_llm.side_effect = [
            "MRM Validator: Test finding",
            "Model Owner: Test response", 
            "Auditor: Final assessment"
        ]
        
        # Run simulation
        response = client.post(f"/api/v1/simulate/{card_id}?num_rounds=1")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "success"
        assert "simulation_id" in data
        assert data["card_id"] == card_id
    
    def test_simulation_nonexistent_card(self, client):
        """Test simulation with nonexistent card."""
        response = client.post("/api/v1/simulate/nonexistent-card")
        assert response.status_code == 404
    
    def test_get_nonexistent_simulation(self, client):
        """Test getting simulation that doesn't exist."""
        response = client.get("/api/v1/simulate/results/nonexistent-sim")
        assert response.status_code == 404


class TestReportEndpoints:
    """Tests for report generation endpoints."""
    
    def test_report_no_simulation(self, client, sample_model_card_data):
        """Test generating report without simulation."""
        # First, ingest a model card
        response = client.post(
            "/api/v1/ingest/model_card/json",
            json=sample_model_card_data
        )
        card_id = response.json()["card_id"]
        
        # Try to get report without simulation
        response = client.get(f"/api/v1/report/{card_id}")
        assert response.status_code == 404
    
    def test_report_nonexistent_card(self, client):
        """Test generating report for nonexistent card."""
        response = client.get("/api/v1/report/nonexistent-card")
        assert response.status_code == 404
    
    def test_list_reports_empty(self, client):
        """Test listing reports when none exist."""
        response = client.get("/api/v1/reports")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "success"
        assert data["count"] == 0
