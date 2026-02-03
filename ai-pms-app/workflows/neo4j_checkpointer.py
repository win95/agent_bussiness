# app/workflows/neo4j_checkpointer.py
"""
Neo4j-based persistent checkpointer for LangGraph workflows.
Provides complete checkpoint persistence using Neo4j graph database.
"""

from typing import Dict, Any, Optional, AsyncGenerator, List, Union, Tuple
from datetime import datetime, timezone
import json
import uuid
import asyncio
# Import langchain compatibility
from core.langchain_compat import (
    LANGCHAIN_AVAILABLE, RunnableConfig, warn_if_unavailable
)

# Try to import langgraph checkpoint components
try:
    from langgraph.checkpoint.base import BaseCheckpointSaver, Checkpoint, CheckpointTuple
    LANGGRAPH_CHECKPOINT_AVAILABLE = True
except ImportError:
    LANGGRAPH_CHECKPOINT_AVAILABLE = False
    warn_if_unavailable("LangGraph checkpoint functionality")
    
    # Fallback checkpoint classes
    class BaseCheckpointSaver:
        def __init__(self):
            pass
        
        async def setup(self):
            pass
        
        async def put(self, config, checkpoint):
            pass
        
        async def get(self, config):
            return None
        
        async def list(self, config, limit=None):
            return []
    
    class Checkpoint:
        def __init__(self, **kwargs):
            for k, v in kwargs.items():
                setattr(self, k, v)
    
    class CheckpointTuple:
        def __init__(self, **kwargs):
            for k, v in kwargs.items():
                setattr(self, k, v)

from core.neo4j_db import neo4j_manager
import logging

logger = logging.getLogger(__name__)


class Neo4jCheckpointSaver(BaseCheckpointSaver):
    """
    Neo4j-based checkpoint saver for LangGraph workflows.
    Provides persistent storage of workflow checkpoints with full CRUD operations.
    """
    
    def __init__(self):
        self.neo4j_manager = neo4j_manager
        self._setup_lock = asyncio.Lock()
        logger.info("Neo4j checkpointer initialized")
    
    async def setup(self) -> None:
        """
        Initialize Neo4j database with checkpoint-specific constraints and indexes.
        """
        async with self._setup_lock:
            try:
                async with self.neo4j_manager.get_session() as session:
                    # Create constraints for unique checkpoint identification
                    constraints = [
                        "CREATE CONSTRAINT checkpoint_id_unique IF NOT EXISTS FOR (c:Checkpoint) REQUIRE c.id IS UNIQUE",
                        "CREATE CONSTRAINT thread_id_unique IF NOT EXISTS FOR (t:Thread) REQUIRE t.thread_id IS UNIQUE",
                    ]
                    
                    # Create indexes for performance
                    indexes = [
                        "CREATE INDEX checkpoint_thread_id IF NOT EXISTS FOR (c:Checkpoint) ON (c.thread_id)",
                        "CREATE INDEX checkpoint_created_at IF NOT EXISTS FOR (c:Checkpoint) ON (c.created_at)",
                        "CREATE INDEX checkpoint_checkpoint_ns IF NOT EXISTS FOR (c:Checkpoint) ON (c.checkpoint_ns)",
                        "CREATE INDEX checkpoint_step IF NOT EXISTS FOR (c:Checkpoint) ON (c.step)",
                        "CREATE INDEX thread_updated_at IF NOT EXISTS FOR (t:Thread) ON (t.updated_at)",
                        "CREATE INDEX checkpoint_write_task_id IF NOT EXISTS FOR (w:CheckpointWrite) ON (w.task_id)",
                    ]
                    
                    for constraint in constraints:
                        try:
                            await session.run(constraint)
                            logger.debug(f"Applied constraint: {constraint}")
                        except Exception as e:
                            logger.warning(f"Constraint already exists or failed: {e}")
                    
                    for index in indexes:
                        try:
                            await session.run(index)
                            logger.debug(f"Applied index: {index}")
                        except Exception as e:
                            logger.warning(f"Index already exists or failed: {e}")
                    
                    logger.info("Neo4j checkpointer setup completed successfully")
                    
            except Exception as e:
                logger.error(f"Failed to setup Neo4j checkpointer: {e}")
                raise
    
    def _serialize_checkpoint(self, checkpoint: Checkpoint) -> str:
        """Serialize checkpoint to JSON string for storage."""
        return json.dumps(checkpoint, default=str)
    
    def _deserialize_checkpoint(self, checkpoint_data: str) -> Checkpoint:
        """Deserialize JSON string to checkpoint object."""
        return json.loads(checkpoint_data)
    
    def _get_thread_id(self, config: RunnableConfig) -> str:
        """Extract thread_id from config."""
        return config.get("configurable", {}).get("thread_id", "")
    
    def _get_checkpoint_ns(self, config: RunnableConfig) -> str:
        """Extract checkpoint_ns from config."""
        return config.get("configurable", {}).get("checkpoint_ns", "")
    
    async def aput(
        self,
        config: RunnableConfig,
        checkpoint: Checkpoint,
        metadata: Dict[str, Any],
        new_versions: Dict[str, str] | None = None,
    ) -> RunnableConfig:
        """
        Store a checkpoint for the given configuration.
        """
        thread_id = self._get_thread_id(config)
        checkpoint_ns = self._get_checkpoint_ns(config)
        
        if not thread_id:
            raise ValueError("thread_id is required in config")
        
        checkpoint_id = checkpoint.get("id", str(uuid.uuid4()))
        current_time = datetime.now(timezone.utc).isoformat()
        
        try:
            async with self.neo4j_manager.get_session() as session:
                # Ensure thread node exists
                await session.run(
                    """
                    MERGE (t:Thread {thread_id: $thread_id})
                    ON CREATE SET t.created_at = $created_at, t.updated_at = $updated_at
                    ON MATCH SET t.updated_at = $updated_at
                    """,
                    thread_id=thread_id,
                    created_at=current_time,
                    updated_at=current_time
                )
                
                # Create checkpoint node
                await session.run(
                    """
                    MATCH (t:Thread {thread_id: $thread_id})
                    CREATE (c:Checkpoint {
                        id: $checkpoint_id,
                        thread_id: $thread_id,
                        checkpoint_ns: $checkpoint_ns,
                        checkpoint_data: $checkpoint_data,
                        metadata: $metadata,
                        new_versions: $new_versions,
                        step: coalesce($step, 0),
                        created_at: $created_at,
                        updated_at: $created_at
                    })
                    CREATE (t)-[:HAS_CHECKPOINT]->(c)
                    """,
                    thread_id=thread_id,
                    checkpoint_id=checkpoint_id,
                    checkpoint_ns=checkpoint_ns,
                    checkpoint_data=self._serialize_checkpoint(checkpoint),
                    metadata=json.dumps(metadata),
                    new_versions=json.dumps(new_versions) if new_versions else None,
                    step=checkpoint.get("step", 0),
                    created_at=current_time,
                    updated_at=current_time
                )
                
                # Link to previous checkpoint if exists
                await session.run(
                    """
                    MATCH (t:Thread {thread_id: $thread_id})
                    MATCH (c:Checkpoint {id: $checkpoint_id})
                    OPTIONAL MATCH (t)-[:HAS_CHECKPOINT]->(prev:Checkpoint)
                    WHERE prev.id <> $checkpoint_id
                    WITH c, prev ORDER BY prev.created_at DESC LIMIT 1
                    WHERE prev IS NOT NULL
                    CREATE (prev)-[:NEXT_VERSION]->(c)
                    """,
                    thread_id=thread_id,
                    checkpoint_id=checkpoint_id
                )
                
                logger.info(f"Stored checkpoint {checkpoint_id} for thread {thread_id}")
                
                return {
                    "configurable": {
                        "thread_id": thread_id,
                        "checkpoint_ns": checkpoint_ns
                    }
                }
                
        except Exception as e:
            logger.error(f"Failed to store checkpoint for thread {thread_id}: {e}")
            raise
    
    async def aget(self, config: RunnableConfig) -> Optional[CheckpointTuple]:
        """
        Retrieve the latest checkpoint for the given configuration.
        """
        thread_id = self._get_thread_id(config)
        checkpoint_ns = self._get_checkpoint_ns(config)
        
        if not thread_id:
            return None
        
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run(
                    """
                    MATCH (t:Thread {thread_id: $thread_id})-[:HAS_CHECKPOINT]->(c:Checkpoint)
                    WHERE ($checkpoint_ns = '' OR c.checkpoint_ns = $checkpoint_ns)
                    WITH c ORDER BY c.created_at DESC LIMIT 1
                    RETURN c.id as checkpoint_id, c.checkpoint_data, c.metadata, 
                           c.new_versions, c.step, c.thread_id, c.checkpoint_ns
                    """,
                    thread_id=thread_id,
                    checkpoint_ns=checkpoint_ns
                )
                
                record = await result.single()
                
                if not record:
                    return None
                
                checkpoint_data = self._deserialize_checkpoint(record["checkpoint_data"])
                metadata = json.loads(record["metadata"]) if record["metadata"] else {}
                new_versions = json.loads(record["new_versions"]) if record["new_versions"] else None
                
                config_with_checkpoint = {
                    "configurable": {
                        "thread_id": record["thread_id"],
                        "checkpoint_ns": record["checkpoint_ns"]
                    }
                }
                
                checkpoint_tuple = CheckpointTuple(
                    config=config_with_checkpoint,
                    checkpoint=checkpoint_data,
                    metadata=metadata,
                    new_versions=new_versions
                )
                
                logger.debug(f"Retrieved checkpoint {record['checkpoint_id']} for thread {thread_id}")
                return checkpoint_tuple
                
        except Exception as e:
            logger.error(f"Failed to retrieve checkpoint for thread {thread_id}: {e}")
            return None
    
    async def alist(
        self,
        config: RunnableConfig,
        *,
        filter: Optional[Dict[str, Any]] = None,
        before: Optional[RunnableConfig] = None,
        limit: Optional[int] = None,
    ) -> AsyncGenerator[CheckpointTuple, None]:
        """
        List checkpoints for the given configuration.
        """
        thread_id = self._get_thread_id(config)
        checkpoint_ns = self._get_checkpoint_ns(config)
        
        if not thread_id:
            return
        
        try:
            async with self.neo4j_manager.get_session() as session:
                query = """
                    MATCH (t:Thread {thread_id: $thread_id})-[:HAS_CHECKPOINT]->(c:Checkpoint)
                    WHERE ($checkpoint_ns = '' OR c.checkpoint_ns = $checkpoint_ns)
                """
                
                params = {
                    "thread_id": thread_id,
                    "checkpoint_ns": checkpoint_ns
                }
                
                # Apply filters
                if before:
                    before_thread_id = self._get_thread_id(before)
                    before_checkpoint_ns = self._get_checkpoint_ns(before)
                    if before_thread_id == thread_id:
                        query += " AND c.created_at < $before_time"
                        # For simplicity, we'll use a time-based filter
                        params["before_time"] = datetime.now(timezone.utc).isoformat()
                
                query += " ORDER BY c.created_at DESC"
                
                if limit:
                    query += " LIMIT $limit"
                    params["limit"] = limit
                
                query += " RETURN c.id as checkpoint_id, c.checkpoint_data, c.metadata, " \
                         "c.new_versions, c.step, c.thread_id, c.checkpoint_ns"
                
                result = await session.run(query, params)
                
                async for record in result:
                    try:
                        checkpoint_data = self._deserialize_checkpoint(record["checkpoint_data"])
                        metadata = json.loads(record["metadata"]) if record["metadata"] else {}
                        new_versions = json.loads(record["new_versions"]) if record["new_versions"] else None
                        
                        config_with_checkpoint = {
                            "configurable": {
                                "thread_id": record["thread_id"],
                                "checkpoint_ns": record["checkpoint_ns"]
                            }
                        }
                        
                        checkpoint_tuple = CheckpointTuple(
                            config=config_with_checkpoint,
                            checkpoint=checkpoint_data,
                            metadata=metadata,
                            new_versions=new_versions
                        )
                        
                        yield checkpoint_tuple
                        
                    except Exception as e:
                        logger.warning(f"Failed to process checkpoint record: {e}")
                        continue
                        
        except Exception as e:
            logger.error(f"Failed to list checkpoints for thread {thread_id}: {e}")
    
    async def aput_writes(
        self,
        config: RunnableConfig,
        writes: List[Tuple[str, Any]],
        task_id: str,
        task_path: str = "",
    ) -> None:
        """
        Store writes associated with a checkpoint.
        """
        thread_id = self._get_thread_id(config)
        
        if not thread_id:
            return
        
        try:
            async with self.neo4j_manager.get_session() as session:
                # Store writes as separate nodes linked to the latest checkpoint
                writes_data = json.dumps(writes)
                
                await session.run(
                    """
                    MATCH (t:Thread {thread_id: $thread_id})-[:HAS_CHECKPOINT]->(c:Checkpoint)
                    WITH c ORDER BY c.created_at DESC LIMIT 1
                    CREATE (w:CheckpointWrite {
                        writes_data: $writes_data,
                        task_id: $task_id,
                        task_path: $task_path,
                        created_at: $created_at
                    })
                    CREATE (c)-[:HAS_WRITE]->(w)
                    """,
                    thread_id=thread_id,
                    writes_data=writes_data,
                    task_id=task_id,
                    task_path=task_path,
                    created_at=datetime.now(timezone.utc).isoformat()
                )
                
                logger.debug(f"Stored {len(writes)} writes for thread {thread_id}, task {task_id}")
                
        except Exception as e:
            logger.error(f"Failed to store writes for thread {thread_id}: {e}")
    
    # Synchronous methods for compatibility
    def put(
        self,
        config: RunnableConfig,
        checkpoint: Checkpoint,
        metadata: Dict[str, Any],
        new_versions: Dict[str, str] | None = None,
    ) -> RunnableConfig:
        """Synchronous version of aput."""
        return asyncio.run(self.aput(config, checkpoint, metadata, new_versions))
    
    def get(self, config: RunnableConfig) -> Optional[CheckpointTuple]:
        """Synchronous version of aget."""
        return asyncio.run(self.aget(config))
    
    def list(
        self,
        config: RunnableConfig,
        *,
        filter: Optional[Dict[str, Any]] = None,
        before: Optional[RunnableConfig] = None,
        limit: Optional[int] = None,
    ) -> List[CheckpointTuple]:
        """Synchronous version of alist."""
        return list(asyncio.run(self.alist(config, filter=filter, before=before, limit=limit)))
    
    def put_writes(
        self,
        config: RunnableConfig,
        writes: List[Tuple[str, Any]],
        task_id: str,
        task_path: str = "",
    ) -> None:
        """Synchronous version of aput_writes."""
        asyncio.run(self.aput_writes(config, writes, task_id, task_path))
    
    async def cleanup_old_checkpoints(self, thread_id: str, keep_count: int = 50) -> int:
        """
        Clean up old checkpoints for a thread, keeping only the most recent ones.
        
        Args:
            thread_id: Thread ID to clean up
            keep_count: Number of recent checkpoints to keep
            
        Returns:
            Number of checkpoints cleaned up
        """
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run(
                    """
                    MATCH (t:Thread {thread_id: $thread_id})-[:HAS_CHECKPOINT]->(c:Checkpoint)
                    WITH c ORDER BY c.created_at DESC SKIP $keep_count
                    DETACH DELETE c
                    RETURN count(c) as deleted_count
                    """,
                    thread_id=thread_id,
                    keep_count=keep_count
                )
                
                record = await result.single()
                deleted_count = record["deleted_count"] if record else 0
                
                if deleted_count > 0:
                    logger.info(f"Cleaned up {deleted_count} old checkpoints for thread {thread_id}")
                
                return deleted_count
                
        except Exception as e:
            logger.error(f"Failed to cleanup old checkpoints for thread {thread_id}: {e}")
            return 0
    
    async def get_thread_metadata(self, thread_id: str) -> Optional[Dict[str, Any]]:
        """
        Get metadata about a thread including checkpoint count and latest activity.
        
        Args:
            thread_id: Thread ID to get metadata for
            
        Returns:
            Thread metadata dictionary
        """
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run(
                    """
                    MATCH (t:Thread {thread_id: $thread_id})
                    OPTIONAL MATCH (t)-[:HAS_CHECKPOINT]->(c:Checkpoint)
                    OPTIONAL MATCH (t)-[:HAS_CHECKPOINT]->(latest:Checkpoint)
                    WITH t, count(c) as checkpoint_count, latest
                    ORDER BY latest.created_at DESC LIMIT 1
                    RETURN t.thread_id, t.created_at, t.updated_at, 
                           checkpoint_count, latest.created_at as latest_checkpoint_at
                    """,
                    thread_id=thread_id
                )
                
                record = await result.single()
                if not record:
                    return None
                
                return {
                    "thread_id": record["t.thread_id"],
                    "created_at": record["t.created_at"],
                    "updated_at": record["t.updated_at"],
                    "checkpoint_count": record["checkpoint_count"],
                    "latest_checkpoint_at": record["latest_checkpoint_at"]
                }
                
        except Exception as e:
            logger.error(f"Failed to get thread metadata for {thread_id}: {e}")
            return None
    
    async def rollback_to_checkpoint(self, thread_id: str, checkpoint_id: str) -> bool:
        """
        Rollback a thread to a specific checkpoint by removing newer checkpoints.
        
        Args:
            thread_id: Thread ID to rollback
            checkpoint_id: Checkpoint ID to rollback to
            
        Returns:
            True if rollback successful
        """
        try:
            async with self.neo4j_manager.get_session() as session:
                # Remove checkpoints newer than the target
                result = await session.run(
                    """
                    MATCH (t:Thread {thread_id: $thread_id})-[:HAS_CHECKPOINT]->(c:Checkpoint)
                    WHERE c.created_at > (
                        MATCH (target:Checkpoint {id: $checkpoint_id})
                        RETURN target.created_at
                    )
                    DETACH DELETE c
                    RETURN count(c) as deleted_count
                    """,
                    thread_id=thread_id,
                    checkpoint_id=checkpoint_id
                )
                
                record = await result.single()
                deleted_count = record["deleted_count"] if record else 0
                
                logger.info(f"Rolled back thread {thread_id} to checkpoint {checkpoint_id}, "
                           f"deleted {deleted_count} newer checkpoints")
                
                return True
                
        except Exception as e:
            logger.error(f"Failed to rollback thread {thread_id} to checkpoint {checkpoint_id}: {e}")
            return False


# Global checkpointer instance
neo4j_checkpointer = Neo4jCheckpointSaver()