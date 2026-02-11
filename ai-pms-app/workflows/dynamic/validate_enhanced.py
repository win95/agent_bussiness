# ai-pms-app/workflows/dynamic/validate_enhanced.py
"""
Enhanced validation node with workflow rule engine integration
Combines existing validation with new rule-based decision making
"""

import logging
from datetime import datetime, date
from typing import Dict, List, Any, Optional
import re

from .validate import HotelBusinessValidator, HotelValidationError
from .rules.workflow_engine import WorkflowRuleEngine
from .rules.config import WorkflowRuleConfig

logger = logging.getLogger(__name__)


class EnhancedWorkflowValidator:
    """Enhanced validator that combines traditional validation with rule-based decision making"""
    
    def __init__(self):
        self.business_validator = HotelBusinessValidator()
        self.rule_engine = WorkflowRuleEngine()
        self.rule_config = WorkflowRuleConfig()
        
        # Performance tracking
        self.validation_metrics = {
            "total_validations": 0,
            "successful_validations": 0,
            "rule_applications": 0,
            "business_rule_validations": 0,
            "average_validation_time_ms": 0.0,
            "total_validation_time_ms": 0.0
        }
        
        logger.info("EnhancedWorkflowValidator initialized")
    
    async def validate_workflow_state(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Enhanced validation using both traditional business rules and workflow rule engine
        
        Args:
            state: Workflow state to validate
            
        Returns:
            Enhanced validation result with rule applications
        """
        start_time = datetime.utcnow()
        
        try:
            # Initialize validation result
            validation_result = {
                "validation_passed": False,
                "errors": [],
                "warnings": [],
                "business_rule_validations": [],
                "rule_applications": [],
                "validation_timestamp": start_time.isoformat(),
                "validation_method": "enhanced"
            }
            
            # Step 1: Apply workflow rule engine for intelligent decision making
            rule_results = await self._apply_workflow_rules(state)
            validation_result["rule_applications"] = self._format_rule_results(rule_results)
            
            # Step 2: Perform traditional business validations
            business_validations = await self._perform_business_validations(state)
            validation_result["business_rule_validations"] = business_validations
            
            # Step 3: Combine validation results
            validation_result["errors"].extend(business_validations.get("errors", []))
            validation_result["warnings"].extend(business_validations.get("warnings", []))
            
            # Step 4: Determine overall validation status
            validation_result["validation_passed"] = (
                len(validation_result["errors"]) == 0 and
                self._check_rule_success(rule_results)
            )
            
            # Step 5: Add rule-based recommendations
            if validation_result["validation_passed"]:
                recommendations = await self._generate_rule_recommendations(state, rule_results)
                validation_result["recommendations"] = recommendations
            
            # Update metrics
            self._update_validation_metrics(validation_result, start_time)
            
            logger.info(f"Enhanced validation completed: {validation_result['validation_passed']}")
            return validation_result
            
        except Exception as e:
            logger.error(f"Enhanced validation failed: {e}")
            return {
                "validation_passed": False,
                "errors": [f"Validation error: {str(e)}"],
                "warnings": [],
                "business_rule_validations": [],
                "rule_applications": [],
                "validation_timestamp": start_time.isoformat(),
                "validation_method": "enhanced",
                "validation_error": True
            }
    
    async def _apply_workflow_rules(self, state: Dict[str, Any]) -> Dict[str, List[Any]]:
        """Apply workflow rule engine to state"""
        try:
            # Determine which rule categories to apply based on state
            rule_categories = self._determine_rule_categories(state)
            
            # Apply rules using the workflow rule engine
            if "staff_coordination" in rule_categories:
                staff_results = self.rule_engine.apply_staff_coordination_rules(state, ["staff_coordination"])
            else:
                staff_results = []
            
            if "guest_service" in rule_categories:
                guest_results = self.rule_engine.apply_guest_service_rules(state, ["guest_service"])
            else:
                guest_results = []
            
            if "room_management" in rule_categories:
                room_results = self.rule_engine.apply_room_management_rules(state, ["room_management"])
            else:
                room_results = []
            
            if "reservation" in rule_categories:
                reservation_results = self.rule_engine.apply_reservation_rules(state, ["reservation"])
            else:
                reservation_results = []
            
            return {
                "staff_coordination": staff_results,
                "guest_service": guest_results,
                "room_management": room_results,
                "reservation": reservation_results
            }
            
        except Exception as e:
            logger.error(f"Error applying workflow rules: {e}")
            return {}
    
    def _determine_rule_categories(self, state: Dict[str, Any]) -> List[str]:
        """Determine which rule categories to apply based on state"""
        categories = []
        
        # Check for staff coordination needs
        if (state.get("requires_staff_coordination", False) or 
            state.get("cross_department_coordination", False) or
            state.get("primary_agent_id") is not None):
            categories.append("staff_coordination")
        
        # Check for guest service needs
        if (state.get("requires_guests", False) or
            state.get("guest_service_request", False) or
            state.get("vip_guest", False)):
            categories.append("guest_service")
        
        # Check for room management needs
        if (state.get("requires_rooms", False) or
            state.get("room_allocation_needed", False) or
            state.get("room_maintenance_needed", False)):
            categories.append("room_management")
        
        # Check for reservation needs
        if (state.get("requires_reservation", False) or
            state.get("booking_request", False) or
            state.get("checkin_date") is not None):
            categories.append("reservation")
        
        return categories
    
    async def _perform_business_validations(self, state: Dict[str, Any]) -> Dict[str, List[str]]:
        """Perform traditional business validations"""
        errors = []
        warnings = []
        
        try:
            # Date validation
            if state.get("checkin_date") and state.get("checkout_date"):
                date_errors = self.business_validator.validate_date_range(
                    state["checkin_date"], state["checkout_date"]
                )
                errors.extend(date_errors)
            
            # Guest count validation
            if "guest_count" in state:
                guest_errors = self.business_validator.validate_guest_count(state["guest_count"])
                errors.extend(guest_errors)
            
            # Email validation
            if "guest_email" in state:
                email_errors = self.business_validator.validate_email(state["guest_email"])
                errors.extend(email_errors)
            
            # Phone validation
            if "guest_phone" in state:
                phone_errors = self.business_validator.validate_phone(state["guest_phone"])
                errors.extend(phone_errors)
            
            # Room type validation
            if state.get("room_type") and state.get("available_room_types"):
                room_errors = self.business_validator.validate_room_type(
                    state["room_type"], state["available_room_types"]
                )
                errors.extend(room_errors)
            
            # Room capacity validation
            if (state.get("room_id") and 
                state.get("guest_count") and 
                state.get("room_capacity")):
                capacity_errors = self.business_validator.validate_booking_capacity(
                    state["room_id"], state["guest_count"], state["room_capacity"]
                )
                errors.extend(capacity_errors)
            
        except Exception as e:
            logger.error(f"Error in business validations: {e}")
            errors.append(f"Business validation error: {str(e)}")
        
        return {"errors": errors, "warnings": warnings}
    
    def _check_rule_success(self, rule_results: Dict[str, List[Any]]) -> bool:
        """Check if rule applications were successful"""
        if not rule_results:
            return True  # No rules applied is considered success
        
        for category, results in rule_results.items():
            if results and not any(r.success for r in results):
                return False
        
        return True
    
    def _format_rule_results(self, rule_results: Dict[str, List[Any]]) -> List[Dict[str, Any]]:
        """Format rule results for validation output"""
        formatted_results = []
        
        for category, results in rule_results.items():
            for result in results:
                formatted_results.append({
                    "category": category,
                    "rule_id": result.rule_id,
                    "rule_name": result.rule_name,
                    "success": result.success,
                    "confidence": result.confidence,
                    "actions_taken": len(result.actions_taken),
                    "explanation": result.explanation,
                    "processing_time_ms": result.processing_time_ms
                })
        
        return formatted_results
    
    async def _generate_rule_recommendations(self, state: Dict[str, Any], 
                                            rule_results: Dict[str, List[Any]]) -> List[str]:
        """Generate recommendations based on rule applications"""
        recommendations = []
        
        try:
            # Analyze successful rule applications
            for category, results in rule_results.items():
                successful_results = [r for r in results if r.success]
                
                if category == "staff_coordination" and successful_results:
                    recommendations.append("Staff coordination optimized using skill-based matching")
                
                elif category == "guest_service" and successful_results:
                    recommendations.append("Guest service routing optimized for satisfaction")
                
                elif category == "room_management" and successful_results:
                    recommendations.append("Room allocation optimized for guest preferences")
                
                elif category == "reservation" and successful_results:
                    recommendations.append("Reservation validated with business rule compliance")
            
            # Add general recommendations based on state
            if state.get("vip_guest", False):
                recommendations.append("VIP guest protocols activated for enhanced service")
            
            if state.get("cross_department_coordination", False):
                recommendations.append("Cross-department coordination protocol enabled")
            
            if state.get("requires_rooms", False) and state.get("requires_guests", False):
                recommendations.append("Room and guest services coordinated for optimal experience")
            
        except Exception as e:
            logger.error(f"Error generating recommendations: {e}")
            recommendations.append("Unable to generate recommendations due to error")
        
        return recommendations
    
    def _update_validation_metrics(self, validation_result: Dict[str, Any], start_time: datetime):
        """Update validation performance metrics"""
        processing_time = (datetime.utcnow() - start_time).total_seconds() * 1000
        
        self.validation_metrics["total_validations"] += 1
        if validation_result["validation_passed"]:
            self.validation_metrics["successful_validations"] += 1
        
        self.validation_metrics["rule_applications"] += len(validation_result.get("rule_applications", []))
        self.validation_metrics["business_rule_validations"] += len(validation_result.get("business_rule_validations", []))
        
        self.validation_metrics["total_validation_time_ms"] += processing_time
        if self.validation_metrics["total_validations"] > 0:
            self.validation_metrics["average_validation_time_ms"] = (
                self.validation_metrics["total_validation_time_ms"] / 
                self.validation_metrics["total_validations"]
            )
    
    def get_validation_metrics(self) -> Dict[str, Any]:
        """Get validation performance metrics"""
        return self.validation_metrics.copy()
    
    def reset_metrics(self):
        """Reset validation metrics"""
        self.validation_metrics = {
            "total_validations": 0,
            "successful_validations": 0,
            "rule_applications": 0,
            "business_rule_validations": 0,
            "average_validation_time_ms": 0.0,
            "total_validation_time_ms": 0.0
        }
        logger.info("EnhancedWorkflowValidator metrics reset")


# Enhanced validation node for workflow integration
async def enhanced_validate_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Enhanced validation node that integrates workflow rule engine
    Replaces or enhances the existing validate_node
    """
    validator = EnhancedWorkflowValidator()
    
    # Perform enhanced validation
    validation_result = await validator.validate_workflow_state(state)
    
    # Update state with validation results
    state["validation_result"] = validation_result
    state["validation_passed"] = validation_result["validation_passed"]
    state["validation_errors"] = validation_result["errors"]
    state["validation_warnings"] = validation_result["warnings"]
    
    # Add rule application summary
    if validation_result["rule_applications"]:
        state["rule_application_summary"] = {
            "total_rules_applied": len(validation_result["rule_applications"]),
            "successful_applications": len([r for r in validation_result["rule_applications"] if r["success"]]),
            "categories_used": list(set(r["category"] for r in validation_result["rule_applications"]))
        }
    
    # Add recommendations if available
    if validation_result.get("recommendations"):
        state["validation_recommendations"] = validation_result["recommendations"]
    
    # Log validation outcome
    if validation_result["validation_passed"]:
        logger.info("Enhanced validation passed successfully")
    else:
        logger.warning(f"Enhanced validation failed with {len(validation_result['errors'])} errors")
    
    return state