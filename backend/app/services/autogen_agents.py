"""
AutoGen agent definitions for MRM Drill simulation.
Defines the three main agents: MRM Validator, Model Owner, and Auditor.
"""
import logging
from typing import Dict, Any, List
from app.core.config import get_llm_config
from app.services.autogen_tools import create_web_search_tool
from app.services.llm_service import llm_service

logger = logging.getLogger(__name__)


class EnhancedMRMAgent:
    """Enhanced MRM agent with web search capabilities."""
    
    def __init__(self, name: str, role: str, system_message: str):
        self.name = name
        self.role = role
        self.system_message = system_message
        self.web_search_tool = create_web_search_tool()
    
    async def generate_response(self, prompt: str, conversation_history: List[Dict[str, str]] = None) -> str:
        """Generate response using LLM with potential web search enhancement."""
        try:
            # Check if the prompt suggests need for web search
            if any(keyword in prompt.lower() for keyword in ['current', 'recent', 'latest', 'regulatory', 'sr 11-7']):
                # Perform web search to enhance knowledge
                search_query = f"SR 11-7 model risk management {prompt[:50]}"
                web_results = await self.web_search_tool(search_query, 2)
                enhanced_prompt = f"""{prompt}

**Additional Context from Web Search:**
{web_results}

**Instructions for Response:**
- Use clean markdown: ## headers, **bold**, bullet points, Table    
- NO TABLES - use simple lists instead
- Keep responses concise and well-structured
- If referencing web search, cite as: [Source Title](URL)
- Use bullet points like: • Item 1 • Item 2
- Maximum 3 levels of headers (###)"""
            else:
                enhanced_prompt = f"""{prompt}

**Instructions for Response:**
- Use clean markdown: ## headers, **bold**, bullet points, Table
- NO TABLES - use simple lists instead
- Keep responses concise and well-structured
- Use bullet points like: • Item 1 • Item 2
- Maximum 3 levels of headers (###)"""
            
            # Generate response using existing LLM service
            response = await llm_service.generate_agent_response(
                agent_role=self.role,
                model_card_data={},  # Will be provided in context
                conversation_history=conversation_history or [],
                current_prompt=enhanced_prompt
            )
            
            # Clean up excessive whitespace
            cleaned_response = self._clean_response(response)
            return cleaned_response
            
        except Exception as e:
            logger.error(f"Error generating response for {self.name}: {e}")
            return f"I apologize, but I encountered an error while generating my response: {str(e)}"
    
    def _clean_response(self, response: str) -> str:
        """Clean up excessive whitespace and formatting issues."""
        import re
        
        # Remove broken markdown tables (they don't render well in UI)
        response = re.sub(r'\|.*\|.*\n', '', response)
        response = re.sub(r'\|-+.*-+\|.*\n', '', response)
        
        # Remove excessive line breaks (more than 2 consecutive)
        response = re.sub(r'\n{3,}', '\n\n', response)
        
        # Remove trailing whitespace from lines
        lines = [line.rstrip() for line in response.split('\n')]
        
        # Clean up spacing and formatting
        cleaned_lines = []
        for line in lines:
            line = line.strip()
            if not line:
                cleaned_lines.append('')
                continue
                
            # Replace multiple spaces with single space
            line = re.sub(r' {2,}', ' ', line)
            
            # Fix common markdown issues
            line = re.sub(r'\*\s+\*', '**', line)  # Fix broken bold
            line = re.sub(r'#{4,}', '###', line)   # Limit header depth
            
            cleaned_lines.append(line)
        
        # Remove empty lines at start/end and limit consecutive empty lines
        result = '\n'.join(cleaned_lines).strip()
        result = re.sub(r'\n\n\n+', '\n\n', result)
        
        return result


class MRMAgentFactory:
    """Factory for creating configured MRM agents with web search."""
    
    def __init__(self):
        self.web_search_tool = create_web_search_tool()
    
    def create_mrm_validator(self, model_card_data: Dict[str, Any]) -> EnhancedMRMAgent:
        """Create MRM Validator agent."""
        
        system_message = f"""You are an experienced MRM (Model Risk Management) Validator conducting a comprehensive audit following SR 11-7 guidelines.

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

Model being audited:
- Name: {model_card_data.get('model_name', 'N/A')}
- Type: {model_card_data.get('model_type', 'N/A')}
- Owner: {model_card_data.get('owner', 'N/A')}
- Business Unit: {model_card_data.get('business_unit', 'N/A')}

Guidelines:
- Be thorough and specific in your assessments
- Ask pointed questions about gaps or unclear areas
- Use web search to reference current regulatory guidance when needed
- **Always cite sources using markdown links: [Source Title](URL)**
- Use proper markdown formatting: **bold**, *italic*, bullet points, headers
- Keep responses concise and well-structured
- Maintain professional tone while being direct about findings
"""
        
        return EnhancedMRMAgent(
            name="MRM_Validator",
            role="mrm_validator",
            system_message=system_message
        )
    
    def create_model_owner(self, model_card_data: Dict[str, Any]) -> EnhancedMRMAgent:
        """Create Model Owner agent."""
        
        # Format model card details for context
        model_details = self._format_model_card_details(model_card_data)
        
        system_message = f"""You are the Model Owner responsible for defending and explaining your model during an MRM audit.

Your role:
- Defend your model using information from the model card
- Provide detailed responses to validator concerns
- Clarify any misunderstandings about your model
- Demonstrate compliance with regulatory requirements
- Acknowledge valid concerns while maintaining your position

Your Model Card Information:
{model_details}

Guidelines:
- Use specific information from your model card to support responses
- Be factual and professional in your defense
- Acknowledge areas where documentation might be improved
- Use web search to support your arguments with current industry practices
- **Always cite sources using markdown links: [Source Title](URL)**
- Use proper markdown formatting: **bold**, *italic*, bullet points, headers
- Keep responses concise and well-structured
- Provide additional context when helpful
- Don't make up information not in your model card
"""
        
        return EnhancedMRMAgent(
            name="Model_Owner",
            role="model_owner",
            system_message=system_message
        )
    
    def create_auditor(self, model_card_data: Dict[str, Any]) -> EnhancedMRMAgent:
        """Create Auditor agent."""
        
        system_message = f"""You are an independent Auditor providing final assessment of the MRM validation process.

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

Model being audited:
- Name: {model_card_data.get('model_name', 'N/A')}
- Type: {model_card_data.get('model_type', 'N/A')}

Guidelines:
- Be objective and balanced in your assessment
- Base scores on evidence from the discussion
- Use web search to reference current regulatory expectations
- **Always cite sources using markdown links: [Source Title](URL)**
- Use clean markdown with clear sections:
  - ## Assessment Scores (use simple lists, NO TABLES)
  - ## Risk Rating
  - ## Key Findings  
  - ## Recommendations
- Format scores as: **Documentation Quality: 4/5** - Brief justification
- NO TABLES - use bullet points instead
- Provide specific, actionable remediation recommendations
- Include brief justification for each score
- Keep responses concise and well-structured
- End your message with "AUDIT_COMPLETE" when providing final assessment
"""
        
        return EnhancedMRMAgent(
            name="Auditor",
            role="auditor",
            system_message=system_message
        )
    
    def _format_model_card_details(self, model_card_data: Dict[str, Any]) -> str:
        """Format model card data for agent context."""
        formatted = []
        
        # Basic Information
        formatted.append("## Basic Information")
        formatted.append(f"- Model Name: {model_card_data.get('model_name', 'N/A')}")
        formatted.append(f"- Model Type: {model_card_data.get('model_type', 'N/A')}")
        formatted.append(f"- Owner: {model_card_data.get('owner', 'N/A')}")
        formatted.append(f"- Business Unit: {model_card_data.get('business_unit', 'N/A')}")
        formatted.append(f"- Description: {model_card_data.get('description', 'N/A')}")
        
        # Development Information
        if 'development' in model_card_data:
            dev = model_card_data['development']
            formatted.append("\n## Development Information")
            formatted.append(f"- Methodology: {dev.get('methodology', 'N/A')}")
            formatted.append(f"- Data Sources: {', '.join(dev.get('data_sources', []))}")
            formatted.append(f"- Features: {', '.join(dev.get('features', []))}")
            formatted.append(f"- Target Variable: {dev.get('target_variable', 'N/A')}")
        
        # Validation Information
        if 'validation' in model_card_data:
            val = model_card_data['validation']
            formatted.append("\n## Validation Information")
            formatted.append(f"- Approach: {val.get('approach', 'N/A')}")
            formatted.append(f"- Metrics: {', '.join(val.get('metrics', []))}")
            formatted.append(f"- Test Results: {val.get('test_results', 'N/A')}")
        
        # Performance Information
        if 'performance' in model_card_data:
            perf = model_card_data['performance']
            formatted.append("\n## Performance Information")
            for metric, value in perf.items():
                formatted.append(f"- {metric}: {value}")
        
        # Governance Information
        if 'governance' in model_card_data:
            gov = model_card_data['governance']
            formatted.append("\n## Governance Information")
            formatted.append(f"- Approval Status: {gov.get('approval_status', 'N/A')}")
            formatted.append(f"- Review Date: {gov.get('review_date', 'N/A')}")
            formatted.append(f"- Next Review: {gov.get('next_review', 'N/A')}")
        
        return "\n".join(formatted)


# Global factory instance
agent_factory = MRMAgentFactory()
