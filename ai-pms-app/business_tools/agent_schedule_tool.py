# app/business_tools/agent_schedule_tool.py
"""
Agent scheduling and availability management
Advanced scheduling with shift patterns, time-off management, and availability calendars
"""

from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta, timezone
import logging
import uuid
import json

from core.neo4j_db import neo4j_manager
from core.neo4j_schemas import AgentStatus

logger = logging.getLogger(__name__)

class AgentScheduleTool:
    """Advanced agent scheduling and availability management"""
    
    def __init__(self):
        self.neo4j_manager = neo4_manager
    
    async def create_shift_schedule(self, agent_id: str, schedule_config: Dict) -> Dict:
        """Create shift schedule for agent"""
        try:
            schedule_id = str(uuid.uuid4())
            
            async with self.neo4j_manager.get_session() as session:
                await session.run("""
                    MERGE (a:Agent {erp_agent_id: $agent_id})
                    CREATE (s:Schedule {
                        schedule_id: $schedule_id,
                        agent_id: $agent_id,
                        type: $schedule_type,
                        timezone: $timezone,
                        start_time: $start_time,
                        end_time: $end_time,
                        recurring_pattern: $recurring_pattern,
                        shift_details: $shift_details,
                        exceptions: $exceptions,
                        created_by: $created_by,
                        created_at: $created_at,
                        is_active: $is_active,
                        updated_at: $updated_at
                    }
                """, 
                    agent_id=agent_id,
                    schedule_id=schedule_id,
                    schedule_type=schedule_config.get("type", "recurring"),
                    timezone=schedule_config.get("timezone", "UTC"),
                    start_time=schedule_config.get("start_time"),
                    end_time=schedule_config.get("end_time"),
                    recurring_pattern=schedule_config.get("recurring_pattern", "weekly"),
                    shift_details=schedule_config.get("shift_details", {}),
                    exceptions=schedule_config.get("exceptions", []),
                    created_by=schedule_config.get("created_by", "system"),
                    created_at=datetime.utcnow().isoformat(),
                    is_active=True,
                    updated_at=datetime.utcnow().isoformat()
                )
                
                logger.info(f"Created shift schedule {schedule_id} for agent {agent_id}")
                
                return {
                    "success": True,
                    "schedule_id": schedule_id,
                    "agent_id": agent_id,
                    "type": schedule_config.get("type"),
                    "timezone": schedule_config.get("timezone", "UTC")
                }
                
        except Exception as e:
            logger.error(f"Failed to create shift schedule for agent {agent_id}: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def get_agent_schedule(self, agent_id: str, period: str = "current") -> Dict:
        """Get agent's current or historical schedule"""
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (a:Agent {erp_agent_id: $agent_id})-[r:HAS_SCHEDULE]->(s:Schedule)
                    WHERE s.is_active = true
                    AND s.created_at >= $period_start
                    AND s.created_at <= $period_end
                    RETURN s.schedule_id as schedule_id,
                           s.type as type,
                           s.timezone as timezone,
                           s.start_time as start_time,
                           s.end_time as end_time,
                           s.is_active as is_active,
                           s.shift_details as shift_details
                           s.created_at as created_at,
                           s.updated_at as updated_at
                    ORDER BY s.created_at DESC
                """, 
                    agent_id=agent_id,
                    period_start=self._get_period_start(period),
                    period_end=self._get_period_end(period)
                )
                
                schedules = []
                async for record in result:
                    schedules.append({
                        "schedule_id": record["schedule_id"],
                        "type": record["type"],
                        "timezone": record["timezone"],
                        "start_time": record["start_time"],
                        "end_time": record["end_time"],
                        "shift_details": record["shift_details"],
                        "is_active": record["is_active"],
                        "created_at": record["created_at"],
                        "updated_at": record["updated_at"]
                    })
                
                return {
                    "success": True,
                    "agent_id": agent_id,
                    "period": period,
                    "schedules": schedules
                }
                
        except Exception as e:
            logger.error(f"Failed to get schedule for agent {agent_id}: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "schedules": []
            }
    
    async def update_agent_schedule(self, agent_id: str, schedule_id: str, updates: Dict) -> Dict:
        """Update existing agent schedule"""
        try:
            async with self.neo4j_manager.get_session() as session:
                await session.run("""
                    MATCH (a:Agent {erp_agent_id: $agent_id})-[r:HAS_SCHEDULE]->(s:Schedule {schedule_id: $schedule_id})
                    SET s += $updates,
                        s.updated_at = datetime()
                    """, 
                    agent_id=agent_id,
                    schedule_id=schedule_id,
                    updates=updates
                )
                
                logger.info(f"Updated schedule {schedule_id} for agent {agent_id}")
                
                return {
                    "success": True,
                    "schedule_id": schedule_id,
                    "updated_at": datetime.utcnow().isoformat()
                }
                
        except Exception as e:
            logger.error(f"Failed to update schedule {schedule_id} for agent {agent_id}: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def request_timeoff(self, agent_id: str, timeoff_request: Dict) -> Dict:
        """Request time-off for agent"""
        try:
            timeoff_id = str(uuid.uuid4())
            
            async with self.neo4j_manager.get_session() as session:
                await session.run("""
                    MERGE (a:Agent {erp_agent_id: $agent_id})
                    CREATE (t:TimeOff {
                        timeoff_id: $timeoff_id,
                        agent_id: $agent_id,
                        type: $timeoff_type,
                        start_date: $start_date,
                        end_date: $end_date,
                        reason: $reason,
                        status: 'pending',
                        created_by: $created_by,
                        created_at: $created_at,
                        approved_by: null,
                        approved_at: null,
                        requires_coverage: $requires_coverage
                    }
                """, 
                    agent_id=agent_id,
                    timeoff_id=timeoff_id,
                    timeoff_type=timeoff_request.get("type", "vacation"),
                    start_date=timeoff_request.get("start_date"),
                    end_date=timeoff_request.get("end_date"),
                    reason=timeoff_request.get("reason", "Time off request"),
                    requires_coverage=timeoff_request.get("requires_coverage", False),
                    created_by=timeoff_request.get("created_by", "system"),
                    created_at=datetime.utcnow().isoformat(),
                    status='pending'
                )
                
                logger.info(f"Created timeoff request {timeoff_id} for agent {agent_id}")
                
                return {
                    "success": True,
                    "timeoff_id": timeoff_id,
                    "status": "pending",
                    "agent_id": agent_id
                }
                
        except Exception as e:
            logger.error(f"Failed to create timeoff request for agent {agent_id}: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def get_agent_availability(self, agent_id: str, date_range: Dict) -> Dict:
        """Get agent availability for specific date range"""
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (a:Agent {erp_agent_id: $agent_id})
                    OPTIONAL MATCH (a)-[:HAS_SCHEDULE]->(s:Schedule)
                    OPTIONAL MATCH (a)-[:HAS_TIMEOFF]->(t:TimeOff)
                    WHERE 
                        (s.start_time >= $start_date AND s.end_time <= $end_date)
                        OR
                        (t.start_date >= $start_date AND t.end_date <= $end_date)
                    RETURN 
                        a.erp_agent_id as agent_id,
                        a.name as name,
                        a.status as status,
                        s.type as schedule_type,
                        t.start_time as start_time,
                        t.end_time as end_time,
                        t.shift_details as shift_details,
                        t.is_active as is_active,
                        t.created_at as created_at
                    """, 
                    agent_id=agent_id,
                    start_date=date_range.get("start_date"),
                    end_date=date_range.get("end_date"),
                    timezone=date_range.get("timezone", "UTC")
                )
                
                records = []
                async for record in result:
                    availability_data = {
                        "date": record["start_time"],
                        "type": record["type"] or "unknown",
                        "available": record["is_active"],
                        "shift_details": record["shift_details"] if "shift_details" in record else {}
                    }
                    records.append(availability_data)
                
                return {
                    "success": True,
                    "agent_id": agent_id,
                    "date_range": date_range,
                    "availability": records,
                    "total_hours": self._calculate_available_hours(records)
                }
                
        except Exception as e:
            logger.error(f"Failed to get availability for agent {agent_id}: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "availability": records
            }
    
    def _get_period_start(self, period: str) -> str:
        """Get start date for period"""
        now = datetime.utcnow()
        
        if period == "current":
            # Current week
            return (now - timedelta(days=now.weekday())).strftime("%Y-%m-%d")
        elif period == "week":
            return (now - timedelta(days=7)).strftime("%Y-%m-%d")
        elif period == "month":
            return (now - timedelta(days=30)).strftime("%Y-%m-01")
        else:
            return "2000-01-01"  # Default to current year start
    
    def _get_period_end(self, period: str) -> str:
        """Get end date for period"""
        now = datetime.utcnow()
        
        if period == "current":
            return (now + timedelta(days=7-now.weekday())).strftime("%Y-%m-%d")
        elif period == "week":
            return (now + timedelta(days=7-now.weekday())).strftime("%Y-%m-%d")
        elif period == "month":
            # End of current month
            year, month = now.year, now.month
            last_day = (datetime(year, month + 1, 1) - timedelta(days=1)
            return last_day.strftime("%Y-%m-%d")
        else:
            return "2099-12-31"  # Default to far future
    
    def _calculate_available_hours(self, availability_records: List[Dict]) -> float:
        """Calculate total available hours from availability records"""
        total_hours = 0.0
        
        for record in availability_records:
            if record["available"] and record.get("type") in ["morning_shift", "evening_shift"]:
                # Calculate hours based on shift type
                if record["type"] == "morning_shift":
                    hours = 8.0  # 6 AM - 2 PM = 8 hours
                elif record["type"] == "evening_shift":
                    hours = 8.0  # 2 PM - 10 PM = 8 hours
                elif record["type"] == "night_shift":
                    hours = 8.0  # 10 PM - 6 AM = 8 hours
                else:
                    hours = 4.0  # Default to 4 hours
                
                total_hours += hours
            
        return total_hours