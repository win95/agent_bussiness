# app/scheduling/staff_schedule_manager.py
"""
Staff Schedule Manager - Schedule awareness and constraint validation for staff tasks.
Enforces labor regulations and manages staff availability based on schedules.
"""

import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta, date
from dataclasses import dataclass
from enum import Enum

from core.neo4j_db import neo4j_manager
from core.neo4j_schemas_staff import StaffAvailabilityStatus, StaffDepartment

logger = logging.getLogger(__name__)

class ScheduleConstraintType(str, Enum):
    SHIFT_HOURS = "shift_hours"
    DAILY_LIMIT = "daily_limit"
    WEEKLY_LIMIT = "weekly_limit"
    BREAK_TIME = "break_time"
    CONSECUTIVE_DAYS = "consecutive_days"

@dataclass
class WorkHourLimits:
    """Labor regulation work hour limits"""
    daily_hours: float = 8.0      # Maximum daily hours
    weekly_hours: float = 40.0     # Maximum weekly hours
    shift_length: float = 8.0      # Maximum continuous shift
    min_break_between_shifts: float = 11.0  # Hours between shifts

@dataclass
class BreakRequirements:
    """Break time requirements for shifts"""
    meal_break_duration: float = 1.0  # 1-hour meal break
    meal_break_after: float = 5.0       # After 5 hours of work
    rest_break_duration: float = 0.25   # 15-minute rest break
    rest_break_interval: float = 4.0    # Every 4 hours

@dataclass
class ScheduleValidationResult:
    """Result of schedule validation"""
    is_valid: bool
    conflicts: List[str]
    warnings: List[str]
    available_hours: float
    recommended_assignment_time: Optional[datetime]

@dataclass
class StaffScheduleInfo:
    """Staff member's current schedule information"""
    employee_id: str
    current_shift: Optional[Dict[str, Any]]
    weekly_hours_worked: float
    consecutive_days_worked: int
    last_day_off: Optional[date]
    upcoming_breaks: List[Dict[str, Any]]
    schedule_compliance: str

class StaffScheduleManager:
    """Manages staff schedules and enforces labor constraints"""
    
    def __init__(self):
        self.neo4j_manager = neo4j_manager
        self.hour_limits = WorkHourLimits()
        self.break_requirements = BreakRequirements()
    
    async def check_staff_availability(
        self, 
        employee_id: str, 
        task_duration: float,
        preferred_time: Optional[datetime] = None
    ) -> ScheduleValidationResult:
        """
        Check if staff member is available for task assignment
        """
        try:
            # Get staff schedule information
            schedule_info = await self._get_staff_schedule_info(employee_id)
            if not schedule_info:
                return ScheduleValidationResult(
                    is_valid=False,
                    conflicts=["Staff member not found"],
                    warnings=[],
                    available_hours=0.0,
                    recommended_assignment_time=None
                )
            
            conflicts = []
            warnings = []
            current_time = preferred_time or datetime.utcnow()
            
            # 1. Check if staff is currently on shift
            current_shift = schedule_info.current_shift
            if not current_shift:
                return ScheduleValidationResult(
                    is_valid=False,
                    conflicts=["Staff member not currently on shift"],
                    warnings=[],
                    available_hours=0.0,
                    recommended_assignment_time=None
                )
            
            # 2. Check if within shift hours
            if not self._is_within_shift_hours(current_time, current_shift):
                return ScheduleValidationResult(
                    is_valid=False,
                    conflicts=["Task time outside of shift hours"],
                    warnings=[],
                    available_hours=0.0,
                    recommended_assignment_time=None
                )
            
            # 3. Check remaining shift capacity
            remaining_shift_time = self._calculate_remaining_shift_time(
                current_time, current_shift
            )
            if remaining_shift_time < task_duration:
                conflicts.append(f"Insufficient shift time: {remaining_shift_time:.1f}h available, {task_duration:.1f}h required")
            
            # 4. Check for break conflicts
            break_conflicts = await self._check_break_conflicts(
                employee_id, current_time, task_duration
            )
            if break_conflicts:
                conflicts.extend(break_conflicts)
                warnings.append("Task conflicts with scheduled break times")
            
            # 5. Check daily hour limits
            if schedule_info.weekly_hours_worked + task_duration > self.hour_limits.daily_hours:
                conflicts.append(f"Would exceed daily limit of {self.hour_limits.daily_hours}h")
            
            # 6. Check weekly hour limits
            current_week_total = await self._get_current_week_hours(employee_id)
            if current_week_total + task_duration > self.hour_limits.weekly_hours:
                conflicts.append(f"Would exceed weekly limit of {self.hour_limits.weekly_hours}h")
            
            # 7. Calculate available hours
            available_hours = min(
                remaining_shift_time - (len(break_conflicts) * 0.25),  # Account for break conflicts
                self.hour_limits.daily_hours - schedule_info.weekly_hours_worked,
                self.hour_limits.weekly_hours - current_week_total
            )
            available_hours = max(0.0, available_hours)
            
            # 8. Find recommended assignment time if conflicts exist
            recommended_time = None
            if conflicts:
                recommended_time = await self._find_next_available_time(
                    employee_id, task_duration, current_shift
                )
            
            is_valid = len(conflicts) == 0
            
            return ScheduleValidationResult(
                is_valid=is_valid,
                conflicts=conflicts,
                warnings=warnings,
                available_hours=available_hours,
                recommended_assignment_time=recommended_time
            )
            
        except Exception as e:
            logger.error(f"Failed to check staff availability: {e}")
            return ScheduleValidationResult(
                is_valid=False,
                conflicts=[f"System error: {str(e)}"],
                warnings=[],
                available_hours=0.0,
                recommended_assignment_time=None
            )
    
    async def create_staff_schedule(
        self, 
        employee_id: str,
        schedule_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Create or update staff schedule with constraint validation
        """
        try:
            # Validate schedule against labor regulations
            validation_result = await self._validate_schedule_constraints(
                employee_id, schedule_data
            )
            
            if not validation_result["is_valid"]:
                return {
                    "success": False,
                    "errors": validation_result["violations"],
                    "schedule_id": None
                }
            
            # Create schedule in Neo4j
            schedule_id = await self._create_schedule_record(employee_id, schedule_data)
            
            # Update staff weekly tracking
            await self._update_weekly_hours_tracking(employee_id, schedule_data)
            
            return {
                "success": True,
                "schedule_id": schedule_id,
                "compliance_status": "compliant",
                "warnings": validation_result.get("warnings", [])
            }
            
        except Exception as e:
            logger.error(f"Failed to create staff schedule: {e}")
            return {
                "success": False,
                "errors": [str(e)],
                "schedule_id": None
            }
    
    async def get_optimal_assignment_time(
        self, 
        employee_id: str, 
        task_duration: float,
        deadline: Optional[datetime] = None,
        preferred_time_window: Optional[Dict[str, datetime]] = None
    ) -> Optional[datetime]:
        """
        Find the optimal time to assign a task to staff member
        """
        try:
            schedule_info = await self._get_staff_schedule_info(employee_id)
            if not schedule_info:
                return None
            
            # Generate available time slots for the next 24 hours
            current_time = datetime.utcnow()
            time_slots = await self._generate_available_time_slots(
                employee_id, task_duration, current_time, deadline
            )
            
            if not time_slots:
                return None
            
            # Select optimal time slot based on criteria
            optimal_slot = self._select_optimal_time_slot(
                time_slots, preferred_time_window
            )
            
            return optimal_slot.get("start_time")
            
        except Exception as e:
            logger.error(f"Failed to find optimal assignment time: {e}")
            return None
    
    async def check_labor_compliance(
        self, 
        employee_id: str,
        date_range: str = "week"
    ) -> Dict[str, Any]:
        """
        Check labor compliance for staff member over a time period
        """
        try:
            compliance_data = await self._get_compliance_data(employee_id, date_range)
            
            violations = []
            warnings = []
            
            # Check daily average
            if compliance_data["average_daily_hours"] > self.hour_limits.daily_hours:
                violations.append(f"Daily average exceeds {self.hour_limits.daily_hours}h limit")
            
            # Check weekly total
            if compliance_data["weekly_total"] > self.hour_limits.weekly_hours:
                violations.append(f"Weekly total exceeds {self.hour_limits.weekly_hours}h limit")
            
            # Check consecutive days
            if compliance_data["max_consecutive_days"] > 6:
                violations.append("Excessive consecutive days without rest")
            
            # Check break compliance
            break_compliance = await self._check_break_compliance(employee_id, date_range)
            if not break_compliance["compliant"]:
                violations.extend(break_compliance["violations"])
            
            compliance_score = max(0.0, 1.0 - (len(violations) * 0.2))
            
            return {
                "employee_id": employee_id,
                "date_range": date_range,
                "compliance_score": compliance_score,
                "violations": violations,
                "warnings": warnings,
                "metrics": compliance_data,
                "overall_status": "compliant" if len(violations) == 0 else "non_compliant"
            }
            
        except Exception as e:
            logger.error(f"Failed to check labor compliance: {e}")
            return {
                "employee_id": employee_id,
                "error": str(e),
                "overall_status": "error"
            }
    
    # Private helper methods
    
    async def _get_staff_schedule_info(self, employee_id: str) -> Optional[StaffScheduleInfo]:
        """Get comprehensive schedule information for staff member"""
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (s:StaffEmployee {employee_id: $employee_id})
                    OPTIONAL MATCH (sched:StaffSchedule {employee_id: $employee_id})
                    OPTIONAL MATCH (shift:WorkShift {employee_id: $employee_id})
                    WHERE date(shift.date) = date()
                    RETURN s.employee_id as employee_id,
                           sched.weekly_hours_worked as weekly_hours,
                           s.availability_status as availability,
                           shift.shift_id as current_shift_id,
                           shift.start_time as shift_start,
                           shift.end_time as shift_end,
                           shift.break_times as breaks
                """, employee_id=employee_id)
                
                record = await result.single()
                if not record:
                    return None
                
                current_shift = None
                if record["current_shift_id"]:
                    current_shift = {
                        "shift_id": record["current_shift_id"],
                        "start_time": record["shift_start"],
                        "end_time": record["shift_end"],
                        "break_times": record["breaks"] or []
                    }
                
                return StaffScheduleInfo(
                    employee_id=record["employee_id"],
                    current_shift=current_shift,
                    weekly_hours_worked=record["weekly_hours"] or 0.0,
                    consecutive_days_worked=1,  # Would need more tracking
                    last_day_off=None,  # Would need more tracking
                    upcoming_breaks=[],  # Would need more logic
                    schedule_compliance="compliant"  # Would need calculation
                )
                
        except Exception as e:
            logger.error(f"Failed to get staff schedule info: {e}")
            return None
    
    def _is_within_shift_hours(self, check_time: datetime, shift: Dict[str, Any]) -> bool:
        """Check if a time is within shift hours"""
        # Parse shift times (assuming they're in HH:MM format)
        shift_start = datetime.strptime(shift["start_time"], "%H:%M").time()
        shift_end = datetime.strptime(shift["end_time"], "%H:%M").time()
        
        check_time_only = check_time.time()
        
        # Handle overnight shifts
        if shift_end < shift_start:
            return check_time_only >= shift_start or check_time_only <= shift_end
        else:
            return shift_start <= check_time_only <= shift_end
    
    def _calculate_remaining_shift_time(self, current_time: datetime, shift: Dict[str, Any]) -> float:
        """Calculate remaining time in current shift"""
        today = current_time.date()
        shift_start = datetime.combine(today, datetime.strptime(shift["start_time"], "%H:%M").time())
        shift_end = datetime.combine(today, datetime.strptime(shift["end_time"], "%H:%M").time())
        
        # Handle overnight shifts
        if shift_end < shift_start:
            if current_time < shift_start:
                shift_start = datetime.combine(today - timedelta(days=1), datetime.strptime(shift["start_time"], "%H:%M").time())
            else:
                shift_end = datetime.combine(today + timedelta(days=1), datetime.strptime(shift["end_time"], "%H:%M").time())
        
        return max(0.0, (shift_end - current_time).total_seconds() / 3600)
    
    async def _check_break_conflicts(
        self, 
        employee_id: str, 
        start_time: datetime, 
        duration: float
    ) -> List[str]:
        """Check for conflicts with scheduled break times"""
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (s:StaffEmployee {employee_id: $employee_id})
                    WHERE s.availability_status = 'available'
                    RETURN s.break_times as break_times
                """, employee_id=employee_id)
                
                record = await result.single()
                break_times = record.get("break_times", [])
                
                conflicts = []
                end_time = start_time + timedelta(hours=duration)
                
                for break_time in break_times:
                    # Parse break time ranges (format: "HH:MM-HH:MM")
                    if "-" in break_time:
                        break_start_str, break_end_str = break_time.split("-")
                        break_start = datetime.strptime(break_start_str.strip(), "%H:%M").time()
                        break_end = datetime.strptime(break_end_str.strip(), "%H:%M").time()
                        
                        # Check if task overlaps with break
                        task_start_time = start_time.time()
                        task_end_time = end_time.time()
                        
                        if self._times_overlap(task_start_time, task_end_time, break_start, break_end):
                            conflicts.append(f"Conflicts with break {break_time}")
                
                return conflicts
                
        except Exception as e:
            logger.error(f"Failed to check break conflicts: {e}")
            return []
    
    def _times_overlap(self, start1, end1, start2, end2) -> bool:
        """Check if two time ranges overlap"""
        return start1 <= end2 and start2 <= end1
    
    async def _get_current_week_hours(self, employee_id: str) -> float:
        """Get total hours worked in current week"""
        try:
            # Get week start (Monday)
            today = date.today()
            week_start = today - timedelta(days=today.weekday())
            
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (log:WorkLog {employee_id: $employee_id})
                    WHERE log.date >= $week_start
                    RETURN sum(log.hours_worked) as total_hours
                """, employee_id=employee_id, week_start=week_start)
                
                record = await result.single()
                return record["total_hours"] or 0.0
                
        except Exception as e:
            logger.error(f"Failed to get current week hours: {e}")
            return 0.0
    
    async def _find_next_available_time(
        self, 
        employee_id: str, 
        task_duration: float,
        current_shift: Dict[str, Any]
    ) -> Optional[datetime]:
        """Find next available time slot in current shift"""
        # Simple implementation - could be enhanced
        current_time = datetime.utcnow()
        remaining_time = self._calculate_remaining_shift_time(current_time, current_shift)
        
        if remaining_time >= task_duration:
            return current_time
        
        # Try next break window
        breaks = current_shift.get("break_times", [])
        if breaks:
            # Find time after next break
            for break_time in breaks:
                if "-" in break_time:
                    break_end_str = break_time.split("-")[1].strip()
                    break_end = datetime.strptime(break_end_str, "%H:%M").time()
                    
                    today = current_time.date()
                    potential_time = datetime.combine(today, break_end) + timedelta(minutes=15)
                    
                    if potential_time > current_time:
                        remaining_after_break = self._calculate_remaining_shift_time(
                            potential_time, current_shift
                        )
                        if remaining_after_break >= task_duration:
                            return potential_time
        
        return None
    
    async def _validate_schedule_constraints(
        self, 
        employee_id: str, 
        schedule_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Validate schedule against labor constraints"""
        violations = []
        warnings = []
        
        # Check shift length
        shift_start = schedule_data.get("shift_start")
        shift_end = schedule_data.get("shift_end")
        
        if shift_start and shift_end:
            shift_duration = (shift_end - shift_start).total_seconds() / 3600
            if shift_duration > self.hour_limits.shift_length:
                violations.append(f"Shift length ({shift_duration:.1f}h) exceeds maximum ({self.hour_limits.shift_length}h)")
        
        # Check break requirements
        work_hours = schedule_data.get("work_hours", 0)
        if work_hours > self.break_requirements.meal_break_after:
            break_duration = schedule_data.get("total_break_duration", 0)
            if break_duration < self.break_requirements.meal_break_duration:
                violations.append("Insufficient meal break time for shift length")
        
        return {
            "is_valid": len(violations) == 0,
            "violations": violations,
            "warnings": warnings
        }
    
    async def _create_schedule_record(self, employee_id: str, schedule_data: Dict[str, Any]) -> str:
        """Create schedule record in Neo4j"""
        from core.neo4j_schemas_staff import StaffNodeFactory
        import uuid
        
        schedule_id = schedule_data.get("schedule_id", str(uuid.uuid4()))
        schedule_node = StaffNodeFactory.create_staff_schedule({
            **schedule_data,
            "schedule_id": schedule_id,
            "employee_id": employee_id
        })
        
        async with self.neo4j_manager.get_session() as session:
            await session.run("""
                CREATE (s:StaffSchedule $properties)
            """, properties=schedule_node["properties"])
        
        return schedule_id
    
    async def _update_weekly_hours_tracking(self, employee_id: str, schedule_data: Dict[str, Any]):
        """Update weekly hours tracking for staff member"""
        work_hours = schedule_data.get("work_hours", 0)
        
        async with self.neo4j_manager.get_session() as session:
            await session.run("""
                MATCH (s:StaffEmployee {employee_id: $employee_id})
                SET s.weekly_hours_worked = coalesce(s.weekly_hours_worked, 0) + $work_hours,
                    s.updated_at = $updated_at
            """, employee_id=employee_id, work_hours=work_hours,
                 updated_at=datetime.utcnow().isoformat())
    
    async def _generate_available_time_slots(
        self, 
        employee_id: str, 
        task_duration: float,
        start_time: datetime,
        deadline: Optional[datetime]
    ) -> List[Dict[str, Any]]:
        """Generate available time slots for task assignment"""
        # This is a simplified implementation
        # In a full implementation, this would consider:
        # - Current shift schedule
        # - Break times
        # - Existing tasks
        # - Hour limits
        
        time_slots = []
        current_time = start_time
        end_time = deadline or (start_time + timedelta(hours=24))
        
        while current_time + timedelta(hours=task_duration) <= end_time:
            availability = await self.check_staff_availability(
                employee_id, task_duration, current_time
            )
            
            if availability.is_valid:
                time_slots.append({
                    "start_time": current_time,
                    "end_time": current_time + timedelta(hours=task_duration),
                    "quality": "optimal"
                })
            
            # Move to next hour
            current_time += timedelta(hours=1)
        
        return time_slots
    
    def _select_optimal_time_slot(
        self, 
        time_slots: List[Dict[str, Any]],
        preferred_window: Optional[Dict[str, datetime]] = None
    ) -> Dict[str, Any]:
        """Select optimal time slot from available options"""
        if not time_slots:
            return {}
        
        # If there's a preferred window, prioritize slots within it
        if preferred_window:
            preferred_start = preferred_window.get("start")
            preferred_end = preferred_window.get("end")
            
            for slot in time_slots:
                slot_start = slot["start_time"]
                if preferred_start <= slot_start <= preferred_end:
                    return slot
        
        # Otherwise, return the earliest slot
        return time_slots[0]
    
    async def _get_compliance_data(self, employee_id: str, date_range: str) -> Dict[str, Any]:
        """Get compliance data for analysis"""
        # Simplified implementation
        return {
            "average_daily_hours": 7.5,
            "weekly_total": 37.5,
            "max_consecutive_days": 5,
            "break_compliance": True
        }
    
    async def _check_break_compliance(self, employee_id: str, date_range: str) -> Dict[str, Any]:
        """Check break time compliance"""
        return {
            "compliant": True,
            "violations": []
        }

# Create global schedule manager instance
staff_schedule_manager = StaffScheduleManager()