#!/usr/bin/env python3
"""
Neo4j ERP Removal Migration Script
This script migrates agent data from erp_agent_id to agent_id and removes ERP references.
"""

import asyncio
import logging
import sys
import os
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.neo4j_db import neo4j_manager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def migrate_erp_to_native_ids():
    """Migrate erp_agent_id to agent_id for all agents"""
    
    logger.info("🔄 Starting ERP to Native ID Migration...")
    
    async with neo4j_manager.get_session() as session:
        
        # Step 1: Migrate erp_agent_id to id for agents that don't have id
        logger.info("📝 Step 1: Migrating erp_agent_id to agent_id...")
        
        migration_query = """
        MATCH (a:Agent)
        WHERE a.erp_agent_id IS NOT NULL AND a.id IS NULL
        SET a.id = a.erp_agent_id,
            a.migrated_from_erp = true,
            a.migration_date = date()
        REMOVE a.erp_agent_id, a.erp_type
        RETURN count(a) as migrated_count
        """
        
        try:
            result = await session.run(migration_query)
            record = await result.single()
            migrated_count = record["migrated_count"]
            logger.info(f"✅ Successfully migrated {migrated_count} agents")
        except Exception as e:
            logger.error(f"❌ Migration failed: {e}")
            return False
        
        # Step 2: Remove remaining erp_agent_id and erp_type properties
        logger.info("🧹 Step 2: Removing remaining ERP properties...")
        
        cleanup_query = """
        MATCH (a:Agent)
        WHERE a.erp_agent_id IS NOT NULL OR a.erp_type IS NOT NULL
        REMOVE a.erp_agent_id, a.erp_type
        RETURN count(a) as cleaned_count
        """
        
        try:
            result = await session.run(cleanup_query)
            record = await result.single()
            cleaned_count = record["cleaned_count"]
            logger.info(f"✅ Cleaned up ERP properties from {cleaned_count} agents")
        except Exception as e:
            logger.error(f"❌ Cleanup failed: {e}")
            return False
        
        # Step 3: Validate migration
        logger.info("🔍 Step 3: Validating migration...")
        
        validation_query = """
        MATCH (a:Agent)
        WHERE a.id IS NULL OR a.erp_agent_id IS NOT NULL OR a.erp_type IS NOT NULL
        RETURN count(a) as invalid_count
        """
        
        try:
            result = await session.run(validation_query)
            record = await result.single()
            invalid_count = record["invalid_count"]
            
            if invalid_count == 0:
                logger.info("✅ Migration validation successful - all agents have valid IDs")
            else:
                logger.warning(f"⚠️ Found {invalid_count} agents with invalid migration")
                return False
        except Exception as e:
            logger.error(f"❌ Validation failed: {e}")
            return False
        
        # Step 4: Show migration summary
        logger.info("📊 Step 4: Migration Summary...")
        
        summary_query = """
        MATCH (a:Agent)
        RETURN 
            count(a) as total_agents,
            count(a.migrated_from_erp) as migrated_agents,
            count(a.id) as agents_with_id
        """
        
        try:
            result = await session.run(summary_query)
            record = await result.single()
            
            total = record["total_agents"]
            migrated = record["migrated_agents"]
            with_id = record["agents_with_id"]
            
            logger.info(f"📈 Migration Summary:")
            logger.info(f"   Total Agents: {total}")
            logger.info(f"   Migrated from ERP: {migrated}")
            logger.info(f"   Agents with ID: {with_id}")
            logger.info(f"   Migration Success Rate: {(migrated/total*100):.1f}%" if total > 0 else "N/A")
            
        except Exception as e:
            logger.error(f"❌ Summary generation failed: {e}")
            return False
    
    logger.info("🎉 ERP Migration Completed Successfully!")
    return True


async def check_migration_prerequisites():
    """Check if migration prerequisites are met"""
    
    logger.info("🔍 Checking migration prerequisites...")
    
    async with neo4j_manager.get_session() as session:
        
        # Check if we can connect to Neo4j
        try:
            await session.run("RETURN 1")
            logger.info("✅ Neo4j connection successful")
        except Exception as e:
            logger.error(f"❌ Cannot connect to Neo4j: {e}")
            return False
        
        # Check existing agents
        try:
            result = await session.run("MATCH (a:Agent) RETURN count(a) as count")
            record = await result.single()
            agent_count = record["count"]
            logger.info(f"✅ Found {agent_count} agents in database")
        except Exception as e:
            logger.error(f"❌ Cannot query agents: {e}")
            return False
        
        # Check for existing erp_agent_id usage
        try:
            result = await session.run("""
                MATCH (a:Agent) 
                WHERE a.erp_agent_id IS NOT NULL 
                RETURN count(a) as count
            """)
            record = await result.single()
            erp_count = record["count"]
            logger.info(f"✅ Found {erp_count} agents with erp_agent_id")
        except Exception as e:
            logger.error(f"❌ Cannot check erp_agent_id: {e}")
            return False
    
    return True


async def main():
    """Main migration function"""
    
    logger.info("🚀 Starting ERP Removal Migration Process")
    logger.info(f"Timestamp: {datetime.now().isoformat()}")
    
    # Check prerequisites
    if not await check_migration_prerequisites():
        logger.error("❌ Prerequisites check failed. Aborting migration.")
        return False
    
    # Run migration
    success = await migrate_erp_to_native_ids()
    
    if success:
        logger.info("🎉 Migration completed successfully!")
        logger.info("💡 Next steps:")
        logger.info("   1. Restart application")
        logger.info("   2. Update any remaining code references")
        logger.info("   3. Run integration tests")
        return True
    else:
        logger.error("❌ Migration failed. Please check logs and fix issues.")
        return False


if __name__ == "__main__":
    asyncio.run(main())