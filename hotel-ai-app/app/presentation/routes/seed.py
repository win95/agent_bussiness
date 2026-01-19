# app/presentation/routes/seed.py
"""
Seed data management routes
"""

from fastapi import APIRouter, HTTPException, Depends, status, Query
from typing import Dict, Any
from pydantic import BaseModel
from datetime import datetime
from app.core.security import require_permissions
from app.core.seed_data import seed_data_manager
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/seed", tags=["Seed Data"])


class SeedDataRequest(BaseModel):
    """Request model for seed data creation"""
    clear_existing: bool = False
    users_count: int = 10
    rooms_count: int = 50
    reservations_count: int = 30
    reviews_count: int = 20


@router.post("/create", response_model=Dict[str, Any])
async def create_seed_data(
    request: SeedDataRequest,
    current_user = Depends(require_permissions(["admin"]))
) -> Dict[str, Any]:
    """
    Create seed data for testing
    """
    try:
        success = await seed_data_manager.create_all_seed_data(
            clear_existing=request.clear_existing
        )
        
        if success:
            return {
                "message": "Seed data created successfully",
                "users_created": request.users_count,
                "rooms_created": request.rooms_count,
                "reservations_created": request.reservations_count,
                "reviews_created": request.reviews_count,
                "clear_existing": request.clear_existing
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create seed data"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Create seed data error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create seed data: {str(e)}"
        )


@router.post("/clear", response_model=Dict[str, Any])
async def clear_all_data(
    current_user = Depends(require_permissions(["admin"]))
) -> Dict[str, Any]:
    """
    Clear all existing data from the database
    """
    try:
        await seed_data_manager.clear_all_data()
        
        return {
            "message": "All data cleared successfully",
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Clear data error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to clear data: {str(e)}"
        )


@router.post("/admin", response_model=Dict[str, Any])
async def create_admin_user(
    current_user = Depends(require_permissions(["admin"]))
) -> Dict[str, Any]:
    """
    Create admin user for testing
    """
    try:
        success = await seed_data_manager.create_admin_user()
        
        if success:
            return {
                "message": "Admin user created successfully",
                "email": "admin@hotelai.com",
                "password": "admin123"
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create admin user"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Create admin user error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create admin user: {str(e)}"
        )