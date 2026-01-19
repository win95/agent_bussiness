# app/integrations/base_integration.py
"""
Base abstract class for all communication tool integrations.
Defines common interface and shared functionality for handling incoming
and outgoing messages across different platforms.
"""

import logging
import hmac
import hashlib
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from datetime import datetime

from app.integrations.models import Integration, WebhookLog, MessageDelivery, WebhookStatus

logger = logging.getLogger(__name__)


class BaseIntegration(ABC):
    """
    Abstract base class for communication platform integrations.
    All platform-specific integrations should inherit from this class.
    """

    def __init__(self, integration_config: Integration):
        """
        Initialize integration with configuration.
        
        Args:
            integration_config: Database model with integration settings
        """
        self.config = integration_config
        self.platform = integration_config.platform
        self.webhook_secret = integration_config.webhook_secret
        self.integration_id = integration_config.id
        self.name = integration_config.name
        logger.info(f"Initialized {self.platform.value} integration: {self.name}")

    @abstractmethod
    async def validate_incoming_webhook(self, headers: Dict[str, str], body: bytes) -> bool:
        """
        Validate incoming webhook signature/authenticity.
        
        Args:
            headers: HTTP headers from webhook request
            body: Raw request body bytes
            
        Returns:
            True if webhook is authentic, False otherwise
        """
        pass

    @abstractmethod
    async def parse_incoming_message(self, headers: Dict[str, str], body: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parse incoming webhook payload into standardized message format.
        
        Args:
            headers: HTTP headers from webhook request
            body: Parsed JSON payload from webhook
            
        Returns:
            Standardized message dictionary with keys:
            - sender: Who sent the message
            - recipient: Who received the message  
            - content: Message content
            - timestamp: When message was sent
            - message_type: Type of message (text, image, file, etc.)
            - platform_metadata: Platform-specific data
        """
        pass

    @abstractmethod
    async def format_outgoing_message(self, message_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Format message data for platform-specific outbound delivery.
        
        Args:
            message_data: Standardized message data
            
        Returns:
            Platform-specific request payload for webhook/API call
        """
        pass

    @abstractmethod
    async def send_message(self, formatted_message: Dict[str, Any]) -> Dict[str, Any]:
        """
        Send formatted message to platform API/webhook.
        
        Args:
            formatted_message: Platform-formatted message data
            
        Returns:
            Response data from platform including message ID
        """
        pass

    async def process_incoming_webhook(
        self, 
        headers: Dict[str, str], 
        body: bytes,
        webhook_log: Optional[WebhookLog] = None
    ) -> Dict[str, Any]:
        """
        Process incoming webhook end-to-end.
        
        Args:
            headers: HTTP headers from webhook request
            body: Raw request body bytes
            webhook_log: Optional log entry to update
            
        Returns:
            Processing result with status and data
        """
        try:
            # Validate webhook authenticity
            is_valid = await self.validate_incoming_webhook(headers, body)
            if not is_valid:
                logger.warning(f"Invalid webhook signature for {self.platform.value} integration")
                return {
                    "status": "error",
                    "message": "Invalid webhook signature",
                    "platform": self.platform.value
                }

            # Parse JSON body
            import json
            try:
                body_data = json.loads(body.decode('utf-8')) if isinstance(body, bytes) else body
            except json.JSONDecodeError as e:
                logger.error(f"Invalid JSON in webhook body: {e}")
                return {
                    "status": "error", 
                    "message": "Invalid JSON payload",
                    "platform": self.platform.value
                }

            # Parse platform-specific message
            parsed_message = await self.parse_incoming_message(headers, body_data)
            
            # Add platform metadata
            parsed_message.update({
                "integration_id": self.integration_id,
                "platform": self.platform.value,
                "processed_at": datetime.utcnow().isoformat()
            })

            logger.info(f"Successfully processed incoming {self.platform.value} message")
            return {
                "status": "success",
                "message": "Webhook processed successfully",
                "platform": self.platform.value,
                "data": parsed_message
            }

        except Exception as e:
            logger.error(f"Error processing webhook for {self.platform.value}: {e}")
            return {
                "status": "error",
                "message": f"Processing error: {str(e)}",
                "platform": self.platform.value
            }

    async def process_outgoing_message(
        self, 
        message_data: Dict[str, Any],
        delivery_record: Optional[MessageDelivery] = None
    ) -> Dict[str, Any]:
        """
        Process outgoing message end-to-end.
        
        Args:
            message_data: Standardized message data
            delivery_record: Optional delivery record to update
            
        Returns:
            Delivery result with status and response data
        """
        try:
            # Format message for platform
            formatted_message = await self.format_outgoing_message(message_data)
            
            # Send to platform
            response = await self.send_message(formatted_message)
            
            # Extract platform message ID if available
            external_message_id = self._extract_message_id(response)
            
            logger.info(f"Successfully sent {self.platform.value} message: {external_message_id}")
            return {
                "status": "success",
                "message": "Message sent successfully",
                "platform": self.platform.value,
                "external_message_id": external_message_id,
                "response": response
            }

        except Exception as e:
            logger.error(f"Error sending {self.platform.value} message: {e}")
            return {
                "status": "error",
                "message": f"Send error: {str(e)}",
                "platform": self.platform.value
            }

    def _extract_message_id(self, response: Dict[str, Any]) -> Optional[str]:
        """
        Extract platform-specific message ID from response.
        Override in subclasses for platform-specific logic.
        
        Args:
            response: Response from platform API
            
        Returns:
            Platform message ID or None if not found
        """
        # Default implementation - look for common field names
        for field in ['message_id', 'id', 'message', 'msg_id']:
            if field in response:
                return str(response[field])
        return None

    def _verify_hmac_signature(self, body: bytes, signature: str, secret: str) -> bool:
        """
        Verify HMAC signature (common for many platforms).
        
        Args:
            body: Raw request body
            signature: Signature from headers
            secret: Secret key for verification
            
        Returns:
            True if signature is valid
        """
        if not signature or not secret:
            return False
            
        try:
            # Remove prefix if present (e.g., "sha256=")
            if '=' in signature:
                signature = signature.split('=', 1)[1]
                
            expected_signature = hmac.new(
                secret.encode('utf-8'),
                body,
                hashlib.sha256
            ).hexdigest()
            
            return hmac.compare_digest(signature, expected_signature)
            
        except Exception as e:
            logger.error(f"Error verifying HMAC signature: {e}")
            return False

    def get_platform_config(self, key: str, default: Any = None) -> Any:
        """
        Get platform-specific configuration value.
        
        Args:
            key: Configuration key
            default: Default value if key not found
            
        Returns:
            Configuration value or default
        """
        return self.config.config.get(key, default)

    def is_event_enabled(self, event_type: str) -> bool:
        """
        Check if specific event type is enabled for this integration.
        
        Args:
            event_type: Event type to check
            
        Returns:
            True if event is enabled
        """
        return event_type in self.config.event_types

    def apply_message_filters(self, message_data: Dict[str, Any]) -> bool:
        """
        Apply configured filters to determine if message should be processed.
        
        Args:
            message_data: Message data to filter
            
        Returns:
            True if message passes all filters
        """
        filters = self.config.filters or {}
        
        # Check sender filters
        if 'allowed_senders' in filters:
            if message_data.get('sender') not in filters['allowed_senders']:
                return False
                
        # Check content filters
        if 'blocked_keywords' in filters:
            content = message_data.get('content', '').lower()
            for keyword in filters['blocked_keywords']:
                if keyword.lower() in content:
                    return False
                    
        # Check time filters
        if 'active_hours' in filters:
            current_hour = datetime.utcnow().hour
            start_hour, end_hour = filters['active_hours']
            if not (start_hour <= current_hour <= end_hour):
                return False
                
        return True

    def __repr__(self):
        return f"<{self.__class__.__name__} {self.name} ({self.platform.value})>"