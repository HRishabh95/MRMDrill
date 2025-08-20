"""
Unit tests for Pydantic models.
"""
import pytest
from datetime import datetime
from pydantic import ValidationError

from app.models.model_card import (
    ModelCard, ModelType, RiskRating, AgentMessage, AgentRole,
    SimulationResult, Finding, AuditScore, AuditReport
)


class TestModelCard:
    """Tests for ModelCard model."""
    
    def test_valid_model_card(self):
        """Test creating a valid model card."""
        data = {
            "model_name": "Test Model",
            "model_version": "1.0",
            "model_type": ModelType.CREDIT_RISK,
            "owner": "John Doe",
            "business_unit": "Risk Management",
            "description": "Test model description",
            "intended_use": "Credit risk assessment",
            "methodology": "Logistic regression",
            "data_sources": ["Internal data", "External bureau"]
        }
        
        card = ModelCard(**data)
        assert card.model_name == "Test Model"
        assert card.model_type == ModelType.CREDIT_RISK
        assert len(card.data_sources) == 2
    
    def test_missing_required_fields(self):
        """Test validation error for missing required fields."""
        data = {
            "model_name": "Test Model"
            # Missing other required fields
        }
        
        with pytest.raises(ValidationError) as exc_info:
            ModelCard(**data)
        
        errors = exc_info.value.errors()
        required_fields = [error["loc"][0] for error in errors]
        assert "model_version" in required_fields
        assert "model_type" in required_fields
    
    def test_optional_fields(self):
        """Test model card with optional fields."""
        data = {
            "model_name": "Test Model",
            "model_version": "1.0",
            "model_type": ModelType.MACHINE_LEARNING,
            "owner": "Jane Smith",
            "business_unit": "Analytics",
            "description": "ML model",
            "intended_use": "Prediction",
            "methodology": "Random Forest",
            "data_sources": ["Data source 1"],
            "assumptions": ["Assumption 1", "Assumption 2"],
            "limitations": ["Limitation 1"],
            "inherent_risk": RiskRating.MEDIUM,
            "residual_risk": RiskRating.LOW
        }
        
        card = ModelCard(**data)
        assert len(card.assumptions) == 2
        assert len(card.limitations) == 1
        assert card.inherent_risk == RiskRating.MEDIUM


class TestAgentMessage:
    """Tests for AgentMessage model."""
    
    def test_valid_message(self):
        """Test creating a valid agent message."""
        message = AgentMessage(
            role=AgentRole.MRM_VALIDATOR,
            content="This is a test message",
            message_type="finding"
        )
        
        assert message.role == AgentRole.MRM_VALIDATOR
        assert message.content == "This is a test message"
        assert message.message_type == "finding"
        assert isinstance(message.timestamp, datetime)
    
    def test_default_values(self):
        """Test default values in agent message."""
        message = AgentMessage(
            role=AgentRole.AUDITOR,
            content="Test content"
        )
        
        assert message.message_type == "text"
        assert message.metadata == {}


class TestSimulationResult:
    """Tests for SimulationResult model."""
    
    def test_valid_simulation_result(self):
        """Test creating a valid simulation result."""
        result = SimulationResult(
            card_id="test-card-123",
            simulation_id="sim-456",
            status="completed",
            overall_score=3.5,
            risk_rating=RiskRating.MEDIUM
        )
        
        assert result.card_id == "test-card-123"
        assert result.simulation_id == "sim-456"
        assert result.status == "completed"
        assert result.overall_score == 3.5
        assert result.risk_rating == RiskRating.MEDIUM
        assert isinstance(result.start_time, datetime)
    
    def test_empty_transcript(self):
        """Test simulation result with empty transcript."""
        result = SimulationResult(
            card_id="test-card",
            simulation_id="test-sim"
        )
        
        assert result.transcript == []
        assert result.findings == []


class TestAuditScore:
    """Tests for AuditScore model."""
    
    def test_valid_score(self):
        """Test creating a valid audit score."""
        score = AuditScore(
            category="Documentation",
            score=4.0,
            weight=0.3,
            justification="Well documented with minor gaps"
        )
        
        assert score.category == "Documentation"
        assert score.score == 4.0
        assert score.weight == 0.3
    
    def test_score_validation(self):
        """Test score validation constraints."""
        # Score out of range
        with pytest.raises(ValidationError):
            AuditScore(
                category="Test",
                score=6.0,  # > 5
                weight=0.5,
                justification="Test"
            )
        
        # Weight out of range
        with pytest.raises(ValidationError):
            AuditScore(
                category="Test",
                score=3.0,
                weight=1.5,  # > 1
                justification="Test"
            )


class TestFinding:
    """Tests for Finding model."""
    
    def test_valid_finding(self):
        """Test creating a valid finding."""
        finding = Finding(
            id="finding-1",
            category="validation",
            severity=RiskRating.HIGH,
            title="Missing OOS validation",
            description="The model lacks out-of-sample validation results",
            evidence="No OOS testing documentation found",
            recommendation="Conduct comprehensive OOS validation",
            regulatory_reference="SR 11-7 Section 3.2"
        )
        
        assert finding.id == "finding-1"
        assert finding.severity == RiskRating.HIGH
        assert finding.category == "validation"
        assert finding.regulatory_reference == "SR 11-7 Section 3.2"


class TestAuditReport:
    """Tests for AuditReport model."""
    
    def test_valid_audit_report(self):
        """Test creating a valid audit report."""
        scores = [
            AuditScore(
                category="Documentation",
                score=3.0,
                weight=0.3,
                justification="Adequate documentation"
            )
        ]
        
        findings = [
            Finding(
                id="f1",
                category="governance",
                severity=RiskRating.MEDIUM,
                title="Test finding",
                description="Test description"
            )
        ]
        
        report = AuditReport(
            card_id="card-123",
            model_name="Test Model",
            executive_summary="Test summary",
            overall_score=3.2,
            risk_rating=RiskRating.MEDIUM,
            scores=scores,
            findings=findings,
            key_recommendations=["Recommendation 1"],
            remediation_plan="Test remediation plan"
        )
        
        assert report.card_id == "card-123"
        assert report.overall_score == 3.2
        assert len(report.scores) == 1
        assert len(report.findings) == 1
        assert isinstance(report.audit_date, datetime)
