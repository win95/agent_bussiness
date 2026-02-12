# app/agents/admin_initializer.py
"""
Admin Agent Initializer - Creates default admin agents on system startup
Bootstrap system with default admin agent that has full permissions and skills
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime

from agents.admin_agent_controller import admin_agent_controller
from core.neo4j_ogm import neo4j_ogm_manager as neo4j_manager

logger = logging.getLogger(__name__)


class AdminInitializer:
    """
    Initializes the system with default admin agents and configurations.
    Ensures there's always at least one admin agent available.
    """

    def __init__(self):
        self.admin_controller = admin_agent_controller
        self.neo4j_manager = neo4j_manager

    async def initialize_admin_system(self) -> Dict[str, Any]:
        """
        Initialize admin system with default admin agent if none exists.
        This should be called during application startup.
        """
        try:
            logger.info("Initializing admin system...")

            # Check if any admin agents exist
            admin_agents = await self._get_existing_admin_agents()
            
            if admin_agents:
                logger.info(f"Found {len(admin_agents)} existing admin agents")
                return {
                    "success": True,
                    "action": "no_action_needed",
                    "existing_admins": len(admin_agents),
                    "message": "Admin system already initialized"
                }

            # Create default admin agent
            result = await self._create_default_admin_agent()
            
            if result["success"]:
                logger.info("Default admin agent created successfully")
                return {
                    "success": True,
                    "action": "created_default_admin",
                    "admin_agent_id": result["agent_id"],
                    "admin_agent_name": result["agent"]["name"],
                    "skills_count": result["skills_count"],
                    "permissions": result["permissions"],
                    "message": "Default admin agent created successfully"
                }
            else:
                logger.error("Failed to create default admin agent")
                return {
                    "success": False,
                    "action": "creation_failed",
                    "error": result.get("error", "Unknown error"),
                    "message": "Failed to create default admin agent"
                }

        except Exception as e:
            logger.error(f"Admin system initialization failed: {e}")
            return {
                "success": False,
                "action": "initialization_failed",
                "error": str(e),
                "message": "Admin system initialization failed"
            }

    async def create_admin_with_custom_config(
        self,
        name: str,
        email: Optional[str] = None,
        department_codes: Optional[list] = None,
        metadata: Optional[dict] = None
    ) -> Dict[str, Any]:
        """
        Create admin agent with custom configuration.
        Useful for setting up specific admin roles.
        """
        try:
            result = await self.admin_controller.create_admin_agent(
                name=name,
                email=email,
                department_codes=department_codes,
                metadata=metadata
            )

            if result["success"]:
                logger.info(f"Created custom admin agent: {name}")
                return {
                    "success": True,
                    "admin_agent": result,
                    "message": f"Custom admin agent '{name}' created successfully"
                }
            else:
                return {
                    "success": False,
                    "error": result.get("error", "Unknown error"),
                    "message": f"Failed to create custom admin agent '{name}'"
                }

        except Exception as e:
            logger.error(f"Custom admin agent creation failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": f"Failed to create custom admin agent '{name}'"
            }

    async def ensure_admin_exists(self) -> bool:
        """
        Ensure at least one admin agent exists.
        Returns True if admin agent exists or was created successfully.
        """
        try:
            admin_agents = await self._get_existing_admin_agents()
            
            if not admin_agents:
                logger.warning("No admin agents found, creating default...")
                result = await self._create_default_admin_agent()
                return result["success"]
            
            return True

        except Exception as e:
            logger.error(f"Failed to ensure admin exists: {e}")
            return False

    async def get_admin_status(self) -> Dict[str, Any]:
        """Get current admin system status"""
        try:
            admin_agents = await self._get_existing_admin_agents()
            
            if not admin_agents:
                return {
                    "admin_system_status": "not_initialized",
                    "admin_count": 0,
                    "admin_agents": [],
                    "requires_initialization": True,
                    "message": "No admin agents found - system needs initialization"
                }

            # Get admin details
            admin_details = []
            for agent in admin_agents:
                details = await self.admin_controller.get_agent_details(agent["id"])
                if details["success"]:
                    admin_details.append(details)

            return {
                "admin_system_status": "initialized",
                "admin_count": len(admin_agents),
                "admin_agents": admin_details,
                "requires_initialization": False,
                "last_checked": datetime.utcnow().isoformat(),
                "message": f"Admin system initialized with {len(admin_agents)} admin agents"
            }

        except Exception as e:
            logger.error(f"Failed to get admin status: {e}")
            return {
                "admin_system_status": "error",
                "admin_count": 0,
                "admin_agents": [],
                "requires_initialization": True,
                "error": str(e),
                "message": "Error checking admin system status"
            }

    # ==================== PRIVATE METHODS ====================

    async def _get_existing_admin_agents(self) -> list:
        """Get existing admin agents from database"""
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (a:Agent)
                    WHERE a.metadata CONTAINS 'agent_type'
                    AND a.metadata.agent_type = 'admin'
                    RETURN a.id as id, a.name as name, a.metadata as metadata
                    ORDER BY a.created_at ASC
                """)
                
                admin_agents = []
                async for record in result:
                    admin_agents.append({
                        "id": record["id"],
                        "name": record["name"],
                        "metadata": record["metadata"] or {}
                    })
                
                return admin_agents

        except Exception as e:
            logger.error(f"Failed to get existing admin agents: {e}")
            return []

    async def _create_default_admin_agent(self) -> Dict[str, Any]:
        """Create the default system administrator agent"""
        try:
            return await self.admin_controller.create_admin_agent(
                name="System Administrator",
                email="admin@system.local",
                department_codes=["admin", "management", "system", "all"],
                metadata={
                    "default_admin": True,
                    "auto_created": True,
                    "initialization": True,
                    "created_by": "admin_initializer",
                    "access_level": "super_admin",
                    "emergency_override": True,
                    "system_config_access": True,
                    "initialization_timestamp": datetime.utcnow().isoformat()
                }
            )

        except Exception as e:
            logger.error(f"Failed to create default admin agent: {e}")
            return {"success": False, "error": str(e)}

    async def _create_emergency_admin_agent(self) -> Dict[str, Any]:
        """Create emergency admin agent for recovery scenarios"""
        try:
            return await self.admin_controller.create_admin_agent(
                name="Emergency Administrator",
                email="emergency@system.local",
                department_codes=["admin", "emergency"],
                metadata={
                    "emergency_admin": True,
                    "temporary": True,
                    "created_by": "admin_initializer",
                    "access_level": "super_admin",
                    "emergency_override": True,
                    "system_config_access": True,
                    "expires_at": (datetime.utcnow() + datetime.timedelta(days=7)).isoformat(),
                    "purpose": "Emergency recovery access"
                }
            )

        except Exception as e:
            logger.error(f"Failed to create emergency admin agent: {e}")
            return {"success": False, "error": str(e)}


# Global admin initializer instance
admin_initializer = AdminInitializer()


# ==================== STARTUP HOOK ====================

async def initialize_admin_system_on_startup() -> Dict[str, Any]:
    """
    Initialize admin system during application startup.
    This should be called from main.py lifespan context.
    """
    try:
        logger.info("Starting admin system initialization...")
        result = await admin_initializer.initialize_admin_system()
        
        if result["success"]:
            logger.info("Admin system initialization completed successfully")
        else:
            logger.error(f"Admin system initialization failed: {result.get('error')}")
        
        return result

    except Exception as e:
        logger.error(f"Admin system startup initialization failed: {e}")
        return {
            "success": False,
            "error": str(e),
            "message": "Admin system startup initialization failed"
        }


# ==================== UTILITY FUNCTIONS ====================

async def get_or_create_admin() -> Dict[str, Any]:
    """
    Utility function to get existing admin or create default one.
    Useful for operations that require admin context.
    """
    try:
        admin_agents = await admin_initializer._get_existing_admin_agents()
        
        if admin_agents:
            # Return first existing admin
            admin_id = admin_agents[0]["id"]
            details = await admin_controller.get_agent_details(admin_id)
            return {
                "success": True,
                "action": "existing_admin_used",
                "admin_agent": details if details["success"] else None,
                "admin_id": admin_id
            }
        else:
            # Create default admin
            result = await admin_initializer._create_default_admin_agent()
            return {
                "success": result["success"],
                "action": "default_admin_created" if result["success"] else "creation_failed",
                "admin_agent": result if result["success"] else None,
                "admin_id": result.get("agent_id") if result["success"] else None
            }

    except Exception as e:
        logger.error(f"Failed to get or create admin: {e}")
        return {
            "success": False,
            "action": "error",
            "admin_agent": None,
            "admin_id": None,
            "error": str(e)
        }