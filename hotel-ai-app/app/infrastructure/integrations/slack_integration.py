# app/integrations/slack_integration.py
"""
Slack integration for bidirectional communication.
Handles Slack webhooks, slash commands, and bot interactions.
"""

import logging
import json
import httpx
from typing import Dict, Any, Optional
from datetime import datetime

from app.integrations.base_integration import BaseIntegration
from app.integrations.models import IntegrationPlatform

logger = logging.getLogger(__name__)


class SlackIntegration(BaseIntegration):
    """
    Slack platform integration.
    Supports:
    - Incoming webhooks from Slack apps
    - Outgoing messages via Slack API
    - Slash commands
    - Interactive components (buttons, modals)
    """

    async def validate_incoming_webhook(self, headers: Dict[str, str], body: bytes) -> bool:
        """
        Validate Slack webhook signature using HMAC verification.
        
        Args:
            headers: HTTP headers containing Slack signature
            body: Raw request body bytes
            
        Returns:
            True if webhook signature is valid
        """
        timestamp = headers.get('X-Slack-Request-Timestamp')
        signature = headers.get('X-Slack-Signature')
        
        if not timestamp or not signature or not self.webhook_secret:
            logger.warning("Missing Slack signature headers or webhook secret")
            return False
        
        # Check timestamp to prevent replay attacks (5 minute window)
        try:
            request_time = int(timestamp)
            current_time = int(datetime.utcnow().timestamp())
            if abs(current_time - request_time) > 300:
                logger.warning(f"Slack webhook timestamp too old: {timestamp}")
                return False
        except ValueError:
            logger.warning(f"Invalid Slack timestamp format: {timestamp}")
            return False
        
        # Create the base string for HMAC verification
        base_string = f"v0:{timestamp}:{body.decode('utf-8')}"
        
        return self._verify_hmac_signature(
            base_string.encode('utf-8'),
            signature,
            self.webhook_secret
        )

    async def parse_incoming_message(self, headers: Dict[str, str], body: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parse Slack webhook payload into standardized message format.
        
        Args:
            headers: HTTP headers (not used for Slack)
            body: Slack webhook payload
            
        Returns:
            Standardized message dictionary
        """
        
        # Handle different types of Slack events
        event_type = body.get('type')
        
        if event_type == 'url_verification':
            # URL verification challenge
            return {
                "event_type": "url_verification",
                "challenge": body.get('challenge'),
                "sender": "system",
                "recipient": "slack_bot",
                "content": "URL verification challenge",
                "timestamp": datetime.utcnow().isoformat(),
                "message_type": "system",
                "platform_metadata": body
            }
        
        elif event_type == 'event_callback':
            # Regular event callback
            event = body.get('event', {})
            event_subtype = event.get('subtype')
            
            # Skip message edits, bot messages, and other system events
            skip_types = ['message_changed', 'message_deleted', 'bot_message', 'file_share']
            if event_subtype in skip_types:
                return {
                    "event_type": "ignored_system_event",
                    "sender": "system",
                    "recipient": "slack_bot",
                    "content": f"Ignored event type: {event_subtype}",
                    "timestamp": datetime.utcnow().isoformat(),
                    "message_type": "system",
                    "platform_metadata": body
                }
            
            # Extract message details
            user_id = event.get('user')
            channel = event.get('channel')
            text = event.get('text', '')
            ts = event.get('ts')
            
            # Handle thread replies
            thread_ts = event.get('thread_ts')
            reply_count = event.get('reply_count', 0)
            
            # Parse message content
            content = self._parse_slack_message_content(event)
            
            return {
                "sender": user_id,
                "recipient": channel,
                "content": content,
                "timestamp": ts,
                "message_type": "text" if content else "file",
                "platform_metadata": {
                    "event_type": event_type,
                    "event_subtype": event_subtype,
                    "channel": channel,
                    "channel_type": event.get('channel_type'),
                    "thread_ts": thread_ts,
                    "reply_count": reply_count,
                    "raw_event": event,
                    "team_id": body.get('team_id'),
                    "api_app_id": body.get('api_app_id')
                }
            }
        
        elif event_type == 'interactive_message':
            # Interactive components (buttons, modals, etc.)
            payload = body.get('payload', json.loads(body.get('payload', '{}')))
            user = payload.get('user', {})
            action = payload.get('actions', [{}])[0]
            
            return {
                "event_type": "interactive",
                "sender": user.get('id'),
                "recipient": payload.get('channel', {}).get('id'),
                "content": f"Interactive action: {action.get('value', action.get('text', {}).get('text', 'Unknown'))}",
                "timestamp": payload.get('action_ts'),
                "message_type": "interactive",
                "platform_metadata": {
                    "action": action,
                    "callback_id": payload.get('callback_id'),
                    "trigger_id": payload.get('trigger_id'),
                    "raw_payload": payload
                }
            }
        
        else:
            # Unknown event type
            return {
                "event_type": event_type,
                "sender": "unknown",
                "recipient": "slack_bot",
                "content": f"Unhandled event type: {event_type}",
                "timestamp": datetime.utcnow().isoformat(),
                "message_type": "system",
                "platform_metadata": body
            }

    async def format_outgoing_message(self, message_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Format message data for Slack API delivery.
        
        Args:
            message_data: Standardized message data
            
        Returns:
            Slack API request payload
        """
        content = message_data.get('content', '')
        channel = message_data.get('recipient', '')
        message_type = message_data.get('message_type', 'text')
        
        # Base payload
        payload = {
            "channel": channel
        }
        
        if message_type == 'text':
            payload['text'] = content
        elif message_type == 'blocks':
            # Use Slack Block Kit for rich messages
            blocks = message_data.get('blocks', [])
            if blocks:
                payload['blocks'] = blocks
            else:
                # Fallback to text if no blocks provided
                payload['text'] = content
        
        # Add optional parameters
        if 'thread_ts' in message_data:
            payload['thread_ts'] = message_data['thread_ts']
        
        if message_data.get('reply_broadcast'):
            payload['reply_broadcast'] = True
            
        # Add message metadata
        metadata = message_data.get('metadata', {})
        if metadata:
            payload['metadata'] = {
                'event_type': 'hotel_ai_message',
                'event_payload': metadata
            }
        
        return payload

    async def send_message(self, formatted_message: Dict[str, Any]) -> Dict[str, Any]:
        """
        Send message to Slack via API.
        
        Args:
            formatted_message: Slack-formatted message data
            
        Returns:
            Slack API response
        """
        bot_token = self.get_platform_config('bot_token')
        if not bot_token:
            raise ValueError("Slack bot token not configured")
        
        headers = {
            'Authorization': f'Bearer {bot_token}',
            'Content-Type': 'application/json'
        }
        
        # Determine API endpoint based on message content
        if 'blocks' in formatted_message:
            api_url = 'https://slack.com/api/chat.postMessage'
        else:
            api_url = 'https://slack.com/api/chat.postMessage'
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                api_url,
                headers=headers,
                json=formatted_message
            )
            
            result = response.json()
            
            if not result.get('ok'):
                error = result.get('error', 'Unknown error')
                logger.error(f"Slack API error: {error}")
                raise Exception(f"Slack API error: {error}")
            
            return result

    def _parse_slack_message_content(self, event: Dict[str, Any]) -> str:
        """
        Parse Slack message content, handling mentions and formatting.
        
        Args:
            event: Slack event data
            
        Returns:
            Parsed message content
        """
        # Get raw text
        text = event.get('text', '')
        
        # Parse attachments if present
        attachments = event.get('attachments', [])
        for attachment in attachments:
            if attachment.get('text'):
                text += f"\n{attachment['text']}"
            if attachment.get('fallback'):
                text += f"\n{attachment['fallback']}"
        
        # Parse blocks if present
        blocks = event.get('blocks', [])
        for block in blocks:
            if block.get('type') == 'section':
                elements = block.get('elements', [])
                for element in elements:
                    if element.get('type') == 'mrkdwn':
                        text += f"\n{element.get('text', '')}"
                    elif element.get('type') == 'plain_text':
                        text += f"\n{element.get('text', '')}"
            elif block.get('type') == 'rich_text':
                elements = block.get('elements', [])
                for element in elements:
                    if element.get('type') == 'rich_text_section':
                        for child in element.get('elements', []):
                            if child.get('type') == 'text':
                                text += child.get('text', '')
                            elif child.get('type') == 'user':
                                text += f"@{child.get('user_id', '')}"
                            elif child.get('type') == 'channel':
                                text += f"#{child.get('channel_id', '')}"
        
        # Convert Slack mentions to readable format
        text = text.replace('<!here>', '@here')
        text = text.replace('<!channel>', '@channel')
        text = text.replace('<!everyone>', '@everyone')
        
        # Convert user and channel mentions
        import re
        text = re.sub(r'<@(\w+)>', r'@\1', text)
        text = re.sub(r'<#(\w+)\|([^>]+)>', r'#\2', text)
        
        # Convert URLs
        text = re.sub(r'<(https?://[^>|]+)(?:\|([^>]+))?>', r'\1', text)
        
        return text.strip()

    def _extract_message_id(self, response: Dict[str, Any]) -> Optional[str]:
        """
        Extract message ID from Slack API response.
        
        Args:
            response: Slack API response
            
        Returns:
            Message timestamp (acts as ID)
        """
        return response.get('ts')

    async def handle_url_verification(self, challenge: str) -> Dict[str, str]:
        """
        Handle Slack URL verification challenge.
        
        Args:
            challenge: Challenge string from Slack
            
        Returns:
            Response dictionary for the challenge
        """
        return {"challenge": challenge}

    async def open_modal(
        self,
        trigger_id: str,
        view: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Open a modal view in Slack.
        
        Args:
            trigger_id: Trigger ID from interaction
            view: Modal view definition
            
        Returns:
            Slack API response
        """
        bot_token = self.get_platform_config('bot_token')
        if not bot_token:
            raise ValueError("Slack bot token not configured")
        
        headers = {
            'Authorization': f'Bearer {bot_token}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            'trigger_id': trigger_id,
            'view': view
        }
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                'https://slack.com/api/views.open',
                headers=headers,
                json=payload
            )
            
            result = response.json()
            
            if not result.get('ok'):
                error = result.get('error', 'Unknown error')
                logger.error(f"Slack modal error: {error}")
                raise Exception(f"Slack modal error: {error}")
            
            return result

    async def update_message(
        self,
        channel: str,
        ts: str,
        updated_message: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Update an existing message in Slack.
        
        Args:
            channel: Channel ID
            ts: Message timestamp
            updated_message: Updated message content
            
        Returns:
            Slack API response
        """
        bot_token = self.get_platform_config('bot_token')
        if not bot_token:
            raise ValueError("Slack bot token not configured")
        
        headers = {
            'Authorization': f'Bearer {bot_token}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            'channel': channel,
            'ts': ts,
            **updated_message
        }
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                'https://slack.com/api/chat.update',
                headers=headers,
                json=payload
            )
            
            result = response.json()
            
            if not result.get('ok'):
                error = result.get('error', 'Unknown error')
                logger.error(f"Slack message update error: {error}")
                raise Exception(f"Slack message update error: {error}")
            
            return result