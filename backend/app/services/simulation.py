"""
Simulation service for MRM Drill - orchestrates agent interactions.
Manages the flow between MRM Validator, Model Owner, and Auditor.
"""
import uuid
import asyncio
from datetime import datetime
from typing import Dict, List, Optional, Any, AsyncGenerator
import logging

from app.models.model_card import (
    ModelCard, AgentMessage, AgentRole, SimulationResult, 
    Finding, AuditScore, RiskRating
)
from app.services.llm_service import llm_service

logger = logging.getLogger(__name__)


class SimulationEngine:
    """Manages the simulation of MRM validation process."""
    
    def __init__(self):
        self.active_simulations: Dict[str, SimulationResult] = {}
        
    async def start_simulation(
        self, 
        card_id: str, 
        model_card: ModelCard,
        num_rounds: int = 3
    ) -> AsyncGenerator[AgentMessage, None]:
        """
        Start a new simulation with the given model card.
        
        Args:
            card_id: Unique identifier for the model card
            model_card: The model card to simulate against
            num_rounds: Number of validator-owner interaction rounds
            
        Yields:
            AgentMessage: Real-time messages from agents
        """
        simulation_id = str(uuid.uuid4())
        
        # Initialize simulation result
        simulation = SimulationResult(
            card_id=card_id,
            simulation_id=simulation_id,
            start_time=datetime.now(),
            status="running",
            transcript=[],
            findings=[]
        )
        
        self.active_simulations[simulation_id] = simulation
        
        try:
            # Convert model card to dict for LLM context
            model_card_dict = model_card.dict()
            
            # Phase 1: MRM Validator raises initial findings
            yield await self._mrm_validator_initial_assessment(
                simulation, model_card_dict
            )
            
            # Phase 2: Multi-round discussion between Validator and Owner
            for round_num in range(num_rounds):
                logger.info(f"Starting round {round_num + 1}")
                
                # Validator asks specific questions or raises concerns
                yield await self._mrm_validator_round(
                    simulation, model_card_dict, round_num + 1
                )
                
                # Model owner responds
                yield await self._model_owner_response(
                    simulation, model_card_dict
                )
                
                # Brief pause between rounds
                await asyncio.sleep(0.5)
            
            # Phase 3: Auditor final assessment
            yield await self._auditor_assessment(
                simulation, model_card_dict
            )
            
            # Mark simulation as complete
            simulation.status = "completed"
            simulation.end_time = datetime.now()
            
        except Exception as e:
            logger.error(f"Simulation error: {e}")
            simulation.status = "failed"
            yield AgentMessage(
                role=AgentRole.AUDITOR,
                content=f"Simulation encountered an error: {str(e)}",
                message_type="error"
            )
    
    async def _mrm_validator_initial_assessment(
        self, 
        simulation: SimulationResult, 
        model_card_dict: Dict[str, Any]
    ) -> AgentMessage:
        """MRM Validator conducts initial assessment."""
        
        prompt = f"""
        Conduct an initial MRM assessment of this model card. Focus on:
        
        1. Completeness of documentation
        2. Validation methodology adequacy
        3. Governance and approval processes
        4. Risk management controls
        5. Regulatory compliance (SR 11-7)
        
        Model Card Summary:
        - Model: {model_card_dict.get('model_name', 'N/A')}
        - Type: {model_card_dict.get('model_type', 'N/A')}
        - Owner: {model_card_dict.get('owner', 'N/A')}
        - Business Unit: {model_card_dict.get('business_unit', 'N/A')}
        
        Identify the top 3-4 most critical findings. Be specific and reference SR 11-7 requirements where applicable.
        """
        
        response = await llm_service.generate_agent_response(
            agent_role="mrm_validator",
            model_card_data=model_card_dict,
            conversation_history=[],
            current_prompt=prompt
        )
        
        message = AgentMessage(
            role=AgentRole.MRM_VALIDATOR,
            content=response,
            message_type="initial_assessment"
        )
        
        simulation.transcript.append(message)
        return message
    
    async def _mrm_validator_round(
        self, 
        simulation: SimulationResult, 
        model_card_dict: Dict[str, Any],
        round_num: int
    ) -> AgentMessage:
        """MRM Validator asks follow-up questions or raises specific concerns."""
        
        # Build conversation history for context
        recent_messages = simulation.transcript[-4:] if simulation.transcript else []
        conversation_history = [
            {"role": msg.role.value, "content": msg.content} 
            for msg in recent_messages
        ]
        
        focus_areas = [
            "out-of-sample validation and backtesting results",
            "model assumptions and their validation",
            "data quality and lineage documentation",
            "ongoing monitoring and performance tracking",
            "governance approval process and controls"
        ]
        
        focus = focus_areas[(round_num - 1) % len(focus_areas)]
        
        prompt = f"""
        Round {round_num}: Focus on {focus}.
        
        Based on the conversation so far, ask specific questions or raise concerns about:
        - {focus}
        - Any gaps you've identified in the model owner's previous responses
        - Specific regulatory requirements that may not be met
        
        Be direct and ask for evidence or documentation. Reference specific parts of SR 11-7 if applicable.
        """
        
        response = await llm_service.generate_agent_response(
            agent_role="mrm_validator",
            model_card_data=model_card_dict,
            conversation_history=conversation_history,
            current_prompt=prompt
        )
        
        message = AgentMessage(
            role=AgentRole.MRM_VALIDATOR,
            content=response,
            message_type=f"round_{round_num}"
        )
        
        simulation.transcript.append(message)
        return message
    
    async def _model_owner_response(
        self, 
        simulation: SimulationResult, 
        model_card_dict: Dict[str, Any]
    ) -> AgentMessage:
        """Model Owner responds to validator concerns."""
        
        # Get recent conversation for context
        recent_messages = simulation.transcript[-2:] if simulation.transcript else []
        conversation_history = [
            {"role": msg.role.value, "content": msg.content} 
            for msg in recent_messages
        ]
        
        # Get the last validator message
        last_validator_msg = ""
        for msg in reversed(simulation.transcript):
            if msg.role == AgentRole.MRM_VALIDATOR:
                last_validator_msg = msg.content
                break
        
        prompt = f"""
        The MRM Validator has raised the following concerns:
        {last_validator_msg}
        
        Respond by:
        1. Addressing each specific concern raised
        2. Referencing relevant sections of your model card
        3. Providing additional context or clarification
        4. Explaining your compliance approach where applicable
        5. Acknowledging any valid points while defending your position
        
        Use information from your model card to support your responses. Be professional and factual.
        """
        
        response = await llm_service.generate_agent_response(
            agent_role="model_owner",
            model_card_data=model_card_dict,
            conversation_history=conversation_history,
            current_prompt=prompt
        )
        
        message = AgentMessage(
            role=AgentRole.MODEL_OWNER,
            content=response,
            message_type="response"
        )
        
        simulation.transcript.append(message)
        return message
    
    async def _auditor_assessment(
        self, 
        simulation: SimulationResult, 
        model_card_dict: Dict[str, Any]
    ) -> AgentMessage:
        """Auditor provides final assessment and scoring."""
        
        # Summarize the full conversation
        conversation_summary = self._summarize_conversation(simulation.transcript)
        
        prompt = f"""
        Based on the complete discussion between the MRM Validator and Model Owner, provide your final audit assessment.
        
        Conversation Summary:
        {conversation_summary}
        
        Provide:
        1. Scores (0-5) for each category:
           - Documentation Quality
           - Validation Adequacy  
           - Governance & Controls
           - Data Quality
           - Ongoing Monitoring
        
        2. Overall Risk Rating (LOW/MEDIUM/HIGH/CRITICAL)
        
        3. Top 3 remediation recommendations with specific actions
        
        4. Brief justification for your scores
        
        Format your response clearly with sections for scores, risk rating, and recommendations.
        """
        
        response = await llm_service.generate_agent_response(
            agent_role="auditor",
            model_card_data=model_card_dict,
            conversation_history=[],
            current_prompt=prompt
        )
        
        message = AgentMessage(
            role=AgentRole.AUDITOR,
            content=response,
            message_type="final_assessment"
        )
        
        simulation.transcript.append(message)
        
        # Parse scores and risk rating from auditor response
        self._parse_auditor_scores(simulation, response)
        
        return message
    
    def _summarize_conversation(self, transcript: List[AgentMessage]) -> str:
        """Create a summary of the conversation for the auditor."""
        summary_parts = []
        
        for msg in transcript:
            role_name = msg.role.value.replace('_', ' ').title()
            content_preview = msg.content[:200] + "..." if len(msg.content) > 200 else msg.content
            summary_parts.append(f"{role_name}: {content_preview}")
        
        return "\n\n".join(summary_parts)
    
    def _parse_auditor_scores(self, simulation: SimulationResult, auditor_response: str):
        """Extract scores and risk rating from auditor response."""
        try:
            # Simple parsing - in production, you'd want more robust parsing
            lines = auditor_response.lower().split('\n')
            
            # Look for risk rating
            for line in lines:
                if 'risk rating' in line or 'overall risk' in line:
                    if 'critical' in line:
                        simulation.risk_rating = RiskRating.CRITICAL
                    elif 'high' in line:
                        simulation.risk_rating = RiskRating.HIGH
                    elif 'medium' in line:
                        simulation.risk_rating = RiskRating.MEDIUM
                    elif 'low' in line:
                        simulation.risk_rating = RiskRating.LOW
                    break
            
            # Extract overall score (simple average for now)
            # In production, you'd parse individual scores and compute weighted average
            if simulation.risk_rating == RiskRating.CRITICAL:
                simulation.overall_score = 1.0
            elif simulation.risk_rating == RiskRating.HIGH:
                simulation.overall_score = 2.0
            elif simulation.risk_rating == RiskRating.MEDIUM:
                simulation.overall_score = 3.0
            elif simulation.risk_rating == RiskRating.LOW:
                simulation.overall_score = 4.0
            else:
                simulation.overall_score = 2.5  # Default
                
        except Exception as e:
            logger.warning(f"Could not parse auditor scores: {e}")
            simulation.overall_score = 2.5
            simulation.risk_rating = RiskRating.MEDIUM
    
    def get_simulation_result(self, simulation_id: str) -> Optional[SimulationResult]:
        """Get simulation result by ID."""
        return self.active_simulations.get(simulation_id)
    
    def get_simulation_by_card_id(self, card_id: str) -> Optional[SimulationResult]:
        """Get the most recent simulation for a card ID."""
        for simulation in reversed(list(self.active_simulations.values())):
            if simulation.card_id == card_id:
                return simulation
        return None


# Global simulation engine instance
simulation_engine = SimulationEngine()
