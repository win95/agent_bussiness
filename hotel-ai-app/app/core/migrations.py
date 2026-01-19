# app/core/migrations.py
"""
Database migration system for Neo4j schema changes
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
import logging
from pathlib import Path
import json

from app.core.neo4j_db import neo4j_manager
from app.core.config import settings

logger = logging.getLogger(__name__)


class Migration:
    """Base migration class"""
    
    def __init__(self, version: str, description: str, up_query: str, down_query: Optional[str] = None):
        self.version = version
        self.description = description
        self.up_query = up_query
        self.down_query = down_query
        self.created_at = datetime.utcnow()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert migration to dictionary"""
        return {
            "version": self.version,
            "description": self.description,
            "up_query": self.up_query,
            "down_query": self.down_query,
            "created_at": self.created_at.isoformat()
        }


class MigrationManager:
    """Manages database migrations"""
    
    def __init__(self):
        self.migrations: List[Migration] = []
        self._initialize_migrations()
    
    def _initialize_migrations(self):
        """Initialize migration definitions"""
        
        # Migration 001: Add hotel entities
        self.migrations.append(Migration(
            version="001",
            description="Add hotel entities (Room, Reservation, Review, User) constraints and indexes",
            up_query="""
                -- Create constraints for hotel entities
                CREATE CONSTRAINT room_id_unique IF NOT EXISTS FOR (r:Room) REQUIRE r.id IS UNIQUE;
                CREATE CONSTRAINT room_number_unique IF NOT EXISTS FOR (r:Room) REQUIRE r.room_number IS UNIQUE;
                CREATE CONSTRAINT reservation_id_unique IF NOT EXISTS FOR (res:Reservation) REQUIRE res.id IS UNIQUE;
                CREATE CONSTRAINT review_id_unique IF NOT EXISTS FOR (rev:Review) REQUIRE rev.id IS UNIQUE;
                CREATE CONSTRAINT hotel_user_id_unique IF NOT EXISTS FOR (u:HotelUser) REQUIRE u.id IS UNIQUE;
                CREATE CONSTRAINT hotel_user_email_unique IF NOT EXISTS FOR (u:HotelUser) REQUIRE u.email IS UNIQUE;
                
                -- Create indexes for performance
                CREATE INDEX room_status_index IF NOT EXISTS FOR (r:Room) ON (r.status);
                CREATE INDEX room_type_index IF NOT EXISTS FOR (r:Room) ON (r.room_type);
                CREATE INDEX room_floor_index IF NOT EXISTS FOR (r:Room) ON (r.floor);
                CREATE INDEX reservation_status_index IF NOT EXISTS FOR (res:Reservation) ON (res.status);
                CREATE INDEX reservation_guest_email_index IF NOT EXISTS FOR (res:Reservation) ON (res.guest_email);
                CREATE INDEX reservation_checkin_index IF NOT EXISTS FOR (res:Reservation) ON (res.checkin_date);
                CREATE INDEX reservation_checkout_index IF NOT EXISTS FOR (res:Reservation) ON (res.checkout_date);
                CREATE INDEX review_rating_index IF NOT EXISTS FOR (rev:Review) ON (rev.rating);
                CREATE INDEX review_reservation_index IF NOT EXISTS FOR (rev:Review) ON (rev.reservation_id);
                CREATE INDEX hotel_user_email_index IF NOT EXISTS FOR (u:HotelUser) ON (u.email);
            """,
            down_query="""
                -- Drop constraints (reverse order)
                DROP CONSTRAINT hotel_user_email_unique IF EXISTS;
                DROP CONSTRAINT hotel_user_id_unique IF EXISTS;
                DROP CONSTRAINT review_id_unique IF EXISTS;
                DROP CONSTRAINT reservation_id_unique IF EXISTS;
                DROP CONSTRAINT room_number_unique IF EXISTS;
                DROP CONSTRAINT room_id_unique IF EXISTS;
                
                -- Drop indexes (reverse order)
                DROP INDEX hotel_user_email_index IF EXISTS;
                DROP INDEX review_reservation_index IF EXISTS;
                DROP INDEX review_rating_index IF EXISTS;
                DROP INDEX reservation_checkout_index IF EXISTS;
                DROP INDEX reservation_checkin_index IF EXISTS;
                DROP INDEX reservation_guest_email_index IF EXISTS;
                DROP INDEX reservation_status_index IF EXISTS;
                DROP INDEX room_floor_index IF EXISTS;
                DROP INDEX room_type_index IF EXISTS;
                DROP INDEX room_status_index IF EXISTS;
            """
        ))
        
        # Migration 002: Add relationships between entities
        self.migrations.append(Migration(
            version="002", 
            description="Add relationships between hotel entities",
            up_query="""
                -- Create relationship indexes for performance
                CREATE INDEX room_reservation_index IF NOT EXISTS FOR ()-[r:HAS_RESERVATION]-() ON (r.created_at);
                CREATE INDEX reservation_review_index IF NOT EXISTS FOR ()-[r:HAS_REVIEW]-() ON (r.created_at);
                CREATE INDEX user_reservation_index IF NOT EXISTS FOR ()-[r:MADE_RESERVATION]-() ON (r.created_at);
                CREATE INDEX user_review_index IF NOT EXISTS FOR ()-[r:WROTE_REVIEW]-() ON (r.created_at);
                
                -- Update existing Room nodes with additional properties if they exist
                MATCH (r:Room)
                WHERE r.capacity IS NULL
                SET r.capacity = 2, r.price_per_night = 100.0, r.amenities = [], r.description = '';
            """,
            down_query="""
                -- Drop relationship indexes
                DROP INDEX user_review_index IF EXISTS;
                DROP INDEX user_reservation_index IF EXISTS;
                DROP INDEX reservation_review_index IF EXISTS;
                DROP INDEX room_reservation_index IF EXISTS;
            """
        ))
        
        # Migration 003: Add audit fields and timestamps
        self.migrations.append(Migration(
            version="003",
            description="Add audit fields and timestamps to all entities",
            up_query="""
                -- Add created_at and updated_at to existing nodes if missing
                MATCH (r:Room) WHERE r.created_at IS NULL SET r.created_at = datetime(), r.updated_at = datetime();
                MATCH (res:Reservation) WHERE res.created_at IS NULL SET res.created_at = datetime(), res.updated_at = datetime();
                MATCH (rev:Review) WHERE rev.created_at IS NULL SET rev.created_at = datetime(), rev.updated_at = datetime();
                MATCH (u:HotelUser) WHERE u.created_at IS NULL SET u.created_at = datetime(), r.updated_at = datetime();
                
                -- Add soft delete capability
                MATCH (r:Room) WHERE r.deleted IS NULL SET r.deleted = false;
                MATCH (res:Reservation) WHERE res.deleted IS NULL SET res.deleted = false;
                MATCH (rev:Review) WHERE rev.deleted IS NULL SET rev.deleted = false;
                MATCH (u:HotelUser) WHERE u.deleted IS NULL SET u.deleted = false;
            """,
            down_query="""
                -- Remove audit fields (optional - usually not needed in rollback)
                -- MATCH (n) WHERE n.deleted IS NOT NULL REMOVE n.deleted, n.created_at, n.updated_at;
            """
        ))
    
    async def ensure_migration_table(self):
        """Ensure migration tracking table exists"""
        query = """
            CREATE CONSTRAINT migration_version_unique IF NOT EXISTS FOR (m:Migration) REQUIRE m.version IS UNIQUE;
            CREATE INDEX migration_applied_at_index IF NOT EXISTS FOR (m:Migration) ON (m.applied_at);
        """
        
        try:
            session = neo4j_manager.get_session()
            await session.run(query)
            await session.close()
            logger.info("Migration tracking constraints created")
        except Exception as e:
            logger.error(f"Failed to create migration tracking: {e}")
            raise
    
    async def get_applied_migrations(self) -> List[str]:
        """Get list of applied migration versions"""
        query = "MATCH (m:Migration) RETURN m.version as version ORDER BY m.applied_at"
        
        try:
            session = neo4j_manager.get_session()
            result = await session.run(query)
            versions = []
            async for record in result:
                versions.append(record["version"])
            await session.close()
            return versions
        except Exception as e:
            logger.error(f"Failed to get applied migrations: {e}")
            return []
    
    async def get_pending_migrations(self) -> List[Migration]:
        """Get list of pending migrations"""
        applied_versions = await self.get_applied_migrations()
        return [m for m in self.migrations if m.version not in applied_versions]
    
    async def apply_migration(self, migration: Migration):
        """Apply a single migration"""
        try:
            session = neo4j_manager.get_session()
            
            # Start transaction
            async with session.begin_transaction() as tx:
                # Apply migration query
                await tx.run(migration.up_query)
                
                # Record migration as applied
                await tx.run("""
                    CREATE (m:Migration {
                        version: $version,
                        description: $description,
                        applied_at: datetime(),
                        query: $up_query
                    })
                """, {
                    "version": migration.version,
                    "description": migration.description,
                    "up_query": migration.up_query
                })
            
            await session.close()
            logger.info(f"Applied migration {migration.version}: {migration.description}")
            
        except Exception as e:
            logger.error(f"Failed to apply migration {migration.version}: {e}")
            raise
    
    async def rollback_migration(self, migration: Migration):
        """Rollback a single migration"""
        if not migration.down_query:
            logger.warning(f"Migration {migration.version} cannot be rolled back (no down query)")
            return False
        
        try:
            session = neo4j_manager.get_session()
            
            # Start transaction
            async with session.begin_transaction() as tx:
                # Apply rollback query
                await tx.run(migration.down_query)
                
                # Remove migration record
                await tx.run("""
                    MATCH (m:Migration {version: $version})
                    DELETE m
                """, {"version": migration.version})
            
            await session.close()
            logger.info(f"Rolled back migration {migration.version}: {migration.description}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to rollback migration {migration.version}: {e}")
            return False
    
    async def migrate(self):
        """Run all pending migrations"""
        await self.ensure_migration_table()
        
        pending = await self.get_pending_migrations()
        
        if not pending:
            logger.info("No pending migrations")
            return
        
        logger.info(f"Found {len(pending)} pending migrations")
        
        for migration in pending:
            await self.apply_migration(migration)
        
        logger.info("All migrations applied successfully")
    
    async def rollback(self, target_version: str = None):
        """Rollback migrations"""
        if target_version:
            # Rollback to specific version
            applied_versions = await self.get_applied_migrations()
            migrations_to_rollback = []
            
            for version in reversed(applied_versions):
                if version == target_version:
                    break
                migration = next((m for m in self.migrations if m.version == version), None)
                if migration:
                    migrations_to_rollback.append(migration)
        else:
            # Rollback last migration only
            applied_versions = await self.get_applied_migrations()
            if applied_versions:
                last_version = applied_versions[-1]
                migration = next((m for m in self.migrations if m.version == last_version), None)
                if migration:
                    migrations_to_rollback = [migration]
        
        if not migrations_to_rollback:
            logger.info("No migrations to rollback")
            return
        
        logger.info(f"Rolling back {len(migrations_to_rollback)} migrations")
        
        for migration in migrations_to_rollback:
            success = await self.rollback_migration(migration)
            if not success:
                logger.error(f"Failed to rollback migration {migration.version}, stopping rollback")
                break
        
        logger.info("Rollback completed")
    
    async def get_status(self) -> Dict[str, Any]:
        """Get migration status"""
        await self.ensure_migration_table()
        
        applied_versions = await self.get_applied_migrations()
        pending = await self.get_pending_migrations()
        
        return {
            "total_migrations": len(self.migrations),
            "applied_count": len(applied_versions),
            "pending_count": len(pending),
            "applied_versions": applied_versions,
            "pending_versions": [m.version for m in pending],
            "last_applied": applied_versions[-1] if applied_versions else None
        }


# Global migration manager instance
migration_manager = MigrationManager()