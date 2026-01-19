# app/knowledge/extractors/conversation_extractor.py
"""
Conversation Extractor for real-time chat and communication data extraction.

Extracts knowledge from:
- WhatsApp messages and conversations
- In-app chat logs
- Voice call transcriptions
- Email communications
- Support ticket interactions

Focuses on guest preferences, complaints, requests, and service feedback.
"""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
import json

from app.knowledge.graphiti_manager import graphiti_manager

logger = logging.getLogger(__name__)

class ConversationExtractor:
    """
    Real-time extractor for conversation data.
    Processes incoming messages and extracts actionable knowledge.
    """

    def __init__(self):
        self.graphiti_manager = graphiti_manager
        logger.info("ConversationExtractor initialized")

    async def extract_whatsapp_message(
        self,
        message_id: str,
        sender_info: Dict[str, Any],
        message_content: str,
        metadata: Dict[str, Any]
    ) -> bool:
        """
        Extract knowledge from WhatsApp message.
        
        Args:
            message_id: Unique message identifier
            sender_info: Sender information (guest/staff)
            message_content: Message text content
            metadata: WhatsApp metadata (timestamp, media, etc.)
            
        Returns:
            True if successfully extracted
        """
        try:
            episode_body = f"""
            WhatsApp Conversation Analysis:
            
            Message Information:
            - Message ID: {message_id}
            - Timestamp: {metadata.get('timestamp', datetime.utcnow().isoformat())}
            - Message Type: {metadata.get('message_type', 'text')}
            - Direction: {metadata.get('direction', 'incoming')}
            
            Sender Information:
            - Name: {sender_info.get('name', 'Unknown')}
            - Phone: {sender_info.get('phone', 'N/A')}
            - Type: {sender_info.get('type', 'guest')}  # guest, staff, system
            - Guest ID: {sender_info.get('guest_id', 'N/A')}
            - Current Room: {sender_info.get('current_room', 'N/A')}
            
            Message Content:
            "{message_content}"
            
            Analysis:
            - Intent Category: {self._classify_message_intent(message_content)}
            - Sentiment: {self._analyze_sentiment(message_content)}
            - Urgency: {self._assess_urgency(message_content)}
            - Topics: {', '.join(self._extract_topics(message_content))}
            
            Context:
            - Previous Messages: {metadata.get('conversation_context', {}).get('message_count', 0)}
            - Reservation Related: {'Yes' if self._is_reservation_related(message_content) else 'No'}
            - Service Request: {'Yes' if self._is_service_request(message_content) else 'No'}
            - Complaint: {'Yes' if self._is_complaint(message_content) else 'No'}
            
            Action Items:
            - Requires Follow-up: {'Yes' if self._requires_followup(message_content) else 'No'}
            - Staff Assignment Needed: {'Yes' if self._needs_staff_assignment(message_content) else 'No'}
            - Department: {self._determine_department(message_content)}
            """
            
            success = await self.graphiti_manager.add_knowledge_episode(
                name=f"WhatsApp Message - {sender_info.get('name', 'Unknown')}",
                episode_body=episode_body,
                source_description="WhatsApp Communication Channel",
                reference_time=datetime.fromisoformat(metadata.get('timestamp', datetime.utcnow().isoformat()))
            )
            
            if success:
                logger.info(f"✓ Extracted WhatsApp message: {message_id}")
                
                # Extract guest preferences if identifiable
                if sender_info.get('guest_id'):
                    await self._extract_guest_preferences(
                        sender_info.get('guest_id'),
                        message_content,
                        sender_info
                    )
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to extract WhatsApp message {message_id}: {e}")
            return False

    async def extract_support_ticket(
        self,
        ticket_id: str,
        guest_info: Dict[str, Any],
        ticket_details: Dict[str, Any],
        conversation_history: List[Dict[str, Any]]
    ) -> bool:
        """
        Extract knowledge from support ticket conversation.
        
        Args:
            ticket_id: Support ticket identifier
            guest_info: Guest information
            ticket_details: Ticket specifics and resolution
            conversation_history: List of conversation exchanges
            
        Returns:
            True if successfully extracted
        """
        try:
            # Build conversation summary
            conversation_summary = self._summarize_conversation(conversation_history)
            
            episode_body = f"""
            Support Ticket Analysis:
            
            Ticket Information:
            - Ticket ID: {ticket_id}
            - Category: {ticket_details.get('category', 'General Inquiry')}
            - Priority: {ticket_details.get('priority', 'Normal')}
            - Status: {ticket_details.get('status', 'Open')}
            - Created: {ticket_details.get('created_at', datetime.utcnow().isoformat())}
            - Resolved: {ticket_details.get('resolved_at', 'Not resolved')}
            
            Guest Information:
            - Guest Name: {guest_info.get('name', 'N/A')}
            - Guest ID: {guest_info.get('id', 'N/A')}
            - Room Number: {guest_info.get('room_number', 'N/A')}
            - Stay Duration: {guest_info.get('stay_duration', 'N/A')}
            
            Issue Description:
            "{ticket_details.get('description', '')}"
            
            Conversation Summary:
            {conversation_summary}
            
            Resolution Details:
            - Resolution Type: {ticket_details.get('resolution_type', 'N/A')}
            - Staff Assigned: {ticket_details.get('staff_assigned', 'N/A')}
            - Time to Resolution: {ticket_details.get('resolution_time', 'N/A')}
            - Guest Satisfaction: {ticket_details.get('satisfaction_rating', 'Not rated')}
            - Follow-up Required: {ticket_details.get('follow_up_required', False)}
            
            Impact Analysis:
            - Service Impact: {ticket_details.get('service_impact', 'None')}
            - Guest Experience Impact: {ticket_details.get('experience_impact', 'Minor')}
            - Operational Impact: {ticket_details.get('operational_impact', 'None')}
            - Process Improvement Needed: {ticket_details.get('process_improvement', 'No')}
            
            Lessons Learned:
            {ticket_details.get('lessons_learned', 'None documented')}
            """
            
            success = await self.graphiti_manager.add_knowledge_episode(
                name=f"Support Ticket {ticket_id} - {guest_info.get('name', 'Unknown')}",
                episode_body=episode_body,
                source_description="Customer Support System",
                reference_time=datetime.utcnow()
            )
            
            if success:
                logger.info(f"✓ Extracted support ticket: {ticket_id}")
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to extract support ticket {ticket_id}: {e}")
            return False

    async def extract_voice_transcription(
        self,
        call_id: str,
        participants: List[Dict[str, Any]],
        transcription: str,
        call_metadata: Dict[str, Any]
    ) -> bool:
        """
        Extract knowledge from voice call transcription.
        
        Args:
            call_id: Call identifier
            participants: Call participants (guest, staff)
            transcription: Full call transcription
            call_metadata: Call details (duration, direction, etc.)
            
        Returns:
            True if successfully extracted
        """
        try:
            episode_body = f"""
            Voice Call Analysis:
            
            Call Information:
            - Call ID: {call_id}
            - Duration: {call_metadata.get('duration', 'N/A')}
            - Direction: {call_metadata.get('direction', 'incoming')}
            - Timestamp: {call_metadata.get('timestamp', datetime.utcnow().isoformat())}
            - Call Type: {call_metadata.get('call_type', 'service inquiry')}
            
            Participants:
            {self._format_participants(participants)}
            
            Call Transcription:
            "{transcription[:2000]}{'...' if len(transcription) > 2000 else ''}"
            
            Key Topics Discussed:
            {', '.join(self._extract_topics(transcription))}
            
            Sentiment Analysis:
            - Overall Tone: {self._analyze_sentiment(transcription)}
            - Emotional State: {self._analyze_emotional_state(transcription)}
            - Satisfaction Level: {self._assess_satisfaction(transcription)}
            
            Action Items Identified:
            {self._extract_action_items(transcription)}
            
            Service Insights:
            - Service Quality Feedback: {self._extract_service_feedback(transcription)}
            - Improvement Suggestions: {self._extract_improvement_suggestions(transcription)}
            - Guest Preferences: {self._extract_preferences(transcription)}
            
            Resolution Status:
            - Issue Resolved: {'Yes' if self._is_resolved(transcription) else 'No'}
            - Follow-up Required: {'Yes' if self._needs_followup(transcription) else 'No'}
            - Escalation: {'Yes' if self._requires_escalation(transcription) else 'No'}
            """
            
            success = await self.graphiti_manager.add_knowledge_episode(
                name=f"Voice Call {call_id}",
                episode_body=episode_body,
                source_description="Phone Call Transcription System",
                reference_time=datetime.fromisoformat(call_metadata.get('timestamp', datetime.utcnow().isoformat()))
            )
            
            if success:
                logger.info(f"✓ Extracted voice call transcription: {call_id}")
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to extract voice call {call_id}: {e}")
            return False

    async def extract_email_communication(
        self,
        email_id: str,
        sender_info: Dict[str, Any],
        recipients: List[Dict[str, Any]],
        subject: str,
        email_content: str,
        email_metadata: Dict[str, Any]
    ) -> bool:
        """
        Extract knowledge from email communications.
        
        Args:
            email_id: Email identifier
            sender_info: Email sender information
            recipients: List of email recipients
            subject: Email subject line
            email_content: Full email body
            email_metadata: Email metadata (thread, attachments, etc.)
            
        Returns:
            True if successfully extracted
        """
        try:
            episode_body = f"""
            Email Communication Analysis:
            
            Email Information:
            - Email ID: {email_id}
            - Subject: "{subject}"
            - Timestamp: {email_metadata.get('timestamp', datetime.utcnow().isoformat())}
            - Thread ID: {email_metadata.get('thread_id', 'N/A')}
            - Attachments: {', '.join(email_metadata.get('attachments', []))}
            
            Sender Information:
            - Name: {sender_info.get('name', 'N/A')}
            - Email: {sender_info.get('email', 'N/A')}
            - Type: {sender_info.get('type', 'external')}  # guest, staff, external
            - Guest ID: {sender_info.get('guest_id', 'N/A')}
            
            Recipients:
            {self._format_recipients(recipients)}
            
            Email Content:
            "{email_content[:1500]}{'...' if len(email_content) > 1500 else ''}"
            
            Communication Analysis:
            - Intent: {self._classify_email_intent(subject, email_content)}
            - Priority: {self._assess_email_priority(subject, email_content)}
            - Response Required: {'Yes' if self._requires_response(email_content) else 'No'}
            - Topics: {', '.join(self._extract_topics(email_content))}
            
            Business Context:
            - Reservation Related: {'Yes' if self._is_reservation_related(email_content) else 'No'}
            - Service Request: {'Yes' if self._is_service_request(email_content) else 'No'}
            - Complaint: {'Yes' if self._is_complaint(email_content) else 'No'}
            - Feedback: {'Yes' if self._is_feedback(email_content) else 'No'}
            
            Action Required:
            - Department: {self._determine_department(email_content)}
            - Response Deadline: {email_metadata.get('response_deadline', 'Standard')}
            - Escalation Level: {email_metadata.get('escalation_level', 'Normal')}
            """
            
            success = await self.graphiti_manager.add_knowledge_episode(
                name=f"Email - {subject[:50]}{'...' if len(subject) > 50 else ''}",
                episode_body=episode_body,
                source_description="Email Communication System",
                reference_time=datetime.fromisoformat(email_metadata.get('timestamp', datetime.utcnow().isoformat()))
            )
            
            if success:
                logger.info(f"✓ Extracted email: {email_id}")
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to extract email {email_id}: {e}")
            return False

    # Helper methods for content analysis

    def _classify_message_intent(self, message: str) -> str:
        """Classify the intent of a message"""
        message_lower = message.lower()
        
        if any(word in message_lower for word in ['help', 'problem', 'issue', 'broken']):
            return 'complaint/support'
        elif any(word in message_lower for word in ['request', 'need', 'want', 'please']):
            return 'service request'
        elif any(word in message_lower for word in ['book', 'reserve', 'reservation']):
            return 'booking inquiry'
        elif any(word in message_lower for word in ['thank', 'great', 'excellent', 'love']):
            return 'praise/feedback'
        elif any(word in message_lower for word in ['check', 'status', 'when', 'where']):
            return 'information inquiry'
        else:
            return 'general communication'

    def _analyze_sentiment(self, text: str) -> str:
        """Analyze sentiment of text"""
        text_lower = text.lower()
        
        positive_words = ['great', 'excellent', 'amazing', 'wonderful', 'perfect', 'love', 'thank', 'appreciate']
        negative_words = ['bad', 'terrible', 'awful', 'disappointed', 'problem', 'issue', 'broken', 'dirty']
        
        positive_count = sum(1 for word in positive_words if word in text_lower)
        negative_count = sum(1 for word in negative_words if word in text_lower)
        
        if positive_count > negative_count:
            return 'positive'
        elif negative_count > positive_count:
            return 'negative'
        else:
            return 'neutral'

    def _assess_urgency(self, message: str) -> str:
        """Assess urgency level of message"""
        message_lower = message.lower()
        
        if any(word in message_lower for word in ['urgent', 'emergency', 'immediately', 'asap']):
            return 'high'
        elif any(word in message_lower for word in ['soon', 'quickly', 'please']):
            return 'medium'
        else:
            return 'low'

    def _extract_topics(self, text: str) -> List[str]:
        """Extract key topics from text"""
        topics = []
        text_lower = text.lower()
        
        topic_keywords = {
            'room': ['room', 'suite', 'accommodation', 'bed', 'bathroom'],
            'food': ['food', 'restaurant', 'dining', 'breakfast', 'lunch', 'dinner'],
            'service': ['service', 'staff', 'help', 'assistance'],
            'reservation': ['reservation', 'booking', 'check-in', 'check-out'],
            'facilities': ['pool', 'gym', 'spa', 'wifi', 'parking'],
            'billing': ['bill', 'payment', 'charge', 'cost', 'price'],
            'transportation': ['airport', 'taxi', 'shuttle', 'transport'],
            'cleaning': ['clean', 'housekeeping', 'maintenance', 'dirty']
        }
        
        for topic, keywords in topic_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                topics.append(topic)
        
        return topics

    def _is_reservation_related(self, text: str) -> bool:
        """Check if text is reservation-related"""
        reservation_keywords = ['book', 'reserve', 'reservation', 'check-in', 'check-out', 'booking']
        return any(keyword in text.lower() for keyword in reservation_keywords)

    def _is_service_request(self, text: str) -> bool:
        """Check if text contains service request"""
        service_keywords = ['need', 'want', 'request', 'please', 'can i', 'could you']
        return any(keyword in text.lower() for keyword in service_keywords)

    def _is_complaint(self, text: str) -> bool:
        """Check if text contains complaint"""
        complaint_keywords = ['problem', 'issue', 'broken', 'dirty', 'disappointed', 'terrible', 'awful']
        return any(keyword in text.lower() for keyword in complaint_keywords)

    def _requires_followup(self, text: str) -> bool:
        """Check if message requires follow-up"""
        followup_keywords = ['call me back', 'follow up', 'let me know', 'update me']
        return any(keyword in text.lower() for keyword in followup_keywords)

    def _needs_staff_assignment(self, text: str) -> bool:
        """Check if message requires staff assignment"""
        assignment_keywords = ['send someone', 'maintenance', 'housekeeping', 'manager']
        return any(keyword in text.lower() for keyword in assignment_keywords)

    def _determine_department(self, text: str) -> str:
        """Determine which department should handle the request"""
        text_lower = text.lower()
        
        if any(word in text_lower for word in ['maintenance', 'broken', 'repair', 'fix']):
            return 'maintenance'
        elif any(word in text_lower for word in ['clean', 'housekeeping', 'dirty', 'towel']):
            return 'housekeeping'
        elif any(word in text_lower for word in ['food', 'restaurant', 'dining', 'menu']):
            return 'food_beverage'
        elif any(word in text_lower for word in ['bill', 'payment', 'charge']):
            return 'billing'
        elif any(word in text_lower for word in ['room', 'key', 'check', 'reservation']):
            return 'front_desk'
        else:
            return 'general'

    async def _extract_guest_preferences(self, guest_id: str, message: str, sender_info: Dict[str, Any]) -> None:
        """Extract guest preferences from message"""
        preferences = []
        
        # Look for preference indicators
        if 'quiet' in message.lower():
            preferences.append('prefers quiet room')
        if 'high floor' in message.lower():
            preferences.append('prefers high floor')
        if 'near elevator' in message.lower():
            preferences.append('prefers room near elevator')
        
        if preferences:
            await self.graphiti_manager.add_guest_knowledge(
                guest_id=guest_id,
                guest_info=sender_info,
                preferences=preferences,
                history=[f"WhatsApp conversation: {message[:100]}..."]
            )

    def _summarize_conversation(self, history: List[Dict[str, Any]]) -> str:
        """Summarize conversation history"""
        if not history:
            return "No conversation history available"
        
        summary = []
        for i, msg in enumerate(history[-5:]):  # Last 5 messages
            speaker = msg.get('speaker', 'Unknown')
            content = msg.get('content', '')[:100]
            if len(content) == 100:
                content += '...'
            summary.append(f"{i+1}. {speaker}: {content}")
        
        return '\n'.join(summary)

    def _format_participants(self, participants: List[Dict[str, Any]]) -> str:
        """Format participant information"""
        formatted = []
        for participant in participants:
            name = participant.get('name', 'Unknown')
            role = participant.get('role', 'participant')
            formatted.append(f"- {name} ({role})")
        return '\n'.join(formatted)

    def _format_recipients(self, recipients: List[Dict[str, Any]]) -> str:
        """Format recipient information"""
        formatted = []
        for recipient in recipients:
            name = recipient.get('name', recipient.get('email', 'Unknown'))
            formatted.append(f"- {name}")
        return '\n'.join(formatted)

    def _analyze_emotional_state(self, text: str) -> str:
        """Analyze emotional state from transcription"""
        text_lower = text.lower()
        
        if any(word in text_lower for word in ['angry', 'frustrated', 'upset']):
            return 'angry'
        elif any(word in text_lower for word in ['happy', 'pleased', 'satisfied']):
            return 'happy'
        elif any(word in text_lower for word in ['worried', 'concerned', 'anxious']):
            return 'concerned'
        else:
            return 'neutral'

    def _assess_satisfaction(self, text: str) -> str:
        """Assess satisfaction level"""
        text_lower = text.lower()
        
        if any(word in text_lower for word in ['satisfied', 'happy', 'great', 'excellent']):
            return 'satisfied'
        elif any(word in text_lower for word in ['unsatisfied', 'disappointed', 'poor']):
            return 'unsatisfied'
        else:
            return 'neutral'

    def _extract_action_items(self, text: str) -> str:
        """Extract action items from transcription"""
        action_indicators = ['need to', 'should', 'will', 'going to', 'please']
        sentences = text.split('.')
        actions = []
        
        for sentence in sentences:
            if any(indicator in sentence.lower() for indicator in action_indicators):
                actions.append(sentence.strip())
        
        return '\n'.join(actions[:3])  # Top 3 actions

    def _extract_service_feedback(self, text: str) -> str:
        """Extract service feedback from text"""
        feedback_patterns = [
            'service was', 'staff was', 'the service', 'your staff', 'food was', 'room was'
        ]
        
        feedback = []
        text_lower = text.lower()
        
        for pattern in feedback_patterns:
            if pattern in text_lower:
                # Find the sentence containing the pattern
                sentences = text.split('.')
                for sentence in sentences:
                    if pattern in sentence.lower():
                        feedback.append(sentence.strip())
                        break
        
        return '\n'.join(feedback[:2])  # Top 2 feedback points

    def _extract_improvement_suggestions(self, text: str) -> str:
        """Extract improvement suggestions"""
        suggestion_indicators = ['suggest', 'recommend', 'should', 'could improve', 'better if']
        
        suggestions = []
        text_lower = text.lower()
        
        for indicator in suggestion_indicators:
            if indicator in text_lower:
                sentences = text.split('.')
                for sentence in sentences:
                    if indicator in sentence.lower():
                        suggestions.append(sentence.strip())
                        break
        
        return '\n'.join(suggestions[:3])  # Top 3 suggestions

    def _extract_preferences(self, text: str) -> str:
        """Extract guest preferences from conversation"""
        preference_indicators = ['prefer', 'like', 'enjoy', 'would like', 'wish']
        
        preferences = []
        text_lower = text.lower()
        
        for indicator in preference_indicators:
            if indicator in text_lower:
                sentences = text.split('.')
                for sentence in sentences:
                    if indicator in sentence.lower():
                        preferences.append(sentence.strip())
                        break
        
        return '\n'.join(preferences[:3])  # Top 3 preferences

    def _is_resolved(self, text: str) -> str:
        """Check if issue is resolved in conversation"""
        resolution_indicators = ['resolved', 'fixed', 'solved', 'taken care of', 'thank you for']
        return any(indicator in text.lower() for indicator in resolution_indicators)

    def _classify_email_intent(self, subject: str, content: str) -> str:
        """Classify email intent from subject and content"""
        combined = (subject + ' ' + content).lower()
        
        if any(word in combined for word in ['inquiry', 'question', 'information']):
            return 'information request'
        elif any(word in combined for word in ['complaint', 'problem', 'issue']):
            return 'complaint'
        elif any(word in combined for word in ['booking', 'reservation']):
            return 'booking request'
        elif any(word in combined for word in ['feedback', 'review']):
            return 'feedback'
        else:
            return 'general communication'

    def _assess_email_priority(self, subject: str, content: str) -> str:
        """Assess email priority"""
        combined = (subject + ' ' + content).lower()
        
        if any(word in combined for word in ['urgent', 'emergency', 'asap']):
            return 'high'
        elif any(word in combined for word in ['important', 'priority']):
            return 'medium'
        else:
            return 'normal'

    def _requires_response(self, content: str) -> bool:
        """Check if email requires response"""
        response_indicators = ['?', 'please', 'could you', 'would you', 'let me know']
        return any(indicator in content.lower() for indicator in response_indicators)

    def _is_feedback(self, text: str) -> bool:
        """Check if text contains feedback"""
        feedback_keywords = ['feedback', 'review', 'experience', 'opinion', 'suggest']
        return any(keyword in text.lower() for keyword in feedback_keywords)

    def _requires_escalation(self, text: str) -> bool:
        """Check if issue requires escalation"""
        escalation_indicators = ['manager', 'supervisor', 'escalate', 'speak to manager']
        return any(indicator in text.lower() for indicator in escalation_indicators)