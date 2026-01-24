# ai-pms-app/workflows/dynamic/validate.py
"""
Enhanced hotel domain validation node.
Validates hotel-specific business rules, parameters, and constraints before task execution.
"""

from templates.loader import TemplateLoader
from datetime import datetime, date, timedelta
from typing import Dict, List, Any, Optional
import re
import logging

logger = logging.getLogger(__name__)

class HotelValidationError(Exception):
    """Hotel domain specific validation error"""
    pass

class HotelBusinessValidator:
    """Hotel business rule validator"""
    
    @staticmethod
    def validate_date_range(checkin: str, checkout: str) -> List[str]:
        """Validate hotel date range constraints"""
        errors = []
        today = date.today()
        
        try:
            checkin_date = date.fromisoformat(checkin)
            checkout_date = date.fromisoformat(checkout)
        except ValueError as e:
            return [f"Invalid date format: {e}"]
        
        # Business rules
        if checkin_date < today:
            errors.append("Check-in date cannot be in the past")
        
        if checkout_date <= checkin_date:
            errors.append("Check-out date must be after check-in date")
        
        # Maximum stay limit (e.g., 30 days)
        if (checkout_date - checkin_date).days > 30:
            errors.append("Maximum stay duration is 30 days")
        
        # Booking window (e.g., max 1 year in advance)
        if (checkin_date - today).days > 365:
            errors.append("Booking date cannot be more than 1 year in advance")
        
        return errors
    
    @staticmethod
    def validate_guest_count(count: int) -> List[str]:
        """Validate guest count constraints"""
        errors = []
        
        if count < 1:
            errors.append("At least 1 guest is required")
        elif count > 10:
            errors.append("Maximum 10 guests allowed per booking")
        
        return errors
    
    @staticmethod
    def validate_room_type(room_type: str, available_types: List[str]) -> List[str]:
        """Validate room type against available inventory"""
        if not available_types:
            return []
        
        valid_types = [rt.lower() for rt in available_types]
        if room_type.lower() not in valid_types:
            return [f"Invalid room type. Available types: {', '.join(available_types)}"]
        
        return []
    
    @staticmethod
    def validate_email(email: str) -> List[str]:
        """Validate email format"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(pattern, email):
            return ["Invalid email format"]
        return []
    
    @staticmethod
    def validate_phone(phone: str) -> List[str]:
        """Validate phone number format"""
        # Basic phone validation - can be enhanced based on region
        pattern = r'^[\d\s\-\+\(\)]{10,}$'
        if not re.match(pattern, phone):
            return ["Invalid phone number format"]
        return []
    
    @staticmethod
    def validate_booking_capacity(room_id: str, guest_count: int, room_capacity: Dict[str, int]) -> List[str]:
        """Validate room capacity for guest count"""
        if not room_capacity or room_id not in room_capacity:
            return []  # Skip if capacity data not available
        
        max_capacity = room_capacity[room_id]
        if guest_count > max_capacity:
            return [f"Room {room_id} capacity is {max_capacity} guests, but {guest_count} requested"]
        
        return []

async def validate_node(state: dict) -> dict:
    """Enhanced hotel domain validation before task execution"""
    
    task_id = state.get("selected_task_id")
    action_params = state.get("action_params", {})
    
    logger.info(f"Validating hotel task: {task_id} with params: {action_params}")
    
    errors = []
    warnings = []
    
    # Task-specific validation
    if task_id == "check_availability":
        errors.extend(_validate_availability_params(action_params))
    
    elif task_id == "calculate_pricing":
        errors.extend(_validate_pricing_params(action_params))
    
    elif task_id == "create_reservation":
        errors.extend(_validate_reservation_params(action_params))
    
    elif task_id == "modify_reservation":
        errors.extend(_validate_modification_params(action_params))
    
    elif task_id == "cancel_reservation":
        errors.extend(_validate_cancellation_params(action_params))
    
    elif task_id == "check_in_guest":
        errors.extend(_validate_checkin_params(action_params))
    
    elif task_id == "check_out_guest":
        errors.extend(_validate_checkout_params(action_params))
    
    elif task_id == "guest_services":
        errors.extend(_validate_service_params(action_params))
    
    # Update state with validation results
    if errors:
        state["validation_status"] = "invalid"
        state["validation_errors"] = errors
        state["validation_warnings"] = warnings
        state["pending_human"] = True
        state["pending_reason"] = "Validation failed: " + "; ".join(errors)
        state["messages"].append(f"❌ [VALIDATION FAILED] {'; '.join(errors)}")
        logger.warning(f"Validation failed for task {task_id}: {errors}")
    
    else:
        state["validation_status"] = "valid"
        state["validation_errors"] = []
        state["validation_warnings"] = warnings
        state["messages"].append(f"✅ [VALIDATION PASSED] {task_id} ready to execute")
        if warnings:
            state["messages"].append(f"⚠️ [WARNINGS] {'; '.join(warnings)}")
        logger.info(f"Validation passed for task {task_id}")
    
    # Update conversion funnel
    if "conversion_funnel" in state:
        state["conversion_funnel"]["validated"] = True
    
    state["updated_at"] = datetime.utcnow().isoformat()
    return state

def _validate_availability_params(params: Dict[str, Any]) -> List[str]:
    """Validate availability check parameters"""
    errors = []
    validator = HotelBusinessValidator()
    
    # Required parameters
    checkin = params.get("checkin_date")
    checkout = params.get("checkout_date")
    guests = params.get("number_of_guests")
    
    if not checkin:
        errors.append("Check-in date is required")
    if not checkout:
        errors.append("Check-out date is required")
    if not guests:
        errors.append("Number of guests is required")
    
    # Date validation
    if checkin and checkout:
        errors.extend(validator.validate_date_range(checkin, checkout))
    
    # Guest count validation
    if guests:
        errors.extend(validator.validate_guest_count(guests))
    
    return errors

def _validate_pricing_params(params: Dict[str, Any]) -> List[str]:
    """Validate pricing calculation parameters"""
    errors = []
    validator = HotelBusinessValidator()
    
    # Required parameters
    room_id = params.get("room_id")
    checkin = params.get("checkin_date")
    checkout = params.get("checkout_date")
    guests = params.get("number_of_guests")
    
    if not room_id:
        errors.append("Room ID is required for pricing")
    if not checkin:
        errors.append("Check-in date is required")
    if not checkout:
        errors.append("Check-out date is required")
    if not guests:
        errors.append("Number of guests is required")
    
    # Date validation
    if checkin and checkout:
        errors.extend(validator.validate_date_range(checkin, checkout))
    
    return errors

def _validate_reservation_params(params: Dict[str, Any]) -> List[str]:
    """Validate reservation creation parameters"""
    errors = []
    validator = HotelBusinessValidator()
    
    # Required guest information
    guest_name = params.get("guest_name")
    guest_email = params.get("guest_email")
    guest_phone = params.get("guest_phone")
    
    if not guest_name or len(guest_name.strip()) < 2:
        errors.append("Guest name is required (minimum 2 characters)")
    
    if guest_email:
        errors.extend(validator.validate_email(guest_email))
    else:
        errors.append("Guest email is required")
    
    if guest_phone:
        errors.extend(validator.validate_phone(guest_phone))
    
    # Required booking information
    room_id = params.get("room_id")
    checkin = params.get("checkin_date")
    checkout = params.get("checkout_date")
    guests = params.get("number_of_guests")
    
    if not room_id:
        errors.append("Room ID is required")
    if not checkin:
        errors.append("Check-in date is required")
    if not checkout:
        errors.append("Check-out date is required")
    if not guests:
        errors.append("Number of guests is required")
    
    # Date validation
    if checkin and checkout:
        errors.extend(validator.validate_date_range(checkin, checkout))
    
    # Guest count validation
    if guests:
        errors.extend(validator.validate_guest_count(guests))
    
    return errors

def _validate_modification_params(params: Dict[str, Any]) -> List[str]:
    """Validate reservation modification parameters"""
    errors = []
    
    booking_id = params.get("booking_id")
    modifications = params.get("modifications")
    
    if not booking_id:
        errors.append("Booking ID is required for modification")
    
    if not modifications:
        errors.append("Modifications details are required")
    
    # Validate modification fields if provided
    if modifications:
        if "checkin_date" in modifications or "checkout_date" in modifications:
            checkin = modifications.get("checkin_date") or params.get("checkin_date")
            checkout = modifications.get("checkout_date") or params.get("checkout_date")
            if checkin and checkout:
                validator = HotelBusinessValidator()
                errors.extend(validator.validate_date_range(checkin, checkout))
    
    return errors

def _validate_cancellation_params(params: Dict[str, Any]) -> List[str]:
    """Validate cancellation parameters"""
    errors = []
    
    booking_id = params.get("booking_id")
    reason = params.get("reason")
    
    if not booking_id:
        errors.append("Booking ID is required for cancellation")
    
    if not reason or len(reason.strip()) < 5:
        errors.append("Cancellation reason is required (minimum 5 characters)")
    
    return errors

def _validate_checkin_params(params: Dict[str, Any]) -> List[str]:
    """Validate guest check-in parameters"""
    errors = []
    
    booking_id = params.get("booking_id")
    guest_name = params.get("guest_name")
    identification = params.get("identification")
    
    if not booking_id:
        errors.append("Booking ID is required for check-in")
    
    if not guest_name or len(guest_name.strip()) < 2:
        errors.append("Guest name is required for check-in")
    
    if not identification:
        errors.append("Guest identification is required for check-in")
    
    return errors

def _validate_checkout_params(params: Dict[str, Any]) -> List[str]:
    """Validate guest check-out parameters"""
    errors = []
    
    booking_id = params.get("booking_id")
    room_number = params.get("room_number")
    guest_name = params.get("guest_name")
    
    if not booking_id:
        errors.append("Booking ID is required for check-out")
    
    if not room_number:
        errors.append("Room number is required for check-out")
    
    if not guest_name or len(guest_name.strip()) < 2:
        errors.append("Guest name is required for check-out")
    
    return errors

def _validate_service_params(params: Dict[str, Any]) -> List[str]:
    """Validate guest service request parameters"""
    errors = []
    
    service_type = params.get("service_type")
    room_number = params.get("room_number")
    guest_name = params.get("guest_name")
    details = params.get("details")
    
    if not service_type:
        errors.append("Service type is required")
    
    if not room_number:
        errors.append("Room number is required for service requests")
    
    if not guest_name or len(guest_name.strip()) < 2:
        errors.append("Guest name is required for service requests")
    
    if not details or len(details.strip()) < 5:
        errors.append("Service details are required (minimum 5 characters)")
    
    return errors