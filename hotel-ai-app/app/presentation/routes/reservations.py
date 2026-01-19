# app/presentation/routes/reservations.py
"""
Reservation API routes
"""

from fastapi import APIRouter, HTTPException, Depends, status, Query
from typing import List, Optional
from datetime import datetime, date

from app.presentation.schemas import (
    ReservationCreate,
    ReservationUpdate,
    ReservationResponse,
    ReservationSearch,
    CheckinRequest,
    CheckoutRequest,
    ReservationStatus
)
from app.infrastructure.business_tools.reservation_tool import ReservationTool
from app.infrastructure.business_tools.tool_registry import tool_registry
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/reservations", tags=["Reservations"])


async def get_reservation_tool() -> ReservationTool:
    """Get reservation tool instance"""
    return tool_registry.get("reservation_tool")


@router.post("/", response_model=ReservationResponse, status_code=status.HTTP_201_CREATED)
async def create_reservation(
    reservation: ReservationCreate,
    tool: ReservationTool = Depends(get_reservation_tool)
) -> ReservationResponse:
    """
    Create a new reservation
    """
    try:
        # Convert to dict for tool
        reservation_data = reservation.dict()
        
        # Create reservation using tool
        result = await tool.create(reservation_data)
        
        if not result:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to create reservation"
            )
        
        # Convert to response format
        return ReservationResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Create reservation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/", response_model=List[ReservationResponse])
async def search_reservations(
    status_filter: Optional[ReservationStatus] = Query(None, description="Filter by status"),
    room_type: Optional[str] = Query(None, description="Filter by room type"),
    guest_name: Optional[str] = Query(None, description="Filter by guest name"),
    guest_email: Optional[str] = Query(None, description="Filter by guest email"),
    checkin_from: Optional[date] = Query(None, description="Check-in date from"),
    checkin_to: Optional[date] = Query(None, description="Check-in date to"),
    checkout_from: Optional[date] = Query(None, description="Check-out date from"),
    checkout_to: Optional[date] = Query(None, description="Check-out date to"),
    limit: int = Query(50, ge=1, le=100, description="Number of results"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
    tool: ReservationTool = Depends(get_reservation_tool)
) -> List[ReservationResponse]:
    """
    Search reservations with filters
    """
    try:
        # Build filters
        filters = []
        
        if status_filter:
            filters.append ["status", "=", status_filter.value]
        
        if room_type:
            filters.append ["room_type", "=", room_type]
            
        if guest_name:
            filters.append ["guest_name", "like", f"%{guest_name}%"]
            
        if guest_email:
            filters.append ["guest_email", "=", guest_email]
            
        if checkin_from:
            filters.append ["checkin_date", ">=", checkin_from.isoformat()]
            
        if checkin_to:
            filters.append ["checkin_date", "<=", checkin_to.isoformat()]
            
        if checkout_from:
            filters.append ["checkout_date", ">=", checkout_from.isoformat()]
            
        if checkout_to:
            filters.append ["checkout_date", "<=", checkout_to.isoformat()]
        
        # Search using tool
        results = await tool.search(filters)
        
        # Apply pagination
        paginated_results = results[offset:offset + limit]
        
        return [ReservationResponse(**result) for result in paginated_results]
        
    except Exception as e:
        logger.error(f"Search reservations error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/{reservation_id}", response_model=ReservationResponse)
async def get_reservation(
    reservation_id: str,
    tool: ReservationTool = Depends(get_reservation_tool)
) -> ReservationResponse:
    """
    Get reservation details by ID
    """
    try:
        result = await tool.get(reservation_id)
        
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Reservation not found"
            )
        
        return ReservationResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get reservation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.put("/{reservation_id}", response_model=ReservationResponse)
async def update_reservation(
    reservation_id: str,
    reservation_update: ReservationUpdate,
    tool: ReservationTool = Depends(get_reservation_tool)
) -> ReservationResponse:
    """
    Update reservation details
    """
    try:
        # Get existing reservation first
        existing = await tool.get(reservation_id)
        if not existing:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Reservation not found"
            )
        
        # Update with new data
        update_data = reservation_update.dict(exclude_unset=True)
        updated_data = {**existing, **update_data}
        
        # Use adapter to update
        doctype = "Hotel Reservation" if hasattr(tool.adapter, "doctype") else "sale.sale"
        result = await tool.adapter.update(doctype, reservation_id, update_data)
        
        if not result:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to update reservation"
            )
        
        return ReservationResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Update reservation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.post("/{reservation_id}/checkin", response_model=ReservationResponse)
async def checkin_reservation(
    reservation_id: str,
    checkin_request: CheckinRequest,
    tool: ReservationTool = Depends(get_reservation_tool)
) -> ReservationResponse:
    """
    Check-in a reservation
    """
    try:
        # Check-in using tool
        result = await tool.checkin(reservation_id, checkin_request.room_number)
        
        if not result:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to check-in reservation"
            )
        
        return ReservationResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Check-in reservation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.post("/{reservation_id}/checkout", response_model=ReservationResponse)
async def checkout_reservation(
    reservation_id: str,
    checkout_request: CheckoutRequest,
    tool: ReservationTool = Depends(get_reservation_tool)
) -> ReservationResponse:
    """
    Check-out a reservation
    """
    try:
        # Check-out using tool
        result = await tool.checkout(reservation_id)
        
        if not result:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to check-out reservation"
            )
        
        return ReservationResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Check-out reservation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/guest/{guest_email}", response_model=List[ReservationResponse])
async def get_guest_reservations(
    guest_email: str,
    tool: ReservationTool = Depends(get_reservation_tool)
) -> List[ReservationResponse]:
    """
    Get all reservations for a specific guest
    """
    try:
        # Search by guest email
        filters = [["guest_email", "=", guest_email]]
        results = await tool.search(filters)
        
        return [ReservationResponse(**result) for result in results]
        
    except Exception as e:
        logger.error(f"Get guest reservations error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.delete("/{reservation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def cancel_reservation(
    reservation_id: str,
    tool: ReservationTool = Depends(get_reservation_tool)
) -> None:
    """
    Cancel a reservation
    """
    try:
        # Get existing reservation
        existing = await tool.get(reservation_id)
        if not existing:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Reservation not found"
            )
        
        # Update status to cancelled
        doctype = "Hotel Reservation" if hasattr(tool.adapter, "doctype") else "sale.sale"
        result = await tool.adapter.update(doctype, reservation_id, {"status": "cancelled"})
        
        if not result:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to cancel reservation"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Cancel reservation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )