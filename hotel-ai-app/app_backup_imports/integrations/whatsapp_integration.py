# app/integrations/whatsapp_integration.py
"""
WhatsApp integration using WhatsApp Business API.
Handles WhatsApp webhook events and outgoing messages.
"""

import logging
import json
import httpx
from typing import Dict, Any, Optional
from datetime import datetime

from app.integrations.base_integration import BaseIntegration
from app.integrations.models import IntegrationPlatform

logger = logging.getLogger(__name__)


class WhatsAppIntegration(BaseIntegration):
    """
    WhatsApp platform integration using WhatsApp Business API.
    Supports:
    - Incoming messages from WhatsApp
    - Outgoing messages via WhatsApp API
    - Message status updates
    """

    async def validate_incoming_webhook(self, headers: Dict[str, str], body: bytes) -> bool:
        """
        Validate WhatsApp webhook using verify token.
        
        Args:
            headers: HTTP headers from webhook request
            body: Raw request body bytes
            
        Returns:
            True if webhook is valid
        """
        # For WhatsApp, verification is typically done with a verify token
        # during webhook setup, not on every request
        
        # Check for required headers
        if not headers.get('X-Hub-Signature-256'):
            logger.warning("Missing WhatsApp signature header")
            return False
        
        verify_token = self.get_platform_config('verify_token')
        if not verify_token:
            logger.warning("WhatsApp verify token not configured")
            return False
        
        # Verify webhook signature
        signature = headers['X-Hub-Signature-256']
        if not signature.startswith('sha256='):
            logger.warning("Invalid WhatsApp signature format")
            return False
        
        signature = signature[7:]  # Remove 'sha256=' prefix
        
        return self._verify_hmac_signature(
            body,
            signature,
            verify_token
        )

    async def parse_incoming_message(self, headers: Dict[str, str], body: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parse WhatsApp webhook payload into standardized message format.
        
        Args:
            headers: HTTP headers (not used for WhatsApp)
            body: WhatsApp webhook payload
            
        Returns:
            Standardized message dictionary
        """
        object_type = body.get('object', '')
        
        if object_type == 'page':
            # Facebook Page webhook (WhatsApp uses this format)
            entries = body.get('entry', [])
            for entry in entries:
                changes = entry.get('changes', [])
                for change in changes:
                    if change.get('field') == 'messages':
                        messages = change.get('value', {}).get('messages', [])
                        for message in messages:
                            if message.get('type') == 'text':
                                return self._parse_text_message(message, entry)
                            elif message.get('type') == 'image':
                                return self._parse_media_message(message, entry, 'image')
                            elif message.get('type') == 'audio':
                                return self._parse_media_message(message, entry, 'audio')
                            elif message.get('type') == 'video':
                                return self._parse_media_message(message, entry, 'video')
                            elif message.get('type') == 'document':
                                return self._parse_media_message(message, entry, 'document')
                            elif message.get('type') == 'location':
                                return self._parse_location_message(message, entry)
                            elif message.get('type') == 'interactive':
                                return self._parse_interactive_message(message, entry)
                    
                    elif change.get('field') == 'messaging_postbacks':
                        postbacks = change.get('value', {}).get('postback', {})
                        if postbacks:
                            return self._parse_postback_message(postbacks, entry)
        
        # Handle webhook verification
        elif object_type == 'user':
            # User-related events (profile updates, etc.)
            return {
                "event_type": "user_update",
                "sender": "system",
                "recipient": "whatsapp_bot",
                "content": "User profile update",
                "timestamp": datetime.utcnow().isoformat(),
                "message_type": "system",
                "platform_metadata": body
            }
        
        # Default response for unhandled events
        return {
            "event_type": "unhandled",
            "sender": "unknown",
            "recipient": "whatsapp_bot",
            "content": f"Unhandled WhatsApp event: {object_type}",
            "timestamp": datetime.utcnow().isoformat(),
            "message_type": "system",
            "platform_metadata": body
        }

    async def format_outgoing_message(self, message_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Format message data for WhatsApp API delivery.
        
        Args:
            message_data: Standardized message data
            
        Returns:
            WhatsApp API request payload
        """
        recipient = message_data.get('recipient', '')
        content = message_data.get('content', '')
        message_type = message_data.get('message_type', 'text')
        
        # Base payload structure
        payload = {
            "messaging_product": "whatsapp",
            "to": recipient,
            "type": message_type
        }
        
        if message_type == 'text':
            payload['text'] = {
                "body": content
            }
        elif message_type == 'template':
            template_name = message_data.get('template_name')
            template_vars = message_data.get('template_variables', {})
            payload['template'] = {
                "name": template_name,
                "language": {"code": "en"},
                "components": [
                    {
                        "type": "body",
                        "parameters": [
                            {"type": "text", "text": var} 
                            for var in template_vars.values()
                        ]
                    }
                ]
            }
        elif message_type == 'image':
            image_url = message_data.get('media_url')
            caption = message_data.get('caption', '')
            payload['image'] = {
                "link": image_url,
                "caption": caption
            }
        elif message_type == 'document':
            doc_url = message_data.get('media_url')
            filename = message_data.get('filename', 'document')
            payload['document'] = {
                "link": doc_url,
                "filename": filename
            }
        elif message_type == 'location':
            location = message_data.get('location', {})
            payload['location'] = {
                "latitude": location.get('latitude'),
                "longitude": location.get('longitude'),
                "name": location.get('name', ''),
                "address": location.get('address', '')
            }
        elif message_type == 'interactive':
            interactive = message_data.get('interactive', {})
            payload['interactive'] = interactive
        
        # Add optional context for replies
        if 'context_message_id' in message_data:
            payload['context'] = {
                "message_id": message_data['context_message_id']
            }
        
        return payload

    async def send_message(self, formatted_message: Dict[str, Any]) -> Dict[str, Any]:
        """
        Send message to WhatsApp via Business API.
        
        Args:
            formatted_message: WhatsApp-formatted message data
            
        Returns:
            WhatsApp API response
        """
        access_token = self.get_platform_config('access_token')
        phone_number_id = self.get_platform_config('phone_number_id')
        
        if not access_token or not phone_number_id:
            raise ValueError("WhatsApp access token or phone number ID not configured")
        
        api_url = f"https://graph.facebook.com/v18.0/{phone_number_id}/messages"
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json'
        }
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                api_url,
                headers=headers,
                json=formatted_message
            )
            
            result = response.json()
            
            if 'error' in result:
                error = result['error']
                logger.error(f"WhatsApp API error: {error}")
                raise Exception(f"WhatsApp API error: {error}")
            
            return result

    def _parse_text_message(self, message: Dict[str, Any], entry: Dict[str, Any]) -> Dict[str, Any]:
        """Parse text message from WhatsApp payload"""
        sender = message.get('from')
        text_content = message.get('text', {}).get('body', '')
        timestamp = message.get('timestamp')
        message_id = message.get('id')
        
        return {
            "sender": sender,
            "recipient": entry.get('id'),
            "content": text_content,
            "timestamp": timestamp,
            "message_type": "text",
            "platform_metadata": {
                "event_type": "message",
                "message_id": message_id,
                "phone_number_id": message.get('to'),
                "raw_message": message,
                "entry_id": entry.get('id'),
                "time": entry.get('time')
            }
        }

    def _parse_media_message(self, message: Dict[str, Any], entry: Dict[str, Any], media_type: str) -> Dict[str, Any]:
        """Parse media message (image, audio, video, document) from WhatsApp payload"""
        sender = message.get('from')
        media_info = message.get(media_type, {})
        media_id = media_info.get('id')
        caption = media_info.get('caption', '')
        timestamp = message.get('timestamp')
        message_id = message.get('id')
        
        content = f"[{media_type.upper()}]"
        if caption:
            content += f" - {caption}"
        
        return {
            "sender": sender,
            "recipient": entry.get('id'),
            "content": content,
            "timestamp": timestamp,
            "message_type": media_type,
            "platform_metadata": {
                "event_type": "message",
                "message_id": message_id,
                "media_id": media_id,
                "media_type": media_type,
                "caption": caption,
                "phone_number_id": message.get('to'),
                "raw_message": message,
                "entry_id": entry.get('id'),
                "time": entry.get('time')
            }
        }

    def _parse_location_message(self, message: Dict[str, Any], entry: Dict[str, Any]) -> Dict[str, Any]:
        """Parse location message from WhatsApp payload"""
        sender = message.get('from')
        location = message.get('location', {})
        latitude = location.get('latitude')
        longitude = location.get('longitude')
        name = location.get('name', '')
        address = location.get('address', '')
        timestamp = message.get('timestamp')
        message_id = message.get('id')
        
        content = f"📍 Location: {name or 'Unknown'}"
        if address:
            content += f"\n{address}"
        
        return {
            "sender": sender,
            "recipient": entry.get('id'),
            "content": content,
            "timestamp": timestamp,
            "message_type": "location",
            "platform_metadata": {
                "event_type": "message",
                "message_id": message_id,
                "latitude": latitude,
                "longitude": longitude,
                "location_name": name,
                "address": address,
                "phone_number_id": message.get('to'),
                "raw_message": message,
                "entry_id": entry.get('id'),
                "time": entry.get('time')
            }
        }

    def _parse_interactive_message(self, message: Dict[str, Any], entry: Dict[str, Any]) -> Dict[str, Any]:
        """Parse interactive message (buttons, list replies) from WhatsApp payload"""
        sender = message.get('from')
        interactive = message.get('interactive', {})
        timestamp = message.get('timestamp')
        message_id = message.get('id')
        
        # Handle button reply
        if interactive.get('type') == 'button_reply':
            button_reply = interactive.get('button_reply', {})
            button_id = button_reply.get('id')
            button_text = button_reply.get('title')
            content = f"Button clicked: {button_text}"
            
        # Handle list reply
        elif interactive.get('type') == 'list_reply':
            list_reply = interactive.get('list_reply', {})
            list_id = list_reply.get('id')
            list_title = list_reply.get('title')
            content = f"List selection: {list_title}"
            
        else:
            content = "Interactive message received"
        
        return {
            "sender": sender,
            "recipient": entry.get('id'),
            "content": content,
            "timestamp": timestamp,
            "message_type": "interactive",
            "platform_metadata": {
                "event_type": "message",
                "message_id": message_id,
                "interactive_type": interactive.get('type'),
                "interactive_data": interactive,
                "phone_number_id": message.get('to'),
                "raw_message": message,
                "entry_id": entry.get('id'),
                "time": entry.get('time')
            }
        }

    def _parse_postback_message(self, postback: Dict[str, Any], entry: Dict[str, Any]) -> Dict[str, Any]:
        """Parse postback message from WhatsApp payload"""
        sender = postback.get('sender', {}).get('id')
        postback_data = postback.get('payload')
        timestamp = postback.get('timestamp')
        
        content = f"Postback: {postback_data}"
        
        return {
            "sender": sender,
            "recipient": entry.get('id'),
            "content": content,
            "timestamp": timestamp,
            "message_type": "postback",
            "platform_metadata": {
                "event_type": "postback",
                "postback_data": postback_data,
                "phone_number_id": postback.get('recipient', {}).get('id'),
                "raw_postback": postback,
                "entry_id": entry.get('id'),
                "time": entry.get('time')
            }
        }

    def _extract_message_id(self, response: Dict[str, Any]) -> Optional[str]:
        """
        Extract message ID from WhatsApp API response.
        
        Args:
            response: WhatsApp API response
            
        Returns:
            Message ID or None if not found
        """
        messages = response.get('messages', [])
        if messages and len(messages) > 0:
            return messages[0].get('id')
        return None

    async def handle_webhook_verification(self, mode: str, token: str, challenge: str) -> Optional[str]:
        """
        Handle WhatsApp webhook verification challenge.
        
        Args:
            mode: Hub mode
            token: Hub verify token
            challenge: Challenge string
            
        Returns:
            Challenge string if verification successful, None otherwise
        """
        verify_token = self.get_platform_config('webhook_verify_token')
        
        if mode == 'subscribe' and token == verify_token:
            return challenge
        
        return None