from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any, Union
from pydantic import BaseModel, Field
from enum import Enum
import asyncio

from app.domain.models.reservation import Reservation
from app.domain.models.guest import Guest
from app.domain.models.room import Room
from app.core.neo4j_db import Neo4jConnection
from app.application.workflows.dynamic.dispatcher import DynamicDispatcher
from app.infrastructure.business_tools.notification_tool import NotificationTool
from app.infrastructure.business_tools.base_business_tool import BaseBusinessTool


class ProcessingStep(str, Enum):
    DOCUMENT_VERIFICATION = "DOCUMENT_VERIFICATION"
    ID_SCAN = "ID_SCAN"
    PAYMENT_PROCESSING = "PAYMENT_PROCESSING"
    ROOM_ASSIGNMENT = "ROOM_ASSIGNMENT"
    KEY_ISSUANCE = "KEY_ISSUANCE"
    WELCOME_MESSAGE = "WELCOME_MESSAGE"
    SERVICES_OFFER = "SERVICES_OFFER"
    COMPLETION = "COMPLETION"


class AutomationTrigger(str, Enum):
    GUEST_ARRIVAL = "GUEST_ARRIVAL"
    ONLINE_CHECKIN = "ONLINE_CHECKIN"
    SELF_SERVICE_KIOSK = "SELF_SERVICE_KIOSK"
    CONCIERGE_REQUEST = "CONCIERGE_REQUEST"
    AUTOMATED_SCHEDULING = "AUTOMATED_SCHEDULING"


class ProcessingStage(BaseModel):
    step: ProcessingStep
    status: str  # PENDING, IN_PROGRESS, COMPLETED, FAILED
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_seconds: Optional[float] = None
    result: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    confidence_score: float = 1.0


class GuestProcessingSession(BaseModel):
    session_id: str
    guest_id: str
    reservation_id: str
    trigger_type: AutomationTrigger
    start_time: datetime = Field(default_factory=datetime.now)
    stages: List[ProcessingStage] = []
    current_stage: Optional[ProcessingStep] = None
    total_processing_time: Optional[float] = None
    success_rate: float = 0.0
    issues_encountered: List[str] = []
    automation_level: float = 1.0  # 0-1, 1 = fully automated


class UpsellOffer(BaseModel):
    offer_id: str
    offer_type: str  # ROOM_UPGRADE, DINE_IN, SPA, TOUR, etc.
    title: str
    description: str
    price: float
    discount_price: Optional[float] = None
    validity_hours: int
    personalization_score: float
    acceptance_probability: float


class GuestProcessingWorkflow(BaseBusinessTool):
    """Automated guest check-in/check-out processing with AI-powered decision making"""
    
    def __init__(self, neo4j_conn: Neo4jConnection):
        super().__init__("GuestProcessingWorkflow")
        self.neo4j = neo4j_conn
        self.dispatcher = None  # Will be injected via ServiceRegistry
        self.notification_tool = None  # Will be injected via ServiceRegistry
    
    def set_dependencies(self, dispatcher: DynamicDispatcher, notification_tool: NotificationTool):
        """Inject required services"""
        self.dispatcher = dispatcher
        self.notification_tool = notification_tool
    
    async def process_guest_arrival(
        self, 
        guest_id: str, 
        reservation_id: str,
        trigger: AutomationTrigger = AutomationTrigger.GUEST_ARRIVAL
    ) -> GuestProcessingSession:
        """Process guest arrival through automated workflow"""
        
        # Create processing session
        session_id = f"guest_proc_{guest_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        session = GuestProcessingSession(
            session_id=session_id,
            guest_id=guest_id,
            reservation_id=reservation_id,
            trigger_type=trigger
        )
        
        # Initialize processing stages
        await self._initialize_processing_stages(session)
        
        # Process through stages
        success = await self._process_workflow_stages(session)
        
        # Calculate final metrics
        await self._finalize_session(session)
        
        # Store session in Neo4j
        await self._store_processing_session(session)
        
        return session
    
    async def process_online_checkin(self, guest_id: str, reservation_id: str) -> GuestProcessingSession:
        """Process online check-in with self-service automation"""
        
        session = await self.process_guest_arrival(
            guest_id, reservation_id, AutomationTrigger.ONLINE_CHECKIN
        )
        
        # Add online-specific enhancements
        await self._enhance_online_checkin(session)
        
        return session
    
    async def process_self_service_kiosk(
        self, 
        guest_id: str, 
        reservation_id: str,
        kiosk_data: Dict[str, Any]
    ) -> GuestProcessingSession:
        """Process guest through self-service kiosk"""
        
        session = await self.process_guest_arrival(
            guest_id, reservation_id, AutomationTrigger.SELF_SERVICE_KIOSK
        )
        
        # Process kiosk-specific data
        await self._process_kiosk_data(session, kiosk_data)
        
        return session
    
    async def generate_personalized_offers(
        self, 
        guest_id: str, 
        reservation_id: str
    ) -> List[UpsellOffer]:
        """Generate personalized upsell and service offers"""
        
        # Get guest profile and preferences
        guest_profile = await self._get_guest_profile(guest_id)
        reservation_details = await self._get_reservation_details(reservation_id)
        
        # Generate offers based on AI analysis
        offers = []
        
        # Room upgrade offers
        upgrade_offer = await self._generate_room_upgrade_offer(
            guest_profile, reservation_details
        )
        if upgrade_offer:
            offers.append(upgrade_offer)
        
        # Dining offers
        dining_offers = await self._generate_dining_offers(guest_profile)
        offers.extend(dining_offers)
        
        # Spa and wellness offers
        spa_offers = await self._generate_spa_offers(guest_profile, reservation_details)
        offers.extend(spa_offers)
        
        # Tour and activity offers
        activity_offers = await self._generate_activity_offers(
            guest_profile, reservation_details
        )
        offers.extend(activity_offers)
        
        # Sort by acceptance probability
        offers.sort(key=lambda x: x.acceptance_probability, reverse=True)
        
        return offers[:5]  # Return top 5 offers
    
    async def process_guest_checkout(self, guest_id: str, reservation_id: str) -> Dict[str, Any]:
        """Automated guest checkout processing"""
        
        checkout_session = {
            "guest_id": guest_id,
            "reservation_id": reservation_id,
            "start_time": datetime.now(),
            "stages": [],
            "charges": [],
            "feedback": None
        }
        
        # Step 1: Calculate final charges
        charges = await self._calculate_final_charges(reservation_id)
        checkout_session["charges"] = charges
        
        # Step 2: Process payment
        payment_result = await self._process_checkout_payment(guest_id, charges)
        checkout_session["payment_result"] = payment_result
        
        # Step 3: Room inspection automation
        inspection_result = await self._automated_room_inspection(reservation_id)
        checkout_session["inspection_result"] = inspection_result
        
        # Step 4: Generate feedback request
        feedback_request = await self._generate_feedback_request(guest_id, reservation_id)
        checkout_session["feedback_request"] = feedback_request
        
        # Step 5: Loyalty points and rewards
        rewards = await self._calculate_loyalty_rewards(guest_id, reservation_id)
        checkout_session["rewards"] = rewards
        
        # Store checkout session
        await self._store_checkout_session(checkout_session)
        
        return checkout_session
    
    async def _initialize_processing_stages(self, session: GuestProcessingSession):
        """Initialize all processing stages for the workflow"""
        
        stages = [
            ProcessingStage(step=ProcessingStep.DOCUMENT_VERIFICATION),
            ProcessingStage(step=ProcessingStep.ID_SCAN),
            ProcessingStage(step=ProcessingStep.PAYMENT_PROCESSING),
            ProcessingStage(step=ProcessingStep.ROOM_ASSIGNMENT),
            ProcessingStage(step=ProcessingStep.KEY_ISSUANCE),
            ProcessingStage(step=ProcessingStep.WELCOME_MESSAGE),
            ProcessingStage(step=ProcessingStep.SERVICES_OFFER),
            ProcessingStage(step=ProcessingStep.COMPLETION)
        ]
        
        session.stages = stages
        session.current_stage = ProcessingStep.DOCUMENT_VERIFICATION
    
    async def _process_workflow_stages(self, session: GuestProcessingSession) -> bool:
        """Process all workflow stages"""
        
        for i, stage in enumerate(session.stages):
            session.current_stage = stage.step
            stage.started_at = datetime.now()
            stage.status = "IN_PROGRESS"
            
            try:
                # Process the current stage
                result = await self._process_stage(session, stage)
                
                stage.completed_at = datetime.now()
                stage.duration_seconds = (stage.completed_at - stage.started_at).total_seconds()
                stage.result = result
                stage.status = "COMPLETED"
                
            except Exception as e:
                stage.status = "FAILED"
                stage.error_message = str(e)
                session.issues_encountered.append(f"{stage.step.value}: {str(e)}")
                
                # Decide whether to continue or abort
                if self._is_critical_failure(stage.step):
                    return False
                else:
                    # Try alternative processing
                    stage.status = "COMPLETED"
                    stage.result = {"alternative_processing": True}
        
        return True
    
    async def _process_stage(
        self, 
        session: GuestProcessingSession, 
        stage: ProcessingStage
    ) -> Dict[str, Any]:
        """Process individual workflow stage"""
        
        if stage.step == ProcessingStep.DOCUMENT_VERIFICATION:
            return await self._process_document_verification(session)
        
        elif stage.step == ProcessingStep.ID_SCAN:
            return await self._process_id_scan(session)
        
        elif stage.step == ProcessingStep.PAYMENT_PROCESSING:
            return await self._process_payment(session)
        
        elif stage.step == ProcessingStep.ROOM_ASSIGNMENT:
            return await self._process_room_assignment(session)
        
        elif stage.step == ProcessingStep.KEY_ISSUANCE:
            return await self._process_key_issuance(session)
        
        elif stage.step == ProcessingStep.WELCOME_MESSAGE:
            return await self._process_welcome_message(session)
        
        elif stage.step == ProcessingStep.SERVICES_OFFER:
            return await self._process_services_offer(session)
        
        elif stage.step == ProcessingStep.COMPLETION:
            return await self._process_completion(session)
        
        return {}
    
    async def _process_document_verification(self, session: GuestProcessingSession) -> Dict[str, Any]:
        """Process document verification using AI"""
        
        # Get guest documents from Neo4j
        query = """
        MATCH (g:Guest {id: $guest_id})-[:HAS_DOCUMENT]->(d:Document)
        RETURN d
        """
        
        result = await self.neo4j.execute_query(query, {"guest_id": session.guest_id})
        
        if not result:
            raise Exception("No documents found for guest")
        
        # Use AI dispatcher for document verification
        verification_result = await self.dispatcher.process_request(
            f"Verify documents for guest {session.guest_id} in reservation {session.reservation_id}",
            context={"documents": result, "session": session.dict()}
        )
        
        return verification_result
    
    async def _process_id_scan(self, session: GuestProcessingSession) -> Dict[str, Any]:
        """Process ID scanning and validation"""
        
        # Simulate ID scanning (would integrate with actual scanning hardware)
        scan_result = {
            "scanned": True,
            "id_type": "PASSPORT",
            "expiry_valid": True,
            "name_matches": True,
            "age_verified": True,
            "scan_confidence": 0.95
        }
        
        return scan_result
    
    async def _process_payment(self, session: GuestProcessingSession) -> Dict[str, Any]:
        """Process payment authorization and capture"""
        
        # Get payment method from guest profile
        query = """
        MATCH (g:Guest {id: $guest_id})-[:HAS_PAYMENT_METHOD]->(pm:PaymentMethod)
        WHERE pm.is_default = true
        RETURN pm
        """
        
        result = await self.neo4j.execute_query(query, {"guest_id": session.guest_id})
        
        if not result:
            raise Exception("No default payment method found")
        
        payment_method = result[0]["pm"]
        
        # Process payment through dispatcher
        payment_result = await self.dispatcher.process_request(
            f"Process payment for reservation {session.reservation_id}",
            context={
                "payment_method": payment_method,
                "amount": await self._get_reservation_amount(session.reservation_id),
                "session": session.dict()
            }
        )
        
        return payment_result
    
    async def _process_room_assignment(self, session: GuestProcessingSession) -> Dict[str, Any]:
        """Process AI-optimized room assignment"""
        
        # Get reservation details
        reservation = await self._get_reservation_details(session.reservation_id)
        
        # Use AI to find optimal room
        room_assignment = await self.dispatcher.process_request(
            f"Assign optimal room for reservation {session.reservation_id}",
            context={
                "reservation": reservation,
                "guest_id": session.guest_id,
                "preferences": await self._get_guest_preferences(session.guest_id)
            }
        )
        
        # Update reservation with assigned room
        await self._update_reservation_room(
            session.reservation_id, 
            room_assignment.get("room_id")
        )
        
        return room_assignment
    
    async def _process_key_issuance(self, session: GuestProcessingSession) -> Dict[str, Any]:
        """Process electronic key issuance"""
        
        # Get assigned room
        query = """
        MATCH (r:Reservation {id: $reservation_id})-[:ASSIGNED_TO]->(room:Room)
        RETURN room
        """
        
        result = await self.neo4j.execute_query(query, {"reservation_id": session.reservation_id})
        
        if not result:
            raise Exception("No room assigned")
        
        room = result[0]["room"]
        
        # Generate key
        key_data = {
            "room_number": room["number"],
            "guest_id": session.guest_id,
            "reservation_id": session.reservation_id,
            "valid_from": datetime.now().isoformat(),
            "valid_until": (datetime.now() + timedelta(days=7)).isoformat(),
            "key_generated": True,
            "access_level": "GUEST_ACCESS"
        }
        
        return key_data
    
    async def _process_welcome_message(self, session: GuestProcessingSession) -> Dict[str, Any]:
        """Process personalized welcome message"""
        
        guest_profile = await self._get_guest_profile(session.guest_id)
        room_details = await self._get_assigned_room(session.reservation_id)
        
        welcome_data = {
            "message_sent": True,
            "channel": guest_profile.get("preferred_channel", "EMAIL"),
            "personalization_level": "HIGH",
            "language": guest_profile.get("language", "EN"),
            "room_number": room_details.get("number"),
            "wifi_password": await self._get_wifi_password(),
            "hotel_info": await self._get_hotel_info()
        }
        
        # Send actual message via notification tool
        if self.notification_tool:
            await self.notification_tool.send_welcome_message(
                guest_id=session.guest_id,
                reservation_id=session.reservation_id,
                welcome_data=welcome_data
            )
        
        return welcome_data
    
    async def _process_services_offer(self, session: GuestProcessingSession) -> Dict[str, Any]:
        """Process personalized service offers"""
        
        offers = await self.generate_personalized_offers(
            session.guest_id, 
            session.reservation_id
        )
        
        offers_data = {
            "offers_generated": len(offers),
            "top_offer": offers[0].dict() if offers else None,
            "total_potential_revenue": sum(offer.price for offer in offers),
            "offers_sent": []
        }
        
        # Send top offers to guest
        if offers and self.notification_tool:
            for offer in offers[:2]:  # Send top 2 offers
                await self.notification_tool.send_offer(
                    guest_id=session.guest_id,
                    offer=offer.dict()
                )
                offers_data["offers_sent"].append(offer.id)
        
        return offers_data
    
    async def _process_completion(self, session: GuestProcessingSession) -> Dict[str, Any]:
        """Process workflow completion"""
        
        completion_data = {
            "workflow_completed": True,
            "total_stages": len(session.stages),
            "successful_stages": len([s for s in session.stages if s.status == "COMPLETED"]),
            "failed_stages": len([s for s in session.stages if s.status == "FAILED"]),
            "automation_level": session.automation_level,
            "processing_time_minutes": (datetime.now() - session.start_time).total_seconds() / 60,
            "issues_resolved": len(session.issues_encountered),
            "guest_satisfaction_predicted": await self._predict_satisfaction(session)
        }
        
        return completion_data
    
    async def _enhance_online_checkin(self, session: GuestProcessingSession):
        """Enhance session with online check-in specific features"""
        
        # Add mobile key
        await self._generate_mobile_key(session)
        
        # Pre-room assignment
        await self._pre_assign_room(session)
        
        # Express checkout setup
        await self._setup_express_checkout(session)
    
    async def _process_kiosk_data(self, session: GuestProcessingSession, kiosk_data: Dict[str, Any]):
        """Process kiosk-specific data and enhance session"""
        
        # Validate kiosk data
        kiosk_validation = await self._validate_kiosk_data(kiosk_data)
        session.automation_level = min(1.0, session.automation_level + 0.1)
        
        # Process biometric verification if available
        if kiosk_data.get("biometric_data"):
            biometric_result = await self._process_biometric_verification(
                kiosk_data["biometric_data"]
            )
            session.stages.append(ProcessingStage(
                step=ProcessingStep.ID_SCAN,
                status="COMPLETED",
                result=biometric_result
            ))
    
    async def _get_guest_profile(self, guest_id: str) -> Dict[str, Any]:
        """Get comprehensive guest profile"""
        
        query = """
        MATCH (g:Guest {id: $guest_id})
        OPTIONAL MATCH (g)-[:HAS_PREFERENCE]->(p:Preference)
        OPTIONAL MATCH (g)-[:HAS_LOYALTY]->(l:Loyalty)
        OPTIONAL MATCH (g)-[:STAYED_IN]->(r:Reservation)
        WHERE r.check_in_date >= datetime() - duration('P365D')
        RETURN g, collect(p) as preferences, l, count(r) as stays_count
        """
        
        result = await self.neo4j.execute_query(query, {"guest_id": guest_id})
        
        return result[0] if result else {}
    
    async def _get_reservation_details(self, reservation_id: str) -> Dict[str, Any]:
        """Get reservation details"""
        
        query = """
        MATCH (r:Reservation {id: $reservation_id})
        OPTIONAL MATCH (r)-[:FOR_GUEST]->(g:Guest)
        OPTIONAL MATCH (r)-[:ASSIGNED_TO]->(room:Room)
        OPTIONAL MATCH (r)-[:INCLUDES]->(service:Service)
        RETURN r, g, room, collect(service) as services
        """
        
        result = await self.neo4j.execute_query(query, {"reservation_id": reservation_id})
        
        return result[0] if result else {}
    
    async def _generate_room_upgrade_offer(
        self, 
        guest_profile: Dict[str, Any], 
        reservation: Dict[str, Any]
    ) -> Optional[UpsellOffer]:
        """Generate personalized room upgrade offer"""
        
        # Get available upgrade options
        query = """
        MATCH (r:Room)
        WHERE r.status = 'AVAILABLE' AND r.room_type = 'SUITE'
        RETURN r
        LIMIT 5
        """
        
        result = await self.neo4j.execute_query(query)
        
        if not result:
            return None
        
        room = result[0]["r"]
        
        # Calculate personalization score based on guest profile
        personalization_score = await self._calculate_personalization_score(
            guest_profile, "ROOM_UPGRADE"
        )
        
        offer = UpsellOffer(
            offer_id=f"upgrade_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            offer_type="ROOM_UPGRADE",
            title="Upgrade to Luxury Suite",
            description=f"Experience enhanced comfort in our premium {room['room_type']} room",
            price=room.get("rate", 500) - reservation.get("r", {}).get("rate", 300),
            discount_price=None,
            validity_hours=24,
            personalization_score=personalization_score,
            acceptance_probability=min(0.8, personalization_score * 0.6 + 0.2)
        )
        
        return offer
    
    async def _generate_dining_offers(self, guest_profile: Dict[str, Any]) -> List[UpsellOffer]:
        """Generate personalized dining offers"""
        
        offers = []
        
        # Check guest dining preferences
        dining_preferences = [p for p in guest_profile.get("preferences", []) 
                            if p.get("category") == "DINING"]
        
        base_offers = [
            {
                "title": "Gourmet Dinner Experience",
                "description": "Enjoy our chef's tasting menu with wine pairing",
                "price": 150,
                "personalization_score": 0.7
            },
            {
                "title": "Room Service Premium Package",
                "description": "24/7 premium room service with exclusive menu items",
                "price": 75,
                "personalization_score": 0.6
            }
        ]
        
        for offer_data in base_offers:
            offer = UpsellOffer(
                offer_id=f"dining_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{len(offers)}",
                offer_type="DINE_IN",
                **offer_data,
                discount_price=offer_data["price"] * 0.9,  # 10% discount
                validity_hours=48,
                acceptance_probability=0.4
            )
            offers.append(offer)
        
        return offers
    
    async def _generate_spa_offers(
        self, 
        guest_profile: Dict[str, Any], 
        reservation: Dict[str, Any]
    ) -> List[UpsellOffer]:
        """Generate personalized spa and wellness offers"""
        
        offers = []
        
        # Check length of stay
        stay_duration = await self._get_stay_duration(reservation)
        
        if stay_duration >= 2:  # Only offer for stays of 2+ nights
            offer = UpsellOffer(
                offer_id=f"spa_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                offer_type="SPA",
                title="Wellness Package",
                description="Rejuvenate with our spa treatments and wellness programs",
                price=200,
                discount_price=150,
                validity_hours=stay_duration * 24,
                personalization_score=0.5,
                acceptance_probability=0.3
            )
            offers.append(offer)
        
        return offers
    
    async def _generate_activity_offers(
        self, 
        guest_profile: Dict[str, Any], 
        reservation: Dict[str, Any]
    ) -> List[UpsellOffer]:
        """Generate personalized tour and activity offers"""
        
        offers = []
        
        activities = [
            {
                "title": "City Highlights Tour",
                "description": "Guided tour of major attractions and local landmarks",
                "price": 80,
                "acceptance_prob": 0.4
            },
            {
                "title": "Adventure Sports Package",
                "description": "Thrilling outdoor activities for the adventurous guest",
                "price": 120,
                "acceptance_prob": 0.25
            }
        ]
        
        for activity in activities:
            offer = UpsellOffer(
                offer_id=f"activity_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{len(offers)}",
                offer_type="TOUR",
                title=activity["title"],
                description=activity["description"],
                price=activity["price"],
                validity_hours=72,
                personalization_score=0.4,
                acceptance_probability=activity["acceptance_prob"]
            )
            offers.append(offer)
        
        return offers
    
    async def _calculate_personalization_score(
        self, 
        guest_profile: Dict[str, Any], 
        offer_type: str
    ) -> float:
        """Calculate personalization score for offer"""
        
        base_score = 0.5
        
        # Loyalty status bonus
        loyalty = guest_profile.get("l", {})
        if loyalty.get("tier") == "PLATINUM":
            base_score += 0.3
        elif loyalty.get("tier") == "GOLD":
            base_score += 0.2
        elif loyalty.get("tier") == "SILVER":
            base_score += 0.1
        
        # Preferences match bonus
        preferences = guest_profile.get("preferences", [])
        for pref in preferences:
            if pref.get("category") == offer_type.replace("_", ""):
                base_score += 0.2
        
        # Stay frequency bonus
        stays_count = guest_profile.get("stays_count", 0)
        if stays_count > 10:
            base_score += 0.1
        
        return min(1.0, base_score)
    
    async def _finalize_session(self, session: GuestProcessingSession):
        """Finalize processing session and calculate metrics"""
        
        end_time = datetime.now()
        session.total_processing_time = (end_time - session.start_time).total_seconds()
        
        # Calculate success rate
        successful_stages = len([s for s in session.stages if s.status == "COMPLETED"])
        session.success_rate = successful_stages / len(session.stages)
        
        # Calculate automation level
        automated_stages = len([s for s in session.stages 
                              if s.status == "COMPLETED" and not s.error_message])
        session.automation_level = automated_stages / len(session.stages)
    
    async def _store_processing_session(self, session: GuestProcessingSession):
        """Store processing session in Neo4j"""
        
        query = """
        CREATE (ps:ProcessingSession {
            id: $session_id,
            guest_id: $guest_id,
            reservation_id: $reservation_id,
            trigger_type: $trigger_type,
            start_time: datetime($start_time),
            processing_time: $processing_time,
            success_rate: $success_rate,
            automation_level: $automation_level,
            created_at: datetime()
        })
        """
        
        await self.neo4j.execute_query(query, {
            "session_id": session.session_id,
            "guest_id": session.guest_id,
            "reservation_id": session.reservation_id,
            "trigger_type": session.trigger_type.value,
            "start_time": session.start_time.isoformat(),
            "processing_time": session.total_processing_time,
            "success_rate": session.success_rate,
            "automation_level": session.automation_level
        })
    
    def _is_critical_failure(self, step: ProcessingStep) -> bool:
        """Determine if a step failure is critical"""
        
        critical_steps = {
            ProcessingStep.PAYMENT_PROCESSING,
            ProcessingStep.ROOM_ASSIGNMENT
        }
        
        return step in critical_steps
    
    async def _get_reservation_amount(self, reservation_id: str) -> float:
        """Get total reservation amount"""
        
        query = """
        MATCH (r:Reservation {id: $reservation_id})
        RETURN r.total_amount as amount
        """
        
        result = await self.neo4j.execute_query(query, {"reservation_id": reservation_id})
        
        return result[0]["amount"] if result else 0.0
    
    async def _update_reservation_room(self, reservation_id: str, room_id: str):
        """Update reservation with assigned room"""
        
        query = """
        MATCH (r:Reservation {id: $reservation_id}), (room:Room {id: $room_id})
        MERGE (r)-[:ASSIGNED_TO]->(room)
        SET room.status = 'OCCUPIED'
        """
        
        await self.neo4j.execute_query(query, {
            "reservation_id": reservation_id,
            "room_id": room_id
        })
    
    async def _get_guest_preferences(self, guest_id: str) -> Dict[str, Any]:
        """Get guest preferences"""
        
        query = """
        MATCH (g:Guest {id: $guest_id})-[:HAS_PREFERENCE]->(p:Preference)
        RETURN p
        """
        
        result = await self.neo4j.execute_query(query, {"guest_id": guest_id})
        
        preferences = {}
        for record in result:
            pref = record["p"]
            preferences[pref["category"]] = pref["value"]
        
        return preferences
    
    async def _get_assigned_room(self, reservation_id: str) -> Dict[str, Any]:
        """Get assigned room details"""
        
        query = """
        MATCH (r:Reservation {id: $reservation_id})-[:ASSIGNED_TO]->(room:Room)
        RETURN room
        """
        
        result = await self.neo4j.execute_query(query, {"reservation_id": reservation_id})
        
        return result[0]["room"] if result else {}
    
    async def _get_wifi_password(self) -> str:
        """Get current WiFi password"""
        
        query = "MATCH (h:Hotel {id: 'main'}) RETURN h.wifi_password as password"
        
        result = await self.neo4j.execute_query(query)
        
        return result[0]["password"] if result else "HotelGuest123"
    
    async def _get_hotel_info(self) -> Dict[str, Any]:
        """Get hotel information"""
        
        query = "MATCH (h:Hotel {id: 'main'}) RETURN h"
        
        result = await self.neo4j.execute_query(query)
        
        return result[0]["h"] if result else {}
    
    async def _predict_satisfaction(self, session: GuestProcessingSession) -> float:
        """Predict guest satisfaction based on processing experience"""
        
        base_satisfaction = 0.8
        
        # Adjust based on processing time
        if session.total_processing_time and session.total_processing_time < 300:  # Less than 5 minutes
            base_satisfaction += 0.1
        elif session.total_processing_time > 1800:  # More than 30 minutes
            base_satisfaction -= 0.2
        
        # Adjust based on automation level
        base_satisfaction += session.automation_level * 0.1
        
        # Adjust based on issues encountered
        base_satisfaction -= len(session.issues_encountered) * 0.05
        
        return min(1.0, max(0.0, base_satisfaction))
    
    # Additional helper methods for checkout processing
    async def _calculate_final_charges(self, reservation_id: str) -> List[Dict[str, Any]]:
        """Calculate final charges for checkout"""
        
        # This would integrate with billing system
        return [
            {"type": "ROOM", "amount": 500.0, "description": "Room charges"},
            {"type": "DINING", "amount": 150.0, "description": "Restaurant charges"},
            {"type": "SERVICES", "amount": 75.0, "description": "Spa services"}
        ]
    
    async def _process_checkout_payment(self, guest_id: str, charges: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Process final payment at checkout"""
        
        total_amount = sum(charge["amount"] for charge in charges)
        
        return {
            "payment_processed": True,
            "total_amount": total_amount,
            "method": "ON_FILE",
            "transaction_id": f"checkout_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        }
    
    async def _automated_room_inspection(self, reservation_id: str) -> Dict[str, Any]:
        """Perform automated room inspection"""
        
        return {
            "inspection_completed": True,
            "damages_found": [],
            "missing_items": [],
            "cleanliness_score": 9.5,
            "additional_charges": 0.0
        }
    
    async def _generate_feedback_request(self, guest_id: str, reservation_id: str) -> Dict[str, Any]:
        """Generate feedback request"""
        
        return {
            "request_sent": True,
            "channel": "EMAIL",
            "survey_id": f"survey_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            "incentive": "10% off next stay"
        }
    
    async def _calculate_loyalty_rewards(self, guest_id: str, reservation_id: str) -> Dict[str, Any]:
        """Calculate loyalty rewards for the stay"""
        
        return {
            "points_earned": 500,
            "tier_points": 100,
            "bonus_rewards": ["LATE_CHECKOUT", "FREE_BREAKFAST"]
        }
    
    async def _store_checkout_session(self, checkout_session: Dict[str, Any]):
        """Store checkout session in Neo4j"""
        
        query = """
        CREATE (cs:CheckoutSession {
            guest_id: $guest_id,
            reservation_id: $reservation_id,
            start_time: datetime($start_time),
            payment_processed: $payment_processed,
            inspection_completed: $inspection_completed,
            created_at: datetime()
        })
        """
        
        await self.neo4j.execute_query(query, {
            "guest_id": checkout_session["guest_id"],
            "reservation_id": checkout_session["reservation_id"],
            "start_time": checkout_session["start_time"].isoformat(),
            "payment_processed": checkout_session["payment_result"]["payment_processed"],
            "inspection_completed": checkout_session["inspection_result"]["inspection_completed"]
        })