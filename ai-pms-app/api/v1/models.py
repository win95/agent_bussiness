"""
OpenAI v1 Model Management Endpoint
Provides model listing and details in OpenAI v1 format
"""

import time
import logging
from typing import Dict, Any

from fastapi import APIRouter, HTTPException
from models.api.openai_v1 import ModelList, ModelInfo, ErrorResponse
from core.config import settings

logger = logging.getLogger(__name__)

# Create router
model_router = APIRouter(tags=["OpenAI v1 Models"])


@model_router.get("/models", response_model=ModelList)
async def list_models():
    """
    List available models in OpenAI v1 format.
    Returns pms-agent model with appropriate metadata.
    """
    try:
        # In the future, this could be dynamic based on available LLM backends
        models = [
            ModelInfo(
                id="pms-agent",
                object="model",
                created=int(time.time()),
                owned_by="pms-agent-system"
            ),
            # Add additional model variants as needed
            ModelInfo(
                id="pms-agent-turbo",
                object="model", 
                created=int(time.time()),
                owned_by="pms-agent-system"
            ),
            ModelInfo(
                id="pms-agent-pro",
                object="model",
                created=int(time.time()),
                owned_by="pms-agent-system"
            )
        ]
        
        return ModelList(data=models)
        
    except Exception as e:
        logger.error(f"Error listing models: {e}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "message": "Failed to list models",
                    "type": "internal_server_error"
                }
            }
        )


@model_router.get("/models/{model_id}", 
                  response_model=ModelInfo,
                  responses={404: {"model": ErrorResponse}})
async def get_model(model_id: str):
    """
    Get details of a specific model.
    Returns model information for pms-agent system.
    """
    try:
        # Available models
        available_models = {
            "pms-agent": {
                "description": "Hotel AI standard model for general hotel operations",
                "capabilities": ["chat", "function_calling", "hotel_booking", "room_management"]
            },
            "pms-agent-turbo": {
                "description": "Hotel AI turbo model for fast responses",
                "capabilities": ["chat", "function_calling", "hotel_booking"]
            },
            "pms-agent-pro": {
                "description": "Hotel AI pro model with advanced capabilities",
                "capabilities": ["chat", "function_calling", "hotel_booking", "room_management", "analytics", "multilingual"]
            }
        }
        
        if model_id not in available_models:
            raise HTTPException(
                status_code=404,
                detail={
                    "error": {
                        "message": f"Model '{model_id}' not found",
                        "type": "model_not_found",
                        "param": "model_id"
                    }
                }
            )
        
        model_info = available_models[model_id]
        
        return ModelInfo(
            id=model_id,
            object="model",
            created=int(time.time()),
            owned_by="pms-agent-system"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting model {model_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "message": "Failed to get model information",
                    "type": "internal_server_error"
                }
            }
        )


@model_router.delete("/models/{model_id}", 
                    response_model=Dict[str, Any],
                    responses={404: {"model": ErrorResponse}})
async def delete_model(model_id: str):
    """
    Delete a model (placeholder - not implemented).
    Included for OpenAI v1 API compatibility.
    """
    raise HTTPException(
        status_code=404,
        detail={
            "error": {
                "message": f"Model deletion not supported for '{model_id}'",
                "type": "not_supported",
                "param": "model_id"
            }
        }
    )