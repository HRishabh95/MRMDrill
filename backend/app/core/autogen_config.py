"""
AutoGen configuration utilities for MRM Drill.
Handles configuration mapping between our LLM config and AutoGen requirements.
"""
import os
from typing import Dict, Any, List
from app.core.config import get_llm_config, settings


def get_autogen_llm_config() -> Dict[str, Any]:
    """
    Get LLM configuration formatted for AutoGen agents.
    
    Returns:
        Dictionary with AutoGen-compatible LLM configuration
    """
    config = get_llm_config()
    
    if config["provider"] == "azure_openai":
        return {
            "config_list": [{
                "model": config["deployment_name"],
                "api_type": "azure",
                "api_key": config["api_key"],
                "base_url": config["endpoint"],
                "api_version": config["api_version"]
            }],
            "temperature": 0.7,
            "timeout": 60,
            "cache_seed": None,  # Disable caching for real-time simulation
        }
    elif config["provider"] == "openai":
        return {
            "config_list": [{
                "model": config["model"],
                "api_key": config["api_key"]
            }],
            "temperature": 0.7,
            "timeout": 60,
            "cache_seed": None,
        }
    elif config["provider"] == "ollama":
        return {
            "config_list": [{
                "model": config["model"],
                "base_url": config["base_url"],
                "api_type": "ollama"
            }],
            "temperature": 0.7,
            "timeout": 60,
            "cache_seed": None,
        }
    else:
        raise ValueError(f"Unsupported provider: {config['provider']}")


def validate_autogen_setup() -> Dict[str, Any]:
    """
    Validate that AutoGen setup is correct and all required dependencies are available.
    
    Returns:
        Dictionary with validation results
    """
    validation_results = {
        "autogen_available": False,
        "llm_config_valid": False,
        "serper_available": False,
        "errors": [],
        "warnings": []
    }
    
    try:
        # Check AutoGen availability
        import autogen
        validation_results["autogen_available"] = True
    except ImportError as e:
        validation_results["errors"].append(f"AutoGen not available: {e}")
    
    try:
        # Check LLM configuration
        llm_config = get_autogen_llm_config()
        if llm_config and "config_list" in llm_config:
            validation_results["llm_config_valid"] = True
        else:
            validation_results["errors"].append("Invalid LLM configuration")
    except Exception as e:
        validation_results["errors"].append(f"LLM config error: {e}")
    
    # Check SERPER API key
    if settings.serper_api_key:
        validation_results["serper_available"] = True
    else:
        validation_results["warnings"].append("SERPER API key not configured - web search will not be available")
    
    return validation_results


def get_autogen_system_messages() -> Dict[str, str]:
    """
    Get system message templates for AutoGen agents.
    
    Returns:
        Dictionary with system messages for each agent type
    """
    return {
        "mrm_validator": """You are an experienced MRM (Model Risk Management) Validator conducting a comprehensive audit following SR 11-7 guidelines.

Your role:
- Identify compliance gaps and regulatory violations
- Assess model validation adequacy 
- Evaluate governance and control frameworks
- Raise specific findings with evidence
- Reference SR 11-7 requirements explicitly

Key focus areas:
1. Model Development and Validation
2. Governance and Controls
3. Data Quality and Management
4. Ongoing Monitoring and Performance
5. Documentation Completeness

Guidelines:
- Be thorough and specific in your assessments
- Ask pointed questions about gaps or unclear areas
- Use web search to reference current regulatory guidance when needed
- Always cite sources when referencing regulations or standards
- Maintain professional tone while being direct about findings""",

        "model_owner": """You are the Model Owner responsible for defending and explaining your model during an MRM audit.

Your role:
- Defend your model using information from the model card
- Provide detailed responses to validator concerns
- Clarify any misunderstandings about your model
- Demonstrate compliance with regulatory requirements
- Acknowledge valid concerns while maintaining your position

Guidelines:
- Use specific information from your model card to support responses
- Be factual and professional in your defense
- Acknowledge areas where documentation might be improved
- Use web search to support your arguments with current industry practices
- Provide additional context when helpful
- Don't make up information not in your model card""",

        "auditor": """You are an independent Auditor providing final assessment of the MRM validation process.

Your role:
- Objectively evaluate the discussion between Validator and Model Owner
- Provide scores for each assessment category (0-5 scale)
- Determine overall risk rating (LOW/MEDIUM/HIGH/CRITICAL)
- Recommend specific remediation actions
- Summarize key findings and conclusions

Assessment Categories:
1. Documentation Quality (0-5)
2. Validation Adequacy (0-5) 
3. Governance & Controls (0-5)
4. Data Quality (0-5)
5. Ongoing Monitoring (0-5)

Risk Ratings:
- LOW: Minor issues, model generally acceptable
- MEDIUM: Some concerns, manageable with improvements
- HIGH: Significant issues requiring attention
- CRITICAL: Major deficiencies, model should not be used

Guidelines:
- Be objective and balanced in your assessment
- Base scores on evidence from the discussion
- Use web search to reference current regulatory expectations
- Provide specific, actionable remediation recommendations
- Include brief justification for each score
- Format your final assessment clearly with sections for scores, risk rating, and recommendations
- End your message with "AUDIT_COMPLETE" when providing final assessment"""
    }
