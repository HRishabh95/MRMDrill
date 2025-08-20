"""
Report generation endpoints for MRM Drill.
Generates markdown audit reports from simulation results.
"""
from fastapi import APIRouter, HTTPException, Query, Response
from fastapi.responses import PlainTextResponse
from typing import Optional
import logging

from app.services.storage import storage_service
from app.services.report_generator import report_generator

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/report/{card_id}")
async def get_audit_report(
    card_id: str,
    format: str = Query("json", description="Response format: json or markdown"),
    regenerate: bool = Query(False, description="Force regeneration of report")
):
    """
    Generate or retrieve audit report for a model card.
    
    Args:
        card_id: Model card ID
        format: Response format (json or markdown)
        regenerate: Force regeneration even if cached report exists
        
    Returns:
        Audit report in requested format
    """
    try:
        # Check if report exists and regeneration not forced
        if not regenerate:
            existing_report = storage_service.storage.get_report(card_id)
            if existing_report:
                logger.info(f"Returning cached report for card {card_id}")
                if format == "markdown":
                    return PlainTextResponse(
                        content=existing_report,
                        media_type="text/markdown",
                        headers={"Content-Disposition": f"attachment; filename=audit_report_{card_id}.md"}
                    )
                else:
                    return {
                        "status": "success",
                        "card_id": card_id,
                        "report": existing_report,
                        "source": "cached"
                    }
        
        # Retrieve model card
        model_card = storage_service.storage.get_model_card(card_id)
        if not model_card:
            raise HTTPException(
                status_code=404,
                detail=f"Model card {card_id} not found"
            )
        
        # Get latest simulation result
        simulation_result = storage_service.storage.get_latest_simulation_for_card(card_id)
        if not simulation_result:
            raise HTTPException(
                status_code=404,
                detail=f"No simulation results found for card {card_id}. Run a simulation first."
            )
        
        if simulation_result.status != "completed":
            raise HTTPException(
                status_code=400,
                detail=f"Simulation for card {card_id} is not completed (status: {simulation_result.status})"
            )
        
        # Generate report
        logger.info(f"Generating report for card {card_id}")
        report_content = report_generator.generate_report(model_card, simulation_result)
        
        # Store generated report
        storage_service.storage.store_report(card_id, report_content)
        
        # Return in requested format
        if format == "markdown":
            return PlainTextResponse(
                content=report_content,
                media_type="text/markdown",
                headers={"Content-Disposition": f"attachment; filename=audit_report_{card_id}.md"}
            )
        else:
            return {
                "status": "success",
                "card_id": card_id,
                "model_name": model_card.model_name,
                "simulation_id": simulation_result.simulation_id,
                "overall_score": simulation_result.overall_score,
                "risk_rating": simulation_result.risk_rating.value if simulation_result.risk_rating else None,
                "report": report_content,
                "source": "generated"
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating report for card {card_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate report: {str(e)}"
        )


@router.get("/report/{card_id}/download")
async def download_audit_report(card_id: str):
    """
    Download audit report as markdown file.
    
    Args:
        card_id: Model card ID
        
    Returns:
        Markdown file download
    """
    try:
        # Get or generate report
        report_content = None
        
        # Try cached report first
        existing_report = storage_service.storage.get_report(card_id)
        if existing_report:
            report_content = existing_report
        else:
            # Generate new report
            model_card = storage_service.storage.get_model_card(card_id)
            if not model_card:
                raise HTTPException(
                    status_code=404,
                    detail=f"Model card {card_id} not found"
                )
            
            simulation_result = storage_service.storage.get_latest_simulation_for_card(card_id)
            if not simulation_result or simulation_result.status != "completed":
                raise HTTPException(
                    status_code=404,
                    detail=f"No completed simulation found for card {card_id}"
                )
            
            report_content = report_generator.generate_report(model_card, simulation_result)
            storage_service.storage.store_report(card_id, report_content)
        
        # Return as downloadable file
        filename = f"mrm_audit_report_{model_card.model_name.replace(' ', '_')}_{card_id[:8]}.md"
        
        return Response(
            content=report_content,
            media_type="text/markdown",
            headers={
                "Content-Disposition": f"attachment; filename={filename}",
                "Content-Type": "text/markdown; charset=utf-8"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error downloading report for card {card_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to download report: {str(e)}"
        )


@router.get("/report/simulation/{simulation_id}")
async def get_report_by_simulation(
    simulation_id: str,
    format: str = Query("json", description="Response format: json or markdown")
):
    """
    Generate report for a specific simulation.
    
    Args:
        simulation_id: Simulation ID
        format: Response format (json or markdown)
        
    Returns:
        Audit report for the simulation
    """
    try:
        # Get simulation result
        simulation_result = storage_service.storage.get_simulation_result(simulation_id)
        if not simulation_result:
            raise HTTPException(
                status_code=404,
                detail=f"Simulation {simulation_id} not found"
            )
        
        if simulation_result.status != "completed":
            raise HTTPException(
                status_code=400,
                detail=f"Simulation {simulation_id} is not completed"
            )
        
        # Get model card
        model_card = storage_service.storage.get_model_card(simulation_result.card_id)
        if not model_card:
            raise HTTPException(
                status_code=404,
                detail=f"Model card {simulation_result.card_id} not found"
            )
        
        # Generate report
        report_content = report_generator.generate_report(model_card, simulation_result)
        
        if format == "markdown":
            return PlainTextResponse(
                content=report_content,
                media_type="text/markdown",
                headers={"Content-Disposition": f"attachment; filename=audit_report_{simulation_id}.md"}
            )
        else:
            return {
                "status": "success",
                "simulation_id": simulation_id,
                "card_id": simulation_result.card_id,
                "model_name": model_card.model_name,
                "overall_score": simulation_result.overall_score,
                "risk_rating": simulation_result.risk_rating.value if simulation_result.risk_rating else None,
                "report": report_content
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating report for simulation {simulation_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate report: {str(e)}"
        )


@router.get("/reports")
async def list_available_reports():
    """
    List all available reports.
    
    Returns:
        List of cards with available reports
    """
    try:
        # Get all model cards
        cards = storage_service.storage.list_model_cards()
        
        # Check which have reports or completed simulations
        available_reports = []
        for card_info in cards:
            card_id = card_info["card_id"]
            
            # Check for cached report
            has_cached_report = storage_service.storage.get_report(card_id) is not None
            
            # Check for completed simulation
            latest_sim = storage_service.storage.get_latest_simulation_for_card(card_id)
            has_completed_simulation = (
                latest_sim is not None and 
                latest_sim.status == "completed"
            )
            
            if has_cached_report or has_completed_simulation:
                available_reports.append({
                    "card_id": card_id,
                    "model_name": card_info["model_name"],
                    "model_type": card_info["model_type"],
                    "owner": card_info["owner"],
                    "has_cached_report": has_cached_report,
                    "has_completed_simulation": has_completed_simulation,
                    "latest_simulation_id": latest_sim.simulation_id if latest_sim else None,
                    "overall_score": latest_sim.overall_score if latest_sim else None,
                    "risk_rating": (
                        latest_sim.risk_rating.value if latest_sim and latest_sim.risk_rating 
                        else None
                    )
                })
        
        return {
            "status": "success",
            "count": len(available_reports),
            "reports": available_reports
        }
        
    except Exception as e:
        logger.error(f"Error listing available reports: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="Failed to list available reports"
        )
