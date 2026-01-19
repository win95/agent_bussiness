# app/api/routes/integrations.py
"""
API routes for communication tool integrations.
Provides endpoints for managing integrations, handling webhooks, and sending messages.
"""

import logging
from fastapi import APIRouter, HTTPException, Depends, Request, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, List
import json

# integration_manager and webhook_service removed - PostgreSQL-based
# from app.integrations.integration_manager import integration_manager
# from app.integrations.webhook_service import webhook_service
from app.infrastructure.integrations.models import Integration, IntegrationPlatform, IntegrationStatus, WebhookStatus

logger = logging.getLogger(__name__)

router = APIRouter()

# Note: integration_manager and webhook_service removed (PostgreSQL-based)
# This file now provides mock endpoints for integration testing
# In production, these would be reimplemented using Neo4j or in-memory storage

class MockIntegrationManager:
    """Mock integration manager for API endpoints"""
    
    async def list_all_integrations(self):
        return []
    
    async def get_integration_config(self, integration_id: int):
        return None
    
    async def register_integration(self, integration):
        return False
    
    async def update_integration(self, integration_id: int, updates):
        return False
    
    async def delete_integration(self, integration_id: int):
        return False
    
    async def test_integration(self, integration_id: int):
        return {"status": "success", "message": "Mock test successful"}
    
    async def get_active_integrations(self, platform=None):
        return []
    
    async def get_integration_stats(self):
        return {"total": 0, "active": 0, "inactive": 0}

class MockWebhookService:
    """Mock webhook service for API endpoints"""
    
    async def send_outgoing_message(self, integration_id, message, recipient):
        return {"status": "success", "message_id": "mock_id_123"}
    
    async def process_incoming_webhook(self, platform, headers, body):
        return {"status": "success", "processed": True}
    
    async def get_webhook_logs(self, integration_id=None, limit=None):
        return []
    
    async def retry_failed_webhooks(self):
        return {"retried": 0, "failed": 0}

# Mock instances
integration_manager = MockIntegrationManager()
webhook_service = MockWebhookService()


# Request/Response Models
class IntegrationCreateRequest(BaseModel):
    """Request model for creating new integration"""
    name: str = Field(..., description="Integration name")
    platform: str = Field(..., description="Platform type (slack, whatsapp, email, etc.)")
    config: Dict[str, Any] = Field(default_factory=dict, description="Platform-specific configuration")
    webhook_secret: Optional[str] = Field(None, description="Webhook secret for verification")
    webhook_url: Optional[str] = Field(None, description="Incoming webhook URL")
    event_types: List[str] = Field(default_factory=list, description="Event types to handle")
    filters: Dict[str, Any] = Field(default_factory=dict, description="Message filters")
    description: Optional[str] = Field(None, description="Integration description")


class IntegrationUpdateRequest(BaseModel):
    """Request model for updating integration"""
    name: Optional[str] = Field(None, description="Integration name")
    config: Optional[Dict[str, Any]] = Field(None, description="Platform-specific configuration")
    webhook_secret: Optional[str] = Field(None, description="Webhook secret for verification")
    webhook_url: Optional[str] = Field(None, description="Incoming webhook URL")
    event_types: Optional[List[str]] = Field(None, description="Event types to handle")
    filters: Optional[Dict[str, Any]] = Field(None, description="Message filters")
    description: Optional[str] = Field(None, description="Integration description")
    status: Optional[str] = Field(None, description="Integration status")


class MessageSendRequest(BaseModel):
    """Request model for sending outgoing message"""
    integration_id: int = Field(..., description="Integration ID to use for sending")
    recipient: str = Field(..., description="Message recipient")
    content: str = Field(..., description="Message content")
    message_type: str = Field(default="text", description="Message type (text, blocks, etc.)")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional metadata")
    source_type: str = Field(default="manual", description="Source type (manual, workflow, system)")
    source_id: Optional[str] = Field(None, description="Source identifier")


class BroadcastMessageRequest(BaseModel):
    """Request model for broadcasting message to multiple integrations"""
    message_data: Dict[str, Any] = Field(..., description="Standardized message data")
    integration_ids: Optional[List[int]] = Field(None, description="Specific integration IDs (empty = all active)")
    platforms: Optional[List[str]] = Field(None, description="Filter by platform types")


# Integration Management Endpoints
@router.get("/integrations")
async def list_integrations():
    """
    List all configured integrations.
    """
    try:
        integrations = await integration_manager.list_all_integrations()
        return {
            "status": "success",
            "data": integrations,
            "count": len(integrations)
        }
    except Exception as e:
        logger.error(f"Error listing integrations: {e}")
        raise HTTPException(status_code=500, detail="Failed to list integrations")


@router.get("/integrations/{integration_id}")
async def get_integration(integration_id: int):
    """
    Get specific integration configuration.
    """
    try:
        config = await integration_manager.get_integration_config(integration_id)
        if not config:
            raise HTTPException(status_code=404, detail="Integration not found")
        
        return {
            "status": "success",
            "data": config
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting integration {integration_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to get integration")


@router.post("/integrations")
async def create_integration(request: IntegrationCreateRequest):
    """
    Create a new integration configuration.
    """
    try:
        # Validate platform
        try:
            platform = IntegrationPlatform(request.platform)
        except ValueError:
            available_platforms = [p.value for p in IntegrationPlatform]
            raise HTTPException(
                status_code=400, 
                detail=f"Invalid platform '{request.platform}'. Available: {available_platforms}"
            )
        
        # Create integration object
        integration = Integration(
            name=request.name,
            platform=platform,
            config=request.config,
            webhook_secret=request.webhook_secret,
            webhook_url=request.webhook_url,
            event_types=request.event_types,
            filters=request.filters,
            description=request.description,
            status=IntegrationStatus.PENDING
        )
        
        # Register integration
        success = await integration_manager.register_integration(integration)
        if not success:
            raise HTTPException(status_code=400, detail="Failed to register integration")
        
        return {
            "status": "success",
            "message": "Integration created successfully",
            "data": {
                "id": integration.id,
                "name": integration.name,
                "platform": integration.platform.value,
                "status": integration.status.value
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating integration: {e}")
        raise HTTPException(status_code=500, detail="Failed to create integration")


@router.put("/integrations/{integration_id}")
async def update_integration(integration_id: int, request: IntegrationUpdateRequest):
    """
    Update an existing integration configuration.
    """
    try:
        # Prepare update data
        updates = {}
        for field, value in request.dict(exclude_unset=True).items():
            if field == "status":
                try:
                    updates[field] = IntegrationStatus(value)
                except ValueError:
                    available_statuses = [s.value for s in IntegrationStatus]
                    raise HTTPException(
                        status_code=400,
                        detail=f"Invalid status '{value}'. Available: {available_statuses}"
                    )
            elif field == "platform":
                try:
                    updates[field] = IntegrationPlatform(value)
                except ValueError:
                    available_platforms = [p.value for p in IntegrationPlatform]
                    raise HTTPException(
                        status_code=400,
                        detail=f"Invalid platform '{value}'. Available: {available_platforms}"
                    )
            else:
                updates[field] = value
        
        if not updates:
            raise HTTPException(status_code=400, detail="No updates provided")
        
        # Update integration
        success = await integration_manager.update_integration(integration_id, updates)
        if not success:
            raise HTTPException(status_code=404, detail="Integration not found")
        
        return {
            "status": "success",
            "message": "Integration updated successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating integration {integration_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to update integration")


@router.delete("/integrations/{integration_id}")
async def delete_integration(integration_id: int):
    """
    Delete an integration configuration.
    """
    try:
        success = await integration_manager.delete_integration(integration_id)
        if not success:
            raise HTTPException(status_code=404, detail="Integration not found")
        
        return {
            "status": "success",
            "message": "Integration deleted successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting integration {integration_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete integration")


@router.post("/integrations/{integration_id}/test")
async def test_integration(integration_id: int):
    """
    Test integration connectivity and configuration.
    """
    try:
        result = await integration_manager.test_integration(integration_id)
        
        return {
            "status": result["status"],
            "message": result["message"],
            "details": result.get("details", {})
        }
        
    except Exception as e:
        logger.error(f"Error testing integration {integration_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to test integration")


@router.post("/integrations/{integration_id}/activate")
async def activate_integration(integration_id: int):
    """
    Activate an integration.
    """
    try:
        success = await integration_manager.update_integration(
            integration_id, 
            {"status": IntegrationStatus.ACTIVE}
        )
        if not success:
            raise HTTPException(status_code=404, detail="Integration not found")
        
        return {
            "status": "success",
            "message": "Integration activated successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error activating integration {integration_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to activate integration")


@router.post("/integrations/{integration_id}/deactivate")
async def deactivate_integration(integration_id: int):
    """
    Deactivate an integration.
    """
    try:
        success = await integration_manager.deactivate_integration(integration_id)
        if not success:
            raise HTTPException(status_code=404, detail="Integration not found")
        
        return {
            "status": "success",
            "message": "Integration deactivated successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deactivating integration {integration_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to deactivate integration")


# Messaging Endpoints
@router.post("/integrations/send")
async def send_message(request: MessageSendRequest):
    """
    Send message through specific integration.
    """
    try:
        message_data = {
            "recipient": request.recipient,
            "content": request.content,
            "message_type": request.message_type,
            "metadata": request.metadata
        }
        
        result = await webhook_service.send_outgoing_message(
            request.integration_id,
            message_data,
            request.source_type,
            request.source_id
        )
        
        return {
            "status": result["status"],
            "message": result["message"],
            "data": {
                "integration_id": request.integration_id,
                "external_message_id": result.get("external_message_id"),
                "response": result.get("response", {})
            }
        }
        
    except Exception as e:
        logger.error(f"Error sending message: {e}")
        raise HTTPException(status_code=500, detail="Failed to send message")


@router.post("/integrations/broadcast")
async def broadcast_message(request: BroadcastMessageRequest):
    """
    Broadcast message to multiple integrations.
    """
    try:
        # Determine which integrations to use
        if request.integration_ids:
            # Use specific integrations
            integration_ids = request.integration_ids
        elif request.platforms:
            # Use all integrations of specified platforms
            integration_ids = []
            for platform_str in request.platforms:
                try:
                    platform = IntegrationPlatform(platform_str)
                    handlers = await integration_manager.get_active_integrations(platform)
                    integration_ids.extend([handler.integration_id for handler in handlers])
                except ValueError:
                    logger.warning(f"Unknown platform: {platform_str}")
        else:
            # Use all active integrations
            handlers = await integration_manager.get_active_integrations()
            integration_ids = [handler.integration_id for handler in handlers]
        
        if not integration_ids:
            return {
                "status": "warning",
                "message": "No active integrations found for broadcasting"
            }
        
        # Send to each integration
        results = []
        for integration_id in integration_ids:
            try:
                result = await webhook_service.send_outgoing_message(
                    integration_id,
                    request.message_data
                )
                results.append({
                    "integration_id": integration_id,
                    "status": result["status"],
                    "message": result["message"],
                    "external_message_id": result.get("external_message_id")
                })
            except Exception as e:
                results.append({
                    "integration_id": integration_id,
                    "status": "error",
                    "message": str(e),
                    "external_message_id": None
                })
        
        # Count successes and failures
        success_count = sum(1 for r in results if r["status"] == "success")
        total_count = len(results)
        
        return {
            "status": "success",
            "message": f"Broadcast completed: {success_count}/{total_count} successful",
            "data": {
                "total_sent": total_count,
                "successful": success_count,
                "failed": total_count - success_count,
                "results": results
            }
        }
        
    except Exception as e:
        logger.error(f"Error broadcasting message: {e}")
        raise HTTPException(status_code=500, detail="Failed to broadcast message")


# Webhook Endpoints
@router.post("/webhook/{integration_id}")
async def handle_webhook(integration_id: int, request: Request, background_tasks: BackgroundTasks):
    """
    Handle incoming webhook from external system.
    """
    try:
        # Get request data
        headers = dict(request.headers)
        body = await request.body()
        
        # Process webhook
        result = await webhook_service.process_incoming_webhook(
            integration_id, headers, body
        )
        
        # Handle special Slack URL verification
        if result.get("data", {}).get("event_type") == "url_verification":
            challenge = result["data"].get("challenge")
            if challenge:
                return JSONResponse(content={"challenge": challenge})
        
        # Queue background processing for successful webhooks
        if result["status"] == "success":
            background_tasks.add_task(
                _process_webhook_message,
                integration_id,
                result.get("data", {})
            )
        
        return {
            "status": result["status"],
            "message": result["message"]
        }
        
    except Exception as e:
        logger.error(f"Error handling webhook: {e}")
        raise HTTPException(status_code=500, detail="Failed to process webhook")


@router.get("/webhooks/logs")
async def get_webhook_logs(
    integration_id: Optional[int] = None,
    status: Optional[str] = None,
    limit: int = 100,
    offset: int = 0
):
    """
    Get webhook delivery logs.
    """
    try:
        # Parse status
        webhook_status = None
        if status:
            try:
                webhook_status = WebhookStatus(status)
            except ValueError:
                available_statuses = [s.value for s in WebhookStatus]
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid status '{status}'. Available: {available_statuses}"
                )
        
        logs = await webhook_service.get_webhook_logs(
            integration_id=integration_id,
            status=webhook_status,
            limit=limit,
            offset=offset
        )
        
        return {
            "status": "success",
            "data": logs,
            "count": len(logs)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting webhook logs: {e}")
        raise HTTPException(status_code=500, detail="Failed to get webhook logs")


@router.post("/webhooks/retry-failed")
async def retry_failed_webhooks():
    """
    Retry failed webhooks that are due for retry.
    """
    try:
        retry_count = await webhook_service.retry_failed_webhooks()
        
        return {
            "status": "success",
            "message": f"Retried {retry_count} failed webhooks",
            "data": {
                "retried_count": retry_count
            }
        }
        
    except Exception as e:
        logger.error(f"Error retrying failed webhooks: {e}")
        raise HTTPException(status_code=500, detail="Failed to retry webhooks")


# Monitoring and Statistics
@router.get("/integrations/stats")
async def get_integration_stats():
    """
    Get integration statistics.
    """
    try:
        stats = await integration_manager.get_integration_stats()
        
        return {
            "status": "success",
            "data": stats
        }
        
    except Exception as e:
        logger.error(f"Error getting integration stats: {e}")
        raise HTTPException(status_code=500, detail="Failed to get statistics")


@router.get("/platforms")
async def get_supported_platforms():
    """
    Get list of supported platforms and their capabilities.
    """
    try:
        platforms = {}
        for platform in IntegrationPlatform:
            platforms[platform.value] = {
                "name": platform.value.title(),
                "description": f"{platform.value.title()} integration"
            }
        
        return {
            "status": "success",
            "data": platforms
        }
        
    except Exception as e:
        logger.error(f"Error getting supported platforms: {e}")
        raise HTTPException(status_code=500, detail="Failed to get platforms")


# Background task for processing webhook messages
async def _process_webhook_message(integration_id: int, message_data: Dict[str, Any]):
    """
    Background task to process incoming webhook messages.
    This could trigger workflows, update databases, etc.
    """
    try:
        logger.info(f"Processing webhook message from integration {integration_id}")
        
        # Here you could:
        # - Trigger workflows based on message content
        # - Update chat history
        # - Send notifications
        # - Update agent status
        
        # For now, just log the message
        logger.debug(f"Webhook message data: {message_data}")
        
    except Exception as e:
        logger.error(f"Error processing webhook message: {e}")