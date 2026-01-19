# app/presentation/routes/rooms.py
"""
Room API routes
"""

from fastapi import APIRouter, HTTPException, Depends, status, Query
from typing import List, Optional
from datetime import datetime, date

from app.presentation.schemas import (
    RoomCreate,
    RoomUpdate,
    RoomResponse,
    RoomSearch,
    RoomAvailabilityRequest,
    RoomAvailabilityResponse,
    RoomStatus,
    RoomStatusUpdate
)
from app.infrastructure.business_tools.room_tool import RoomTool
from app.infrastructure.business_tools.tool_registry import tool_registry
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/rooms", tags=["Rooms"])


async def get_room_tool() -> RoomTool:
    """Get room tool instance"""
    return tool_registry.get("room_tool")


@router.post("/", response_model=RoomResponse, status_code=status.HTTP_201_CREATED)
async def create_room(
    room: RoomCreate,
    tool: RoomTool = Depends(get_room_tool)
) -> RoomResponse:
    """
    Create a new room
    """
    try:
        # Convert to dict for tool
        room_data = room.dict()
        
        # Create room using adapter
        doctype = "Hotel Room" if hasattr(tool.adapter, "doctype") else "stock.location"
        result = await tool.adapter.create(doctype, room_data)
        
        if not result:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to create room"
            )
        
        # Convert to response format
        return RoomResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Create room error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/", response_model=List[RoomResponse])
async def search_rooms(
    room_type: Optional[str] = Query(None, description="Filter by room type"),
    status_filter: Optional[RoomStatus] = Query(None, description="Filter by status"),
    floor: Optional[int] = Query(None, ge=1, le=50, description="Filter by floor"),
    capacity_min: Optional[int] = Query(None, ge=1, description="Minimum capacity"),
    capacity_max: Optional[int] = Query(None, ge=1, description="Maximum capacity"),
    price_min: Optional[float] = Query(None, ge=0, description="Minimum price"),
    price_max: Optional[float] = Query(None, ge=0, description="Maximum price"),
    limit: int = Query(50, ge=1, le=100, description="Number of results"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
    tool: RoomTool = Depends(get_room_tool)
) -> List[RoomResponse]:
    """
    Search rooms with filters
    """
    try:
        # Build filters
        filters = []
        
        if room_type:
            filters.append ["room_type", "=", room_type]
        
        if status_filter:
            filters.append ["status", "=", status_filter.value]
            
        if floor:
            filters.append ["floor", "=", floor]
            
        if capacity_min:
            filters.append ["capacity", ">=", capacity_min]
            
        if capacity_max:
            filters.append ["capacity", "<=", capacity_max]
            
        if price_min:
            filters.append ["price_per_night", ">=", price_min]
            
        if price_max:
            filters.append ["price_per_night", "<=", price_max]
        
        # Search using adapter
        doctype = "Hotel Room" if hasattr(tool.adapter, "doctype") else "stock.location"
        results = await tool.adapter.search(doctype, filters)
        
        # Apply pagination
        paginated_results = results[offset:offset + limit]
        
        return [RoomResponse(**result) for result in paginated_results]
        
    except Exception as e:
        logger.error(f"Search rooms error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/{room_id}", response_model=RoomResponse)
async def get_room(
    room_id: str,
    tool: RoomTool = Depends(get_room_tool)
) -> RoomResponse:
    """
    Get room details by ID
    """
    try:
        doctype = "Hotel Room" if hasattr(tool.adapter, "doctype") else "stock.location"
        result = await tool.adapter.read(doctype, room_id)
        
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Room not found"
            )
        
        return RoomResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get room error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.put("/{room_id}", response_model=RoomResponse)
async def update_room(
    room_id: str,
    room_update: RoomUpdate,
    tool: RoomTool = Depends(get_room_tool)
) -> RoomResponse:
    """
    Update room details
    """
    try:
        # Get existing room first
        doctype = "Hotel Room" if hasattr(tool.adapter, "doctype") else "stock.location"
        existing = await tool.adapter.read(doctype, room_id)
        if not existing:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Room not found"
            )
        
        # Update with new data
        update_data = room_update.dict(exclude_unset=True)
        result = await tool.adapter.update(doctype, room_id, update_data)
        
        if not result:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to update room"
            )
        
        return RoomResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Update room error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.post("/availability", response_model=List[RoomAvailabilityResponse])
async def check_room_availability(
    availability_request: RoomAvailabilityRequest,
    tool: RoomTool = Depends(get_room_tool)
) -> List[RoomAvailabilityResponse]:
    """
    Check room availability for specific dates
    """
    try:
        # Search available rooms
        available_rooms = await tool.search_available(
            checkin=availability_request.checkin_date.isoformat(),
            checkout=availability_request.checkout_date.isoformat(),
            room_type=availability_request.room_type
        )
        
        # Get all rooms to compare
        doctype = "Hotel Room" if hasattr(tool.adapter, "doctype") else "stock.location"
        all_rooms = await tool.adapter.search(doctype, [])
        
        # Build availability response
        availability_responses = []
        
        for room in all_rooms[:availability_request.limit]:
            # Check if room is in available list
            is_available = any(
                available_room.get("id") == room.get("id") 
                for available_room in available_rooms
            )
            
            # Check capacity requirement
            if availability_request.capacity and room.get("capacity", 0) < availability_request.capacity:
                is_available = False
                blocked_reasons = ["Insufficient capacity"]
            else:
                blocked_reasons = []
            
            availability_response = RoomAvailabilityResponse(
                room=RoomResponse(**room),
                available=is_available,
                blocked_reasons=blocked_reasons if not is_available else None
            )
            
            availability_responses.append(availability_response)
        
        return availability_responses
        
    except Exception as e:
        logger.error(f"Check availability error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.patch("/{room_id}/status", response_model=RoomResponse)
async def update_room_status(
    room_id: str,
    status_update: RoomStatusUpdate,
    tool: RoomTool = Depends(get_room_tool)
) -> RoomResponse:
    """
    Update room status
    """
    try:
        # Update status using tool
        result = await tool.update_status(room_id, status_update.status)
        
        if not result:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to update room status"
            )
        
        return RoomResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Update room status error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/status/{status}", response_model=List[RoomResponse])
async def get_rooms_by_status(
    status: RoomStatus,
    tool: RoomTool = Depends(get_room_tool)
) -> List[RoomResponse]:
    """
    Get all rooms with a specific status
    """
    try:
        # Search by status
        filters = [["status", "=", status.value]]
        doctype = "Hotel Room" if hasattr(tool.adapter, "doctype") else "stock.location"
        results = await tool.adapter.search(doctype, filters)
        
        return [RoomResponse(**result) for result in results]
        
    except Exception as e:
        logger.error(f"Get rooms by status error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/floor/{floor}", response_model=List[RoomResponse])
async def get_rooms_by_floor(
    floor: int,
    tool: RoomTool = Depends(get_room_tool)
) -> List[RoomResponse]:
    """
    Get all rooms on a specific floor
    """
    try:
        # Search by floor
        filters = [["floor", "=", floor]]
        doctype = "Hotel Room" if hasattr(tool.adapter, "doctype") else "stock.location"
        results = await tool.adapter.search(doctype, filters)
        
        return [RoomResponse(**result) for result in results]
        
    except Exception as e:
        logger.error(f"Get rooms by floor error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.delete("/{room_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_room(
    room_id: str,
    tool: RoomTool = Depends(get_room_tool)
) -> None:
    """
    Delete a room (soft delete by marking as out of order)
    """
    try:
        # Soft delete by marking as out of order
        await tool.update_status(room_id, "out_of_order")
        
    except Exception as e:
        logger.error(f"Delete room error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )