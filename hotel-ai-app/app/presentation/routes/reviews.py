# app/presentation/routes/reviews.py
"""
Review API routes
"""

from fastapi import APIRouter, HTTPException, Depends, status, Query
from typing import List, Optional
from datetime import datetime

from app.presentation.schemas import (
    ReviewCreate,
    ReviewUpdate,
    ReviewResponse,
    ReviewSearch,
    ReviewStats,
    ReviewRating,
    HotelResponse
)
from app.infrastructure.business_tools.tool_registry import tool_registry
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/reviews", tags=["Reviews"])


async def get_client_tool():
    """Get client tool instance for review operations"""
    return tool_registry.get("client_tool")


@router.post("/", response_model=ReviewResponse, status_code=status.HTTP_201_CREATED)
async def create_review(
    review: ReviewCreate,
    client_tool = Depends(get_client_tool)
) -> ReviewResponse:
    """
    Create a new review
    """
    try:
        # Convert to dict for tool
        review_data = review.dict()
        
        # Create review using adapter
        doctype = "Hotel Review" if hasattr(client_tool.adapter, "doctype") else "comment.comment"
        result = await client_tool.adapter.create(doctype, review_data)
        
        if not result:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to create review"
            )
        
        # Convert to response format
        return ReviewResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Create review error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/", response_model=List[ReviewResponse])
async def search_reviews(
    reservation_id: Optional[str] = Query(None, description="Filter by reservation ID"),
    guest_name: Optional[str] = Query(None, description="Filter by guest name"),
    rating: Optional[ReviewRating] = Query(None, description="Filter by rating"),
    is_verified: Optional[bool] = Query(None, description="Filter by verification status"),
    date_from: Optional[datetime] = Query(None, description="Filter by date from"),
    date_to: Optional[datetime] = Query(None, description="Filter by date to"),
    limit: int = Query(50, ge=1, le=100, description="Number of results"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
    client_tool = Depends(get_client_tool)
) -> List[ReviewResponse]:
    """
    Search reviews with filters
    """
    try:
        # Build filters
        filters = []
        
        if reservation_id:
            filters.append ["reservation_id", "=", reservation_id]
        
        if rating:
            filters.append ["rating", "=", rating.value]
            
        if guest_name:
            filters.append ["guest_name", "like", f"%{guest_name}%"]
            
        if is_verified is not None:
            filters.append ["is_verified", "=", is_verified]
            
        if date_from:
            filters.append ["created_at", ">=", date_from.isoformat()]
            
        if date_to:
            filters.append ["created_at", "<=", date_to.isoformat()]
        
        # Search using adapter
        doctype = "Hotel Review" if hasattr(client_tool.adapter, "doctype") else "comment.comment"
        results = await client_tool.adapter.search(doctype, filters)
        
        # Apply pagination
        paginated_results = results[offset:offset + limit]
        
        return [ReviewResponse(**result) for result in paginated_results]
        
    except Exception as e:
        logger.error(f"Search reviews error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/{review_id}", response_model=ReviewResponse)
async def get_review(
    review_id: str,
    client_tool = Depends(get_client_tool)
) -> ReviewResponse:
    """
    Get review details by ID
    """
    try:
        doctype = "Hotel Review" if hasattr(client_tool.adapter, "doctype") else "comment.comment"
        result = await client_tool.adapter.read(doctype, review_id)
        
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Review not found"
            )
        
        return ReviewResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get review error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.put("/{review_id}", response_model=ReviewResponse)
async def update_review(
    review_id: str,
    review_update: ReviewUpdate,
    client_tool = Depends(get_client_tool)
) -> ReviewResponse:
    """
    Update review details (hotel response only)
    """
    try:
        # Get existing review first
        doctype = "Hotel Review" if hasattr(client_tool.adapter, "doctype") else "comment.comment"
        existing = await client_tool.adapter.read(doctype, review_id)
        if not existing:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Review not found"
            )
        
        # Update with new data
        update_data = review_update.dict(exclude_unset=True)
        result = await client_tool.adapter.update(doctype, review_id, update_data)
        
        if not result:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to update review"
            )
        
        return ReviewResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Update review error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.post("/{review_id}/response", response_model=ReviewResponse)
async def add_hotel_response(
    review_id: str,
    hotel_response: HotelResponse,
    client_tool = Depends(get_client_tool)
) -> ReviewResponse:
    """
    Add hotel response to a review
    """
    try:
        # Get existing review
        doctype = "Hotel Review" if hasattr(client_tool.adapter, "doctype") else "comment.comment"
        existing = await client_tool.adapter.read(doctype, review_id)
        if not existing:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Review not found"
            )
        
        # Update with hotel response
        update_data = {
            "response_from_hotel": hotel_response.response,
            "response_date": datetime.utcnow().isoformat()
        }
        
        result = await client_tool.adapter.update(doctype, review_id, update_data)
        
        if not result:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to add hotel response"
            )
        
        return ReviewResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Add hotel response error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/reservation/{reservation_id}", response_model=List[ReviewResponse])
async def get_reviews_by_reservation(
    reservation_id: str,
    client_tool = Depends(get_client_tool)
) -> List[ReviewResponse]:
    """
    Get all reviews for a specific reservation
    """
    try:
        # Search by reservation ID
        filters = [["reservation_id", "=", reservation_id]]
        doctype = "Hotel Review" if hasattr(client_tool.adapter, "doctype") else "comment.comment"
        results = await client_tool.adapter.search(doctype, filters)
        
        return [ReviewResponse(**result) for result in results]
        
    except Exception as e:
        logger.error(f"Get reviews by reservation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/guest/{guest_name}", response_model=List[ReviewResponse])
async def get_reviews_by_guest(
    guest_name: str,
    client_tool = Depends(get_client_tool)
) -> List[ReviewResponse]:
    """
    Get all reviews by a specific guest name
    """
    try:
        # Search by guest name
        filters = [["guest_name", "like", f"%{guest_name}%"]]
        doctype = "Hotel Review" if hasattr(client_tool.adapter, "doctype") else "comment.comment"
        results = await client_tool.adapter.search(doctype, filters)
        
        return [ReviewResponse(**result) for result in results]
        
    except Exception as e:
        logger.error(f"Get reviews by guest error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/rating/{rating}", response_model=List[ReviewResponse])
async def get_reviews_by_rating(
    rating: ReviewRating,
    client_tool = Depends(get_client_tool)
) -> List[ReviewResponse]:
    """
    Get all reviews with a specific rating
    """
    try:
        # Search by rating
        filters = [["rating", "=", rating.value]]
        doctype = "Hotel Review" if hasattr(client_tool.adapter, "doctype") else "comment.comment"
        results = await client_tool.adapter.search(doctype, filters)
        
        return [ReviewResponse(**result) for result in results]
        
    except Exception as e:
        logger.error(f"Get reviews by rating error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/stats/overview", response_model=ReviewStats)
async def get_review_stats(
    client_tool = Depends(get_client_tool)
) -> ReviewStats:
    """
    Get review statistics and ratings overview
    """
    try:
        # Get all reviews
        doctype = "Hotel Review" if hasattr(client_tool.adapter, "doctype") else "comment.comment"
        all_reviews = await client_tool.adapter.search(doctype, [])
        
        if not all_reviews:
            return ReviewStats(
                total_reviews=0,
                average_rating=0.0,
                rating_distribution={},
                category_averages={}
            )
        
        # Calculate statistics
        total_reviews = len(all_reviews)
        rating_sum = 0
        rating_distribution = {"1": 0, "2": 0, "3": 0, "4": 0, "5": 0}
        
        category_sums = {
            "staff_rating": 0,
            "cleanliness_rating": 0,
            "facilities_rating": 0,
            "location_rating": 0,
            "value_rating": 0
        }
        category_counts = {
            "staff_rating": 0,
            "cleanliness_rating": 0,
            "facilities_rating": 0,
            "location_rating": 0,
            "value_rating": 0
        }
        
        for review in all_reviews:
            # Main rating
            rating = int(review.get("rating", "3"))
            rating_sum += rating
            rating_distribution[str(rating)] += 1
            
            # Category ratings
            for category in category_sums.keys():
                if review.get(category):
                    category_sums[category] += int(review[category])
                    category_counts[category] += 1
        
        # Calculate averages
        average_rating = rating_sum / total_reviews if total_reviews > 0 else 0.0
        
        category_averages = {}
        for category in category_sums.keys():
            if category_counts[category] > 0:
                category_averages[category] = category_sums[category] / category_counts[category]
            else:
                category_averages[category] = 0.0
        
        return ReviewStats(
            total_reviews=total_reviews,
            average_rating=average_rating,
            rating_distribution=rating_distribution,
            category_averages=category_averages
        )
        
    except Exception as e:
        logger.error(f"Get review stats error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.patch("/{review_id}/verify", response_model=ReviewResponse)
async def verify_review(
    review_id: str,
    client_tool = Depends(get_client_tool)
) -> ReviewResponse:
    """
    Mark a review as verified
    """
    try:
        # Update verification status
        doctype = "Hotel Review" if hasattr(client_tool.adapter, "doctype") else "comment.comment"
        update_data = {"is_verified": True}
        result = await client_tool.adapter.update(doctype, review_id, update_data)
        
        if not result:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to verify review"
            )
        
        return ReviewResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Verify review error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.delete("/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_review(
    review_id: str,
    client_tool = Depends(get_client_tool)
) -> None:
    """
    Delete a review (admin only)
    """
    try:
        # Delete review using adapter
        doctype = "Hotel Review" if hasattr(client_tool.adapter, "doctype") else "comment.comment"
        await client_tool.adapter.delete(doctype, review_id)
        
    except Exception as e:
        logger.error(f"Delete review error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )