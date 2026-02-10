"""
OpenAI v1 Model Management Endpoint
Provides model listing and details in OpenAI v1 format
"""

import time
import logging
from typing import Dict, Any

from fastapi import APIRouter, HTTPException
from models.api.openai_v1 import ModelList, ModelInfo, ErrorResponse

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
        # Get current LLM provider and model information
        try:
            from workflows.dynamic.dispatcher import get_current_provider, get_available_providers

            current_provider = get_current_provider()
            available_providers = get_available_providers()
        except ImportError:
            current_provider = "unknown"
            available_providers = []

        # Dynamic models based on available LLM providers
        models = [
            ModelInfo(
                id="pms-agent",
                object="model",
                created=int(time.time()),
                owned_by=f"pms-agent-system ({current_provider})",
            ),
            # Add provider-specific models
            ModelInfo(
                id=f"pms-agent-{current_provider}",
                object="model",
                created=int(time.time()),
                owned_by=f"pms-agent-{current_provider}",
            ),
        ]

        # Add model variants for each available provider
        for provider in available_providers:
            if provider != current_provider:
                models.append(
                    ModelInfo(
                        id=f"pms-agent-{provider}",
                        object="model",
                        created=int(time.time()),
                        owned_by=f"pms-agent-{provider}",
                    )
                )

        return ModelList(data=models)

    except Exception as e:
        logger.error(f"Error listing models: {e}")
        raise HTTPException(
            status_code=500, detail={"error": {"message": "Failed to list models", "type": "internal_server_error"}}
        )


@model_router.get("/models/{model_id}", response_model=ModelInfo, responses={404: {"model": ErrorResponse}})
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
                "capabilities": ["chat", "function_calling", "hotel_booking", "room_management"],
            },
            "pms-agent-turbo": {
                "description": "Hotel AI turbo model for fast responses",
                "capabilities": ["chat", "function_calling", "hotel_booking"],
            },
            "pms-agent-pro": {
                "description": "Hotel AI pro model with advanced capabilities",
                "capabilities": [
                    "chat",
                    "function_calling",
                    "hotel_booking",
                    "room_management",
                    "analytics",
                    "multilingual",
                ],
            },
        }

        if model_id not in available_models:
            raise HTTPException(
                status_code=404,
                detail={
                    "error": {
                        "message": f"Model '{model_id}' not found",
                        "type": "model_not_found",
                        "param": "model_id",
                    }
                },
            )

        available_models[model_id]

        return ModelInfo(id=model_id, object="model", created=int(time.time()), owned_by="pms-agent-system")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting model {model_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail={"error": {"message": "Failed to get model information", "type": "internal_server_error"}},
        )


@model_router.delete("/models/{model_id}", response_model=Dict[str, Any], responses={404: {"model": ErrorResponse}})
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
                "param": "model_id",
            }
        },
    )
