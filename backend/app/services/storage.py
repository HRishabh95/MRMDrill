"""
In-memory storage service for MRM Drill.
Manages model cards, simulation results, and audit reports.
"""
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Any
from collections import OrderedDict
import logging

from app.models.model_card import ModelCard, SimulationResult
from app.core.config import settings

logger = logging.getLogger(__name__)


class InMemoryStorage:
    """In-memory storage for development and testing."""
    
    def __init__(self, max_cards: int = None):
        self.max_cards = max_cards or settings.max_stored_cards
        
        # OrderedDict for LRU behavior
        self._cards: OrderedDict[str, ModelCard] = OrderedDict()
        self._simulations: OrderedDict[str, SimulationResult] = OrderedDict()
        self._reports: OrderedDict[str, str] = OrderedDict()
        
        # Metadata tracking
        self._card_metadata: Dict[str, Dict[str, Any]] = {}
        
        logger.info(f"Initialized in-memory storage with max_cards={self.max_cards}")
    
    def store_model_card(self, model_card: ModelCard) -> str:
        """
        Store a model card and return a unique card ID.
        
        Args:
            model_card: The model card to store
            
        Returns:
            str: Unique card ID
        """
        card_id = str(uuid.uuid4())
        
        # Implement LRU eviction if at capacity
        if len(self._cards) >= self.max_cards:
            # Remove oldest card
            oldest_id = next(iter(self._cards))
            self.remove_model_card(oldest_id)
            logger.info(f"Evicted oldest card {oldest_id} due to capacity limit")
        
        # Store the card
        self._cards[card_id] = model_card
        self._card_metadata[card_id] = {
            "created_at": datetime.now(),
            "access_count": 0,
            "last_accessed": datetime.now()
        }
        
        logger.info(f"Stored model card {card_id}: {model_card.model_name}")
        return card_id
    
    def get_model_card(self, card_id: str) -> Optional[ModelCard]:
        """
        Retrieve a model card by ID.
        
        Args:
            card_id: The card ID to retrieve
            
        Returns:
            ModelCard or None if not found
        """
        if card_id not in self._cards:
            return None
        
        # Update access metadata
        if card_id in self._card_metadata:
            self._card_metadata[card_id]["access_count"] += 1
            self._card_metadata[card_id]["last_accessed"] = datetime.now()
        
        # Move to end for LRU
        card = self._cards[card_id]
        self._cards.move_to_end(card_id)
        
        return card
    
    def list_model_cards(self) -> List[Dict[str, Any]]:
        """
        List all stored model cards with metadata.
        
        Returns:
            List of card summaries
        """
        cards = []
        for card_id, card in self._cards.items():
            metadata = self._card_metadata.get(card_id, {})
            cards.append({
                "card_id": card_id,
                "model_name": card.model_name,
                "model_type": card.model_type.value,
                "owner": card.owner,
                "business_unit": card.business_unit,
                "created_at": metadata.get("created_at"),
                "access_count": metadata.get("access_count", 0),
                "last_accessed": metadata.get("last_accessed")
            })
        
        return cards
    
    def remove_model_card(self, card_id: str) -> bool:
        """
        Remove a model card and associated data.
        
        Args:
            card_id: The card ID to remove
            
        Returns:
            bool: True if removed, False if not found
        """
        if card_id not in self._cards:
            return False
        
        # Remove card and metadata
        del self._cards[card_id]
        self._card_metadata.pop(card_id, None)
        
        # Remove associated simulations
        simulation_ids_to_remove = [
            sim_id for sim_id, sim in self._simulations.items()
            if sim.card_id == card_id
        ]
        for sim_id in simulation_ids_to_remove:
            del self._simulations[sim_id]
        
        # Remove associated reports
        self._reports.pop(card_id, None)
        
        logger.info(f"Removed model card {card_id} and associated data")
        return True
    
    def store_simulation_result(self, simulation_result: SimulationResult) -> str:
        """
        Store a simulation result.
        
        Args:
            simulation_result: The simulation result to store
            
        Returns:
            str: The simulation ID
        """
        simulation_id = simulation_result.simulation_id
        
        # Implement LRU for simulations too
        if len(self._simulations) >= self.max_cards * 2:  # Allow 2 simulations per card
            oldest_sim_id = next(iter(self._simulations))
            del self._simulations[oldest_sim_id]
            logger.info(f"Evicted oldest simulation {oldest_sim_id}")
        
        self._simulations[simulation_id] = simulation_result
        logger.info(f"Stored simulation result {simulation_id} for card {simulation_result.card_id}")
        
        return simulation_id
    
    def get_simulation_result(self, simulation_id: str) -> Optional[SimulationResult]:
        """
        Retrieve a simulation result by ID.
        
        Args:
            simulation_id: The simulation ID
            
        Returns:
            SimulationResult or None if not found
        """
        simulation = self._simulations.get(simulation_id)
        if simulation:
            # Move to end for LRU
            self._simulations.move_to_end(simulation_id)
        
        return simulation
    
    def get_latest_simulation_for_card(self, card_id: str) -> Optional[SimulationResult]:
        """
        Get the most recent simulation for a given card ID.
        
        Args:
            card_id: The card ID
            
        Returns:
            SimulationResult or None if not found
        """
        card_simulations = [
            sim for sim in self._simulations.values()
            if sim.card_id == card_id
        ]
        
        if not card_simulations:
            return None
        
        # Return the most recent one
        return max(card_simulations, key=lambda x: x.start_time)
    
    def list_simulations_for_card(self, card_id: str) -> List[SimulationResult]:
        """
        List all simulations for a given card ID.
        
        Args:
            card_id: The card ID
            
        Returns:
            List of simulation results
        """
        return [
            sim for sim in self._simulations.values()
            if sim.card_id == card_id
        ]
    
    def store_report(self, card_id: str, report_content: str) -> None:
        """
        Store a generated report.
        
        Args:
            card_id: The card ID
            report_content: The markdown report content
        """
        self._reports[card_id] = report_content
        logger.info(f"Stored report for card {card_id}")
    
    def get_report(self, card_id: str) -> Optional[str]:
        """
        Retrieve a stored report.
        
        Args:
            card_id: The card ID
            
        Returns:
            str: Report content or None if not found
        """
        return self._reports.get(card_id)
    
    def get_storage_stats(self) -> Dict[str, Any]:
        """
        Get storage statistics.
        
        Returns:
            Dict with storage stats
        """
        return {
            "cards_stored": len(self._cards),
            "simulations_stored": len(self._simulations),
            "reports_stored": len(self._reports),
            "max_capacity": self.max_cards,
            "memory_usage_estimate": self._estimate_memory_usage()
        }
    
    def _estimate_memory_usage(self) -> str:
        """Estimate memory usage (rough calculation)."""
        # Rough estimate based on object counts
        card_size = len(self._cards) * 1024  # ~1KB per card
        sim_size = len(self._simulations) * 5120  # ~5KB per simulation
        report_size = len(self._reports) * 10240  # ~10KB per report
        
        total_bytes = card_size + sim_size + report_size
        
        if total_bytes < 1024:
            return f"{total_bytes} B"
        elif total_bytes < 1024 * 1024:
            return f"{total_bytes / 1024:.1f} KB"
        else:
            return f"{total_bytes / (1024 * 1024):.1f} MB"
    
    def clear_all(self) -> None:
        """Clear all stored data (for testing)."""
        self._cards.clear()
        self._simulations.clear()
        self._reports.clear()
        self._card_metadata.clear()
        logger.info("Cleared all stored data")


class StorageService:
    """Storage service facade."""
    
    def __init__(self):
        # For now, use in-memory storage
        # In production, this could be swapped for database storage
        self._storage = InMemoryStorage()
    
    @property
    def storage(self) -> InMemoryStorage:
        """Get the underlying storage implementation."""
        return self._storage
    
    def health_check(self) -> Dict[str, Any]:
        """Health check for storage service."""
        try:
            stats = self._storage.get_storage_stats()
            return {
                "status": "healthy",
                "storage_type": "in_memory",
                "stats": stats
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e)
            }


# Global storage service instance
storage_service = StorageService()
