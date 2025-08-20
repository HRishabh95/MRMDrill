"""
Pydantic models for Model Cards and Audit Results.
Defines the data structures for MRM Drill simulator.
"""
from datetime import datetime, date
from enum import Enum
from typing import Dict, List, Optional, Union, Any
from pydantic import BaseModel, Field


class ModelType(str, Enum):
    CREDIT_RISK = "credit_risk"
    MARKET_RISK = "market_risk"
    OPERATIONAL_RISK = "operational_risk"
    MACHINE_LEARNING = "machine_learning"
    STATISTICAL = "statistical"


class RiskRating(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AgentRole(str, Enum):
    MRM_VALIDATOR = "mrm_validator"
    MODEL_OWNER = "model_owner"
    AUDITOR = "auditor"


class ModelCard(BaseModel):
    """Model card structure for MRM validation."""
    
    # Basic Information
    model_name: str = Field(..., description="Name of the model")
    model_version: str = Field(..., description="Version of the model")
    model_type: ModelType = Field(..., description="Type of model")
    owner: str = Field(..., description="Model owner name")
    business_unit: str = Field(..., description="Business unit")
    
    # Model Details
    description: str = Field(..., description="Model description")
    intended_use: str = Field(..., description="Intended use case")
    assumptions: List[str] = Field(default_factory=list, description="Key model assumptions")
    limitations: List[str] = Field(default_factory=list, description="Known limitations")
    
    # Technical Information
    methodology: str = Field(..., description="Modeling methodology")
    data_sources: List[str] = Field(..., description="Data sources used")
    features: List[str] = Field(default_factory=list, description="Model features")
    target_variable: Optional[str] = Field(None, description="Target variable")
    
    # Validation & Testing
    validation_approach: Optional[str] = Field(None, description="Validation methodology")
    backtesting_results: Optional[str] = Field(None, description="Backtesting results")
    performance_metrics: Dict[str, Union[float, str]] = Field(default_factory=dict, description="Performance metrics")
    
    # Governance
    development_date: Optional[Union[date, str]] = Field(None, description="Development date")
    last_validation_date: Optional[Union[date, str]] = Field(None, description="Last validation date")
    next_review_date: Optional[Union[date, str]] = Field(None, description="Next review date")
    regulatory_requirements: List[str] = Field(default_factory=list, description="Applicable regulations")
    
    # Risk Assessment
    inherent_risk: Optional[RiskRating] = Field(None, description="Inherent risk rating")
    residual_risk: Optional[RiskRating] = Field(None, description="Residual risk rating")
    
    # Documentation
    documentation_links: List[str] = Field(default_factory=list, description="Documentation references")
    contact_info: Optional[str] = Field(None, description="Contact information")
    
    # Custom fields for additional metadata
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")


class Finding(BaseModel):
    """Individual audit finding."""
    
    id: str = Field(..., description="Unique finding ID")
    category: str = Field(..., description="Finding category (e.g., 'governance', 'validation')")
    severity: RiskRating = Field(..., description="Severity level")
    title: str = Field(..., description="Finding title")
    description: str = Field(..., description="Detailed description")
    evidence: Optional[str] = Field(None, description="Supporting evidence")
    recommendation: Optional[str] = Field(None, description="Recommended remediation")
    regulatory_reference: Optional[str] = Field(None, description="Regulatory citation")


class AgentMessage(BaseModel):
    """Message from an agent during simulation."""
    
    timestamp: datetime = Field(default_factory=datetime.now)
    role: AgentRole = Field(..., description="Agent role")
    content: str = Field(..., description="Message content")
    message_type: str = Field(default="text", description="Type of message")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")


class SimulationResult(BaseModel):
    """Complete simulation result."""
    
    card_id: str = Field(..., description="Model card ID")
    simulation_id: str = Field(..., description="Simulation ID")
    start_time: datetime = Field(default_factory=datetime.now)
    end_time: Optional[datetime] = Field(None)
    status: str = Field(default="running", description="Simulation status")
    
    # Agent interactions
    transcript: List[AgentMessage] = Field(default_factory=list, description="Complete transcript")
    findings: List[Finding] = Field(default_factory=list, description="All findings raised")
    
    # Final assessment
    overall_score: Optional[float] = Field(None, description="Overall audit score (0-5)")
    risk_rating: Optional[RiskRating] = Field(None, description="Final risk rating")
    
    # Reports
    markdown_report: Optional[str] = Field(None, description="Generated markdown report")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class AuditScore(BaseModel):
    """Audit scoring rubric."""
    
    category: str = Field(..., description="Scoring category")
    score: float = Field(..., ge=0, le=5, description="Score from 0-5")
    weight: float = Field(..., ge=0, le=1, description="Category weight")
    justification: str = Field(..., description="Scoring justification")


class AuditReport(BaseModel):
    """Final audit report structure."""
    
    card_id: str = Field(..., description="Model card ID")
    model_name: str = Field(..., description="Model name")
    audit_date: datetime = Field(default_factory=datetime.now)
    auditor: str = Field(default="MRM Drill Auditor", description="Auditor name")
    
    # Executive Summary
    executive_summary: str = Field(..., description="Executive summary")
    overall_score: float = Field(..., ge=0, le=5, description="Overall score")
    risk_rating: RiskRating = Field(..., description="Risk rating")
    
    # Detailed Scoring
    scores: List[AuditScore] = Field(..., description="Detailed scores by category")
    
    # Findings and Recommendations
    findings: List[Finding] = Field(..., description="Audit findings")
    key_recommendations: List[str] = Field(..., description="Key recommendations")
    
    # Remediation Plan
    remediation_plan: str = Field(..., description="Detailed remediation plan")
    timeline: Optional[str] = Field(None, description="Remediation timeline")
    
    # Regulatory Context
    regulatory_context: Optional[str] = Field(None, description="Regulatory context")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
