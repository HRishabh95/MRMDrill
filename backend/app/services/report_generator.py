"""
Report generator service for creating markdown audit reports.
Uses Jinja2 templates to generate professional audit reports.
"""
from datetime import datetime
from typing import Dict, Any, Optional
from jinja2 import Template, Environment, BaseLoader
import logging

from app.models.model_card import SimulationResult, AuditReport, ModelCard

logger = logging.getLogger(__name__)


class StringTemplateLoader(BaseLoader):
    """Custom Jinja2 loader for string templates."""
    
    def __init__(self, templates: Dict[str, str]):
        self.templates = templates
    
    def get_source(self, environment, template):
        if template not in self.templates:
            raise FileNotFoundError(f"Template {template} not found")
        source = self.templates[template]
        return source, None, lambda: True


class ReportGenerator:
    """Generates markdown audit reports from simulation results."""
    
    def __init__(self):
        self.templates = {
            "audit_report": self._get_audit_report_template(),
            "executive_summary": self._get_executive_summary_template(),
            "findings_section": self._get_findings_section_template()
        }
        
        # Initialize Jinja2 environment
        loader = StringTemplateLoader(self.templates)
        self.jinja_env = Environment(loader=loader, autoescape=False)
        
        # Add custom filters
        self.jinja_env.filters['datetime_format'] = self._datetime_format
        self.jinja_env.filters['risk_color'] = self._risk_color
        self.jinja_env.filters['score_badge'] = self._score_badge
    
    def generate_report(
        self, 
        model_card: ModelCard,
        simulation_result: SimulationResult
    ) -> str:
        """
        Generate a comprehensive markdown audit report.
        
        Args:
            model_card: The original model card
            simulation_result: The completed simulation result
            
        Returns:
            str: Formatted markdown report
        """
        try:
            # Prepare template data
            template_data = self._prepare_template_data(model_card, simulation_result)
            
            # Render the main report template
            template = self.jinja_env.get_template("audit_report")
            report = template.render(**template_data)
            
            # Store the generated report in simulation result
            simulation_result.markdown_report = report
            
            return report
            
        except Exception as e:
            logger.error(f"Error generating report: {e}")
            return self._generate_error_report(str(e))
    
    def _prepare_template_data(
        self, 
        model_card: ModelCard, 
        simulation_result: SimulationResult
    ) -> Dict[str, Any]:
        """Prepare data for template rendering."""
        
        # Extract key conversation points
        validator_concerns = []
        owner_responses = []
        auditor_assessment = ""
        
        for msg in simulation_result.transcript:
            if msg.role.value == "mrm_validator":
                validator_concerns.append(msg.content)
            elif msg.role.value == "model_owner":
                owner_responses.append(msg.content)
            elif msg.role.value == "auditor":
                auditor_assessment = msg.content
        
        # Calculate scores (parse from auditor assessment or use defaults)
        scores = self._extract_scores_from_assessment(auditor_assessment)
        
        # Generate remediation recommendations
        recommendations = self._extract_recommendations(auditor_assessment)
        
        return {
            # Header information
            "model_name": model_card.model_name,
            "model_version": model_card.model_version,
            "model_type": model_card.model_type.value,
            "owner": model_card.owner,
            "business_unit": model_card.business_unit,
            "audit_date": datetime.now(),
            "card_id": simulation_result.card_id,
            
            # Scores and ratings
            "overall_score": simulation_result.overall_score or 2.5,
            "risk_rating": simulation_result.risk_rating.value if simulation_result.risk_rating else "MEDIUM",
            "scores": scores,
            
            # Content sections
            "executive_summary": self._generate_executive_summary(model_card, simulation_result),
            "validator_concerns": validator_concerns,
            "owner_responses": owner_responses,
            "auditor_assessment": auditor_assessment,
            "recommendations": recommendations,
            
            # Model details
            "model_description": model_card.description,
            "intended_use": model_card.intended_use,
            "methodology": model_card.methodology,
            "data_sources": model_card.data_sources,
            "assumptions": model_card.assumptions,
            "limitations": model_card.limitations,
            
            # Governance info
            "development_date": model_card.development_date,
            "last_validation_date": model_card.last_validation_date,
            "next_review_date": model_card.next_review_date,
            "regulatory_requirements": model_card.regulatory_requirements,
            
            # Simulation metadata
            "simulation_duration": self._calculate_duration(simulation_result),
            "num_interactions": len(simulation_result.transcript),
        }
    
    def _extract_scores_from_assessment(self, assessment: str) -> Dict[str, float]:
        """Extract individual scores from auditor assessment."""
        scores = {
            "documentation": 3.0,
            "validation": 3.0,
            "governance": 3.0,
            "data_quality": 3.0,
            "monitoring": 3.0
        }
        
        # Simple parsing - in production, use more robust NLP
        lines = assessment.lower().split('\n')
        for line in lines:
            if 'documentation' in line and any(str(i) in line for i in range(6)):
                for i in range(6):
                    if f'{i}/5' in line or f'{i}.0' in line:
                        scores["documentation"] = float(i)
                        break
            elif 'validation' in line and any(str(i) in line for i in range(6)):
                for i in range(6):
                    if f'{i}/5' in line or f'{i}.0' in line:
                        scores["validation"] = float(i)
                        break
            elif 'governance' in line and any(str(i) in line for i in range(6)):
                for i in range(6):
                    if f'{i}/5' in line or f'{i}.0' in line:
                        scores["governance"] = float(i)
                        break
            elif 'data' in line and any(str(i) in line for i in range(6)):
                for i in range(6):
                    if f'{i}/5' in line or f'{i}.0' in line:
                        scores["data_quality"] = float(i)
                        break
            elif 'monitoring' in line and any(str(i) in line for i in range(6)):
                for i in range(6):
                    if f'{i}/5' in line or f'{i}.0' in line:
                        scores["monitoring"] = float(i)
                        break
        
        return scores
    
    def _extract_recommendations(self, assessment: str) -> list:
        """Extract recommendations from auditor assessment."""
        recommendations = []
        
        # Look for numbered recommendations or bullet points
        lines = assessment.split('\n')
        in_recommendations = False
        
        for line in lines:
            line = line.strip()
            if 'recommendation' in line.lower() or 'remediation' in line.lower():
                in_recommendations = True
                continue
            
            if in_recommendations and line:
                if line.startswith(('1.', '2.', '3.', '-', '•', '*')):
                    recommendations.append(line)
                elif len(recommendations) >= 3:  # Stop after capturing key recommendations
                    break
        
        # Fallback recommendations if none found
        if not recommendations:
            recommendations = [
                "1. Enhance documentation completeness and accessibility",
                "2. Strengthen validation methodology and testing",
                "3. Improve ongoing monitoring and governance processes"
            ]
        
        return recommendations[:5]  # Limit to top 5
    
    def _generate_executive_summary(
        self, 
        model_card: ModelCard, 
        simulation_result: SimulationResult
    ) -> str:
        """Generate executive summary based on simulation results."""
        risk_level = simulation_result.risk_rating.value if simulation_result.risk_rating else "MEDIUM"
        score = simulation_result.overall_score or 2.5
        
        if risk_level == "LOW":
            summary = f"The {model_card.model_name} model demonstrates adequate risk management practices with a score of {score:.1f}/5.0. "
        elif risk_level == "MEDIUM":
            summary = f"The {model_card.model_name} model shows acceptable risk management with some areas for improvement, scoring {score:.1f}/5.0. "
        elif risk_level == "HIGH":
            summary = f"The {model_card.model_name} model presents elevated risk concerns requiring attention, with a score of {score:.1f}/5.0. "
        else:  # CRITICAL
            summary = f"The {model_card.model_name} model exhibits critical risk management deficiencies requiring immediate remediation, scoring {score:.1f}/5.0. "
        
        summary += f"This {model_card.model_type.value} model is used for {model_card.intended_use} within the {model_card.business_unit} business unit. "
        summary += "Key areas identified for improvement include validation methodology, documentation completeness, and ongoing monitoring processes."
        
        return summary
    
    def _calculate_duration(self, simulation_result: SimulationResult) -> str:
        """Calculate simulation duration."""
        if simulation_result.end_time and simulation_result.start_time:
            duration = simulation_result.end_time - simulation_result.start_time
            return f"{duration.total_seconds():.1f} seconds"
        return "In progress"
    
    def _generate_error_report(self, error_message: str) -> str:
        """Generate an error report when template rendering fails."""
        return f"""# Audit Report Generation Error

**Error**: Failed to generate audit report

**Details**: {error_message}

**Timestamp**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Please check the simulation data and try again.
"""
    
    # Jinja2 custom filters
    def _datetime_format(self, value, format='%Y-%m-%d %H:%M:%S'):
        """Format datetime objects."""
        if value is None:
            return "N/A"
        if isinstance(value, str):
            return value
        return value.strftime(format)
    
    def _risk_color(self, risk_level):
        """Return color for risk level."""
        colors = {
            "LOW": "🟢",
            "MEDIUM": "🟡", 
            "HIGH": "🟠",
            "CRITICAL": "🔴"
        }
        return colors.get(risk_level.upper(), "⚪")
    
    def _score_badge(self, score):
        """Generate score badge."""
        if score >= 4.5:
            return f"🟢 {score:.1f}/5.0 (Excellent)"
        elif score >= 3.5:
            return f"🟡 {score:.1f}/5.0 (Good)"
        elif score >= 2.5:
            return f"🟠 {score:.1f}/5.0 (Fair)"
        else:
            return f"🔴 {score:.1f}/5.0 (Poor)"
    
    def _get_audit_report_template(self) -> str:
        """Main audit report template."""
        return """# Model Risk Management Audit Report

## Model Information
- **Model Name**: {{ model_name }}
- **Version**: {{ model_version }}
- **Type**: {{ model_type | title }}
- **Owner**: {{ owner }}
- **Business Unit**: {{ business_unit }}
- **Audit Date**: {{ audit_date | datetime_format('%Y-%m-%d') }}
- **Card ID**: {{ card_id }}

---

## Executive Summary

{{ executive_summary }}

**Overall Risk Rating**: {{ risk_rating | risk_color }} **{{ risk_rating }}**  
**Overall Score**: {{ overall_score | score_badge }}

---

## Detailed Assessment

### Scoring Summary

| Category | Score | Assessment |
|----------|--------|------------|
| Documentation Quality | {{ scores.documentation | score_badge }} | Model documentation and completeness |
| Validation Adequacy | {{ scores.validation | score_badge }} | Testing and validation rigor |
| Governance & Controls | {{ scores.governance | score_badge }} | Risk management framework |
| Data Quality | {{ scores.data_quality | score_badge }} | Data sources and lineage |
| Ongoing Monitoring | {{ scores.monitoring | score_badge }} | Performance tracking |

**Weighted Average**: {{ overall_score | score_badge }}

---

## Key Findings and Discussion

### MRM Validator Concerns
{% for concern in validator_concerns %}
#### Finding {{ loop.index }}
{{ concern }}

{% endfor %}

### Model Owner Responses
{% for response in owner_responses %}
#### Response {{ loop.index }}
{{ response }}

{% endfor %}

### Auditor Assessment
{{ auditor_assessment }}

---

## Remediation Recommendations

{% for recommendation in recommendations %}
{{ recommendation }}
{% endfor %}

---

## Model Details

### Description
{{ model_description }}

### Intended Use
{{ intended_use }}

### Methodology
{{ methodology }}

### Data Sources
{% for source in data_sources %}
- {{ source }}
{% endfor %}

### Key Assumptions
{% for assumption in assumptions %}
- {{ assumption }}
{% endfor %}

### Known Limitations
{% for limitation in limitations %}
- {{ limitation }}
{% endfor %}

---

## Governance Information

- **Development Date**: {{ development_date | datetime_format('%Y-%m-%d') if development_date else 'Not specified' }}
- **Last Validation**: {{ last_validation_date | datetime_format('%Y-%m-%d') if last_validation_date else 'Not specified' }}
- **Next Review Due**: {{ next_review_date | datetime_format('%Y-%m-%d') if next_review_date else 'Not specified' }}

### Regulatory Requirements
{% for requirement in regulatory_requirements %}
- {{ requirement }}
{% endfor %}

---

## Audit Metadata

- **Simulation Duration**: {{ simulation_duration }}
- **Number of Interactions**: {{ num_interactions }}
- **Generated**: {{ audit_date | datetime_format }}

---

*This report was generated by MRM Drill - Model Risk Management Audit Simulator*
"""
    
    def _get_executive_summary_template(self) -> str:
        """Executive summary template."""
        return """Based on comprehensive review of {{ model_name }}, this {{ model_type }} model 
        presents {{ risk_rating }} risk with an overall score of {{ overall_score }}/5.0."""
    
    def _get_findings_section_template(self) -> str:
        """Findings section template."""
        return """## Findings Summary
        
        Total findings identified: {{ findings|length }}
        Critical findings: {{ findings|selectattr("severity", "equalto", "CRITICAL")|list|length }}
        """


# Global report generator instance
report_generator = ReportGenerator()
