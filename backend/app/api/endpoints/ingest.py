"""
Model card ingestion endpoints.
Handles upload and validation of YAML/JSON model cards.
"""
import json
import yaml
from fastapi import APIRouter, UploadFile, File, HTTPException, Form
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from typing import Optional
import logging

from app.models.model_card import ModelCard
from app.services.storage import storage_service

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/ingest/model_card")
async def ingest_model_card(
    file: UploadFile = File(..., description="Model card file (YAML or JSON)"),
    validate_only: bool = Form(False, description="Only validate, don't store")
):
    """
    Ingest a model card from uploaded YAML or JSON file.
    
    Args:
        file: Uploaded model card file
        validate_only: If True, only validate without storing
        
    Returns:
        Dict with card_id and validation status
    """
    try:
        # Validate file type
        if not file.filename:
            raise HTTPException(status_code=400, detail="No filename provided")
        
        file_extension = file.filename.lower().split('.')[-1]
        if file_extension not in ['yaml', 'yml', 'json']:
            raise HTTPException(
                status_code=400, 
                detail=f"Unsupported file format: {file_extension}. Supported: yaml, yml, json"
            )
        
        # Read file content
        content = await file.read()
        if not content:
            raise HTTPException(status_code=400, detail="File is empty")
        
        # Parse based on file type
        try:
            if file_extension in ['yaml', 'yml']:
                raw_data = yaml.safe_load(content.decode('utf-8'))
            else:  # json
                raw_data = json.loads(content.decode('utf-8'))
        except (yaml.YAMLError, json.JSONDecodeError) as e:
            raise HTTPException(
                status_code=400, 
                detail=f"Failed to parse {file_extension.upper()} file: {str(e)}"
            )
        
        if not isinstance(raw_data, dict):
            raise HTTPException(
                status_code=400, 
                detail="Model card must be a JSON object or YAML mapping"
            )
        
        # Validate against ModelCard schema
        try:
            model_card = ModelCard(**raw_data)
        except ValidationError as e:
            error_details = []
            for error in e.errors():
                field = ".".join(str(x) for x in error["loc"])
                error_details.append(f"{field}: {error['msg']}")
            
            raise HTTPException(
                status_code=422,
                detail={
                    "message": "Model card validation failed",
                    "errors": error_details,
                    "raw_errors": e.errors()
                }
            )
        
        # If validation only, return success without storing
        if validate_only:
            return {
                "status": "valid",
                "message": "Model card validation successful",
                "model_name": model_card.model_name,
                "model_type": model_card.model_type,
                "validation_only": True
            }
        
        # Store the model card
        card_id = storage_service.storage.store_model_card(model_card)
        
        logger.info(f"Successfully ingested model card: {model_card.model_name} (ID: {card_id})")
        
        return {
            "status": "success",
            "message": "Model card ingested successfully",
            "card_id": card_id,
            "model_name": model_card.model_name,
            "model_type": model_card.model_type,
            "owner": model_card.owner,
            "business_unit": model_card.business_unit
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error during ingestion: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error during ingestion: {str(e)}"
        )


@router.post("/ingest/model_card/json")
async def ingest_model_card_json(model_card_data: dict):
    """
    Ingest a model card from JSON payload.
    
    Args:
        model_card_data: Model card data as JSON object
        
    Returns:
        Dict with card_id and validation status
    """
    try:
        # Validate against ModelCard schema
        try:
            model_card = ModelCard(**model_card_data)
        except ValidationError as e:
            error_details = []
            for error in e.errors():
                field = ".".join(str(x) for x in error["loc"])
                error_details.append(f"{field}: {error['msg']}")
            
            raise HTTPException(
                status_code=422,
                detail={
                    "message": "Model card validation failed",
                    "errors": error_details
                }
            )
        
        # Store the model card
        card_id = storage_service.storage.store_model_card(model_card)
        
        logger.info(f"Successfully ingested JSON model card: {model_card.model_name} (ID: {card_id})")
        
        return {
            "status": "success",
            "message": "Model card ingested successfully",
            "card_id": card_id,
            "model_name": model_card.model_name,
            "model_type": model_card.model_type,
            "owner": model_card.owner,
            "business_unit": model_card.business_unit
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error during JSON ingestion: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error during ingestion: {str(e)}"
        )


@router.get("/ingest/cards")
async def list_model_cards():
    """
    List all ingested model cards.
    
    Returns:
        List of model card summaries
    """
    try:
        cards = storage_service.storage.list_model_cards()
        return {
            "status": "success",
            "count": len(cards),
            "cards": cards
        }
    except Exception as e:
        logger.error(f"Error listing model cards: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve model cards"
        )


@router.delete("/ingest/cards/{card_id}")
async def delete_model_card(card_id: str):
    """
    Delete a model card and all associated data.
    
    Args:
        card_id: Model card ID to delete
        
    Returns:
        Deletion confirmation
    """
    try:
        # Check if card exists
        existing_card = storage_service.storage.get_model_card(card_id)
        if not existing_card:
            raise HTTPException(
                status_code=404,
                detail=f"Model card {card_id} not found"
            )
        
        # Delete the card and associated data
        success = storage_service.storage.remove_model_card(card_id)
        
        if success:
            logger.info(f"Successfully deleted model card {card_id}: {existing_card.model_name}")
            return {
                "status": "success",
                "message": f"Model card '{existing_card.model_name}' deleted successfully",
                "card_id": card_id,
                "model_name": existing_card.model_name
            }
        else:
            raise HTTPException(
                status_code=500,
                detail="Failed to delete model card"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting model card {card_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete model card: {str(e)}"
        )


@router.get("/ingest/cards/{card_id}")
async def get_model_card(card_id: str):
    """
    Retrieve a specific model card by ID.
    
    Args:
        card_id: The card ID to retrieve
        
    Returns:
        Model card data
    """
    try:
        model_card = storage_service.storage.get_model_card(card_id)
        
        if not model_card:
            raise HTTPException(
                status_code=404,
                detail=f"Model card with ID {card_id} not found"
            )
        
        return {
            "status": "success",
            "card_id": card_id,
            "model_card": model_card.dict()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving model card {card_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve model card"
        )


@router.delete("/ingest/cards/{card_id}")
async def delete_model_card(card_id: str):
    """
    Delete a model card and associated data.
    
    Args:
        card_id: The card ID to delete
        
    Returns:
        Deletion status
    """
    try:
        success = storage_service.storage.remove_model_card(card_id)
        
        if not success:
            raise HTTPException(
                status_code=404,
                detail=f"Model card with ID {card_id} not found"
            )
        
        return {
            "status": "success",
            "message": f"Model card {card_id} deleted successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting model card {card_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="Failed to delete model card"
        )
