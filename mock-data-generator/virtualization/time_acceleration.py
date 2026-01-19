"""
Time Acceleration and Simulation Replay System for Hotel AI Virtualization
Advanced time manipulation and replay capabilities for simulation analysis
"""

import asyncio
import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Callable, Tuple
from dataclasses import dataclass, field, asdict
from enum import Enum
from collections import defaultdict, deque
import logging
import uuid

logger = logging.getLogger(__name__)

class TimeMode(Enum):
    """Time operation modes"""
    REAL_TIME = "real_time"
    ACCELERATED = "accelerated"
    PAUSED = "paused"
    STEP_FORWARD = "step_forward"
    REPLAY = "replay"

class ReplayMode(Enum):
    """Replay operation modes"""
    FULL_SPEED = "full_speed"
    VARIABLE_SPEED = "variable_speed"
    STEP_BY_STEP = "step_by_step"
    BOOKMARK_NAVIGATION = "bookmark_navigation"

class EventType(Enum):
    """Types of events that can be recorded and replayed"""
    AGENT_ACTION = "agent_action"
    GUEST_INTERACTION = "guest_interaction"
    COORDINATION_EVENT = "coordination_event"
    SYSTEM_METRIC = "system_metric"
    BOOKING_EVENT = "booking_event"
    SERVICE_REQUEST = "service_request"
    SCALABILITY_TEST = "scalability_test"
    CUSTOM_EVENT = "custom_event"

@dataclass
class TimeEvent:
    """Event recorded at a specific point in time"""
    id: str
    timestamp: datetime
    event_type: EventType
    source: str  # Source component or agent
    data: Dict[str, Any] = field(default_factory=dict)
    tags: Dict[str, str] = field(default_factory=dict)
    duration: Optional[timedelta] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat(),
            "event_type": self.event_type.value,
            "source": self.source,
            "data": self.data,
            "tags": self.tags,
            "duration": self.duration.total_seconds() if self.duration else None
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'TimeEvent':
        """Create from dictionary"""
        return cls(
            id=data["id"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            event_type=EventType(data["event_type"]),
            source=data["source"],
            data=data["data"],
            tags=data.get("tags", {}),
            duration=timedelta(seconds=data["duration"]) if data.get("duration") else None
        )

@dataclass
class TimeBookmark:
    """Bookmark for navigation in replay"""
    id: str
    name: str
    timestamp: datetime
    description: str
    event_count: int
    created_at: datetime = field(default_factory=datetime.now)

@dataclass
class RecordingSession:
    """Recording session for events"""
    id: str
    name: str
    description: str
    start_time: datetime
    end_time: Optional[datetime] = None
    events: List[TimeEvent] = field(default_factory=list)
    bookmarks: List[TimeBookmark] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    is_recording: bool = False
    
    def add_event(self, event: TimeEvent):
        """Add event to recording"""
        self.events.append(event)
        
        # Update end time
        if self.events:
            self.end_time = max(e.timestamp for e in self.events)
    
    def add_bookmark(self, bookmark: TimeBookmark):
        """Add bookmark to recording"""
        self.bookmarks.append(bookmark)
    
    def get_events_in_range(self, start_time: datetime, end_time: datetime) -> List[TimeEvent]:
        """Get events within time range"""
        return [e for e in self.events if start_time <= e.timestamp <= end_time]
    
    def get_events_by_type(self, event_type: EventType) -> List[TimeEvent]:
        """Get events by type"""
        return [e for e in self.events if e.event_type == event_type]

class VirtualClock:
    """Advanced virtual clock with time acceleration and replay capabilities"""
    
    def __init__(self):
        self.time_mode = TimeMode.REAL_TIME
        self.acceleration_factor = 1.0
        self.virtual_time = datetime.now()
        self.real_start_time = datetime.now()
        self.virtual_start_time = datetime.now()
        
        # Clock state
        self.is_running = False
        self.paused_time = None
        self.total_paused_duration = timedelta(0)
        
        # Event recording
        self.recording_sessions: Dict[str, RecordingSession] = {}
        self.active_recording_id: Optional[str] = None
        self.event_handlers: Dict[EventType, List[Callable]] = defaultdict(list)
        
        # Time synchronization
        self.sync_callbacks: List[Callable[[datetime], None]] = []
        
        # Background tasks
        self.clock_task = None
        self.recording_task = None
    
    async def start(self, time_mode: TimeMode = TimeMode.REAL_TIME, 
                   acceleration_factor: float = 1.0):
        """Start the virtual clock"""
        self.time_mode = time_mode
        self.acceleration_factor = acceleration_factor
        self.is_running = True
        self.real_start_time = datetime.now()
        self.virtual_start_time = datetime.now()
        
        # Start background clock task
        self.clock_task = asyncio.create_task(self._clock_loop())
        
        logger.info(f"Virtual clock started in {time_mode.value} mode with acceleration {acceleration_factor}x")
    
    async def stop(self):
        """Stop the virtual clock"""
        self.is_running = False
        
        if self.clock_task:
            self.clock_task.cancel()
        
        if self.recording_task:
            self.recording_task.cancel()
        
        # Stop any active recording
        if self.active_recording_id:
            await self.stop_recording()
        
        logger.info("Virtual clock stopped")
    
    async def pause(self):
        """Pause the virtual clock"""
        if self.time_mode != TimeMode.PAUSED:
            self.paused_time = datetime.now()
            self.time_mode = TimeMode.PAUSED
            logger.info("Virtual clock paused")
    
    async def resume(self):
        """Resume the virtual clock"""
        if self.time_mode == TimeMode.PAUSED and self.paused_time:
            pause_duration = datetime.now() - self.paused_time
            self.total_paused_duration += pause_duration
            self.paused_time = None
            
            # Restore previous mode
            if self.acceleration_factor == 1.0:
                self.time_mode = TimeMode.REAL_TIME
            else:
                self.time_mode = TimeMode.ACCELERATED
            
            logger.info("Virtual clock resumed")
    
    async def set_acceleration(self, factor: float):
        """Set time acceleration factor"""
        if factor <= 0:
            raise ValueError("Acceleration factor must be positive")
        
        self.acceleration_factor = factor
        
        if factor == 1.0:
            self.time_mode = TimeMode.REAL_TIME
        else:
            self.time_mode = TimeMode.ACCELERATED
        
        logger.info(f"Time acceleration set to {factor}x")
    
    def get_current_time(self) -> datetime:
        """Get current virtual time"""
        if self.time_mode == TimeMode.REAL_TIME:
            return datetime.now()
        elif self.time_mode == TimeMode.PAUSED:
            return self.virtual_time
        elif self.time_mode == TimeMode.ACCELERATED:
            if not self.is_running:
                return self.virtual_time
            
            # Calculate accelerated time
            real_elapsed = datetime.now() - self.real_start_time - self.total_paused_duration
            virtual_elapsed = real_elapsed * self.acceleration_factor
            return self.virtual_start_time + virtual_elapsed
        else:
            return self.virtual_time
    
    async def step_forward(self, duration: timedelta):
        """Step forward in time (for step mode)"""
        self.virtual_time += duration
        await self._trigger_sync_callbacks(self.virtual_time)
        logger.info(f"Stepped forward by {duration}")
    
    # Recording functionality
    async def start_recording(self, name: str, description: str = "") -> str:
        """Start recording events"""
        if self.active_recording_id:
            raise RuntimeError("Recording already in progress")
        
        session_id = f"recording_{uuid.uuid4().hex[:8]}"
        session = RecordingSession(
            id=session_id,
            name=name,
            description=description,
            start_time=self.get_current_time(),
            is_recording=True
        )
        
        self.recording_sessions[session_id] = session
        self.active_recording_id = session_id
        
        logger.info(f"Started recording session {session_id}: {name}")
        return session_id
    
    async def stop_recording(self):
        """Stop current recording session"""
        if not self.active_recording_id:
            raise RuntimeError("No active recording session")
        
        session = self.recording_sessions[self.active_recording_id]
        session.is_recording = False
        session.end_time = self.get_current_time()
        
        logger.info(f"Stopped recording session {self.active_recording_id}: {len(session.events)} events recorded")
        
        self.active_recording_id = None
    
    async def record_event(self, event_type: EventType, source: str, 
                          data: Dict[str, Any], tags: Dict[str, str] = None):
        """Record an event"""
        if not self.active_recording_id:
            return
        
        event = TimeEvent(
            id=f"event_{uuid.uuid4().hex[:8]}",
            timestamp=self.get_current_time(),
            event_type=event_type,
            source=source,
            data=data,
            tags=tags or {}
        )
        
        session = self.recording_sessions[self.active_recording_id]
        session.add_event(event)
        
        # Trigger event handlers
        await self._trigger_event_handlers(event)
    
    async def add_bookmark(self, name: str, description: str = "") -> str:
        """Add bookmark to current recording"""
        if not self.active_recording_id:
            raise RuntimeError("No active recording session")
        
        session = self.recording_sessions[self.active_recording_id]
        
        bookmark = TimeBookmark(
            id=f"bookmark_{uuid.uuid4().hex[:8]}",
            name=name,
            description=description,
            timestamp=self.get_current_time(),
            event_count=len(session.events)
        )
        
        session.add_bookmark(bookmark)
        logger.info(f"Added bookmark '{name}' at {bookmark.timestamp}")
        
        return bookmark.id
    
    async def _clock_loop(self):
        """Main clock loop"""
        while self.is_running:
            try:
                if self.time_mode != TimeMode.PAUSED:
                    self.virtual_time = self.get_current_time()
                    await self._trigger_sync_callbacks(self.virtual_time)
                
                await asyncio.sleep(0.1)  # Update every 100ms
            except Exception as e:
                logger.error(f"Error in clock loop: {e}")
                await asyncio.sleep(1)
    
    async def _trigger_sync_callbacks(self, current_time: datetime):
        """Trigger time synchronization callbacks"""
        for callback in self.sync_callbacks:
            try:
                await callback(current_time)
            except Exception as e:
                logger.error(f"Error in sync callback: {e}")
    
    async def _trigger_event_handlers(self, event: TimeEvent):
        """Trigger event handlers for recorded event"""
        for handler in self.event_handlers[event.event_type]:
            try:
                await handler(event)
            except Exception as e:
                logger.error(f"Error in event handler: {e}")

class SimulationReplayEngine:
    """Engine for replaying recorded simulations"""
    
    def __init__(self, virtual_clock: VirtualClock):
        self.virtual_clock = virtual_clock
        self.replay_mode = ReplayMode.FULL_SPEED
        self.is_replaying = False
        self.current_replay_session: Optional[RecordingSession] = None
        self.replay_position = 0
        self.replay_speed = 1.0
        
        # Replay state
        self.replay_start_time: Optional[datetime] = None
        self.replay_events_to_process: List[TimeEvent] = []
        self.bookmark_callbacks: Dict[str, List[Callable]] = defaultdict(list)
        
        # Background task
        self.replay_task = None
    
    async def start_replay(self, recording_id: str, mode: ReplayMode = ReplayMode.FULL_SPEED,
                           start_time: datetime = None, end_time: datetime = None) -> bool:
        """Start replaying a recording session"""
        if recording_id not in self.virtual_clock.recording_sessions:
            logger.error(f"Recording {recording_id} not found")
            return False
        
        if self.is_replaying:
            logger.error("Replay already in progress")
            return False
        
        self.current_replay_session = self.virtual_clock.recording_sessions[recording_id]
        self.replay_mode = mode
        self.is_replaying = True
        self.replay_position = 0
        
        # Filter events for time range
        all_events = self.current_replay_session.events
        if start_time or end_time:
            start = start_time or self.current_replay_session.start_time
            end = end_time or self.current_replay_session.end_time
            self.replay_events_to_process = [
                e for e in all_events if start <= e.timestamp <= end
            ]
        else:
            self.replay_events_to_process = all_events.copy()
        
        self.replay_events_to_process.sort(key=lambda e: e.timestamp)
        
        logger.info(f"Starting replay of {len(self.replay_events_to_process)} events in {mode.value} mode")
        
        # Start replay based on mode
        if mode == ReplayMode.FULL_SPEED:
            self.replay_task = asyncio.create_task(self._replay_full_speed())
        elif mode == ReplayMode.VARIABLE_SPEED:
            self.replay_task = asyncio.create_task(self._replay_variable_speed())
        elif mode == ReplayMode.STEP_BY_STEP:
            self.replay_task = asyncio.create_task(self._replay_step_by_step())
        elif mode == ReplayMode.BOOKMARK_NAVIGATION:
            self.replay_task = asyncio.create_task(self._replay_bookmark_navigation())
        
        return True
    
    async def stop_replay(self):
        """Stop current replay"""
        if not self.is_replaying:
            return
        
        self.is_replaying = False
        
        if self.replay_task:
            self.replay_task.cancel()
        
        logger.info("Replay stopped")
    
    async def set_replay_speed(self, speed: float):
        """Set replay speed multiplier"""
        if speed <= 0:
            raise ValueError("Replay speed must be positive")
        
        self.replay_speed = speed
        logger.info(f"Replay speed set to {speed}x")
    
    async def jump_to_bookmark(self, bookmark_id: str) -> bool:
        """Jump to specific bookmark"""
        if not self.current_replay_session:
            return False
        
        bookmark = next((b for b in self.current_replay_session.bookmarks if b.id == bookmark_id), None)
        if not bookmark:
            return False
        
        # Set replay position to bookmark timestamp
        self.replay_position = 0
        for i, event in enumerate(self.replay_events_to_process):
            if event.timestamp >= bookmark.timestamp:
                self.replay_position = i
                break
        
        # Trigger bookmark callbacks
        await self._trigger_bookmark_callbacks(bookmark_id)
        
        logger.info(f"Jumped to bookmark '{bookmark.name}' at {bookmark.timestamp}")
        return True
    
    async def add_bookmark_callback(self, bookmark_id: str, callback: Callable):
        """Add callback for bookmark"""
        self.bookmark_callbacks[bookmark_id].append(callback)
    
    async def _replay_full_speed(self):
        """Replay events at full speed (no timing constraints)"""
        self.replay_start_time = datetime.now()
        
        for i, event in enumerate(self.replay_events_to_process[self.replay_position:]):
            if not self.is_replaying:
                break
            
            self.replay_position = self.replay_position + 1
            
            # Set virtual clock to event time
            self.virtual_clock.virtual_time = event.timestamp
            
            # Replay event
            await self._replay_event(event)
            
            # Small delay to prevent overwhelming the system
            await asyncio.sleep(0.01)
        
        await self._finish_replay()
    
    async def _replay_variable_speed(self):
        """Replay events with variable speed control"""
        self.replay_start_time = datetime.now()
        
        if not self.replay_events_to_process:
            await self._finish_replay()
            return
        
        first_event_time = self.replay_events_to_process[0].timestamp
        
        for i, event in enumerate(self.replay_events_to_process[self.replay_position:]):
            if not self.is_replaying:
                break
            
            self.replay_position = self.replay_position + 1
            
            # Calculate when this event should occur
            real_time_offset = (event.timestamp - first_event_time).total_seconds() / self.replay_speed
            target_real_time = self.replay_start_time + timedelta(seconds=real_time_offset)
            
            # Wait until target time
            current_time = datetime.now()
            if current_time < target_real_time:
                await asyncio.sleep((target_real_time - current_time).total_seconds())
            
            # Set virtual clock and replay event
            self.virtual_clock.virtual_time = event.timestamp
            await self._replay_event(event)
        
        await self._finish_replay()
    
    async def _replay_step_by_step(self):
        """Replay events step by step (manual control)"""
        logger.info("Step-by-step replay mode. Use advance_step() to move to next event.")
        
        while self.is_replaying and self.replay_position < len(self.replay_events_to_process):
            await asyncio.sleep(0.1)  # Wait for manual advancement
    
    async def advance_step(self) -> bool:
        """Advance one step in step-by-step mode"""
        if not self.is_replaying or self.replay_mode != ReplayMode.STEP_BY_STEP:
            return False
        
        if self.replay_position >= len(self.replay_events_to_process):
            await self._finish_replay()
            return False
        
        event = self.replay_events_to_process[self.replay_position]
        self.replay_position += 1
        
        # Set virtual clock and replay event
        self.virtual_clock.virtual_time = event.timestamp
        await self._replay_event(event)
        
        return True
    
    async def _replay_bookmark_navigation(self):
        """Replay with bookmark navigation"""
        logger.info("Bookmark navigation mode. Use jump_to_bookmark() to navigate.")
        
        # Wait for manual navigation
        while self.is_replaying:
            await asyncio.sleep(0.1)
    
    async def _replay_event(self, event: TimeEvent):
        """Replay a single event"""
        # Trigger original event handlers
        await self.virtual_clock._trigger_event_handlers(event)
        
        # Special handling for different event types
        if event.event_type == EventType.AGENT_ACTION:
            await self._replay_agent_action(event)
        elif event.event_type == EventType.GUEST_INTERACTION:
            await self._replay_guest_interaction(event)
        elif event.event_type == EventType.COORDINATION_EVENT:
            await self._replay_coordination_event(event)
        elif event.event_type == EventType.SYSTEM_METRIC:
            await self._replay_system_metric(event)
    
    async def _replay_agent_action(self, event: TimeEvent):
        """Replay agent action event"""
        # This would interface with the coordination manager
        pass
    
    async def _replay_guest_interaction(self, event: TimeEvent):
        """Replay guest interaction event"""
        # This would interface with the guest interaction simulator
        pass
    
    async def _replay_coordination_event(self, event: TimeEvent):
        """Replay coordination event"""
        # This would interface with the coordination manager
        pass
    
    async def _replay_system_metric(self, event: TimeEvent):
        """Replay system metric event"""
        # This would interface with the metrics collector
        pass
    
    async def _trigger_bookmark_callbacks(self, bookmark_id: str):
        """Trigger callbacks for bookmark"""
        if bookmark_id in self.bookmark_callbacks:
            for callback in self.bookmark_callbacks[bookmark_id]:
                try:
                    await callback(bookmark_id)
                except Exception as e:
                    logger.error(f"Error in bookmark callback: {e}")
    
    async def _finish_replay(self):
        """Finish replay session"""
        self.is_replaying = False
        replay_duration = datetime.now() - self.replay_start_time if self.replay_start_time else timedelta(0)
        
        logger.info(f"Replay completed in {replay_duration}")
        
        # Trigger completion callbacks
        await self._trigger_replay_completion_callbacks()
    
    async def _trigger_replay_completion_callbacks(self):
        """Trigger replay completion callbacks"""
        # This would trigger any registered completion callbacks
        pass

class TimeAnalysisTools:
    """Tools for analyzing time-based simulation data"""
    
    def __init__(self, virtual_clock: VirtualClock):
        self.virtual_clock = virtual_clock
    
    async def analyze_event_patterns(self, recording_id: str, 
                                   event_type: EventType = None) -> Dict[str, Any]:
        """Analyze patterns in recorded events"""
        if recording_id not in self.virtual_clock.recording_sessions:
            raise ValueError(f"Recording {recording_id} not found")
        
        session = self.virtual_clock.recording_sessions[recording_id]
        events = session.events
        
        if event_type:
            events = [e for e in events if e.event_type == event_type]
        
        if not events:
            return {"error": "No events found for analysis"}
        
        # Time-based analysis
        timestamps = [e.timestamp for e in events]
        time_gaps = [(timestamps[i+1] - timestamps[i]).total_seconds() 
                     for i in range(len(timestamps)-1)]
        
        # Event frequency analysis
        total_duration = (timestamps[-1] - timestamps[0]).total_seconds()
        event_frequency = len(events) / (total_duration / 3600)  # events per hour
        
        return {
            "recording_id": recording_id,
            "event_type": event_type.value if event_type else "all",
            "total_events": len(events),
            "time_span_hours": total_duration / 3600,
            "event_frequency_per_hour": event_frequency,
            "average_gap_seconds": statistics.mean(time_gaps) if time_gaps else 0,
            "median_gap_seconds": statistics.median(time_gaps) if time_gaps else 0,
            "max_gap_seconds": max(time_gaps) if time_gaps else 0,
            "min_gap_seconds": min(time_gaps) if time_gaps else 0
        }
    
    async def find_bottlenecks(self, recording_id: str) -> List[Dict[str, Any]]:
        """Find performance bottlenecks in recording"""
        if recording_id not in self.virtual_clock.recording_sessions:
            raise ValueError(f"Recording {recording_id} not found")
        
        session = self.virtual_clock.recording_sessions[recording_id]
        bottlenecks = []
        
        # Analyze coordination events for delays
        coordination_events = [e for e in session.events if e.event_type == EventType.COORDINATION_EVENT]
        
        # Group by task and look for completion times
        task_times = defaultdict(list)
        for event in coordination_events:
            task_id = event.data.get("task_id")
            if task_id:
                task_times[task_id].append(event)
        
        # Find tasks with long completion times
        for task_id, events in task_times.items():
            if len(events) >= 2:
                start_time = min(e.timestamp for e in events)
                end_time = max(e.timestamp for e in events)
                duration = (end_time - start_time).total_seconds()
                
                if duration > 60:  # Tasks taking more than 1 minute
                    bottlenecks.append({
                        "type": "coordination_delay",
                        "task_id": task_id,
                        "duration_seconds": duration,
                        "events_count": len(events),
                        "start_time": start_time.isoformat(),
                        "end_time": end_time.isoformat()
                    })
        
        return bottlenecks
    
    async def generate_timeline_visualization(self, recording_id: str) -> Dict[str, Any]:
        """Generate timeline visualization data"""
        if recording_id not in self.virtual_clock.recording_sessions:
            raise ValueError(f"Recording {recording_id} not found")
        
        session = self.virtual_clock.recording_sessions[recording_id]
        
        # Group events by type and time
        timeline_data = {
            "recording_id": recording_id,
            "start_time": session.start_time.isoformat(),
            "end_time": session.end_time.isoformat() if session.end_time else None,
            "bookmarks": [
                {
                    "id": b.id,
                    "name": b.name,
                    "timestamp": b.timestamp.isoformat(),
                    "description": b.description
                }
                for b in session.bookmarks
            ],
            "events": {}
        }
        
        # Group events by type
        for event in session.events:
            event_type = event.event_type.value
            if event_type not in timeline_data["events"]:
                timeline_data["events"][event_type] = []
            
            timeline_data["events"][event_type].append({
                "id": event.id,
                "timestamp": event.timestamp.isoformat(),
                "source": event.source,
                "data": event.data
            })
        
        return timeline_data
    
    async def export_recording(self, recording_id: str, format_type: str = "json") -> str:
        """Export recording in specified format"""
        if recording_id not in self.virtual_clock.recording_sessions:
            raise ValueError(f"Recording {recording_id} not found")
        
        session = self.virtual_clock.recording_sessions[recording_id]
        
        if format_type.lower() == "json":
            export_data = {
                "session": {
                    "id": session.id,
                    "name": session.name,
                    "description": session.description,
                    "start_time": session.start_time.isoformat(),
                    "end_time": session.end_time.isoformat() if session.end_time else None,
                    "metadata": session.metadata
                },
                "events": [event.to_dict() for event in session.events],
                "bookmarks": [
                    {
                        "id": b.id,
                        "name": b.name,
                        "description": b.description,
                        "timestamp": b.timestamp.isoformat(),
                        "event_count": b.event_count
                    }
                    for b in session.bookmarks
                ]
            }
            return json.dumps(export_data, indent=2)
        
        elif format_type.lower() == "csv":
            # CSV format for events
            csv_lines = ["id,timestamp,event_type,source,data"]
            for event in session.events:
                data_str = json.dumps(event.data).replace('"', '""')
                csv_lines.append(f"{event.id},{event.timestamp.isoformat()},{event.event_type.value},{event.source},\"{data_str}\"")
            return "\\n".join(csv_lines)
        
        else:
            raise ValueError(f"Unsupported export format: {format_type}")

if __name__ == "__main__":
    # Example usage
    async def test_time_system():
        # Create virtual clock
        clock = VirtualClock()
        
        # Start accelerated time
        await clock.start(TimeMode.ACCELERATED, acceleration_factor=10.0)
        
        # Start recording
        recording_id = await clock.start_recording("Test Recording", "Testing time acceleration")
        
        # Record some events
        await clock.record_event(EventType.AGENT_ACTION, "test_agent", {"action": "start_task"})
        await asyncio.sleep(1)  # Virtual time advances 10 seconds
        await clock.record_event(EventType.GUEST_INTERACTION, "test_guest", {"interaction": "checkin"})
        await asyncio.sleep(1)  # Another 10 virtual seconds
        
        # Add bookmark
        bookmark_id = await clock.add_bookmark("Important Moment", "Checkpoint for replay")
        
        await asyncio.sleep(2)  # 20 more virtual seconds
        
        # Stop recording
        await clock.stop_recording()
        
        # Stop clock
        await clock.stop()
        
        # Create replay engine
        replay_engine = SimulationReplayEngine(clock)
        
        # Analyze recording
        analysis_tools = TimeAnalysisTools(clock)
        patterns = await analysis_tools.analyze_event_patterns(recording_id)
        print("Event Patterns:", patterns)
        
        bottlenecks = await analysis_tools.find_bottlenecks(recording_id)
        print("Bottlenecks:", bottlenecks)
        
        # Export recording
        exported_data = await analysis_tools.export_recording(recording_id)
        print("Exported recording length:", len(exported_data))
    
    asyncio.run(test_time_system())