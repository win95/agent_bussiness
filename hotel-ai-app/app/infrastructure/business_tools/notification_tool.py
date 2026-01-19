# app/business_tools/notification_tool.py
"""
NotificationTool - Sends notifications
"""
from typing import Dict, List, Optional

class NotificationTool:
    """Handles all notification sending"""

    async def send_sms(self, phone: str, message: str) -> Dict:
        # Integrate with Twilio/Vonage or ERPNext SMS
        return {"success": True, "message": "SMS sent"}

    async def send_confirmation(self, reservation_id: str, phone: str, message: str) -> Dict:
        return await self.send_sms(phone, message)