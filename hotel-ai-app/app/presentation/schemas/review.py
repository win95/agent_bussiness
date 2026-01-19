# app/presentation/schemas/review.py
"""
Pydantic schemas for review-related operations
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class ReviewRating(str, Enum):
    ONE = "1"
    TWO = "2"
    THREE = "3"
    FOUR = "4"
    FIVE = "5"


class BaseReview(BaseModel):
    reservation_id: str = Field(..., min_length=1)
    guest_name: str = Field(..., min_length=1, max_length=100)
    rating: ReviewRating
    title: str = Field(..., min_length=1, max_length=200)
    comment: str = Field(..., min_length=1, max_length=2000)
    staff_rating: Optional[ReviewRating] = None
    cleanliness_rating: Optional[ReviewRating] = None
    facilities_rating: Optional[ReviewRating] = None
    location_rating: Optional[ReviewRating] = None
    value_rating: Optional[ReviewRating] = None

    @validator('comment')
    def comment_not_empty(cls, v):
        if v.strip() == "":
            raise ValueError('Comment cannot be empty')
        return v.strip()


class ReviewCreate(BaseReview):
    pass


class ReviewUpdate(BaseModel):
    rating: Optional[ReviewRating] = None
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    comment: Optional[str] = Field(None, min_length=1, max_length=2000)
    staff_rating: Optional[ReviewRating] = None
    cleanliness_rating: Optional[ReviewRating] = None
    facilities_rating: Optional[ReviewRating] = None
    location_rating: Optional[ReviewRating] = None
    value_rating: Optional[ReviewRating] = None
    is_verified: Optional[bool] = None

    @validator('comment')
    def comment_not_empty(cls, v):
        if v is not None and v.strip() == "":
            raise ValueError('Comment cannot be empty')
        return v.strip() if v else v


class ReviewResponse(BaseReview):
    id: str
    is_verified: bool = False
    created_at: datetime
    updated_at: datetime
    response_from_hotel: Optional[str] = None
    response_date: Optional[datetime] = None

    class Config:
        from_attributes = True


class ReviewSearch(BaseModel):
    reservation_id: Optional[str] = None
    guest_name: Optional[str] = None
    rating: Optional[ReviewRating] = None
    is_verified: Optional[bool] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    limit: int = Field(50, ge=1, le=100)
    offset: int = Field(0, ge=0)


class ReviewStats(BaseModel):
    total_reviews: int
    average_rating: float
    rating_distribution: Dict[str, int]
    category_averages: Dict[str, float]


class HotelResponse(BaseModel):
    response: str = Field(..., min_length=1, max_length=1000)
    review_id: str