"""
Simulation endpoints for MRM Drill.
Handles WebSocket connections for real-time agent simulation.
"""
import json
import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException, Query
from fastapi.responses import JSONResponse
from typing import Optional, Dict, Any
import logging

from app.models.model_card import AgentMessage
from app.services.storage import storage_service
from app.services.simulation import simulation_engine
from app.services.autogen_simulation import autogen_simulation_engine

router = APIRouter()
logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manages WebSocket connections."""
    
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
    
    async def connect(self, websocket: WebSocket, client_id: str):
        """Accept and store WebSocket connection."""
        await websocket.accept()
        self.active_connections[client_id] = websocket
        logger.info(f"Client {client_id} connected")
    
    def disconnect(self, client_id: str):
        """Remove WebSocket connection."""
        if client_id in self.active_connections:
            del self.active_connections[client_id]
            logger.info(f"Client {client_id} disconnected")
    
    async def send_message(self, client_id: str, message: dict):
        """Send message to specific client."""
        if client_id in self.active_connections:
            try:
                await self.active_connections[client_id].send_text(json.dumps(message))
            except Exception as e:
                logger.error(f"Error sending message to {client_id}: {e}")
                self.disconnect(client_id)


# Global connection manager
manager = ConnectionManager()


@router.websocket("/simulate")
async def simulate_websocket(
    websocket: WebSocket,
    card_id: str = Query(..., description="Model card ID to simulate"),
    num_rounds: int = Query(3, description="Number of interaction rounds", ge=1, le=10),
    client_id: Optional[str] = Query(None, description="Optional client ID"),
    use_autogen: bool = Query(True, description="Use AutoGen Round-Robin orchestration")
):
    """
    WebSocket endpoint for real-time MRM simulation.
    
    Args:
        websocket: WebSocket connection
        card_id: Model card ID to simulate
        num_rounds: Number of validator-owner interaction rounds
        client_id: Optional client identifier
    """
    # Generate client ID if not provided
    if not client_id:
        import uuid
        client_id = str(uuid.uuid4())[:8]
    
    await manager.connect(websocket, client_id)
    
    try:
        # Send initial connection confirmation
        await manager.send_message(client_id, {
            "type": "connection",
            "status": "connected",
            "client_id": client_id,
            "message": f"Connected to MRM Drill simulation for card {card_id}"
        })
        
        # Retrieve model card
        model_card = storage_service.storage.get_model_card(card_id)
        if not model_card:
            await manager.send_message(client_id, {
                "type": "error",
                "message": f"Model card {card_id} not found"
            })
            return
        
        # Send simulation start notification
        engine_type = "AutoGen Round-Robin" if use_autogen else "Sequential"
        await manager.send_message(client_id, {
            "type": "simulation_start",
            "card_id": card_id,
            "model_name": model_card.model_name,
            "num_rounds": num_rounds,
            "engine_type": engine_type,
            "message": f"Starting {engine_type} MRM simulation for {model_card.model_name}"
        })
        
        # Choose simulation engine
        engine = autogen_simulation_engine if use_autogen else simulation_engine
        
        # Run simulation and stream results
        async for agent_message in engine.start_simulation(
            card_id=card_id,
            model_card=model_card,
            num_rounds=num_rounds
        ):
            # Convert agent message to WebSocket message
            ws_message = {
                "type": "agent_message",
                "timestamp": agent_message.timestamp.isoformat(),
                "role": agent_message.role.value,
                "content": agent_message.content,
                "message_type": agent_message.message_type,
                "metadata": agent_message.metadata
            }
            
            await manager.send_message(client_id, ws_message)
            
            # Small delay to make the simulation feel more natural
            await asyncio.sleep(0.5)
        
        # Get final simulation result
        simulation_result = engine.get_simulation_by_card_id(card_id)
        if simulation_result:
            # Store simulation result
            storage_service.storage.store_simulation_result(simulation_result)
            
            # Send completion notification
            await manager.send_message(client_id, {
                "type": "simulation_complete",
                "simulation_id": simulation_result.simulation_id,
                "overall_score": simulation_result.overall_score,
                "risk_rating": simulation_result.risk_rating.value if simulation_result.risk_rating else None,
                "num_messages": len(simulation_result.transcript),
                "message": "Simulation completed successfully"
            })
        
    except WebSocketDisconnect:
        logger.info(f"Client {client_id} disconnected during simulation")
    except Exception as e:
        logger.error(f"Simulation error for client {client_id}: {e}", exc_info=True)
        try:
            await manager.send_message(client_id, {
                "type": "error",
                "message": f"Simulation failed: {str(e)}"
            })
        except:
            pass  # Connection might be closed
    finally:
        manager.disconnect(client_id)


@router.post("/simulate/{card_id}")
async def simulate_sync(
    card_id: str,
    num_rounds: int = Query(3, description="Number of interaction rounds", ge=1, le=10),
    use_autogen: bool = Query(True, description="Use AutoGen Round-Robin orchestration")
):
    """
    Synchronous simulation endpoint (returns full results).
    
    Args:
        card_id: Model card ID to simulate
        num_rounds: Number of interaction rounds
        
    Returns:
        Complete simulation results
    """
    try:
        # Retrieve model card
        model_card = storage_service.storage.get_model_card(card_id)
        if not model_card:
            raise HTTPException(
                status_code=404,
                detail=f"Model card {card_id} not found"
            )
        
        # Choose simulation engine
        engine = autogen_simulation_engine if use_autogen else simulation_engine
        
        # Collect all simulation messages
        messages = []
        async for agent_message in engine.start_simulation(
            card_id=card_id,
            model_card=model_card,
            num_rounds=num_rounds
        ):
            messages.append({
                "timestamp": agent_message.timestamp.isoformat(),
                "role": agent_message.role.value,
                "content": agent_message.content,
                "message_type": agent_message.message_type,
                "metadata": agent_message.metadata
            })
        
        # Get final simulation result
        simulation_result = engine.get_simulation_by_card_id(card_id)
        if simulation_result:
            # Store simulation result
            storage_service.storage.store_simulation_result(simulation_result)
            
            return {
                "status": "success",
                "simulation_id": simulation_result.simulation_id,
                "card_id": card_id,
                "model_name": model_card.model_name,
                "overall_score": simulation_result.overall_score,
                "risk_rating": simulation_result.risk_rating.value if simulation_result.risk_rating else None,
                "num_rounds": num_rounds,
                "transcript": messages,
                "simulation_time": (
                    (simulation_result.end_time - simulation_result.start_time).total_seconds()
                    if simulation_result.end_time else None
                )
            }
        else:
            raise HTTPException(
                status_code=500,
                detail="Simulation completed but results not found"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Synchronous simulation error: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Simulation failed: {str(e)}"
        )


@router.get("/simulate/results/{simulation_id}")
async def get_simulation_result(simulation_id: str):
    """
    Get simulation results by simulation ID.
    
    Args:
        simulation_id: The simulation ID
        
    Returns:
        Simulation results
    """
    try:
        simulation_result = storage_service.storage.get_simulation_result(simulation_id)
        
        if not simulation_result:
            raise HTTPException(
                status_code=404,
                detail=f"Simulation {simulation_id} not found"
            )
        
        return {
            "status": "success",
            "simulation_result": {
                "simulation_id": simulation_result.simulation_id,
                "card_id": simulation_result.card_id,
                "start_time": simulation_result.start_time.isoformat(),
                "end_time": simulation_result.end_time.isoformat() if simulation_result.end_time else None,
                "status": simulation_result.status,
                "overall_score": simulation_result.overall_score,
                "risk_rating": simulation_result.risk_rating.value if simulation_result.risk_rating else None,
                "num_messages": len(simulation_result.transcript),
                "transcript": [
                    {
                        "timestamp": msg.timestamp.isoformat(),
                        "role": msg.role.value,
                        "content": msg.content,
                        "message_type": msg.message_type,
                        "metadata": msg.metadata
                    }
                    for msg in simulation_result.transcript
                ]
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving simulation {simulation_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve simulation results"
        )


@router.get("/simulate/cards/{card_id}/simulations")
async def list_card_simulations(card_id: str):
    """
    List all simulations for a specific model card.
    
    Args:
        card_id: The model card ID
        
    Returns:
        List of simulations for the card
    """
    try:
        simulations = storage_service.storage.list_simulations_for_card(card_id)
        
        return {
            "status": "success",
            "card_id": card_id,
            "count": len(simulations),
            "simulations": [
                {
                    "simulation_id": sim.simulation_id,
                    "start_time": sim.start_time.isoformat(),
                    "end_time": sim.end_time.isoformat() if sim.end_time else None,
                    "status": sim.status,
                    "overall_score": sim.overall_score,
                    "risk_rating": sim.risk_rating.value if sim.risk_rating else None,
                    "num_messages": len(sim.transcript)
                }
                for sim in simulations
            ]
        }
        
    except Exception as e:
        logger.error(f"Error listing simulations for card {card_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="Failed to list simulations"
        )
