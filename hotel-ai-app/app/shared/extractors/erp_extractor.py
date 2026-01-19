# app/knowledge/extractors/erp_extractor.py
"""
ERP Data Extractor for real-time hotel data extraction.

Extracts knowledge from ERP system data including:
- Guest reservations and preferences
- Room status and availability
- Service usage and patterns
- Staff assignments and roles

This extractor integrates with both Tryton and ERPNext systems.
"""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime

from app.core.config import settings
from app.knowledge.graphiti_manager import graphiti_manager

logger = logging.getLogger(__name__)

class ERPExtractor:
    """
    Real-time extractor for ERP system data.
    Monitors changes in hotel operations and extracts knowledge episodes.
    """

    def __init__(self):
        self.graphiti_manager = graphiti_manager
        logger.info("ERPExtractor initialized")

    async def extract_reservation_data(
        self,
        reservation_id: str,
        guest_info: Dict[str, Any],
        reservation_details: Dict[str, Any],
        room_info: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Extract knowledge from reservation data.
        
        Args:
            reservation_id: Unique reservation identifier
            guest_info: Guest personal information
            reservation_details: Reservation specifics
            room_info: Assigned room information (if available)
            
        Returns:
            True if successfully extracted
        """
        try:
            episode_body = f"""
            Hotel Reservation Information:
            
            Reservation Details:
            - Reservation ID: {reservation_id}
            - Check-in Date: {reservation_details.get('check_in', 'N/A')}
            - Check-out Date: {reservation_details.get('check_out', 'N/A')}
            - Number of Guests: {reservation_details.get('num_guests', 'N/A')}
            - Room Type Requested: {reservation_details.get('room_type', 'N/A')}
            - Special Requests: {', '.join(reservation_details.get('special_requests', []))}
            - Booking Channel: {reservation_details.get('booking_channel', 'N/A')}
            - Total Amount: {reservation_details.get('total_amount', 'N/A')}
            
            Guest Information:
            - Guest Name: {guest_info.get('name', 'N/A')}
            - Email: {guest_info.get('email', 'N/A')}
            - Phone: {guest_info.get('phone', 'N/A')}
            - Membership Level: {guest_info.get('membership_level', 'Standard')}
            - Previous Stays: {guest_info.get('previous_stays_count', 0)}
            
            Room Information:
            - Room Number: {room_info.get('room_number', 'Not assigned')}
            - Floor: {room_info.get('floor', 'N/A') if room_info else 'N/A'}
            - Room Features: {', '.join(room_info.get('features', []) if room_info else [])}
            """
            
            success = await self.graphiti_manager.add_knowledge_episode(
                name=f"Reservation {reservation_id}",
                episode_body=episode_body,
                source_description=f"{settings.ERP_TYPE.upper()} Reservation System",
                reference_time=datetime.utcnow()
            )
            
            if success:
                logger.info(f"✓ Extracted reservation knowledge: {reservation_id}")
                
                # Also extract guest-specific knowledge
                await self.graphiti_manager.add_guest_knowledge(
                    guest_id=str(guest_info.get('id', reservation_id)),
                    guest_info=guest_info,
                    preferences=reservation_details.get('preferences', []),
                    history=[f"Reservation {reservation_id}"]
                )
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to extract reservation data for {reservation_id}: {e}")
            return False

    async def extract_room_status_change(
        self,
        room_number: str,
        old_status: str,
        new_status: str,
        changed_by: str,
        additional_info: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Extract knowledge from room status changes.
        
        Args:
            room_number: Hotel room number
            old_status: Previous room status
            new_status: New room status
            changed_by: Who made the change
            additional_info: Additional context about the change
            
        Returns:
            True if successfully extracted
        """
        try:
            episode_body = f"""
            Room Status Change:
            
            Room Information:
            - Room Number: {room_number}
            - Previous Status: {old_status}
            - New Status: {new_status}
            - Changed By: {changed_by}
            - Change Timestamp: {datetime.utcnow().isoformat()}
            
            Change Context:
            - Reason for Change: {additional_info.get('reason', 'Status update') if additional_info else 'Status update'}
            - Notes: {additional_info.get('notes', '') if additional_info else ''}
            - Guest Involved: {additional_info.get('guest_name', 'None') if additional_info else 'None'}
            - Maintenance Issues: {', '.join(additional_info.get('maintenance_issues', [])) if additional_info else 'None'}
            
            Impact on Operations:
            - Availability Affected: {'Yes' if new_status in ['occupied', 'maintenance'] else 'No'}
            - Housekeeping Required: {'Yes' if old_status == 'occupied' or new_status == 'vacant_clean' else 'No'}
            """
            
            success = await self.graphiti_manager.add_knowledge_episode(
                name=f"Room {room_number} Status Change",
                episode_body=episode_body,
                source_description=f"{settings.ERP_TYPE.upper()} Housekeeping Management",
                reference_time=datetime.utcnow()
            )
            
            if success:
                logger.info(f"✓ Extracted room status change: {room_number} {old_status} -> {new_status}")
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to extract room status change for {room_number}: {e}")
            return False

    async def extract_service_usage(
        self,
        guest_id: str,
        service_name: str,
        service_details: Dict[str, Any],
        usage_context: Dict[str, Any]
    ) -> bool:
        """
        Extract knowledge from hotel service usage.
        
        Args:
            guest_id: Guest identifier
            service_name: Name of the service used
            service_details: Specific service information
            usage_context: Context of service usage
            
        Returns:
            True if successfully extracted
        """
        try:
            episode_body = f"""
            Service Usage Record:
            
            Service Information:
            - Service Name: {service_name}
            - Service Category: {service_details.get('category', 'General')}
            - Usage Time: {usage_context.get('usage_time', datetime.utcnow().isoformat())}
            - Duration: {usage_context.get('duration', 'N/A')}
            - Cost: {service_details.get('cost', 'N/A')}
            
            Guest Information:
            - Guest ID: {guest_id}
            - Room Number: {usage_context.get('room_number', 'N/A')}
            
            Usage Details:
            - Request Method: {usage_context.get('request_method', 'In-person')}
            - Staff Assigned: {usage_context.get('staff_assigned', 'N/A')}
            - Special Requirements: {', '.join(usage_context.get('special_requirements', []))}
            - Customer Satisfaction: {usage_context.get('satisfaction_rating', 'Not rated')}
            
            Service Context:
            - Location: {service_details.get('location', 'N/A')}
            - Staff Involved: {usage_context.get('staff_names', 'N/A')}
            - Additional Notes: {usage_context.get('notes', '')}
            """
            
            success = await self.graphiti_manager.add_knowledge_episode(
                name=f"Service Usage - {service_name} by Guest {guest_id}",
                episode_body=episode_body,
                source_description=f"{settings.ERP_TYPE.upper()} Service Management",
                reference_time=datetime.utcnow()
            )
            
            if success:
                logger.info(f"✓ Extracted service usage: {service_name} by guest {guest_id}")
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to extract service usage for {service_name}: {e}")
            return False

    async def extract_staff_assignment(
        self,
        staff_id: str,
        staff_info: Dict[str, Any],
        assignment_details: Dict[str, Any],
        role_info: Dict[str, Any]
    ) -> bool:
        """
        Extract knowledge from staff assignments and roles.
        
        Args:
            staff_id: Staff member identifier
            staff_info: Staff member information
            assignment_details: Current assignment details
            role_info: Role and responsibilities information
            
        Returns:
            True if successfully extracted
        """
        try:
            episode_body = f"""
            Staff Assignment Information:
            
            Staff Member:
            - Staff ID: {staff_id}
            - Name: {staff_info.get('name', 'N/A')}
            - Department: {staff_info.get('department', 'N/A')}
            - Position: {staff_info.get('position', 'N/A')}
            - Employment Type: {staff_info.get('employment_type', 'N/A')}
            
            Current Assignment:
            - Assignment Type: {assignment_details.get('assignment_type', 'Regular duty')}
            - Shift: {assignment_details.get('shift', 'N/A')}
            - Work Area: {assignment_details.get('work_area', 'N/A')}
            - Assigned Tasks: {', '.join(assignment_details.get('assigned_tasks', []))}
            - Supervisor: {assignment_details.get('supervisor', 'N/A')}
            
            Role and Responsibilities:
            - Primary Role: {role_info.get('primary_role', 'N/A')}
            - Key Responsibilities: {', '.join(role_info.get('responsibilities', []))}
            - Required Skills: {', '.join(role_info.get('required_skills', []))}
            - Certifications: {', '.join(role_info.get('certifications', []))}
            - Performance Rating: {role_info.get('performance_rating', 'N/A')}
            
            Assignment Context:
            - Assignment Date: {assignment_details.get('assignment_date', datetime.utcnow().date().isoformat())}
            - Duration: {assignment_details.get('duration', 'Ongoing')}
            - Special Notes: {assignment_details.get('notes', '')}
            """
            
            success = await self.graphiti_manager.add_knowledge_episode(
                name=f"Staff Assignment - {staff_info.get('name', staff_id)}",
                episode_body=episode_body,
                source_description=f"{settings.ERP_TYPE.upper()} Human Resources",
                reference_time=datetime.utcnow()
            )
            
            if success:
                logger.info(f"✓ Extracted staff assignment: {staff_info.get('name', staff_id)}")
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to extract staff assignment for {staff_id}: {e}")
            return False

    async def extract_financial_transaction(
        self,
        transaction_id: str,
        transaction_details: Dict[str, Any],
        guest_info: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Extract knowledge from financial transactions.
        
        Args:
            transaction_id: Unique transaction identifier
            transaction_details: Transaction specifics
            guest_info: Related guest information (if applicable)
            
        Returns:
            True if successfully extracted
        """
        try:
            episode_body = f"""
            Financial Transaction Record:
            
            Transaction Details:
            - Transaction ID: {transaction_id}
            - Type: {transaction_details.get('type', 'Payment')}
            - Amount: {transaction_details.get('amount', 'N/A')}
            - Currency: {transaction_details.get('currency', 'USD')}
            - Payment Method: {transaction_details.get('payment_method', 'N/A')}
            - Date/Time: {transaction_details.get('timestamp', datetime.utcnow().isoformat())}
            
            Related Information:
            - Guest Account: {guest_info.get('name', 'Walk-in customer') if guest_info else 'Walk-in customer'}
            - Guest ID: {guest_info.get('id', 'N/A') if guest_info else 'N/A'}
            - Reservation: {transaction_details.get('reservation_id', 'N/A')}
            - Invoice/Bill: {transaction_details.get('invoice_number', 'N/A')}
            
            Transaction Context:
            - Description: {transaction_details.get('description', '')}
            - Department: {transaction_details.get('department', 'Front Desk')}
            - Staff Processed: {transaction_details.get('staff_processed', 'N/A')}
            - Status: {transaction_details.get('status', 'Completed')}
            
            Additional Items:
            - Items/Services: {', '.join(transaction_details.get('items', []))}
            - Taxes: {transaction_details.get('taxes', 'N/A')}
            - Discounts: {transaction_details.get('discounts', 'N/A')}
            """
            
            success = await self.graphiti_manager.add_knowledge_episode(
                name=f"Financial Transaction {transaction_id}",
                episode_body=episode_body,
                source_description=f"{settings.ERP_TYPE.upper()} Financial System",
                reference_time=datetime.utcnow()
            )
            
            if success:
                logger.info(f"✓ Extracted financial transaction: {transaction_id}")
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to extract financial transaction {transaction_id}: {e}")
            return False

    async def initialize_hotel_knowledge(
        self,
        hotel_info: Dict[str, Any],
        initial_data: Dict[str, List[Dict[str, Any]]]
    ) -> bool:
        """
        Initialize the knowledge graph with foundational hotel information.
        
        Args:
            hotel_info: Basic hotel information
            initial_data: Initial datasets (rooms, services, staff, etc.)
            
        Returns:
            True if successfully initialized
        """
        try:
            # Add hotel overview
            overview_episode = f"""
            Hotel Overview:
            
            Basic Information:
            - Hotel Name: {hotel_info.get('name', 'N/A')}
            - Property Type: {hotel_info.get('property_type', 'Hotel')}
            - Star Rating: {hotel_info.get('star_rating', 'N/A')}
            - Location: {hotel_info.get('location', 'N/A')}
            - Total Rooms: {hotel_info.get('total_rooms', 'N/A')}
            - Operating Hours: {hotel_info.get('operating_hours', '24/7')}
            
            Facilities:
            - Restaurants: {', '.join(hotel_info.get('restaurants', []))}
            - Recreational Facilities: {', '.join(hotel_info.get('facilities', []))}
            - Meeting Spaces: {', '.join(hotel_info.get('meeting_spaces', []))}
            - Special Features: {', '.join(hotel_info.get('special_features', []))}
            
            Services Offered:
            - Core Services: {', '.join(hotel_info.get('core_services', []))}
            - Premium Services: {', '.join(hotel_info.get('premium_services', []))}
            - Complimentary Services: {', '.join(hotel_info.get('complimentary_services', []))}
            """
            
            await self.graphiti_manager.add_knowledge_episode(
                name="Hotel Overview",
                episode_body=overview_episode,
                source_description="Hotel Management System Initial Setup",
                reference_time=datetime.utcnow()
            )
            
            # Process initial data
            logger.info("Processing initial hotel datasets...")
            
            # Add room information
            for room in initial_data.get('rooms', []):
                await self.graphiti_manager.add_room_knowledge(
                    room_number=room.get('room_number', ''),
                    room_info=room,
                    amenities=room.get('amenities', [])
                )
            
            # Add service information
            for service in initial_data.get('services', []):
                await self.graphiti_manager.add_service_knowledge(
                    service_name=service.get('name', ''),
                    service_info=service,
                    policies=service.get('policies', [])
                )
            
            # Add staff information
            for staff in initial_data.get('staff', []):
                await self.extract_staff_assignment(
                    staff_id=staff.get('id', ''),
                    staff_info=staff,
                    assignment_details=staff.get('current_assignment', {}),
                    role_info=staff.get('role_info', {})
                )
            
            logger.info("✓ Hotel knowledge graph initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize hotel knowledge: {e}")
            return False