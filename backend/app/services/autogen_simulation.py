"""
AutoGen-based simulation engine for MRM Drill.
Uses RoundRobinGroupChat for proper turn-based agent orchestration with web search capabilities.
"""
import uuid
import asyncio
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any, AsyncGenerator
import json

from autogen_agentchat.teams import RoundRobinGroupChat

from app.models.model_card import (
    ModelCard, AgentMessage, AgentRole, SimulationResult, 
    Finding, AuditScore, RiskRating
)
from app.services.autogen_agents import agent_factory

logger = logging.getLogger(__name__)


class AutoGenSimulationEngine:
    """AutoGen-based simulation engine with Round-Robin orchestration."""
    
    def __init__(self):
        self.active_simulations: Dict[str, SimulationResult] = {}
    
    async def start_simulation(
        self, 
        card_id: str, 
        model_card: ModelCard,
        num_rounds: int = 3
    ) -> AsyncGenerator[AgentMessage, None]:
        """
        Start a new AutoGen simulation with Round-Robin orchestration.
        
        Args:
            card_id: Unique identifier for the model card
            model_card: The model card to simulate against
            num_rounds: Number of discussion rounds
            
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
            # Convert model card to dict for agent context
            model_card_dict = model_card.dict()
            
            # Enhanced Round-Robin simulation with SERPER web search
            
            # Create agents with web search capabilities
            mrm_validator = agent_factory.create_mrm_validator(model_card_dict)
            model_owner = agent_factory.create_model_owner(model_card_dict)
            auditor = agent_factory.create_auditor(model_card_dict)
            
            # Round-Robin participants list
            participants = [mrm_validator, model_owner, auditor]
            
            logger.info(f"Starting Enhanced Round-Robin AutoGen simulation for card {card_id}")
            
            # Build conversation history
            conversation_history = []
            
            # True Round-Robin: Validator -> Owner -> Validator -> Owner -> ... -> Auditor
            # Create a list of turns for proper round-robin
            total_turns = num_rounds * 2  # Each round = Validator + Owner
            current_turn = 0
            
            for turn in range(total_turns):
                current_turn += 1
                
                if turn % 2 == 0:  # Even turns: Validator speaks
                    round_num = (turn // 2) + 1
                    
                    if turn == 0:  # First turn is initial assessment
                        prompt = self._create_initial_prompt(model_card_dict)
                        message_type = "initial_assessment"
                    else:  # Follow-up questions
                        prompt = f"""Round {round_num}: Based on the model owner's previous response, ask specific follow-up questions about:
                        - Model validation procedures and testing adequacy
                        - Ongoing monitoring and performance tracking  
                        - Documentation completeness and governance controls
                        
                        Focus on one specific area and ask pointed questions about any remaining gaps."""
                        message_type = f"round_{round_num}"
                    
                    response = await mrm_validator.generate_response(
                        prompt=prompt,
                        conversation_history=conversation_history[-4:]
                    )
                    
                    msg = AgentMessage(
                        role=AgentRole.MRM_VALIDATOR,
                        content=response,
                        message_type=message_type
                    )
                    
                else:  # Odd turns: Model Owner speaks
                    # Get the last validator message
                    last_validator_msg = conversation_history[-1]["content"] if conversation_history else ""
                    
                    prompt = f"""The MRM Validator just said:
                    {last_validator_msg}
                    
                    Respond by:
                    1. Directly addressing their specific questions or concerns
                    2. Referencing relevant sections of your model card
                    3. Providing evidence to support your position
                    4. Acknowledging any valid points while defending your approach"""
                    
                    response = await model_owner.generate_response(
                        prompt=prompt,
                        conversation_history=conversation_history[-4:]
                    )
                    
                    msg = AgentMessage(
                        role=AgentRole.MODEL_OWNER,
                        content=response,
                        message_type="response"
                    )
                
                # Add to transcript and yield
                simulation.transcript.append(msg)
                conversation_history.append({"role": msg.role.value, "content": response})
                yield msg
                await asyncio.sleep(0.5)  # Shorter delay
            
            # Phase 3: Auditor final assessment with current regulatory context
            auditor_prompt = f"""Based on the complete discussion between the MRM Validator and Model Owner, provide your final audit assessment.
            
            Use current regulatory expectations and recent guidance to inform your assessment.
            
            Please provide:
            1. Scores (0-5) for each category: Documentation Quality, Validation Adequacy, Governance & Controls, Data Quality, Ongoing Monitoring
            2. Overall Risk Rating (LOW/MEDIUM/HIGH/CRITICAL)
            3. Top 3 remediation recommendations with specific actions
            4. Brief justification for your scores based on current best practices
            
            Review the conversation summary: {self._summarize_conversation(simulation.transcript[:10])}"""
            
            auditor_response = await auditor.generate_response(
                prompt=auditor_prompt,
                conversation_history=conversation_history[-6:]
            )
            
            final_msg = AgentMessage(
                role=AgentRole.AUDITOR,
                content=auditor_response,
                message_type="final_assessment"
            )
            simulation.transcript.append(final_msg)
            yield final_msg
            
            # Parse final results from auditor
            self._parse_simulation_results(simulation)
            
            # Mark simulation as complete
            simulation.status = "completed"
            simulation.end_time = datetime.now()
            
        except Exception as e:
            logger.error(f"AutoGen simulation error: {e}")
            simulation.status = "failed"
            yield AgentMessage(
                role=AgentRole.AUDITOR,
                content=f"Simulation encountered an error: {str(e)}",
                message_type="error"
            )
    

    
    def _summarize_conversation(self, transcript: List[AgentMessage]) -> str:
        """Create a summary of the conversation for the auditor."""
        if not transcript:
            return "No conversation history available."
        
        summary_parts = []
        for msg in transcript:
            role_name = msg.role.value.replace('_', ' ').title()
            content_preview = msg.content[:150] + "..." if len(msg.content) > 150 else msg.content
            summary_parts.append(f"{role_name}: {content_preview}")
        
        return "\n\n".join(summary_parts)
    
    def _create_initial_prompt(self, model_card_dict: Dict[str, Any]) -> str:
        """Create the initial prompt to start the MRM audit simulation."""
        
        return f"""
We are conducting an MRM (Model Risk Management) audit simulation following SR 11-7 guidelines.

**Simulation Rules:**
1. MRM Validator: Start with initial assessment, then ask specific follow-up questions
2. Model Owner: Defend your model using the model card information provided
3. Auditor: Provide final assessment with scores and risk rating, end with "AUDIT_COMPLETE"

**Round-Robin Process:**
- Each agent takes turns speaking
- Use web search when you need current regulatory information
- Stay in character and focus on your role

**Model Card Summary:**
- Model Name: {model_card_dict.get('model_name', 'N/A')}
- Model Type: {model_card_dict.get('model_type', 'N/A')}
- Owner: {model_card_dict.get('owner', 'N/A')}
- Business Unit: {model_card_dict.get('business_unit', 'N/A')}

MRM Validator, please begin with your initial assessment of this model card focusing on SR 11-7 compliance.
"""
    
    def _map_agent_name_to_role(self, agent_name: str) -> AgentRole:
        """Map AutoGen agent names to our AgentRole enum."""
        mapping = {
            "MRM_Validator": AgentRole.MRM_VALIDATOR,
            "Model_Owner": AgentRole.MODEL_OWNER,
            "Auditor": AgentRole.AUDITOR
        }
        return mapping.get(agent_name, AgentRole.AUDITOR)
    
    def _determine_message_type(self, content: str, message_index: int, num_rounds: int) -> str:
        """Determine the type of message based on content and position."""
        content_lower = content.lower()
        
        if message_index == 0:
            return "initial_assessment"
        elif "audit_complete" in content_lower:
            return "final_assessment"
        elif "score" in content_lower and "risk rating" in content_lower:
            return "final_assessment"
        elif message_index < num_rounds * 2:
            if message_index % 2 == 0:
                return f"round_{(message_index // 2) + 1}"
            else:
                return "response"
        else:
            return "final_assessment"
    
    def _parse_simulation_results(self, simulation: SimulationResult):
        """Parse results from the auditor's final assessment."""
        try:
            # Find the auditor's final message
            auditor_messages = [
                msg for msg in simulation.transcript 
                if msg.role == AgentRole.AUDITOR
            ]
            
            if not auditor_messages:
                logger.warning("No auditor messages found")
                return
            
            final_message = auditor_messages[-1]
            content = final_message.content.lower()
            
            # Parse risk rating
            if 'critical' in content:
                simulation.risk_rating = RiskRating.CRITICAL
                simulation.overall_score = 1.0
            elif 'high' in content:
                simulation.risk_rating = RiskRating.HIGH
                simulation.overall_score = 2.0
            elif 'medium' in content:
                simulation.risk_rating = RiskRating.MEDIUM
                simulation.overall_score = 3.0
            elif 'low' in content:
                simulation.risk_rating = RiskRating.LOW
                simulation.overall_score = 4.0
            else:
                simulation.risk_rating = RiskRating.MEDIUM
                simulation.overall_score = 2.5
                
            # Extract findings from validator messages
            validator_messages = [
                msg for msg in simulation.transcript 
                if msg.role == AgentRole.MRM_VALIDATOR
            ]
            
            for msg in validator_messages:
                if any(keyword in msg.content.lower() for keyword in ['finding', 'issue', 'gap', 'deficiency']):
                    finding = Finding(
                        category="Validation",
                        description=msg.content[:200] + "..." if len(msg.content) > 200 else msg.content,
                        severity="medium",
                        recommendation="Address the identified concern"
                    )
                    simulation.findings.append(finding)
                    
        except Exception as e:
            logger.warning(f"Could not parse simulation results: {e}")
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


# Global AutoGen simulation engine instance
autogen_simulation_engine = AutoGenSimulationEngine()
