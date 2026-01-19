# app/presentation/routes/migrations.py
"""
Database migration management routes
"""

from fastapi import APIRouter, HTTPException, Depends, status, Query
from typing import Dict, Any, List, Optional
from app.core.security import require_permissions
from app.core.migrations import migration_manager
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/migrations", tags=["Database Migrations"])


@router.get("/status", response_model=Dict[str, Any])
async def get_migration_status(
    current_user = Depends(require_permissions(["admin"]))
) -> Dict[str, Any]:
    """
    Get current migration status
    """
    try:
        status = await migration_manager.get_status()
        return status
    except Exception as e:
        logger.error(f"Get migration status error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get migration status"
        )


@router.post("/migrate", response_model=Dict[str, Any])
async def run_migrations(
    current_user = Depends(require_permissions(["admin"]))
) -> Dict[str, Any]:
    """
    Run all pending migrations
    """
    try:
        # Get status before migration
        before_status = await migration_manager.get_status()
        
        # Run migrations
        await migration_manager.migrate()
        
        # Get status after migration
        after_status = await migration_manager.get_status()
        
        return {
            "message": "Migrations completed successfully",
            "before": before_status,
            "after": after_status,
            "migrated_count": after_status["applied_count"] - before_status["applied_count"]
        }
    except Exception as e:
        logger.error(f"Migration error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Migration failed: {str(e)}"
        )


@router.post("/rollback", response_model=Dict[str, Any])
async def rollback_migrations(
    target_version: Optional[str] = Query(None, description="Target version to rollback to"),
    current_user = Depends(require_permissions(["admin"]))
) -> Dict[str, Any]:
    """
    Rollback migrations
    """
    try:
        # Get status before rollback
        before_status = await migration_manager.get_status()
        
        # Run rollback
        await migration_manager.rollback(target_version)
        
        # Get status after rollback
        after_status = await migration_manager.get_status()
        
        return {
            "message": "Rollback completed successfully",
            "before": before_status,
            "after": after_status,
            "rolled_back_count": before_status["applied_count"] - after_status["applied_count"],
            "target_version": target_version or "last migration"
        }
    except Exception as e:
        logger.error(f"Rollback error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Rollback failed: {str(e)}"
        )


@router.get("/list", response_model=List[Dict[str, Any]])
async def list_migrations(
    current_user = Depends(require_permissions(["admin"]))
) -> List[Dict[str, Any]]:
    """
    List all available migrations
    """
    try:
        migrations = []
        applied_versions = await migration_manager.get_applied_migrations()
        
        for migration in migration_manager.migrations:
            migrations.append({
                "version": migration.version,
                "description": migration.description,
                "applied": migration.version in applied_versions,
                "has_downgrade": migration.down_query is not None
            })
        
        return migrations
    except Exception as e:
        logger.error(f"List migrations error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list migrations"
        )