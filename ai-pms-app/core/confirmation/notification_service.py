# app/core/confirmation/notification_service.py
"""
Notification service for multi-factor confirmation
Handles email, SMS, and in-app notifications
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, Any
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .confirmation_types import ConfirmationRequest, ConfirmationFactor

from .confirmation_storage import ConfirmationStorage
from .confirmation_types import ConfirmationFactor
from ..config import settings

logger = logging.getLogger(__name__)


class ConfirmationNotificationService:
    """Handle multi-factor notification delivery"""
    
    def __init__(self):
        self.storage = ConfirmationStorage()
    
    async def send_email_confirmation(
        self,
        confirmation_id: str,
        request: "ConfirmationRequest",
        user_info: Dict[str, Any]
    ):
        """Send email confirmation with verification code"""
        try:
            if not request.user_email:
                logger.warning(f"No email address available for confirmation {confirmation_id}")
                return
            
            # Generate verification code
            verification_code = self.storage.generate_verification_code()
            expires_at = datetime.utcnow() + timedelta(minutes=5)
            
            # Store code
            await self.storage.store_verification_code(
                confirmation_id, ConfirmationFactor.EMAIL, verification_code, expires_at
            )
            
            # Send email (mock implementation)
            email_content = self._build_email_content(request, verification_code)
            await self._send_email(
                to=request.user_email,
                subject="Action Verification Required",
                content=email_content
            )
            
            logger.info(f"Email confirmation sent to {request.user_email} for {confirmation_id}")
            
        except Exception as e:
            logger.error(f"Failed to send email confirmation for {confirmation_id}: {str(e)}")
            raise
    
    async def send_sms_confirmation(
        self,
        confirmation_id: str,
        request: "ConfirmationRequest",
        user_info: Dict[str, Any]
    ):
        """Send SMS confirmation with verification code"""
        try:
            if not request.user_phone:
                logger.warning(f"No phone number available for confirmation {confirmation_id}")
                return
            
            # Generate verification code
            verification_code = self.storage.generate_verification_code()
            expires_at = datetime.utcnow() + timedelta(minutes=5)
            
            # Store code
            await self.storage.store_verification_code(
                confirmation_id, ConfirmationFactor.SMS, verification_code, expires_at
            )
            
            # Send SMS (mock implementation)
            sms_content = self._build_sms_content(request, verification_code)
            await self._send_sms(
                to=request.user_phone,
                content=sms_content
            )
            
            logger.info(f"SMS confirmation sent to {request.user_phone} for {confirmation_id}")
            
        except Exception as e:
            logger.error(f"Failed to send SMS confirmation for {confirmation_id}: {str(e)}")
            raise
    
    async def send_in_app_confirmation(
        self,
        confirmation_id: str,
        request: "ConfirmationRequest",
        user_info: Dict[str, Any]
    ):
        """Send in-app confirmation"""
        try:
            # Generate verification code
            verification_code = self.storage.generate_verification_code()
            expires_at = datetime.utcnow() + timedelta(minutes=5)
            
            # Store code
            await self.storage.store_verification_code(
                confirmation_id, ConfirmationFactor.IN_APP, verification_code, expires_at
            )
            
            # Send in-app notification (mock implementation)
            notification_content = self._build_in_app_content(request, verification_code)
            await self._send_in_app_notification(
                user_id=request.user_id,
                content=notification_content
            )
            
            logger.info(f"In-app confirmation sent to user {request.user_id} for {confirmation_id}")
            
        except Exception as e:
            logger.error(f"Failed to send in-app confirmation for {confirmation_id}: {str(e)}")
            raise
    
    def _build_email_content(self, request: "ConfirmationRequest", verification_code: str) -> str:
        """Build email content"""
        return f"""
        <html>
        <body>
            <h2>Action Confirmation Required</h2>
            <p>Dear User,</p>
            
            <p>You are attempting to perform the following action:</p>
            <ul>
                <li><strong>Tool:</strong> {request.tool_name}</li>
                <li><strong>Action:</strong> {request.action}</li>
                <li><strong>Risk Level:</strong> {request.risk_level.value}</li>
            </ul>
            
            <p><strong>Your email verification code is:</strong></p>
            <h3 style="font-family: monospace; font-size: 24px; background-color: #f0f0f0; padding: 10px; text-align: center;">
                {verification_code}
            </h3>
            
            <p><strong>Important:</strong></p>
            <ul>
                <li>This code will expire in 5 minutes</li>
                <li>Never share this code with anyone</li>
                <li>If you did not request this action, contact support immediately</li>
            </ul>
            
            <p>Best regards,<br>Hotel AI System</p>
        </body>
        </html>
        """
    
    def _build_sms_content(self, request: "ConfirmationRequest", verification_code: str) -> str:
        """Build SMS content"""
        return f"Hotel AI: Your verification code is {verification_code}. Valid for 5 minutes. Do not share this code."
    
    def _build_in_app_content(self, request: "ConfirmationRequest", verification_code: str) -> str:
        """Build in-app notification content"""
        return {
            "title": "Action Confirmation Required",
            "message": f"You are attempting to {request.action} with {request.tool_name}. Verification code: {verification_code}",
            "confirmation_id": request.confirmation_id or "pending",
            "expires_in": "5 minutes",
            "risk_level": request.risk_level.value,
            "action_required": "Enter verification code to proceed"
        }
    
    async def _send_email(self, to: str, subject: str, content: str):
        """Send email (mock implementation - would integrate with SendGrid/SMTP)"""
        # Mock implementation - in production, integrate with SendGrid or SMTP
        logger.info(f"MOCK EMAIL: To: {to}, Subject: {subject}")
        logger.debug(f"MOCK EMAIL Content: {content[:200]}...")
        
        # Real implementation would use settings.SENDGRID_API_KEY or SMTP settings
        # Example:
        # from sendgrid import SendGridAPIClient
        # from sendgrid.helpers.mail import Mail
        # 
        # message = Mail(
        #     from_email=settings.EMAIL_FROM,
        #     to_emails=to,
        #     subject=subject,
        #     html_content=content
        # )
        # 
        # sg = SendGridAPIClient(settings.SENDGRID_API_KEY)
        # response = sg.send(message)
        # return response
    
    async def _send_sms(self, to: str, content: str):
        """Send SMS (mock implementation - would integrate with Twilio)"""
        # Mock implementation - in production, integrate with Twilio
        logger.info(f"MOCK SMS: To: {to}, Content: {content}")
        
        # Real implementation would use Twilio:
        # from twilio.rest import Client
        # 
        # client = Client(settings.TWILIO_SID, settings.TWILIO_AUTH_TOKEN)
        # message = client.messages.create(
        #     body=content,
        #     from_=settings.TWILIO_FROM_NUMBER,
        #     to=to
        # )
        # return message.sid
    
    async def _send_in_app_notification(self, user_id: str, content: str):
        """Send in-app notification"""
        # Mock implementation - in production, use WebSocket or SSE
        logger.info(f"MOCK IN-APP: User {user_id}, Content: {content}")
        
        # Real implementation would use WebSocket or SSE:
        # from core.websocket_manager import websocket_manager
        # await websocket_manager.send_notification(user_id, content)
        # 
        # Or use SSE:
        # from api.routes.sse import sse_manager
        # await sse_manager.send_notification(user_id, content)