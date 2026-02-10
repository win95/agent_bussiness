# ai-pms-app/core/graphiti_search_recipes.py
"""
Hotel-specific search configuration recipes for Graphiti.
Optimized search configurations for different hotel operation use cases.
"""

from typing import List, Dict, Any
from graphiti_core.search.search_config_recipes import (
    COMBINED_HYBRID_SEARCH_MMR,
    NODE_HYBRID_SEARCH_RRF,
    EDGE_HYBRID_SEARCH_RRF,
    EDGE_HYBRID_SEARCH_EPISODE_MENTIONS,
    EDGE_HYBRID_SEARCH_NODE_DISTANCE,
    COMMUNITY_HYBRID_SEARCH_RRF,
    BM25_KEYWORD_SEARCH,
)
import logging

logger = logging.getLogger(__name__)


class HotelGuestSearchConfig(COMBINED_HYBRID_SEARCH_MMR):
    """Optimized search for guest information and preferences"""

    limit: int = 10
    include_summaries: bool = True
    include_communities: bool = True
    valid_entity_types: List[str] = ["Guest"]
    valid_relationship_types: List[str] = ["BOOKED_BY", "STAYED_IN", "REQUESTED_SERVICE", "PAID_FOR"]
    community_search_config = COMMUNITY_HYBRID_SEARCH_RRF.model_copy()
    community_search_config.limit = 5


class HotelBookingJourneyConfig(EDGE_HYBRID_SEARCH_EPISODE_MENTIONS):
    """Search for complete booking journeys and guest experiences"""

    limit: int = 20
    valid_relationship_types: List[str] = [
        "BOOKED_BY",
        "STAYED_IN",
        "REQUESTED_SERVICE",
        "PAID_FOR",
        "CHECKED_IN",
        "CHECKED_OUT",
    ]
    include_summaries: bool = True
    include_communities: bool = True
    community_search_config = COMMUNITY_HYBRID_SEARCH_RRF.model_copy()
    community_search_config.limit = 10


class HotelRoomSearchConfig(NODE_HYBRID_SEARCH_RRF):
    """Find available rooms with guest preferences"""

    limit: int = 15
    include_summaries: bool = True
    valid_entity_types: List[str] = ["Room"]
    valid_relationship_types: List[str] = ["HAS_AMENITY", "LOCATED_ON_FLOOR", "IN_HOTEL_AREA"]
    include_communities: bool = True
    community_search_config = COMMUNITY_HYBRID_SEARCH_RRF.model_copy()
    community_search_config.limit = 8


class HotelStaffExpertiseConfig(NODE_HYBRID_SEARCH_RRF):
    """Find staff with specific expertise across departments"""

    limit: int = 10
    include_summaries: bool = True
    valid_entity_types: List[str] = ["Staff"]
    valid_relationship_types: List[str] = ["HAS_SKILL", "WORKED_IN_DEPARTMENT", "SUPERVISED_BY", "MEMBER_OF_TEAM"]
    include_communities: bool = True
    community_search_config = COMMUNITY_HYBRID_SEARCH_RRF.model_copy()
    community_search_config.limit = 5


class HotelServicePatternConfig(EDGE_HYBRID_SEARCH_RRF):
    """Analyze service usage patterns and guest preferences"""

    limit: int = 25
    valid_relationship_types: List[str] = ["REQUESTED_SERVICE", "PROVIDED_BY", "RELATED_TO_BOOKING"]
    include_summaries: bool = True
    include_communities: bool = True
    community_search_config = COMMUNITY_HYBRID_SEARCH_RRF.model_copy()
    community_search_config.limit = 10


class HotelRelationshipAnalysisConfig(EDGE_HYBRID_SEARCH_NODE_DISTANCE):
    """Analyze relationship strength and connection patterns"""

    limit: int = 30
    include_summaries: bool = True
    include_communities: bool = True
    valid_relationship_types: List[str] = [
        "BOOKED_BY",
        "STAYED_IN",
        "REQUESTED_SERVICE",
        "PAID_FOR",
        "WORKED_WITH",
        "SUPERVISED_BY",
        "MEMBER_OF_TEAM",
    ]
    community_search_config = COMMUNITY_HYBRID_SEARCH_RRF.model_copy()
    community_search_config.limit = 15


class HotelKeywordSearchConfig(BM25_KEYWORD_SEARCH):
    """Keyword-based search for exact matches"""

    limit: int = 20
    include_summaries: bool = True
    include_communities: bool = False


class HotelTemporalSearchConfig(EDGE_HYBRID_SEARCH_EPISODE_MENTIONS):
    """Temporal search with time-based relationship analysis"""

    limit: int = 50
    include_summaries: bool = True
    include_communities: bool = True
    valid_relationship_types: List[str] = [
        "BOOKED_BY",
        "STAYED_IN",
        "REQUESTED_SERVICE",
        "PAID_FOR",
        "CHECKED_IN",
        "CHECKED_OUT",
        "CANCELLED_BOOKING",
    ]
    community_search_config = COMMUNITY_HYBRID_SEARCH_RRF.model_copy()
    community_search_config.limit = 20


class HotelCommunitySearchConfig(COMMUNITY_HYBRID_SEARCH_RRF):
    """Community-based search for related entities and patterns"""

    limit: int = 25
    include_summaries: bool = True
    include_communities: bool = True
    valid_entity_types: List[str] = ["Guest", "Room", "Staff", "Service"]
    valid_relationship_types: List[str] = [
        "BOOKED_BY",
        "STAYED_IN",
        "REQUESTED_SERVICE",
        "PAID_FOR",
        "HAS_SKILL",
        "WORKED_WITH",
        "SUPERVISED_BY",
    ]


class HotelCrossEncoderSearchConfig(EDGE_HYBRID_SEARCH_CROSS_ENCODER):
    """Cross-encoder search for high-precision relationship matching"""

    limit: int = 15
    include_summaries: bool = True
    include_communities: bool = True
    valid_relationship_types: List[str] = ["BOOKED_BY", "STAYED_IN", "REQUESTED_SERVICE", "PAID_FOR"]
    community_search_config = COMMUNITY_HYBRID_SEARCH_RRF.model_copy()
    community_search_config.limit = 8


class HotelMMRSearchConfig(COMBINED_HYBRID_SEARCH_MMR):
    """MMR (Maximal Marginal Relevance) search for diverse results"""

    limit: int = 20
    include_summaries: bool = True
    include_communities: bool = True
    valid_entity_types: List[str] = ["Guest", "Room", "Staff", "Service"]
    valid_relationship_types: List[str] = ["BOOKED_BY", "STAYED_IN", "REQUESTED_SERVICE", "PAID_FOR"]
    community_search_config = COMMUNITY_HYBRID_SEARCH_RRF.model_copy()
    community_search_config.limit = 10


class HotelRRFSearchConfig(COMBINED_HYBRID_SEARCH_RRF):
    """RRF (Reciprocal Rank Fusion) search for balanced results"""

    limit: int = 25
    include_summaries: bool = True
    include_communities: bool = True
    valid_entity_types: List[str] = ["Guest", "Room", "Staff", "Service"]
    valid_relationship_types: List[str] = ["BOOKED_BY", "STAYED_IN", "REQUESTED_SERVICE", "PAID_FOR"]
    community_search_config = COMMUNITY_HYBRID_SEARCH_RRF.model_copy()
    community_search_config.limit = 12


# Search recipe factory for easy configuration
class HotelSearchRecipeFactory:
    """Factory for creating hotel-specific search configurations"""

    @staticmethod
    def create_guest_search(limit: int = 10) -> HotelGuestSearchConfig:
        """Create guest search configuration"""
        config = HotelGuestSearchConfig.model_copy()
        config.limit = limit
        return config

    @staticmethod
    def create_booking_journey_search(limit: int = 20) -> HotelBookingJourneyConfig:
        """Create booking journey search configuration"""
        config = HotelBookingJourneyConfig.model_copy()
        config.limit = limit
        return config

    @staticmethod
    def create_room_search(limit: int = 15) -> HotelRoomSearchConfig:
        """Create room search configuration"""
        config = HotelRoomSearchConfig.model_copy()
        config.limit = limit
        return config

    @staticmethod
    def create_staff_search(limit: int = 10) -> HotelStaffExpertiseConfig:
        """Create staff expertise search configuration"""
        config = HotelStaffExpertiseConfig.model_copy()
        config.limit = limit
        return config

    @staticmethod
    def create_service_pattern_search(limit: int = 25) -> HotelServicePatternConfig:
        """Create service pattern search configuration"""
        config = HotelServicePatternConfig.model_copy()
        config.limit = limit
        return config

    @staticmethod
    def create_relationship_analysis(limit: int = 30) -> HotelRelationshipAnalysisConfig:
        """Create relationship analysis configuration"""
        config = HotelRelationshipAnalysisConfig.model_copy()
        config.limit = limit
        return config

    @staticmethod
    def create_temporal_search(limit: int = 50) -> HotelTemporalSearchConfig:
        """Create temporal search configuration"""
        config = HotelTemporalSearchConfig.model_copy()
        config.limit = limit
        return config

    @staticmethod
    def create_keyword_search(limit: int = 20) -> HotelKeywordSearchConfig:
        """Create keyword search configuration"""
        config = HotelKeywordSearchConfig.model_copy()
        config.limit = limit
        return config

    @staticmethod
    def create_community_search(limit: int = 25) -> HotelCommunitySearchConfig:
        """Create community search configuration"""
        config = HotelCommunitySearchConfig.model_copy()
        config.limit = limit
        return config

    @staticmethod
    def create_cross_encoder_search(limit: int = 15) -> HotelCrossEncoderSearchConfig:
        """Create cross-encoder search configuration"""
        config = HotelCrossEncoderSearchConfig.model_copy()
        config.limit = limit
        return config

    @staticmethod
    def create_mmr_search(limit: int = 20) -> HotelMMRSearchConfig:
        """Create MMR search configuration"""
        config = HotelMMRSearchConfig.model_copy()
        config.limit = limit
        return config

    @staticmethod
    def create_rrf_search(limit: int = 25) -> HotelRRFSearchConfig:
        """Create RRF search configuration"""
        config = HotelRRFSearchConfig.model_copy()
        config.limit = limit
        return config


# Utility functions for search configuration
def apply_filters_to_config(config, filters: Dict[str, Any]) -> Any:
    """Apply filters to search configuration"""
    if not filters:
        return config

    # Filter by entity types
    if "entity_types" in filters:
        config.valid_entity_types = filters["entity_types"]

    # Filter by relationship types
    if "relationship_types" in filters:
        config.valid_relationship_types = filters["relationship_types"]

    # Filter by date range
    if "start_date" in filters or "end_date" in filters:
        config.date_range = {"start": filters.get("start_date"), "end": filters.get("end_date")}

    # Filter by confidence threshold
    if "min_confidence" in filters:
        config.min_confidence = filters["min_confidence"]

    return config


def get_search_config_by_type(search_type: str, limit: int = 10) -> Any:
    """Get search configuration by type"""
    search_configs = {
        "guest": HotelSearchRecipeFactory.create_guest_search(limit),
        "booking": HotelSearchRecipeFactory.create_booking_journey_search(limit),
        "room": HotelSearchRecipeFactory.create_room_search(limit),
        "staff": HotelSearchRecipeFactory.create_staff_search(limit),
        "service": HotelSearchRecipeFactory.create_service_pattern_search(limit),
        "relationship": HotelSearchRecipeFactory.create_relationship_analysis(limit),
        "temporal": HotelSearchRecipeFactory.create_temporal_search(limit),
        "keyword": HotelSearchRecipeFactory.create_keyword_search(limit),
        "community": HotelSearchRecipeFactory.create_community_search(limit),
        "cross_encoder": HotelSearchRecipeFactory.create_cross_encoder_search(limit),
        "mmr": HotelSearchRecipeFactory.create_mmr_search(limit),
        "rrf": HotelSearchRecipeFactory.create_rrf_search(limit),
        "hybrid": HotelSearchRecipeFactory.create_rrf_search(limit),  # Default to RRF
    }

    return search_configs.get(search_type, search_configs["hybrid"])


# Export all search configurations
__all__ = [
    "HotelGuestSearchConfig",
    "HotelBookingJourneyConfig",
    "HotelRoomSearchConfig",
    "HotelStaffExpertiseConfig",
    "HotelServicePatternConfig",
    "HotelRelationshipAnalysisConfig",
    "HotelKeywordSearchConfig",
    "HotelTemporalSearchConfig",
    "HotelCommunitySearchConfig",
    "HotelCrossEncoderSearchConfig",
    "HotelMMRSearchConfig",
    "HotelRRFSearchConfig",
    "HotelSearchRecipeFactory",
    "apply_filters_to_config",
    "get_search_config_by_type",
]
