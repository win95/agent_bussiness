"""
Core Chat Service
Intelligent chat processing with department-aware agent selection
Integrates with unified agent manager and dynamic workflow system
"""

import asyncio
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any, Tuple
from uuid import uuid4

from .models import (
    ChatRequest, ChatResponse, AgentInfo, WorkflowExecutionInfo, 
    ChatError, MessagePriority
)
from .department_codes import (
    map_department_code, get_department_code, get_department_name,
    is_valid_department_code, get_department_priority
)
from agents.unified_agent_manager import unified_agent_manager
from agent_skills import agent_skills_manager
from workflows.dynamic.graph import dynamic_app
from workflows.dynamic.state import create_default_state
import time

logger = logging.getLogger(__name__)


class DepartmentAgentSelector:
    """Intelligent agent selection for chat routing"""
    
    def __init__(self):
        self.agent_manager = unified_agent_manager
        self.skills_manager = agent_skills_manager
    
    async def select_best_agent(
        self,
        department: str,
        required_skills: List[str],
        message_complexity: float = 0.5,
        priority_level: int = 2
    ) -> Optional[Dict[str, Any]]:
        """
        Select best agent based on department, skills, and availability
        
        Args:
            department: 2-letter department code
            required_skills: List of required skill names
            message_complexity: Complexity score (0.0-1.0)
            priority_level: Message priority level (1-5)
        
        Returns:
            Best agent dictionary or None if no agents available
        """
        try:
            # Map department code to department type
            dept_type = map_department_code(department)
            if not dept_type:
                logger.warning(f"Invalid department code: {department}")
                return None
            
            # Get ready agents in department
            ready_agents = await self.agent_manager.find_ready_agents(
                group_names=[dept_type.value], 
                limit=10
            )
            
            if not ready_agents:
                logger.info(f"No ready agents in department: {department}")
                return None
            
            # Score agents based on multiple factors
            best_agent = None
            best_score = 0.0
            
            for agent in ready_agents:
                score = await self._calculate_agent_score(
                    agent, required_skills, message_complexity, priority_level
                )
                
                logger.debug(f"Agent {agent.get('id', 'unknown')} scored: {score}")
                
                if score > best_score:
                    best_score = score
                    best_agent = agent
            
            logger.info(f"Selected best agent: {best_agent.get('id', 'unknown')} with score: {best_score}")
            return best_agent
            
        except Exception as e:
            logger.error(f"Agent selection failed: {e}")
            return None
    
    async def _calculate_agent_score(
        self,
        agent: Dict[str, Any],
        required_skills: List[str],
        message_complexity: float,
        priority_level: int
    ) -> float:
        """
        Calculate agent selection score based on multiple factors
        
        Scoring Factors:
        - Skill match: 0-40 points
        - Current workload: 0-25 points (lower is better)
        - Agent performance: 0-20 points
        - Department priority: 0-15 points
        
        Args:
            agent: Agent dictionary
            required_skills: List of required skills
            message_complexity: Message complexity (0.0-1.0)
            priority_level: Message priority (1-5)
        
        Returns:
            Score from 0-100 (higher is better)
        """
        score = 0.0
        
        # 1. Skill matching (40 points)
        agent_skills = agent.get('skills', [])
        skill_matches = 0
        if required_skills:
            for skill in required_skills:
                if skill in agent_skills:
                    skill_matches += 1
            skill_score = (skill_matches / len(required_skills)) * 40
        else:
            skill_score = 20  # Average score if no specific skills required
        score += skill_score
        
        # 2. Workload consideration (25 points)
        current_tasks = agent.get('current_tasks', 0)
        max_tasks = 5  # Assume max 5 concurrent tasks
        if current_tasks >= max_tasks:
            workload_score = 0
        else:
            workload_score = ((max_tasks - current_tasks) / max_tasks) * 25
        score += workload_score
        
        # 3. Agent performance (20 points)
        performance_score = agent.get('efficiency_score', 5.0) * 2  # Scale to 20 points
        score += min(performance_score, 20)
        
        # 4. Priority alignment (15 points)
        agent_priority = get_department_priority(agent.get('department', ''))
        priority_alignment = abs(priority_level - agent_priority)
        priority_score = max(0, 15 - priority_alignment)
        score += priority_score
        
        # Complexity adjustment bonus
        if message_complexity < 0.3 and skill_score >= 30:
            score += 5  # Bonus for simple requests handled by skilled agents
        
        return min(score, 100.0)


class WorkflowChatIntegration:
    """Integration between chat and dynamic workflow system"""
    
    def __init__(self):
        self.dynamic_workflow = dynamic_app
    
    async def route_to_workflow(
        self,
        message: str,
        department: Optional[str] = None,
        agent_id: Optional[str] = None,
        additional_context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Route chat message to appropriate workflow
        
        Args:
            message: User message
            department: Target department code
            agent_id: Assigned agent ID
            additional_context: Additional context parameters
        
        Returns:
            Workflow execution result
        """
        try:
            # Create workflow state for chat
            workflow_state = create_default_state(
                request_text=message,
                request_source="chat",
                guest_language="en"
            )
            
            # Add department context
            workflow_state.update({
                "department_context": {
                    "target_department": department,
                    "assigned_agent_id": agent_id,
                    "chat_mode": True
                },
                "additional_params": additional_context or {}
            })
            
            # Generate thread ID for workflow execution
            thread_id = str(uuid4())
            config = {"configurable": {"thread_id": thread_id}}
            
            # Execute workflow
            logger.info(f"Executing workflow for chat message: {message[:50]}...")
            result = await self.dynamic_workflow.ainvoke(workflow_state, config)
            
            return {
                "success": True,
                "workflow_id": thread_id,
                "execution_time_ms": int((time.time() - time.time()) * 1000),  # Placeholder
                "result": result,
                "tasks_created": result.get("executed_tasks", []),
                "business_outcome": result.get("booking_reference") or result.get("task_id")
            }
            
        except Exception as e:
            logger.error(f"Workflow execution failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "workflow_id": str(uuid4())
            }


class LeanChatService:
    """
    Lean chat service integrating dynamic workflow with department agents
    Primary chat processing engine for department-aware AI agent system
    """
    
    def __init__(self):
        self.agent_manager = unified_agent_manager
        self.skills_manager = agent_skills_manager
        self.agent_selector = DepartmentAgentSelector()
        self.workflow_integration = WorkflowChatIntegration()
        self.logger = logger
    
    async def process_chat_message(self, request: ChatRequest) -> ChatResponse:
        """
        Process chat message with department-aware routing
        
        Args:
            request: ChatRequest with all context
            
        Returns:
            ChatResponse with agent assignment and workflow execution
        """
        start_time = time.time()
        
        try:
            # Generate message and session IDs
            message_id = str(uuid4())
            thread_id = request.thread_id or str(uuid4())
            session_id = request.session_id or str(uuid4())
            
            # Determine target department
            target_department = await self._determine_department(
                request.message, 
                request.department_hint
            )
            
            if not target_department:
                return self._create_error_response(
                    "Could not determine appropriate department",
                    "DEPARTMENT_DETECTION_FAILED",
                    message_id, thread_id, session_id, start_time
                )
            
            # Check for human agent requirement
            if request.require_human_agent:
                return await self._create_human_escalation_response(
                    request.message, target_department, message_id, thread_id, session_id, start_time
                )
            
            # Agent selection and assignment
            assigned_agent = None
            responding_agent_info = None
            workflow_execution = None
            
            if request.enable_workflow_execution:
                # Select best agent for the request
                assigned_agent = await self.agent_selector.select_best_agent(
                    department=target_department,
                    required_skills=await self._extract_required_skills(request.message),
                    message_complexity=await self._analyze_message_complexity(request.message),
                    priority_level=int(request.priority.value)
                )
                
                if assigned_agent:
                    # Execute workflow with agent context
                    workflow_result = await self.workflow_integration.route_to_workflow(
                        message=request.message,
                        department=target_department,
                        agent_id=assigned_agent.get('id'),
                        additional_context=request.additional_context
                    )
                    
                    # Create workflow execution info
                    workflow_execution = WorkflowExecutionInfo(
                        workflow_id=workflow_result.get("workflow_id"),
                        execution_steps=[{
                            "step": "agent_assignment",
                            "status": "completed",
                            "agent_id": assigned_agent.get('id'),
                            "timestamp": datetime.utcnow().isoformat()
                        }],
                        execution_time_ms=workflow_result.get("execution_time_ms", 0),
                        tasks_created=workflow_result.get("tasks_created", []),
                        business_outcome=workflow_result.get("business_outcome"),
                        requires_human_followup=not workflow_result.get("success", False),
                        workflow_type="department_chat"
                    )
                    
                    # Create responding agent info
                    responding_agent_info = AgentInfo(
                        agent_id=assigned_agent.get('id'),
                        agent_name=assigned_agent.get('name', 'Unknown Agent'),
                        department=target_department,
                        department_name=get_department_name(target_department),
                        confidence_level=0.85,  # Based on agent score
                        skills_used=assigned_agent.get('skills', [])[:3],  # Top 3 skills
                        response_time_ms=2000,  # Estimated
                        status=assigned_agent.get('status', 'ready')
                    )
                else:
                    # No agents available
                    return await self._create_no_agents_response(
                        target_department, message_id, thread_id, session_id, start_time
                    )
            
            # Generate response based on context
            response_text = await self._generate_response(
                request.message, target_department, assigned_agent, workflow_execution
            )
            
            # Calculate total response time
            total_time = int((time.time() - start_time) * 1000)
            
            # Create final response
            return ChatResponse(
                response=response_text,
                responding_agent=responding_agent_info,
                suggested_agents=[],
                thread_id=thread_id,
                session_id=session_id,
                message_id=message_id,
                workflow_execution=workflow_execution,
                confidence=0.85 if assigned_agent else 0.60,
                satisfaction_prediction=4.2 if assigned_agent else 3.5,
                suggestions=await self._generate_suggestions(
                    request.message, target_department, assigned_agent
                ),
                requires_escalation=not bool(assigned_agent),
                escalation_options=["Request human supervisor", "Schedule callback"] if not assigned_agent else [],
                total_response_time_ms=total_time,
                agent_load_percentage=assigned_agent.get('load_percentage', 0) if assigned_agent else None,
                processing_language=request.language,
                model_version="1.0",
                timestamp=datetime.utcnow()
            )
            
        except Exception as e:
            self.logger.error(f"Chat message processing failed: {e}")
            return self._create_error_response(
                f"Processing failed: {str(e)}",
                "PROCESSING_ERROR",
                str(uuid4()), thread_id or str(uuid4()), 
                session_id or str(uuid4()), start_time
            )
    
    async def _determine_department(self, message: str, hint: Optional[str] = None) -> Optional[str]:
        """Determine target department from message and hint"""
        if hint and is_valid_department_code(hint):
            return hint.upper()
        
        # Simple keyword-based department detection
        message_lower = message.lower()
        keyword_mapping = {
            "FD": ["check in", "check out", "booking", "reservation", "front desk"],
            "HK": ["clean", "room", "housekeeping", "tidy", "linen", "amenities"],
            "MT": ["broken", "repair", "maintenance", "fix", "hvac", "plumbing", "electric"],
            "FB": ["food", "restaurant", "bar", "menu", "dining", "breakfast", "room service"],
            "SEC": ["security", "safety", "emergency", "lost", "theft", "incident"],
            "MG": ["manager", "complaint", "supervisor", "policy", "issue"],
            "HR": ["hr", "employee", "staff", "training", "hiring"],
            "FN": ["bill", "payment", "invoice", "finance", "charge", "cost"],
            "MK": ["marketing", "promotion", "offer", "advertisement", "event"],
            "IT": ["wifi", "internet", "computer", "technology", "software", "password"],
            "CONC": ["tour", "transport", "taxi", "recommendation", "attraction", "concierge"],
        }
        
        # Score departments based on keyword matches
        dept_scores = {}
        for dept_code, keywords in keyword_mapping.items():
            score = sum(1 for keyword in keywords if keyword in message_lower)
            if score > 0:
                dept_scores[dept_code] = score
        
        if dept_scores:
            best_dept = max(dept_scores, key=dept_scores.get)
            return best_dept
        
        return "FD"  # Default to front desk
    
    async def _extract_required_skills(self, message: str) -> List[str]:
        """Extract required skills from message"""
        message_lower = message.lower()
        skill_mapping = {
            "check in": ["hotel_checkin"],
            "check out": ["hotel_checkout"], 
            "booking": ["reservation_management"],
            "clean": ["room_management"],
            "broken": ["apartment_maintenance", "property_access"],
            "food": ["guest_communications"],
            "lost": ["guest_communications"],
            "wifi": ["property_access"],
        }
        
        for keyword, skills in skill_mapping.items():
            if keyword in message_lower:
                return skills
        
        return ["guest_communications"]  # Default skill
    
    async def _analyze_message_complexity(self, message: str) -> float:
        """Analyze message complexity (0.0-1.0)"""
        complexity_score = 0.0
        
        # Length factor
        if len(message) > 200:
            complexity_score += 0.3
        elif len(message) > 100:
            complexity_score += 0.2
        
        # Question vs statement
        if "?" in message:
            complexity_score += 0.1
        
        # Multiple requests
        sentence_count = message.count('.') + message.count('!') + message.count('?')
        if sentence_count > 2:
            complexity_score += 0.2
        
        # Specific details
        if any(word in message.lower() for word in ["room", "number", "time", "date"]):
            complexity_score += 0.1
        
        return min(complexity_score, 1.0)
    
    async def _generate_response(
        self, 
        message: str, 
        department: str, 
        agent: Optional[Dict[str, Any]], 
        workflow_result: Optional[WorkflowExecutionInfo]
    ) -> str:
        """Generate appropriate response based on context"""
        if agent:
            agent_name = agent.get('name', 'Agent')
            dept_name = get_department_name(department)
            return f"I'm {agent_name} from {dept_name}. I'll help you with your request: '{message}'. I'm working on this now and will get back to you shortly."
        elif workflow_result:
            return f"Your request has been processed through our automated system. Reference: {workflow_result.business_outcome or 'Processing complete'}."
        else:
            return f"Your message about '{message}' has been received. I'm routing this to the appropriate {get_department_name(department)} team for assistance."
    
    async def _generate_suggestions(
        self, 
        message: str, 
        department: str, 
        agent: Optional[Dict[str, Any]]
    ) -> List[str]:
        """Generate contextual suggestions based on message and department"""
        suggestions = []
        
        if not agent:
            suggestions.append("Try again in a few minutes when agents may be available")
            suggestions.append("Request human agent assistance")
            suggestions.append("Use emergency options for urgent requests")
        
        if department == "FD":
            suggestions.extend([
                "Have your booking reference ready",
                "Check-in starts at 3:00 PM",
                "Valid ID required for check-in"
            ])
        elif department == "HK":
            suggestions.extend([
                "Room cleaning typically takes 30 minutes",
                "Extra amenities available on request",
                "Housekeeping available 8 AM - 8 PM"
            ])
        elif department == "MT":
            suggestions.extend([
                "Emergency maintenance available 24/7",
                "Non-urgent requests handled within 4 hours",
                "Describe the issue in detail"
            ])
        
        return suggestions[:5]  # Limit to 5 suggestions
    
    async def _create_no_agents_response(
        self, department: str, message_id: str, thread_id: str, 
        session_id: str, start_time: float
    ) -> ChatResponse:
        """Create response when no agents are available"""
        return ChatResponse(
            response=f"No agents are currently available in {get_department_name(department)}. Your request has been queued and will be handled as soon as an agent becomes available.",
            responding_agent=None,
            suggested_agents=[],
            thread_id=thread_id,
            session_id=session_id,
            message_id=message_id,
            workflow_execution=None,
            confidence=0.3,
            satisfaction_prediction=2.5,
            suggestions=[
                "Try again in 5-10 minutes",
                "Request human supervisor",
                "Use urgent options for emergencies"
            ],
            requires_escalation=True,
            escalation_options=["Request human supervisor", "Schedule callback"],
            total_response_time_ms=int((time.time() - start_time) * 1000),
            processing_language="en",
            model_version="1.0",
            timestamp=datetime.utcnow()
        )
    
    async def _create_human_escalation_response(
        self, message: str, department: str, message_id: str,
        thread_id: str, session_id: str, start_time: float
    ) -> ChatResponse:
        """Create response for human agent requests"""
        return ChatResponse(
            response=f"Your request for human assistance has been forwarded to {get_department_name(department)}. A human agent will respond within 5 minutes.",
            responding_agent=AgentInfo(
                agent_id="human_pool",
                agent_name="Human Agent Pool",
                department=department,
                department_name=get_department_name(department),
                confidence_level=1.0,
                skills_used=["human_interaction"],
                response_time_ms=300000,  # 5 minutes
                status="ready"
            ),
            thread_id=thread_id,
            session_id=session_id,
            message_id=message_id,
            workflow_execution=None,
            confidence=1.0,
            satisfaction_prediction=4.0,
            suggestions=["Human agent will have full access to all systems"],
            requires_escalation=False,
            escalation_options=[],
            total_response_time_ms=int((time.time() - start_time) * 1000),
            processing_language="en",
            model_version="1.0",
            timestamp=datetime.utcnow()
        )
    
    def _create_error_response(
        self, error_message: str, error_code: str, message_id: str,
        thread_id: str, session_id: str, start_time: float
    ) -> ChatResponse:
        """Create error response"""
        return ChatResponse(
            response=error_message,
            responding_agent=None,
            suggested_agents=[],
            thread_id=thread_id,
            session_id=session_id,
            message_id=message_id,
            workflow_execution=None,
            confidence=0.0,
            satisfaction_prediction=1.0,
            suggestions=["Try again later", "Contact support directly"],
            requires_escalation=True,
            escalation_options=["Call front desk", "Email support"],
            total_response_time_ms=int((time.time() - start_time) * 1000),
            processing_language="en",
            model_version="1.0",
            timestamp=datetime.utcnow()
        )


# Global chat service instance
lean_chat_service = LeanChatService()