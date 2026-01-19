"""
Virtual Customer Interaction System for Hotel AI
Comprehensive guest behavior simulation and booking pattern generation
"""

import asyncio
import random
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple, Callable
from dataclasses import dataclass, field
from enum import Enum
import logging
from collections import defaultdict, deque

from .virtual_data_architecture import (
    VirtualGuest, GuestProfileType, VirtualizationConfig, 
    GuestBehaviorEngine, VirtualClock
)

logger = logging.getLogger(__name__)

class BookingChannel(Enum):
    """Booking channels"""
    WEBSITE = "website"
    MOBILE_APP = "mobile_app"
    PHONE = "phone"
    TRAVEL_AGENT = "travel_agent"
    OTA = "online_travel_agent"
    DIRECT_WALKIN = "direct_walkin"

class GuestInteractionType(Enum):
    """Types of guest interactions"""
    BOOKING_INQUIRY = "booking_inquiry"
    RESERVATION_CONFIRMATION = "reservation_confirmation"
    CHECKIN = "checkin"
    SERVICE_REQUEST = "service_request"
    COMPLAINT = "complaint"
    COMPLIMENT = "compliment"
    ROOM_SERVICE = "room_service"
    CONCIERGE_REQUEST = "concierge_request"
    CHECKOUT = "checkout"

class ServiceRequestPriority(Enum):
    """Service request priorities"""
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    URGENT = 4

@dataclass
class BookingEvent:
    """Booking event in the virtual system"""
    id: str
    guest_id: str
    event_type: str
    timestamp: datetime = field(default_factory=datetime.now)
    channel: BookingChannel = BookingChannel.WEBSITE
    data: Dict[str, Any] = field(default_factory=dict)
    duration: Optional[timedelta] = None
    satisfaction_impact: float = 0.0

@dataclass
class ServiceRequest:
    """Service request from a virtual guest"""
    id: str
    guest_id: str
    request_type: str
    priority: ServiceRequestPriority
    description: str
    created_at: datetime = field(default_factory=datetime.now)
    assigned_to: Optional[str] = None
    completed_at: Optional[datetime] = None
    resolution_time: Optional[timedelta] = None
    guest_satisfaction: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class BookingJourney:
    """Complete booking journey for a guest"""
    guest_id: str
    journey_id: str
    events: List[BookingEvent] = field(default_factory=list)
    start_time: datetime = field(default_factory=datetime.now)
    end_time: Optional[datetime] = None
    total_value: float = 0.0
    satisfaction_score: float = 0.0
    booking_channel: BookingChannel = BookingChannel.WEBSITE
    
    def add_event(self, event: BookingEvent):
        """Add an event to the journey"""
        self.events.append(event)
        self.satisfaction_score += event.satisfaction_impact

class GuestInteractionSimulator:
    """Simulates guest interactions with the hotel system"""
    
    def __init__(self, config: VirtualizationConfig):
        self.config = config
        self.guest_behavior_engine = GuestBehaviorEngine(config)
        self.active_guests: Dict[str, VirtualGuest] = {}
        self.booking_journeys: Dict[str, BookingJourney] = {}
        self.service_requests: Dict[str, ServiceRequest] = {}
        self.interaction_history: deque = deque(maxlen=10000)
        
        # Interaction patterns
        self.interaction_patterns = {
            GuestInteractionType.BOOKING_INQUIRY: self._simulate_booking_inquiry,
            GuestInteractionType.SERVICE_REQUEST: self._simulate_service_request,
            GuestInteractionType.COMPLAINT: self._simulate_complaint,
            GuestInteractionType.COMPLIMENT: self._simulate_compliment,
            GuestInteractionType.ROOM_SERVICE: self._simulate_room_service,
            GuestInteractionType.CONCIERGE_REQUEST: self._simulate_concierge_request
        }
        
        # Performance metrics
        self.interaction_metrics = defaultdict(list)
        self.booking_conversion_rates = defaultdict(list)
        self.service_satisfaction_scores = []
    
    async def register_guest(self, guest: VirtualGuest):
        """Register a virtual guest in the system"""
        self.active_guests[guest.id] = guest
        
        # Create booking journey
        journey = BookingJourney(
            guest_id=guest.id,
            journey_id=f"journey_{guest.id}_{int(time.time())}",
            booking_channel=random.choice(list(BookingChannel))
        )
        self.booking_journeys[guest.id] = journey
        
        logger.info(f"Registered guest {guest.name} ({guest.profile_type.value})")
    
    async def simulate_booking_journey(self, guest_id: str, 
                                     time_window: timedelta = timedelta(days=30)) -> BookingJourney:
        """Simulate complete booking journey for a guest"""
        if guest_id not in self.active_guests:
            raise ValueError(f"Guest {guest_id} not registered")
        
        guest = self.active_guests[guest_id]
        journey = self.booking_journeys[guest_id]
        
        # Generate booking behavior
        context = {
            "time_window": time_window,
            "booking_channel": journey.booking_channel,
            "hotel_occupancy": random.uniform(0.3, 0.9)
        }
        
        behavior = await self.guest_behavior_engine.generate_behavior(guest, context)
        
        # Simulate booking phases
        journey_events = await self._simulate_booking_phases(guest, behavior, context)
        
        for event in journey_events:
            journey.add_event(event)
            self.interaction_history.append(event)
        
        journey.end_time = datetime.now()
        journey.total_value = behavior.get("estimated_value", random.uniform(200, 2000))
        
        # Calculate final satisfaction
        journey.satisfaction_score = max(0.0, min(1.0, journey.satisfaction_score / len(journey_events)))
        
        # Update guest satisfaction
        guest.satisfaction_level = journey.satisfaction_score
        
        logger.info(f"Completed booking journey for guest {guest_id} with satisfaction {journey.satisfaction_score:.2f}")
        return journey
    
    async def simulate_stay_interactions(self, guest_id: str, 
                                      stay_duration: timedelta = timedelta(days=3)) -> List[ServiceRequest]:
        """Simulate guest interactions during their stay"""
        if guest_id not in self.active_guests:
            raise ValueError(f"Guest {guest_id} not registered")
        
        guest = self.active_guests[guest_id]
        interactions = []
        
        # Generate interaction patterns based on guest profile
        context = {
            "stay_duration": stay_duration,
            "current_hour": datetime.now().hour,
            "day_of_stay": 1
        }
        
        behavior = await self.guest_behavior_engine.generate_behavior(guest, context)
        
        # Simulate daily interactions
        for day in range(1, stay_duration.days + 1):
            context["day_of_stay"] = day
            
            # Morning interactions
            interactions.extend(await self._generate_daily_interactions(
                guest, "morning", day, behavior, context
            ))
            
            # Afternoon interactions
            interactions.extend(await self._generate_daily_interactions(
                guest, "afternoon", day, behavior, context
            ))
            
            # Evening interactions
            interactions.extend(await self._generate_daily_interactions(
                guest, "evening", day, behavior, context
            ))
        
        # Update guest metrics
        for interaction in interactions:
            self.service_requests[interaction.id] = interaction
            self.service_satisfaction_scores.append(interaction.guest_satisfaction or 0.0)
        
        logger.info(f"Generated {len(interactions)} interactions for guest {guest_id} during {stay_duration.days}-day stay")
        return interactions
    
    async def process_service_request(self, request_id: str, resolution_data: Dict[str, Any]):
        """Process and resolve a service request"""
        if request_id not in self.service_requests:
            logger.error(f"Service request {request_id} not found")
            return
        
        request = self.service_requests[request_id]
        request.completed_at = datetime.now()
        request.resolution_time = request.completed_at - request.created_at
        
        # Calculate guest satisfaction based on resolution
        resolution_quality = resolution_data.get("quality", 0.8)
        response_time = request.resolution_time.total_seconds() / 3600.0  # hours
        
        # Satisfaction calculation
        base_satisfaction = resolution_quality * 0.6
        time_satisfaction = max(0.0, 1.0 - (response_time / 2.0)) * 0.4  # Penalize long wait times
        request.guest_satisfaction = base_satisfaction + time_satisfaction
        
        # Update guest overall satisfaction
        guest = self.active_guests.get(request.guest_id)
        if guest:
            guest.satisfaction_level = (
                guest.satisfaction_level * 0.8 + request.guest_satisfaction * 0.2
            )
        
        # Record metrics
        self.interaction_metrics["service_request_resolution"].append({
            "request_id": request_id,
            "resolution_time_hours": response_time,
            "guest_satisfaction": request.guest_satisfaction,
            "request_type": request.request_type,
            "priority": request.priority.name
        })
        
        logger.info(f"Resolved service request {request_id} with satisfaction {request.guest_satisfaction:.2f}")
    
    async def get_interaction_analytics(self) -> Dict[str, Any]:
        """Get comprehensive interaction analytics"""
        analytics = {
            "total_guests": len(self.active_guests),
            "total_interactions": len(self.interaction_history),
            "service_requests": len(self.service_requests),
            "booking_journeys": len(self.booking_journeys),
            "average_satisfaction": 0.0,
            "service_request_metrics": {},
            "booking_conversion_metrics": {},
            "popular_interaction_types": {},
            "peak_interaction_times": {}
        }
        
        # Calculate average satisfaction
        if self.service_satisfaction_scores:
            analytics["average_satisfaction"] = sum(self.service_satisfaction_scores) / len(self.service_satisfaction_scores)
        
        # Service request metrics
        if self.interaction_metrics["service_request_resolution"]:
            resolutions = self.interaction_metrics["service_request_resolution"]
            analytics["service_request_metrics"] = {
                "total_resolved": len(resolutions),
                "average_resolution_time": sum(r["resolution_time_hours"] for r in resolutions) / len(resolutions),
                "average_satisfaction": sum(r["guest_satisfaction"] for r in resolutions) / len(resolutions),
                "resolution_by_priority": self._analyze_by_priority(resolutions)
            }
        
        # Booking conversion metrics
        if self.booking_conversion_rates:
            analytics["booking_conversion_metrics"] = self._analyze_booking_conversions()
        
        # Popular interaction types
        interaction_counts = defaultdict(int)
        for interaction in self.interaction_history:
            interaction_counts[interaction.event_type] += 1
        
        analytics["popular_interaction_types"] = dict(
            sorted(interaction_counts.items(), key=lambda x: x[1], reverse=True)[:10]
        )
        
        # Peak interaction times
        analytics["peak_interaction_times"] = self._analyze_peak_times()
        
        return analytics
    
    async def _simulate_booking_phases(self, guest: VirtualGuest, behavior: Dict[str, Any], 
                                     context: Dict[str, Any]) -> List[BookingEvent]:
        """Simulate the different phases of booking"""
        events = []
        
        # Phase 1: Initial inquiry/discovery
        inquiry_event = await self._generate_booking_inquiry(guest, behavior, context)
        events.append(inquiry_event)
        
        # Phase 2: Room selection and comparison
        if random.random() < behavior.get("booking_probability", 0.7):
            selection_event = await self._generate_room_selection(guest, behavior, context)
            events.append(selection_event)
            
            # Phase 3: Booking confirmation
            confirmation_event = await self._generate_booking_confirmation(guest, behavior, context)
            events.append(confirmation_event)
            
            # Phase 4: Pre-arrival communication
            if random.random() < 0.8:
                prearrival_event = await self._generate_prearrival_communication(guest, behavior, context)
                events.append(prearrival_event)
        
        return events
    
    async def _generate_booking_inquiry(self, guest: VirtualGuest, behavior: Dict[str, Any], 
                                      context: Dict[str, Any]) -> BookingEvent:
        """Generate booking inquiry event"""
        channel = behavior.get("preferred_channel", BookingChannel.WEBSITE)
        
        event = BookingEvent(
            id=f"inquiry_{guest.id}_{int(time.time())}",
            guest_id=guest.id,
            event_type=GuestInteractionType.BOOKING_INQUIRY.value,
            channel=channel,
            data={
                "dates": self._generate_booking_dates(guest),
                "room_preferences": behavior.get("room_preferences", []),
                "guest_count": random.randint(1, 4),
                "special_requests": behavior.get("special_requests", [])
            },
            satisfaction_impact=random.uniform(-0.1, 0.1)  # Small random impact
        )
        
        return event
    
    async def _generate_room_selection(self, guest: VirtualGuest, behavior: Dict[str, Any], 
                                     context: Dict[str, Any]) -> BookingEvent:
        """Generate room selection event"""
        event = BookingEvent(
            id=f"selection_{guest.id}_{int(time.time())}",
            guest_id=guest.id,
            event_type="room_selection",
            data={
                "selected_room": random.choice(["standard", "deluxe", "suite", "presidential"]),
                "view_preference": behavior.get("view_preference", random.choice(["city", "garden", "ocean"])),
                "price_sensitivity": behavior.get("price_sensitivity", "medium"),
                "upgrade_offered": random.random() < 0.3,
                "upgrade_accepted": random.random() < 0.5
            },
            satisfaction_impact=random.uniform(0.0, 0.2)
        )
        
        return event
    
    async def _generate_booking_confirmation(self, guest: VirtualGuest, behavior: Dict[str, Any], 
                                          context: Dict[str, Any]) -> BookingEvent:
        """Generate booking confirmation event"""
        event = BookingEvent(
            id=f"confirmation_{guest.id}_{int(time.time())}",
            guest_id=guest.id,
            event_type=GuestInteractionType.RESERVATION_CONFIRMATION.value,
            data={
                "booking_reference": f"HTL{random.randint(100000, 999999)}",
                "total_amount": random.uniform(150, 1500),
                "payment_method": random.choice(["credit_card", "debit_card", "cash"]),
                "insurance_purchased": random.random() < 0.3,
                "loyalty_points_earned": random.randint(100, 1000)
            },
            satisfaction_impact=random.uniform(0.1, 0.3)
        )
        
        return event
    
    async def _generate_prearrival_communication(self, guest: VirtualGuest, behavior: Dict[str, Any], 
                                               context: Dict[str, Any]) -> BookingEvent:
        """Generate pre-arrival communication event"""
        event = BookingEvent(
            id=f"prearrival_{guest.id}_{int(time.time())}",
            guest_id=guest.id,
            event_type="prearrival_communication",
            data={
                "communication_type": random.choice(["email", "sms", "app_notification"]),
                "days_before_arrival": random.randint(1, 7),
                "content_type": random.choice(["check_in_info", "upgrade_offer", "special_arrangements"]),
                "guest_responded": random.random() < 0.6
            },
            satisfaction_impact=random.uniform(0.0, 0.1)
        )
        
        return event
    
    async def _generate_daily_interactions(self, guest: VirtualGuest, time_of_day: str, 
                                         day: int, behavior: Dict[str, Any], 
                                         context: Dict[str, Any]) -> List[ServiceRequest]:
        """Generate interactions for a specific time of day"""
        interactions = []
        
        # Determine interaction probability based on profile and time
        interaction_probability = behavior.get("request_frequency", 0.3)
        
        if time_of_day == "morning":
            interaction_probability *= 1.2  # Higher activity in morning
            possible_requests = ["wake_up_call", "breakfast_order", "housekeeping_request"]
        elif time_of_day == "afternoon":
            interaction_probability *= 0.8  # Lower activity in afternoon
            possible_requests = ["concierge_request", "maintenance_request", "room_service"]
        else:  # evening
            interaction_probability *= 1.0
            possible_requests = ["dinner_reservation", "room_service", "turndown_service"]
        
        # Generate interactions based on probability
        if random.random() < interaction_probability:
            request_type = random.choice(possible_requests)
            
            service_request = ServiceRequest(
                id=f"request_{guest.id}_{day}_{time_of_day}_{int(time.time())}",
                guest_id=guest.id,
                request_type=request_type,
                priority=self._determine_request_priority(request_type, guest),
                description=self._generate_request_description(request_type, guest),
                metadata={
                    "time_of_day": time_of_day,
                    "day_of_stay": day,
                    "guest_profile": guest.profile_type.value
                }
            )
            
            interactions.append(service_request)
        
        return interactions
    
    async def _simulate_service_request(self, guest: VirtualGuest, context: Dict[str, Any]) -> ServiceRequest:
        """Simulate a service request from a guest"""
        request_types = [
            "housekeeping", "maintenance", "room_service", "concierge", 
            "transportation", "spa_booking", "dining_reservation"
        ]
        
        request = ServiceRequest(
            id=f"service_{guest.id}_{int(time.time())}",
            guest_id=guest.id,
            request_type=random.choice(request_types),
            priority=self._determine_request_priority(random.choice(request_types), guest),
            description=self._generate_request_description(random.choice(request_types), guest)
        )
        
        return request
    
    async def _simulate_complaint(self, guest: VirtualGuest, context: Dict[str, Any]) -> ServiceRequest:
        """Simulate a guest complaint"""
        complaint_types = [
            "noise_complaint", "room_cleanliness", "service_quality", 
            "amenity_issue", "billing_issue"
        ]
        
        complaint = ServiceRequest(
            id=f"complaint_{guest.id}_{int(time.time())}",
            guest_id=guest.id,
            request_type=random.choice(complaint_types),
            priority=ServiceRequestPriority.HIGH,
            description=self._generate_complaint_description(random.choice(complaint_types), guest)
        )
        
        return complaint
    
    async def _simulate_compliment(self, guest: VirtualGuest, context: Dict[str, Any]) -> ServiceRequest:
        """Simulate a guest compliment"""
        compliment_types = [
            "excellent_service", "beautiful_room", "great_food", 
            "helpful_staff", "wonderful_experience"
        ]
        
        compliment = ServiceRequest(
            id=f"compliment_{guest.id}_{int(time.time())}",
            guest_id=guest.id,
            request_type=random.choice(compliment_types),
            priority=ServiceRequestPriority.LOW,
            description=self._generate_compliment_description(random.choice(compliment_types), guest)
        )
        
        return compliment
    
    async def _simulate_room_service(self, guest: VirtualGuest, context: Dict[str, Any]) -> ServiceRequest:
        """Simulate room service order"""
        menu_items = [
            "breakfast_combo", "club_sandwich", "pasta_dish", "salad", 
            "dessert", "beverages", "wine_bottle"
        ]
        
        service = ServiceRequest(
            id=f"room_service_{guest.id}_{int(time.time())}",
            guest_id=guest.id,
            request_type="room_service_order",
            priority=ServiceRequestPriority.MEDIUM,
            description=f"Room service order: {random.choice(menu_items)}"
        )
        
        return service
    
    async def _simulate_concierge_request(self, guest: VirtualGuest, context: Dict[str, Any]) -> ServiceRequest:
        """Simulate concierge service request"""
        request_types = [
            "tour_booking", "restaurant_reservation", "transportation", 
            "ticket_purchase", "local_information", "special_arrangement"
        ]
        
        request = ServiceRequest(
            id=f"concierge_{guest.id}_{int(time.time())}",
            guest_id=guest.id,
            request_type=random.choice(request_types),
            priority=ServiceRequestPriority.MEDIUM,
            description=self._generate_concierge_description(random.choice(request_types), guest)
        )
        
        return request
    
    def _determine_request_priority(self, request_type: str, guest: VirtualGuest) -> ServiceRequestPriority:
        """Determine priority of service request based on type and guest"""
        high_priority_requests = ["maintenance", "security", "medical"]
        
        if request_type in high_priority_requests:
            return ServiceRequestPriority.HIGH
        
        # Adjust based on guest satisfaction
        if guest.satisfaction_level < 0.5:
            return ServiceRequestPriority.HIGH
        elif guest.satisfaction_level < 0.7:
            return ServiceRequestPriority.MEDIUM
        else:
            return ServiceRequestPriority.LOW
    
    def _generate_request_description(self, request_type: str, guest: VirtualGuest) -> str:
        """Generate realistic request description"""
        descriptions = {
            "housekeeping": [
                "Extra towels needed", "Room cleaning request", "Toiletries refill",
                "Pillow request", "Blanket needed"
            ],
            "maintenance": [
                "Air conditioning not working", "TV remote not functioning", 
                "Leaky faucet", "Light bulb replacement", "Wi-Fi issues"
            ],
            "room_service": [
                "Breakfast order", "Late night snack", "Dinner delivery",
                "Beverage service", "Special dietary request"
            ],
            "concierge": [
                "Restaurant recommendation", "City tour booking", 
                "Airport shuttle", "Ticket assistance", "Local directions"
            ]
        }
        
        return random.choice(descriptions.get(request_type, ["General service request"]))
    
    def _generate_complaint_description(self, complaint_type: str, guest: VirtualGuest) -> str:
        """Generate realistic complaint description"""
        descriptions = {
            "noise_complaint": [
                "Too much noise from adjacent room", "Loud hallway traffic",
                "Construction noise", "Elevator noise"
            ],
            "room_cleanliness": [
                "Room not properly cleaned", "Bathroom issues", 
                "Stained linens", "Dust accumulation"
            ],
            "service_quality": [
                "Slow service response", "Unhelpful staff", 
                "Incorrect order", "Poor communication"
            ]
        }
        
        return random.choice(descriptions.get(complaint_type, ["Service complaint"]))
    
    def _generate_compliment_description(self, compliment_type: str, guest: VirtualGuest) -> str:
        """Generate realistic compliment description"""
        descriptions = {
            "excellent_service": [
                "Staff went above and beyond", "Exceptional service quality",
                "Very professional and helpful"
            ],
            "beautiful_room": [
                "Room is beautiful and comfortable", "Love the room design",
                "Great view and amenities"
            ],
            "great_food": [
                "Excellent dining experience", "Food quality outstanding",
                "Best hotel food I've had"
            ]
        }
        
        return random.choice(descriptions.get(compliment_type, ["Positive feedback"]))
    
    def _generate_concierge_description(self, request_type: str, guest: VirtualGuest) -> str:
        """Generate concierge request description"""
        descriptions = {
            "tour_booking": "Would like to book city tour",
            "restaurant_reservation": "Need restaurant reservation for 2 people",
            "transportation": "Airport transfer needed",
            "ticket_purchase": "Concert/museum tickets requested",
            "local_information": "Local attractions and directions"
        }
        
        return descriptions.get(request_type, "Concierge service requested")
    
    def _generate_booking_dates(self, guest: VirtualGuest) -> Dict[str, datetime]:
        """Generate booking dates based on guest profile"""
        check_in = datetime.now() + timedelta(days=random.randint(1, 30))
        
        if guest.profile_type == GuestProfileType.BUSINESS_TRAVELLER:
            stay_duration = random.randint(1, 3)
        elif guest.profile_type == GuestProfileType.LONG_TERM_STAY:
            stay_duration = random.randint(7, 30)
        else:
            stay_duration = random.randint(2, 7)
        
        check_out = check_in + timedelta(days=stay_duration)
        
        return {
            "check_in": check_in,
            "check_out": check_out,
            "nights": stay_duration
        }
    
    def _analyze_by_priority(self, resolutions: List[Dict[str, Any]]) -> Dict[str, Dict[str, float]]:
        """Analyze resolution metrics by priority"""
        by_priority = defaultdict(list)
        
        for resolution in resolutions:
            by_priority[resolution["priority"]].append(resolution)
        
        analysis = {}
        for priority, items in by_priority.items():
            if items:
                analysis[priority] = {
                    "count": len(items),
                    "avg_resolution_time": sum(item["resolution_time_hours"] for item in items) / len(items),
                    "avg_satisfaction": sum(item["guest_satisfaction"] for item in items) / len(items)
                }
        
        return analysis
    
    def _analyze_booking_conversions(self) -> Dict[str, float]:
        """Analyze booking conversion rates"""
        # This would track conversion rates through the booking funnel
        # For now, return mock data
        return {
            "inquiry_to_selection": 0.75,
            "selection_to_booking": 0.85,
            "overall_conversion": 0.64,
            "by_channel": {
                "website": 0.70,
                "mobile_app": 0.65,
                "phone": 0.80,
                "travel_agent": 0.90
            }
        }
    
    def _analyze_peak_times(self) -> Dict[str, Any]:
        """Analyze peak interaction times"""
        # Simplified peak time analysis
        return {
            "peak_hours": [8, 9, 12, 13, 18, 19, 20],  # Peak interaction hours
            "peak_days": ["Friday", "Saturday", "Sunday"],
            "lowest_hours": [2, 3, 4, 5],  # Lowest interaction hours
            "seasonal_trends": {
                "high_season": "June-August, December",
                "low_season": "January-February, November"
            }
        }

if __name__ == "__main__":
    # Example usage
    async def test_guest_interactions():
        config = VirtualizationConfig()
        simulator = GuestInteractionSimulator(config)
        
        # Create a virtual guest
        guest = VirtualGuest(
            id="guest_001",
            name="John Smith",
            profile_type=GuestProfileType.BUSINESS_TRAVELLER,
            satisfaction_level=0.8,
            loyalty_level="gold",
            spending_level=1.2,
            communication_preference="digital"
        )
        
        await simulator.register_guest(guest)
        
        # Simulate booking journey
        journey = await simulator.simulate_booking_journey(guest.id)
        print(f"Booking journey completed with {len(journey.events)} events")
        
        # Simulate stay interactions
        interactions = await simulator.simulate_stay_interactions(guest.id, timedelta(days=3))
        print(f"Generated {len(interactions)} stay interactions")
        
        # Get analytics
        analytics = await simulator.get_interaction_analytics()
        print("Interaction Analytics:")
        for key, value in analytics.items():
            print(f"  {key}: {value}")
    
    asyncio.run(test_guest_interactions())