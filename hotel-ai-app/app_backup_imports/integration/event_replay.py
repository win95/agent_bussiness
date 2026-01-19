"""
Event Replay and Snapshot System

Advanced event replay capabilities with snapshot management for temporal queries and
state reconstruction.
"""

from typing import Dict, List, Optional, Any, Callable, Union
from datetime import datetime, timedelta
import asyncio
import json
import uuid
from dataclasses import dataclass, field
from enum import Enum
import logging
from collections import defaultdict

logger = logging.getLogger(__name__)

class SnapshotStrategy(Enum):
    """Snapshot creation strategies."""
    TIME_BASED = "time_based"
    EVENT_COUNT_BASED = "event_count_based"
    HYBRID = "hybrid"

class ReplayMode(Enum):
    """Event replay modes."""
    LIVE = "live"  # Replay with current time
    HISTORICAL = "historical"  # Replay at specific time
    SPEED_UP = "speed_up"  # Replay at accelerated rate

@dataclass
class SnapshotConfig:
    """Snapshot configuration."""
    strategy: SnapshotStrategy = SnapshotStrategy.HYBRID
    time_interval: timedelta = timedelta(hours=1)  # For time-based
    event_count: int = 100  # For count-based
    max_snapshots: int = 10  # Maximum snapshots to keep
    compression_enabled: bool = True
    encryption_enabled: bool = False

@dataclass
class Snapshot:
    """Aggregate snapshot data."""
    snapshot_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    aggregate_id: str = ""
    aggregate_type: str = ""
    version: int = 0
    timestamp: datetime = field(default_factory=datetime.utcnow)
    state_data: Dict[str, Any] = field(default_factory=dict)
    event_ids: List[str] = field(default_factory=list)
    compressed: bool = False
    encrypted: bool = False
    size_bytes: int = 0

@dataclass
class ReplayRequest:
    """Event replay request."""
    request_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    aggregate_id: Optional[str] = None
    aggregate_type: Optional[str] = None
    event_types: Optional[List[str]] = None
    from_timestamp: Optional[datetime] = None
    to_timestamp: Optional[datetime] = None
    from_version: Optional[int] = None
    to_version: Optional[int] = None
    mode: ReplayMode = ReplayMode.LIVE
    speed_factor: float = 1.0  # For speed_up mode
    filters: Dict[str, Any] = field(default_factory=dict)
    batch_size: int = 100
    callback_url: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class ReplayProgress:
    """Replay progress tracking."""
    request_id: str
    total_events: int
    processed_events: int
    current_timestamp: datetime
    started_at: datetime
    estimated_completion: Optional[datetime] = None
    errors: List[str] = field(default_factory=list)
    status: str = "running"  # running, completed, failed, paused

class SnapshotManager:
    """Manages aggregate snapshots."""
    
    def __init__(self, config: SnapshotConfig):
        self.config = config
        self.snapshots: Dict[str, List[Snapshot]] = defaultdict(list)
        self.snapshot_triggers: Dict[str, Callable] = {}
        self.compression_handlers: Dict[str, Callable] = {}
        self.encryption_handlers: Dict[str, Callable] = {}
        
        # Setup default handlers
        self._setup_default_handlers()
    
    def _setup_default_handlers(self):
        """Setup default compression and encryption handlers."""
        # Simple compression handler (placeholder)
        self.compression_handlers["gzip"] = lambda data: {"compressed": data, "size": len(str(data))}
        self.encryption_handlers["aes"] = lambda data: {"encrypted": data, "size": len(str(data))}
    
    async def create_snapshot(
        self,
        aggregate_id: str,
        aggregate_type: str,
        version: int,
        state_data: Dict[str, Any],
        event_ids: List[str]
    ) -> Snapshot:
        """Create aggregate snapshot."""
        snapshot = Snapshot(
            aggregate_id=aggregate_id,
            aggregate_type=aggregate_type,
            version=version,
            state_data=state_data.copy(),
            event_ids=event_ids.copy(),
            compressed=self.config.compression_enabled,
            encrypted=self.config.encryption_enabled
        )
        
        # Apply compression
        if self.config.compression_enabled and "gzip" in self.compression_handlers:
            compressed_data = self.compression_handlers["gzip"](state_data)
            snapshot.state_data = compressed_data["compressed"]
            snapshot.compressed = True
            snapshot.size_bytes = compressed_data["size"]
        else:
            snapshot.size_bytes = len(json.dumps(state_data))
        
        # Apply encryption
        if self.config.encryption_enabled and "aes" in self.encryption_handlers:
            encrypted_data = self.encryption_handlers["aes"](snapshot.state_data)
            snapshot.state_data = encrypted_data["encrypted"]
            snapshot.encrypted = True
            snapshot.size_bytes = encrypted_data["size"]
        
        # Store snapshot
        self.snapshots[aggregate_id].append(snapshot)
        
        # Maintain snapshot limits
        self._cleanup_old_snapshots(aggregate_id)
        
        logger.info(f"Created snapshot: {snapshot.snapshot_id} for {aggregate_type}:{aggregate_id}")
        return snapshot
    
    async def get_latest_snapshot(self, aggregate_id: str) -> Optional[Snapshot]:
        """Get latest snapshot for aggregate."""
        snapshots = self.snapshots.get(aggregate_id, [])
        if not snapshots:
            return None
        
        return max(snapshots, key=lambda s: s.version)
    
    async def get_snapshot_at_version(self, aggregate_id: str, version: int) -> Optional[Snapshot]:
        """Get snapshot at specific version."""
        snapshots = self.snapshots.get(aggregate_id, [])
        
        # Find snapshot with version <= requested
        eligible_snapshots = [s for s in snapshots if s.version <= version]
        
        if not eligible_snapshots:
            return None
        
        return max(eligible_snapshots, key=lambda s: s.version)
    
    async def get_snapshot_at_time(self, aggregate_id: str, timestamp: datetime) -> Optional[Snapshot]:
        """Get snapshot at specific time."""
        snapshots = self.snapshots.get(aggregate_id, [])
        
        # Find snapshot with timestamp <= requested
        eligible_snapshots = [s for s in snapshots if s.timestamp <= timestamp]
        
        if not eligible_snapshots:
            return None
        
        return max(eligible_snapshots, key=lambda s: s.timestamp)
    
    def should_create_snapshot(self, aggregate_id: str, version: int, last_snapshot_time: Optional[datetime] = None) -> bool:
        """Check if snapshot should be created."""
        if self.config.strategy == SnapshotStrategy.EVENT_COUNT_BASED:
            latest_snapshot = self.snapshots.get(aggregate_id, [])
            if not latest_snapshot:
                return True
            
            events_since_snapshot = version - latest_snapshot[-1].version
            return events_since_snapshot >= self.config.event_count
        
        elif self.config.strategy == SnapshotStrategy.TIME_BASED:
            if not last_snapshot_time:
                return True
            
            return datetime.utcnow() - last_snapshot_time >= self.config.time_interval
        
        elif self.config.strategy == SnapshotStrategy.HYBRID:
            # Check both conditions
            time_condition = True
            count_condition = True
            
            if last_snapshot_time:
                time_condition = datetime.utcnow() - last_snapshot_time >= self.config.time_interval
            
            latest_snapshot = self.snapshots.get(aggregate_id, [])
            if latest_snapshot:
                events_since_snapshot = version - latest_snapshot[-1].version
                count_condition = events_since_snapshot >= self.config.event_count
            
            return time_condition or count_condition
        
        return False
    
    def _cleanup_old_snapshots(self, aggregate_id: str):
        """Clean up old snapshots beyond retention limit."""
        snapshots = self.snapshots.get(aggregate_id, [])
        
        if len(snapshots) > self.config.max_snapshots:
            # Keep the most recent snapshots
            snapshots.sort(key=lambda s: s.version, reverse=True)
            self.snapshots[aggregate_id] = snapshots[:self.config.max_snapshots]
            
            # Delete old snapshots from storage (placeholder)
            deleted_count = len(snapshots) - self.config.max_snapshots
            logger.info(f"Deleted {deleted_count} old snapshots for {aggregate_id}")

class EventReplayer:
    """Event replayer for temporal queries and state reconstruction."""
    
    def __init__(self, event_store, snapshot_manager: SnapshotManager):
        self.event_store = event_store
        self.snapshot_manager = snapshot_manager
        self.active_replays: Dict[str, ReplayProgress] = {}
        self.replay_handlers: Dict[str, Callable] = {}
        self.event_filters: Dict[str, Callable] = {}
        
        # Setup default event filters
        self._setup_default_filters()
    
    def _setup_default_filters(self):
        """Setup default event filters."""
        self.event_filters["correlation_id"] = lambda event, value: event.metadata.correlation_id == value
        self.event_filters["event_type"] = lambda event, value: event.metadata.event_type == value
        self.event_filters["user_id"] = lambda event, value: event.metadata.user_id == value
        self.event_filters["time_range"] = lambda event, range: range[0] <= event.metadata.timestamp <= range[1]
    
    async def start_replay(self, request: ReplayRequest) -> str:
        """Start event replay."""
        # Validate request
        if not request.aggregate_id and not request.aggregate_type:
            raise ValueError("Either aggregate_id or aggregate_type must be specified")
        
        # Get events to replay
        events = await self._get_replay_events(request)
        
        # Create progress tracker
        progress = ReplayProgress(
            request_id=request.request_id,
            total_events=len(events),
            processed_events=0,
            current_timestamp=events[0].metadata.timestamp if events else datetime.utcnow(),
            started_at=datetime.utcnow()
        )
        
        self.active_replays[request.request_id] = progress
        
        # Start replay task
        asyncio.create_task(self._execute_replay(request, events, progress))
        
        logger.info(f"Started replay: {request.request_id} ({len(events)} events)")
        return request.request_id
    
    async def _get_replay_events(self, request: ReplayRequest) -> List:
        """Get events to replay based on request criteria."""
        if request.aggregate_id:
            # Get events for specific aggregate
            events = await self.event_store.get_events(
                request.aggregate_id,
                from_version=request.from_version,
                to_version=request.to_version
            )
            
            # Try to load from snapshot for efficiency
            if request.from_version:
                snapshot = await self.snapshot_manager.get_snapshot_at_version(
                    request.aggregate_id, 
                    request.from_version
                )
                
                if snapshot:
                    # Get events from snapshot version onwards
                    events = await self.event_store.get_events(
                        request.aggregate_id,
                        from_version=snapshot.version + 1
                    )
        
        else:
            # Get events by type across all aggregates
            if request.event_types:
                events = []
                for event_type in request.event_types:
                    type_events = await self.event_store.get_events_by_type(
                        event_type,
                        from_date=request.from_timestamp,
                        to_date=request.to_timestamp
                    )
                    events.extend(type_events)
            else:
                # Get all events (potentially expensive)
                events = []
                for aggregate_events in self.event_store.events.values():
                    events.extend(aggregate_events)
            
            # Filter by time range
            if request.from_timestamp:
                events = [e for e in events if e.metadata.timestamp >= request.from_timestamp]
            
            if request.to_timestamp:
                events = [e for e in events if e.metadata.timestamp <= request.to_timestamp]
            
            # Sort by timestamp
            events.sort(key=lambda e: e.metadata.timestamp)
        
        # Apply additional filters
        for filter_name, filter_value in request.filters.items():
            if filter_name in self.event_filters:
                filter_func = self.event_filters[filter_name]
                events = [e for e in events if filter_func(e, filter_value)]
        
        return events
    
    async def _execute_replay(
        self,
        request: ReplayRequest,
        events: List,
        progress: ReplayProgress
    ):
        """Execute event replay."""
        try:
            start_time = datetime.utcnow()
            
            for i, event in enumerate(events):
                # Check if replay is paused or cancelled
                if progress.status == "paused":
                    await asyncio.sleep(1)
                    continue  # Continue from where we left off
                
                if progress.status == "cancelled":
                    break
                
                # Apply speed factor
                if request.mode == ReplayMode.SPEED_UP and request.speed_factor > 1.0:
                    # Calculate adjusted time delay
                    if i > 0:
                        actual_delay = (event.metadata.timestamp - events[i-1].metadata.timestamp).total_seconds()
                        adjusted_delay = actual_delay / request.speed_factor
                        if adjusted_delay > 0:
                            await asyncio.sleep(adjusted_delay)
                
                # Replay event
                await self._replay_event(event, request)
                
                # Update progress
                progress.processed_events += 1
                progress.current_timestamp = event.metadata.timestamp
                
                # Calculate estimated completion
                elapsed = (datetime.utcnow() - start_time).total_seconds()
                if progress.processed_events > 0:
                    rate = progress.processed_events / elapsed
                    remaining_events = progress.total_events - progress.processed_events
                    estimated_seconds = remaining_events / rate if rate > 0 else 0
                    progress.estimated_completion = datetime.utcnow() + timedelta(seconds=estimated_seconds)
                
                # Send progress updates
                if request.callback_url and progress.processed_events % request.batch_size == 0:
                    await self._send_progress_update(request, progress)
            
            # Complete replay
            progress.status = "completed"
            
            # Send final update
            if request.callback_url:
                await self._send_progress_update(request, progress)
            
            logger.info(f"Completed replay: {request.request_id}")
            
        except Exception as e:
            progress.status = "failed"
            progress.errors.append(str(e))
            
            logger.error(f"Replay failed: {request.request_id} - {str(e)}")
            
            if request.callback_url:
                await self._send_progress_update(request, progress)
        
        finally:
            # Clean up after delay
            await asyncio.sleep(3600)  # Keep for 1 hour
            self.active_replays.pop(request.request_id, None)
    
    async def _replay_event(self, event, request: ReplayRequest):
        """Replay individual event."""
        # Call registered handlers
        if event.metadata.event_type in self.replay_handlers:
            handler = self.replay_handlers[event.metadata.event_type]
            
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(event, request)
                else:
                    # Run in thread pool for sync handlers
                    loop = asyncio.get_event_loop()
                    await loop.run_in_executor(None, handler, event, request)
                    
            except Exception as e:
                logger.error(f"Replay handler failed for {event.metadata.event_type}: {str(e)}")
        
        # Default behavior: publish to event bus in replay mode
        from .enhanced_event_bus import Event, EventPriority
        
        replay_event = Event(
            type=f"replay.{event.metadata.event_type}",
            source="event_replayer",
            data={
                "original_event": event.to_dict(),
                "replay_request_id": request.request_id,
                "replay_mode": request.mode.value
            },
            priority=EventPriority.NORMAL,
            correlation_id=request.metadata.get("correlation_id")
        )
        
        # TODO: Access event_bus - need to inject or access globally
        # await event_bus.publish(replay_event, stream=False)
    
    async def _send_progress_update(self, request: ReplayRequest, progress: ReplayProgress):
        """Send replay progress update."""
        if not request.callback_url:
            return
        
        # This would typically make HTTP request to callback URL
        # For now, just log
        logger.info(
            f"Replay progress {request.request_id}: "
            f"{progress.processed_events}/{progress.total_events} "
            f"({progress.processed_events / progress.total_events * 100:.1f}%)"
        )
    
    async def pause_replay(self, request_id: str) -> bool:
        """Pause active replay."""
        progress = self.active_replays.get(request_id)
        if progress:
            progress.status = "paused"
            logger.info(f"Paused replay: {request_id}")
            return True
        return False
    
    async def resume_replay(self, request_id: str) -> bool:
        """Resume paused replay."""
        progress = self.active_replays.get(request_id)
        if progress and progress.status == "paused":
            progress.status = "running"
            logger.info(f"Resumed replay: {request_id}")
            return True
        return False
    
    async def cancel_replay(self, request_id: str) -> bool:
        """Cancel active replay."""
        progress = self.active_replays.get(request_id)
        if progress:
            progress.status = "cancelled"
            logger.info(f"Cancelled replay: {request_id}")
            return True
        return False
    
    def get_replay_progress(self, request_id: str) -> Optional[Dict[str, Any]]:
        """Get replay progress."""
        progress = self.active_replays.get(request_id)
        if not progress:
            return None
        
        return {
            "request_id": progress.request_id,
            "total_events": progress.total_events,
            "processed_events": progress.processed_events,
            "percentage": progress.processed_events / progress.total_events * 100 if progress.total_events > 0 else 0,
            "current_timestamp": progress.current_timestamp.isoformat(),
            "started_at": progress.started_at.isoformat(),
            "estimated_completion": progress.estimated_completion.isoformat() if progress.estimated_completion else None,
            "status": progress.status,
            "errors": progress.errors
        }
    
    def get_active_replays(self) -> List[Dict[str, Any]]:
        """Get all active replays."""
        return [
            {
                "request_id": progress.request_id,
                "total_events": progress.total_events,
                "processed_events": progress.processed_events,
                "status": progress.status,
                "started_at": progress.started_at.isoformat()
            }
            for progress in self.active_replays.values()
        ]
    
    def register_replay_handler(self, event_type: str, handler: Callable):
        """Register event replay handler."""
        self.replay_handlers[event_type] = handler
        logger.info(f"Registered replay handler: {event_type}")
    
    def add_event_filter(self, filter_name: str, filter_func: Callable):
        """Add custom event filter."""
        self.event_filters[filter_name] = filter_func
        logger.info(f"Added event filter: {filter_name}")

# Global instances
snapshot_config = SnapshotConfig()
snapshot_manager = SnapshotManager(snapshot_config)
event_replayer: Optional[EventReplayer] = None

async def get_event_replayer():
    """Get global event replayer instance."""
    global event_replayer
    if event_replayer is None:
        from .event_sourcing import event_store
        event_replayer = EventReplayer(event_store, snapshot_manager)
    return event_replayer