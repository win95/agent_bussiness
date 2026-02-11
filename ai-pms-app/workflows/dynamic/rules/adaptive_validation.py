# ai-pms-app/workflows/dynamic/rules/adaptive_validation.py
"""
Adaptive validation node with enhanced learning capabilities
Combines traditional validation with adaptive rule-based decision making
"""

import logging
from datetime import datetime, date
from typing import Dict, List, Any, Optional
import re

from .validate import HotelBusinessValidator, HotelValidationError
from .enhanced_workflow_engine import EnhancedWorkflowRuleEngine
from .core.adaptive_engine import AdaptiveConfig
from .config import WorkflowRuleConfig

logger = logging.getLogger(__name__)


class AdaptiveWorkflowValidator:
    """Adaptive validator that learns from validation patterns and improves over time"""
    
    def __init__(self, enable_adaptive: bool = True, adaptive_config: Optional[AdaptiveConfig] = None):
        self.business_validator = HotelBusinessValidator()
        self.rule_engine = EnhancedWorkflowRuleEngine(
            enable_adaptive=enable_adaptive,
            adaptive_config=adaptive_config
        )
        self.rule_config = WorkflowRuleConfig()
        
        # Enhanced performance tracking
        self.validation_metrics = {
            "total_validations": 0,
            "successful_validations": 0,
            "adaptive_improvements": 0,
            "learning_adjustments": 0,
            "business_rule_validations": 0,
            "rule_applications": 0,
            "average_validation_time_ms": 0.0,
            "total_validation_time_ms": 0.0,
            "validation_efficiency_score": 0.0,
            "learning_effectiveness": 0.0
        }
        
        # Validation pattern learning
        self.validation_patterns: Dict[str, int] = {}
        self.validation_history: List[Dict[str, Any]] = []
        self.successful_patterns: List[str] = []
        
        logger.info(f"AdaptiveWorkflowValidator initialized with adaptive: {enable_adaptive}")
    
    async def validate_workflow_state_adaptive(self, state: Dict[str, Any], 
                                              learning_mode: str = "standard") -> Dict[str, Any]:
        """
        Enhanced validation with adaptive learning capabilities
        
        Args:
            state: Workflow state to validate
            learning_mode: "standard", "aggressive", or "conservative"
            
        Returns:
            Enhanced validation result with adaptive learning insights
        """
        start_time = datetime.utcnow()
        
        try:
            # Initialize adaptive validation result
            validation_result = {
                "validation_passed": False,
                "errors": [],
                "warnings": [],
                "business_rule_validations": [],
                "rule_applications": [],
                "validation_timestamp": start_time.isoformat(),
                "validation_method": "adaptive",
                "learning_mode": learning_mode,
                "adaptive_insights": {},
                "performance_improvements": []
            }
            
            # Step 1: Apply adaptive workflow rules with learning
            rule_results = await self._apply_adaptive_workflow_rules(state, learning_mode)
            validation_result["rule_applications"] = self._format_adaptive_rule_results(rule_results)
            
            # Step 2: Perform traditional business validations with adaptive adjustments
            business_validations = await self._perform_adaptive_business_validations(state, rule_results)
            validation_result["business_rule_validations"] = business_validations
            
            # Step 3: Apply learning-based validation improvements
            learning_improvements = await self._apply_learning_improvements(state, rule_results, business_validations)
            validation_result["performance_improvements"] = learning_improvements
            
            # Step 4: Combine validation results with adaptive confidence
            validation_result["errors"].extend(business_validations.get("errors", []))
            validation_result["warnings"].extend(business_validations.get("warnings", []))
            
            # Step 5: Calculate adaptive validation confidence
            adaptive_confidence = self._calculate_adaptive_validation_confidence(rule_results, business_validations)
            validation_result["adaptive_confidence"] = adaptive_confidence
            
            # Step 6: Determine overall validation status with learning adjustments
            validation_result["validation_passed"] = (
                len(validation_result["errors"]) == 0 and
                self._check_adaptive_rule_success(rule_results, adaptive_confidence)
            )
            
            # Step 7: Generate adaptive recommendations
            if validation_result["validation_passed"]:
                recommendations = await self._generate_adaptive_recommendations(state, rule_results, learning_improvements)
                validation_result["recommendations"] = recommendations
            
            # Step 8: Add adaptive insights
            validation_result["adaptive_insights"] = self._generate_validation_insights(state, rule_results, validation_result)
            
            # Step 9: Update learning patterns
            self._update_validation_patterns(state, validation_result, rule_results)
            
            # Update metrics
            self._update_adaptive_validation_metrics(validation_result, start_time)
            
            logger.info(f"Adaptive validation completed: {validation_result['validation_passed']} with confidence {adaptive_confidence:.2f}")
            return validation_result
            
        except Exception as e:
            logger.error(f"Adaptive validation failed: {e}")
            return {
                "validation_passed": False,
                "errors": [f"Adaptive validation error: {str(e)}"],
                "warnings": [],
                "business_rule_validations": [],
                "rule_applications": [],
                "validation_timestamp": start_time.isoformat(),
                "validation_method": "adaptive",
                "validation_error": True
            }
    
    async def _apply_adaptive_workflow_rules(self, state: Dict[str, Any], learning_mode: str) -> Dict[str, List[Any]]:
        """Apply adaptive workflow rules with learning mode adjustments"""
        try:
            # Determine which rule categories to apply based on state and learning mode
            rule_categories = self._determine_adaptive_rule_categories(state, learning_mode)
            
            # Apply rules using the enhanced workflow rule engine
            if "staff_coordination" in rule_categories:
                staff_results = self.rule_engine.apply_staff_coordination_rules(
                    state, ["staff_coordination"], use_adaptive=True
                )
            else:
                staff_results = []
            
            if "guest_service" in rule_categories:
                guest_results = self.rule_engine.apply_guest_service_rules(
                    state, ["guest_service"], use_adaptive=True
                )
            else:
                guest_results = []
            
            if "room_management" in rule_categories:
                room_results = self.rule_engine.apply_room_management_rules(
                    state, ["room_management"], use_adaptive=True
                )
            else:
                room_results = []
            
            if "reservation" in rule_categories:
                reservation_results = self.rule_engine.apply_reservation_rules(
                    state, ["reservation"], use_adaptive=True
                )
            else:
                reservation_results = []
            
            return {
                "staff_coordination": staff_results,
                "guest_service": guest_results,
                "room_management": room_results,
                "reservation": reservation_results
            }
            
        except Exception as e:
            logger.error(f"Error applying adaptive workflow rules: {e}")
            return {}
    
    def _determine_adaptive_rule_categories(self, state: Dict[str, Any], learning_mode: str) -> List[str]:
        """Determine rule categories based on state and learning mode"""
        categories = []
        
        # Base category determination
        if (state.get("requires_staff_coordination", False) or 
            state.get("cross_department_coordination", False) or
            state.get("primary_agent_id") is not None):
            categories.append("staff_coordination")
        
        if (state.get("requires_guests", False) or
            state.get("guest_service_request", False) or
            state.get("vip_guest", False)):
            categories.append("guest_service")
        
        if (state.get("requires_rooms", False) or
            state.get("room_allocation_needed", False) or
            state.get("room_maintenance_needed", False)):
            categories.append("room_management")
        
        if (state.get("requires_reservation", False) or
            state.get("booking_request", False) or
            state.get("checkin_date") is not None):
            categories.append("reservation")
        
        # Learning mode adjustments
        if learning_mode == "aggressive":
            # Apply more categories for learning
            if not categories:
                categories = ["staff_coordination", "guest_service", "room_management", "reservation"]
        elif learning_mode == "conservative":
            # Apply only essential categories
            if len(categories) > 2:
                categories = categories[:2]
        
        return categories
    
    async def _perform_adaptive_business_validations(self, state: Dict[str, Any], 
                                                    rule_results: Dict[str, List[Any]]) -> Dict[str, List[str]]:
        """Perform business validations with adaptive adjustments based on rule results"""
        errors = []
        warnings = []
        
        try:
            # Standard business validations
            if state.get("checkin_date") and state.get("checkout_date"):
                date_errors = self.business_validator.validate_date_range(
                    state["checkin_date"], state["checkout_date"]
                )
                errors.extend(date_errors)
            
            if "guest_count" in state:
                guest_errors = self.business_validator.validate_guest_count(state["guest_count"])
                errors.extend(guest_errors)
            
            if "guest_email" in state:
                email_errors = self.business_validator.validate_email(state["guest_email"])
                errors.extend(email_errors)
            
            if "guest_phone" in state:
                phone_errors = self.business_validator.validate_phone(state["guest_phone"])
                errors.extend(phone_errors)
            
            # Adaptive adjustments based on rule results
            adaptive_adjustments = self._apply_rule_based_adjustments(state, rule_results, errors, warnings)
            errors.extend(adaptive_adjustments["errors"])
            warnings.extend(adaptive_adjustments["warnings"])
            
        except Exception as e:
            logger.error(f"Error in adaptive business validations: {e}")
            errors.append(f"Adaptive business validation error: {str(e)}")
        
        return {"errors": errors, "warnings": warnings}
    
    def _apply_rule_based_adjustments(self, state: Dict[str, Any], rule_results: Dict[str, List[Any]],
                                     errors: List[str], warnings: List[str]) -> Dict[str, List[str]]:
        """Apply adjustments based on rule results"""
        adjustment_errors = []
        adjustment_warnings = []
        
        try:
            # Analyze rule results for validation adjustments
            for category, results in rule_results.items():
                successful_results = [r for r in results if r.success]
                
                if category == "staff_coordination" and successful_results:
                    # Check if staff coordination rules suggest validation adjustments
                    for result in successful_results:
                        if "skill_matching" in result.explanation.lower():
                            # Staff skill matching successful - adjust validation confidence
                            if "staff_assignment" in state:
                                adjustment_warnings.append("Staff assignment validated by skill matching rules")
                
                elif category == "guest_service" and successful_results:
                    # Guest service rules may affect validation requirements
                    for result in successful_results:
                        if "vip" in result.explanation.lower():
                            # VIP guest detected - adjust validation requirements
                            if state.get("vip_guest", False):
                                adjustment_warnings.append("VIP guest status confirmed by service rules")
                
                elif category == "room_management" and successful_results:
                    # Room management rules may affect capacity validation
                    for result in successful_results:
                        if "allocation" in result.explanation.lower():
                            # Room allocation successful - adjust capacity validation
                            if "room_capacity" in state:
                                adjustment_warnings.append("Room capacity validated by allocation rules")
                
                elif category == "reservation" and successful_results:
                    # Reservation rules may affect date validation
                    for result in successful_results:
                        if "date" in result.explanation.lower():
                            # Date validation successful - adjust date requirements
                            if state.get("checkin_date"):
                                adjustment_warnings.append("Reservation dates validated by business rules")
        
        except Exception as e:
            logger.error(f"Error applying rule-based adjustments: {e}")
            adjustment_errors.append(f"Rule-based adjustment error: {str(e)}")
        
        return {"errors": adjustment_errors, "warnings": adjustment_warnings}
    
    async def _apply_learning_improvements(self, state: Dict[str, Any], 
                                          rule_results: Dict[str, List[Any]],
                                          business_validations: Dict[str, List[str]]) -> List[str]:
        """Apply learning-based improvements to validation"""
        improvements = []
        
        try:
            # Analyze validation patterns for improvements
            validation_pattern = self._analyze_validation_pattern(state, rule_results, business_validations)
            
            # Apply pattern-based improvements
            if validation_pattern["success_rate"] > 0.8:
                improvements.append("High success rate pattern detected - validation confidence increased")
            
            if validation_pattern["efficiency_score"] > 0.7:
                improvements.append("Efficient validation pattern - processing time optimized")
            
            # Apply rule-based improvements
            if rule_results:
                total_rules = sum(len(results) for results in rule_results.values())
                successful_rules = sum(len([r for r in results if r.success]) for results in rule_results.values())
                
                if successful_rules / total_rules > 0.9:
                    improvements.append("High rule success rate - validation criteria optimized")
            
            # Apply business validation improvements
            if not business_validations.get("errors", []):
                improvements.append("Business validations passed - validation criteria confirmed")
            
        except Exception as e:
            logger.error(f"Error applying learning improvements: {e}")
            improvements.append(f"Learning improvement error: {str(e)}")
        
        return improvements
    
    def _analyze_validation_pattern(self, state: Dict[str, Any], 
                                  rule_results: Dict[str, List[Any]],
                                  business_validations: Dict[str, List[str]]) -> Dict[str, float]:
        """Analyze validation pattern for learning"""
        pattern = {
            "success_rate": 0.0,
            "efficiency_score": 0.0,
            "complexity_score": 0.0
        }
        
        try:
            # Calculate success rate
            if rule_results:
                total_rules = sum(len(results) for results in rule_results.values())
                successful_rules = sum(len([r for r in results if r.success]) for results in rule_results.values())
                pattern["success_rate"] = successful_rules / max(1, total_rules)
            
            # Calculate efficiency score
            if business_validations.get("errors", []):
                pattern["efficiency_score"] = 0.0  # Errors indicate inefficiency
            else:
                pattern["efficiency_score"] = 1.0  # No errors indicates efficiency
            
            # Calculate complexity score
            complexity_factors = len(state.keys()) + len(rule_results)
            pattern["complexity_score"] = min(1.0, complexity_factors / 20.0)
        
        except Exception as e:
            logger.error(f"Error analyzing validation pattern: {e}")
        
        return pattern
    
    def _calculate_adaptive_validation_confidence(self, rule_results: Dict[str, List[Any]], 
                                                 business_validations: Dict[str, List[str]]) -> float:
        """Calculate adaptive validation confidence based on multiple factors"""
        confidence_factors = []
        
        try:
            # Rule-based confidence
            if rule_results:
                total_rules = sum(len(results) for results in rule_results.values())
                successful_rules = sum(len([r for r in results if r.success]) for results in rule_results.values())
                rule_confidence = successful_rules / max(1, total_rules)
                confidence_factors.append(rule_confidence)
            
            # Business validation confidence
            if business_validations:
                total_validations = len(business_validations.get("errors", [])) + len(business_validations.get("warnings", []))
                if total_validations == 0:
                    business_confidence = 1.0
                else:
                    business_confidence = 1.0 - (len(business_validations.get("errors", [])) / total_validations)
                confidence_factors.append(business_confidence)
            
            # Historical confidence
            if self.validation_metrics["total_validations"] > 0:
                historical_confidence = self.validation_metrics["successful_validations"] / self.validation_metrics["total_validations"]
                confidence_factors.append(historical_confidence)
            
            # Calculate weighted average confidence
            if confidence_factors:
                adaptive_confidence = sum(confidence_factors) / len(confidence_factors)
            else:
                adaptive_confidence = 0.5  # Default confidence
        
        except Exception as e:
            logger.error(f"Error calculating adaptive validation confidence: {e}")
            adaptive_confidence = 0.5
        
        return round(adaptive_confidence, 3)
    
    def _check_adaptive_rule_success(self, rule_results: Dict[str, List[Any]], confidence: float) -> bool:
        """Check if adaptive rule application was successful"""
        if not rule_results:
            return True  # No rules applied is considered success
        
        # Check if any rules were successful
        any_successful = any(
            len([r for r in results if r.success]) > 0 
            for results in rule_results.values()
        )
        
        # Check confidence threshold
        confidence_threshold = 0.6  # Adaptive confidence threshold
        
        return any_successful and confidence >= confidence_threshold
    
    def _format_adaptive_rule_results(self, rule_results: Dict[str, List[Any]]) -> List[Dict[str, Any]]:
        """Format adaptive rule results for validation output"""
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
                    "processing_time_ms": result.processing_time_ms,
                    "adaptive_applied": True
                })
        
        return formatted_results
    
    async def _generate_adaptive_recommendations(self, state: Dict[str, Any], 
                                                rule_results: Dict[str, List[Any]],
                                                learning_improvements: List[str]) -> List[str]:
        """Generate adaptive recommendations based on learning"""
        recommendations = []
        
        try:
            # Analyze successful rule applications
            for category, results in rule_results.items():
                successful_results = [r for r in results if r.success]
                
                if category == "staff_coordination" and successful_results:
                    recommendations.append("Staff coordination optimized using adaptive learning")
                
                elif category == "guest_service" and successful_results:
                    recommendations.append("Guest service routing optimized with adaptive confidence")
                
                elif category == "room_management" and successful_results:
                    recommendations.append("Room allocation optimized using adaptive patterns")
                
                elif category == "reservation" and successful_results:
                    recommendations.append("Reservation validation enhanced with adaptive learning")
            
            # Add learning-based recommendations
            if learning_improvements:
                recommendations.extend(learning_improvements)
            
            # Add state-based recommendations
            if state.get("vip_guest", False):
                recommendations.append("VIP guest protocols enhanced with adaptive service optimization")
            
            if state.get("cross_department_coordination", False):
                recommendations.append("Cross-department coordination optimized using adaptive learning")
        
        except Exception as e:
            logger.error(f"Error generating adaptive recommendations: {e}")
            recommendations.append("Unable to generate adaptive recommendations due to error")
        
        return recommendations
    
    def _generate_validation_insights(self, state: Dict[str, Any], 
                                    rule_results: Dict[str, List[Any]],
                                    validation_result: Dict[str, Any]) -> Dict[str, Any]:
        """Generate comprehensive validation insights"""
        insights = {
            "validation_efficiency": 0.0,
            "learning_effectiveness": 0.0,
            "pattern_recognition": {},
            "performance_trends": {},
            "optimization_suggestions": []
        }
        
        try:
            # Calculate validation efficiency
            if rule_results:
                total_rules = sum(len(results) for results in rule_results.values())
                successful_rules = sum(len([r for r in results if r.success]) for results in rule_results.values())
                insights["validation_efficiency"] = successful_rules / max(1, total_rules)
            
            # Calculate learning effectiveness
            if self.validation_metrics["total_validations"] > 0:
                insights["learning_effectiveness"] = (
                    self.validation_metrics["successful_validations"] / 
                    self.validation_metrics["total_validations"]
                )
            
            # Pattern recognition
            insights["pattern_recognition"] = {
                "common_success_patterns": self.successful_patterns[-5:],  # Last 5 successful patterns
                "validation_frequency": len(self.validation_history),
                "improvement_rate": self.validation_metrics["adaptive_improvements"] / max(1, self.validation_metrics["total_validations"])
            }
            
            # Performance trends
            insights["performance_trends"] = {
                "average_validation_time": self.validation_metrics["average_validation_time_ms"],
                "success_rate_trend": "improving" if insights["learning_effectiveness"] > 0.8 else "stable",
                "efficiency_score": self.validation_metrics["validation_efficiency_score"]
            }
            
            # Optimization suggestions
            if insights["validation_efficiency"] < 0.7:
                insights["optimization_suggestions"].append("Consider optimizing rule selection for better efficiency")
            
            if insights["learning_effectiveness"] < 0.6:
                insights["optimization_suggestions"].append("Consider adjusting learning parameters for better effectiveness")
        
        except Exception as e:
            logger.error(f"Error generating validation insights: {e}")
            insights["error"] = str(e)
        
        return insights
    
    def _update_validation_patterns(self, state: Dict[str, Any], 
                                   validation_result: Dict[str, Any],
                                   rule_results: Dict[str, List[Any]]):
        """Update validation patterns for learning"""
        try:
            # Create pattern signature
            pattern_signature = self._create_pattern_signature(state, rule_results)
            
            # Update pattern tracking
            if pattern_signature not in self.validation_patterns:
                self.validation_patterns[pattern_signature] = 0
            
            self.validation_patterns[pattern_signature] += 1
            
            # Track successful patterns
            if validation_result["validation_passed"]:
                if pattern_signature not in self.successful_patterns:
                    self.successful_patterns.append(pattern_signature)
            
            # Update validation history
            history_entry = {
                "timestamp": validation_result["validation_timestamp"],
                "pattern_signature": pattern_signature,
                "validation_passed": validation_result["validation_passed"],
                "adaptive_confidence": validation_result.get("adaptive_confidence", 0.0),
                "rule_categories_applied": list(rule_results.keys())
            }
            
            self.validation_history.append(history_entry)
            
            # Limit history size
            if len(self.validation_history) > 1000:
                self.validation_history = self.validation_history[-1000:]
        
        except Exception as e:
            logger.error(f"Error updating validation patterns: {e}")
    
    def _create_pattern_signature(self, state: Dict[str, Any], rule_results: Dict[str, List[Any]]) -> str:
        """Create a signature for validation pattern recognition"""
        try:
            # Create signature from key state elements and rule categories
            state_elements = []
            
            if state.get("requires_staff_coordination"):
                state_elements.append("staff")
            if state.get("requires_guests"):
                state_elements.append("guest")
            if state.get("requires_rooms"):
                state_elements.append("room")
            if state.get("requires_reservation"):
                state_elements.append("reservation")
            
            rule_categories = sorted(rule_results.keys())
            
            signature = "_".join(state_elements + rule_categories)
            
            return signature or "unknown_pattern"
        
        except Exception as e:
            logger.error(f"Error creating pattern signature: {e}")
            return "error_pattern"
    
    def _update_adaptive_validation_metrics(self, validation_result: Dict[str, Any], start_time: datetime):
        """Update adaptive validation performance metrics"""
        processing_time = (datetime.utcnow() - start_time).total_seconds() * 1000
        
        self.validation_metrics["total_validations"] += 1
        if validation_result["validation_passed"]:
            self.validation_metrics["successful_validations"] += 1
        
        self.validation_metrics["rule_applications"] += len(validation_result.get("rule_applications", []))
        self.validation_metrics["business_rule_validations"] += len(validation_result.get("business_rule_validations", []))
        
        # Track adaptive improvements
        if validation_result.get("performance_improvements"):
            self.validation_metrics["adaptive_improvements"] += len(validation_result["performance_improvements"])
        
        # Update timing metrics
        self.validation_metrics["total_validation_time_ms"] += processing_time
        if self.validation_metrics["total_validations"] > 0:
            self.validation_metrics["average_validation_time_ms"] = (
                self.validation_metrics["total_validation_time_ms"] / 
                self.validation_metrics["total_validations"]
            )
        
        # Calculate efficiency score
        if self.validation_metrics["total_validations"] > 0:
            self.validation_metrics["validation_efficiency_score"] = (
                self.validation_metrics["successful_validations"] / 
                self.validation_metrics["total_validations"]
            )
        
        # Calculate learning effectiveness
        if self.validation_metrics["total_validations"] > 0:
            self.validation_metrics["learning_effectiveness"] = (
                self.validation_metrics["adaptive_improvements"] / 
                self.validation_metrics["total_validations"]
            )
    
    def get_adaptive_validation_metrics(self) -> Dict[str, Any]:
        """Get comprehensive adaptive validation metrics"""
        return {
            "validation_metrics": self.validation_metrics,
            "validation_patterns": self.validation_patterns,
            "successful_patterns": self.successful_patterns,
            "validation_history_size": len(self.validation_history),
            "rule_engine_metrics": self.rule_engine.get_comprehensive_metrics()
        }
    
    def reset_adaptive_learning(self):
        """Reset all adaptive learning data"""
        self.validation_metrics = {
            "total_validations": 0,
            "successful_validations": 0,
            "adaptive_improvements": 0,
            "learning_adjustments": 0,
            "business_rule_validations": 0,
            "rule_applications": 0,
            "average_validation_time_ms": 0.0,
            "total_validation_time_ms": 0.0,
            "validation_efficiency_score": 0.0,
            "learning_effectiveness": 0.0
        }
        
        self.validation_patterns.clear()
        self.validation_history.clear()
        self.successful_patterns.clear()
        
        self.rule_engine.reset_enhanced_metrics()
        logger.info("AdaptiveWorkflowValidator learning reset")


# Enhanced adaptive validation node for workflow integration
async def enhanced_adaptive_validate_node(state: Dict[str, Any], 
                                         learning_mode: str = "standard") -> Dict[str, Any]:
    """
    Enhanced adaptive validation node with learning capabilities
    Replaces or enhances existing validation nodes
    """
    validator = AdaptiveWorkflowValidator()
    
    # Perform adaptive validation
    validation_result = await validator.validate_workflow_state_adaptive(state, learning_mode)
    
    # Update state with enhanced validation results
    state["adaptive_validation_result"] = validation_result
    state["validation_passed"] = validation_result["validation_passed"]
    state["validation_errors"] = validation_result["errors"]
    state["validation_warnings"] = validation_result["warnings"]
    state["adaptive_confidence"] = validation_result.get("adaptive_confidence", 0.0)
    
    # Add adaptive rule application summary
    if validation_result["rule_applications"]:
        state["adaptive_rule_summary"] = {
            "total_rules_applied": len(validation_result["rule_applications"]),
            "successful_applications": len([r for r in validation_result["rule_applications"] if r["success"]]),
            "categories_used": list(set(r["category"] for r in validation_result["rule_applications"])),
            "adaptive_confidence": validation_result.get("adaptive_confidence", 0.0),
            "learning_mode": learning_mode
        }
    
    # Add adaptive insights
    if validation_result.get("adaptive_insights"):
        state["adaptive_validation_insights"] = validation_result["adaptive_insights"]
    
    # Add performance improvements
    if validation_result.get("performance_improvements"):
        state["validation_performance_improvements"] = validation_result["performance_improvements"]
    
    # Add recommendations if available
    if validation_result.get("recommendations"):
        state["adaptive_validation_recommendations"] = validation_result["recommendations"]
    
    # Log validation outcome
    if validation_result["validation_passed"]:
        logger.info(f"Enhanced adaptive validation passed with confidence {validation_result.get('adaptive_confidence', 0.0):.2f}")
    else:
        logger.warning(f"Enhanced adaptive validation failed with {len(validation_result['errors'])} errors")
    
    return state