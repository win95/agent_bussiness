# app/core/organization_config.py
"""
Department hierarchy and agent configuration for unified personnel system.
Defines organizational structure, naming patterns, and permissions.
"""

from typing import Dict, List, Any
from .neo4j_schemas_staff import StaffDepartment


# Department → Division configuration with naming patterns and permissions
DEPARTMENT_HIERARCHY = {
    StaffDepartment.HOUSEKEEPING: {
        "department_type": "operational",
        "divisions": [
            {
                "name": "room_attendants",
                "roles": ["room_attendant", "suite_specialist", "executive_floor"],
                "naming_pattern": "ra_agent_{sequence}",
                "display_pattern": "Room Attendant {sequence}",
                "default_skills": ["room_cleaning", "guest_interaction", "attention_to_detail", "safety_procedures"],
                "permissions": ["room_access", "cleaning_equipment", "guest_interaction", "linen_access"],
                "skill_levels": {"junior": 3, "senior": 2, "expert": 1}
            },
            {
                "name": "supervisors", 
                "roles": ["supervisor", "floor_manager"],
                "naming_pattern": "hk_supervisor_{sequence}",
                "display_pattern": "Housekeeping Supervisor {sequence}",
                "default_skills": ["team_management", "quality_control", "training", "scheduling", "inventory_management"],
                "permissions": ["room_access", "supervisory", "quality_control", "staff_management", "scheduling", "inventory_access"],
                "skill_levels": {"senior": 2, "expert": 1}
            },
            {
                "name": "specialists",
                "roles": ["laundry_specialist", "public_areas", "linen_manager"],
                "naming_pattern": "hk_specialist_{sequence}",
                "display_pattern": "HK Specialist {sequence}",
                "default_skills": ["laundry_operations", "public_space_maintenance", "inventory_management", "chemical_handling"],
                "permissions": ["laundry_access", "public_areas_access", "inventory_management", "chemical_handling", "equipment_rooms"],
                "skill_levels": {"junior": 1, "senior": 2, "expert": 1}
            }
        ]
    },
    
    StaffDepartment.FRONT_OFFICE: {
        "department_type": "operational",
        "divisions": [
            {
                "name": "check_in_out",
                "roles": ["check_in_agent", "check_out_agent", "guest_registration"],
                "naming_pattern": "fo_agent_{sequence}",
                "display_pattern": "Front Office Agent {sequence}",
                "default_skills": ["guest_registration", "payment_processing", "upselling", "customer_service", "multilingual"],
                "permissions": ["pms_access", "payment_processing", "guest_data_access", "check_in_system", "check_out_system"],
                "skill_levels": {"junior": 2, "senior": 2, "expert": 1}
            },
            {
                "name": "concierge",
                "roles": ["concierge", "bell_service", "guest_services"],
                "naming_pattern": "concierge_{sequence}",
                "display_pattern": "Concierge {sequence}",
                "default_skills": ["local_knowledge", "service_coordination", "reservation_management", "vendor_coordination", "problem_solving"],
                "permissions": ["concierge_system", "reservation_system", "vendor_coordination", "guest_transport", "activity_booking"],
                "skill_levels": {"junior": 1, "senior": 2, "expert": 1}
            }
        ]
    },
    
    StaffDepartment.MAINTENANCE: {
        "department_type": "operational",
        "divisions": [
            {
                "name": "technicians",
                "roles": ["general_technician", "hvac_specialist", "electrical", "plumbing"],
                "naming_pattern": "tech_{sequence}",
                "display_pattern": "Maintenance Technician {sequence}",
                "default_skills": ["electrical_systems", "hvac_maintenance", "plumbing", "safety_procedures", "equipment_repair", "preventive_maintenance"],
                "permissions": ["maintenance_access", "equipment_rooms", "safety_equipment", "tool_rooms", "electrical_rooms", "hvac_access"],
                "skill_levels": {"junior": 2, "senior": 2, "expert": 1}
            },
            {
                "name": "supervisors",
                "roles": ["maintenance_supervisor", "facility_manager"],
                "naming_pattern": "mt_supervisor_{sequence}",
                "display_pattern": "Maintenance Supervisor {sequence}",
                "default_skills": ["project_management", "safety_compliance", "vendor_management", "budget_management", "preventive_planning"],
                "permissions": ["facility_management", "safety_compliance", "vendor_contracts", "maintenance_budget", "project_authority"],
                "skill_levels": {"senior": 1, "expert": 1, "master": 1}
            }
        ]
    },
    
    StaffDepartment.FOOD_BEVERAGE: {
        "department_type": "service",
        "divisions": [
            {
                "name": "restaurant_service",
                "roles": ["server", "bartender", "host", "restaurant_supervisor"],
                "naming_pattern": "fb_server_{sequence}",
                "display_pattern": "F&B Server {sequence}",
                "default_skills": ["customer_service", "menu_knowledge", "upselling", "safety_certified", "alcohol_service", "table_management"],
                "permissions": ["pos_system", "alcohol_service", "food_handling", "dining_areas", "cash_handling"],
                "skill_levels": {"junior": 4, "senior": 2, "expert": 1}
            },
            {
                "name": "room_service",
                "roles": ["room_service_agent", "in_dining_coordinator"],
                "naming_pattern": "rs_agent_{sequence}",
                "display_pattern": "Room Service Agent {sequence}",
                "default_skills": ["in_room_dining", "tray_service", "guest_privacy", "upselling", "timing_coordination"],
                "permissions": ["room_access", "room_service_system", "food_handling", "guest_dining_access", "tray_equipment"],
                "skill_levels": {"junior": 2, "senior": 2, "expert": 1}
            },
            {
                "name": "kitchen",
                "roles": ["line_cook", "prep_cook", "kitchen_supervisor", "chef_de_partie"],
                "naming_pattern": "kitchen_{sequence}",
                "display_pattern": "Kitchen Staff {sequence}",
                "default_skills": ["food_preparation", "cooking_techniques", "food_safety", "kitchen_equipment", "plating", "inventory_control"],
                "permissions": ["kitchen_access", "food_storage", "cooking_equipment", "food_inventory", "health_compliance"],
                "skill_levels": {"junior": 3, "senior": 2, "expert": 1}
            }
        ]
    },
    
    StaffDepartment.MANAGEMENT: {
        "department_type": "executive",
        "divisions": [
            {
                "name": "department_heads",
                "roles": ["department_head", "operations_manager"],
                "naming_pattern": "mgr_{sequence}",
                "display_pattern": "Manager {sequence}",
                "default_skills": ["leadership", "financial_management", "strategic_planning", "staff_development", "performance_analysis", "cross_department_coordination"],
                "permissions": ["full_department_access", "staff_management", "budget_authority", "reporting", "scheduling_authority", "performance_reviews"],
                "skill_levels": {"senior": 2, "expert": 2, "master": 1}
            },
            {
                "name": "executive",
                "roles": ["general_manager", "assistant_manager", "executive_assistant"],
                "naming_pattern": "exec_{sequence}",
                "display_pattern": "Executive {sequence}",
                "default_skills": ["hotel_management", "strategic_leadership", "guest_relations", "business_development", "crisis_management", "legal_compliance"],
                "permissions": ["full_system_access", "all_departments", "policy_management", "legal_compliance", "budget_approval", "strategic_planning"],
                "skill_levels": {"expert": 1, "master": 2}
            }
        ]
    },
    
    StaffDepartment.SECURITY: {
        "department_type": "operational",
        "divisions": [
            {
                "name": "security_officers",
                "roles": ["security_guard", "patrol_supervisor"],
                "naming_pattern": "sec_guard_{sequence}",
                "display_pattern": "Security Officer {sequence}",
                "default_skills": ["security_protocols", "emergency_response", "surveillance", "access_control", "report_writing", "physical_intervention"],
                "permissions": ["security_access", "surveillance_systems", "emergency_equipment", "access_control_systems", "incident_reports", "guest_protection"],
                "skill_levels": {"junior": 3, "senior": 2, "expert": 1}
            },
            {
                "name": "surveillance",
                "roles": ["surveillance_operator", "security_coordinator"],
                "naming_pattern": "sec_surveillance_{sequence}",
                "display_pattern": "Security Operator {sequence}",
                "default_skills": ["camera_monitoring", "threat_assessment", "coordination", "emergency_communication", "incident_logging"],
                "permissions": ["surveillance_access", "monitoring_systems", "emergency_communication", "incident_logging", "security_coordination"],
                "skill_levels": {"junior": 2, "senior": 1, "expert": 1}
            }
        ]
    },
    
    StaffDepartment.SPA_WELLNESS: {
        "department_type": "service",
        "divisions": [
            {
                "name": "spa_therapists",
                "roles": ["massage_therapist", "esthetician", "wellness_coach"],
                "naming_pattern": "spa_therapist_{sequence}",
                "display_pattern": "Spa Therapist {sequence}",
                "default_skills": ["massage_techniques", "wellness_services", "customer_consultation", "treatment_planning", "sanitation_standards"],
                "permissions": ["spa_access", "treatment_rooms", "wellness_equipment", "product_inventory", "guest_privacy"],
                "skill_levels": {"junior": 2, "senior": 2, "expert": 1}
            },
            {
                "name": "fitness_staff",
                "roles": ["fitness_trainer", "pool_attendant", "gym_supervisor"],
                "naming_pattern": "fitness_{sequence}",
                "display_pattern": "Fitness Staff {sequence}",
                "default_skills": ["fitness_instruction", "safety_monitoring", "equipment_maintenance", "health_assessment", "emergency_response"],
                "permissions": ["fitness_center_access", "pool_access", "fitness_equipment", "first_aid_kits", "emergency_response"],
                "skill_levels": {"junior": 2, "senior": 1, "expert": 1}
            }
        ]
    },
    
    StaffDepartment.PROPERTY_MANAGEMENT: {
        "department_type": "executive",
        "divisions": [
            {
                "name": "property_managers",
                "roles": ["property_manager", "assistant_property_manager"],
                "naming_pattern": "pm_manager_{sequence}",
                "display_pattern": "Property Manager {sequence}",
                "default_skills": ["property_overview", "tenant_relations", "vendor_coordination", "financial_management", "lease_administration", "compliance_management"],
                "permissions": ["property_access", "tenant_data_access", "vendor_contracts", "lease_management", "financial_reports", "maintenance_approval"],
                "skill_levels": {"senior": 2, "expert": 1, "master": 1}
            },
            {
                "name": "maintenance_coordinators",
                "roles": ["maintenance_coordinator", "facility_manager"],
                "naming_pattern": "pm_maintenance_{sequence}",
                "display_pattern": "Maintenance Coordinator {sequence}",
                "default_skills": ["maintenance_coordination", "vendor_management", "preventive_maintenance", "budget_tracking", "safety_compliance"],
                "permissions": ["maintenance_access", "vendor_contracts", "work_order_approval", "budget_authority", "safety_inspection"],
                "skill_levels": {"junior": 1, "senior": 2, "expert": 1}
            }
        ]
    },
    
    StaffDepartment.LEASING: {
        "department_type": "operational",
        "divisions": [
            {
                "name": "leasing_agents",
                "roles": ["leasing_agent", "senior_leasing_agent", "leasing_consultant"],
                "naming_pattern": "la_agent_{sequence}",
                "display_pattern": "Leasing Agent {sequence}",
                "default_skills": ["apartment_tours", "lease_creation", "tenant_screening", "customer_service", "market_knowledge", "closing_techniques"],
                "permissions": ["property_access", "unit_access", "lease_creation", "tenant_screening", "application_processing", "showroom_access"],
                "skill_levels": {"junior": 2, "senior": 2, "expert": 1}
            },
            {
                "name": "lease_administration",
                "roles": ["lease_administrator", "lease_specialist"],
                "naming_pattern": "la_admin_{sequence}",
                "display_pattern": "Lease Administrator {sequence}",
                "default_skills": ["lease_processing", "document_management", "compliance", "tenant_communication", "renewal_management"],
                "permissions": ["lease_access", "document_management", "compliance_reporting", "tenant_communication", "renewal_processing"],
                "skill_levels": {"junior": 1, "senior": 2, "expert": 1}
            }
        ]
    },
    
    StaffDepartment.RESIDENTIAL_SERVICES: {
        "department_type": "service",
        "divisions": [
            {
                "name": "community_managers",
                "roles": ["community_manager", "resident_coordinator"],
                "naming_pattern": "rs_community_{sequence}",
                "display_pattern": "Community Manager {sequence}",
                "default_skills": ["community_building", "event_planning", "resident_relations", "conflict_resolution", "amenities_management"],
                "permissions": ["common_areas_access", "event_coordination", "resident_communication", "amenities_management", "community_budget"],
                "skill_levels": {"junior": 1, "senior": 2, "expert": 1}
            },
            {
                "name": "facility_coordinators",
                "roles": ["facility_coordinator", "amenities_manager"],
                "naming_pattern": "rs_facility_{sequence}",
                "display_pattern": "Facility Coordinator {sequence}",
                "default_skills": ["amenities_management", "facility_scheduling", "resident_services", "vendor_coordination", "space_management"],
                "permissions": ["facility_access", "amenities_booking", "vendor_coordination", "space_management", "equipment_rooms"],
                "skill_levels": {"junior": 2, "senior": 1, "expert": 1}
            },
            {
                "name": "residential_security",
                "roles": ["security_officer", "building_access_manager"],
                "naming_pattern": "rs_security_{sequence}",
                "display_pattern": "Residential Security {sequence}",
                "default_skills": ["building_access", "resident_safety", "emergency_response", "surveillance", "visitor_management"],
                "permissions": ["building_access", "security_systems", "emergency_equipment", "visitor_management", "incident_reports"],
                "skill_levels": {"junior": 2, "senior": 1, "expert": 1}
            }
        ]
    }
}


# Role-based task mapping for workflow routing
ROLE_TASK_MAPPING = {
    "room_attendant": ["room_cleaning", "guest_request_room", "maintenance_report"],
    "suite_specialist": ["luxury_room_preparation", "vip_guest_services", "executive_floor_management"],
    "supervisor": ["team_coordination", "quality_inspection", "staff_training", "incident_resolution"],
    "check_in_agent": ["guest_check_in", "registration", "payment_processing", "room_assignment"],
    "check_out_agent": ["guest_check_out", "final_charges", "room_inspection", "feedback_collection"],
    "concierge": ["guest_services", "local_recommendations", "transportation", "activity_booking", "problem_resolution"],
    "technician": ["maintenance_repair", "preventive_maintenance", "equipment_inspection", "emergency_maintenance"],
    "server": ["table_service", "order_taking", "upselling", "customer_service", "payment_processing"],
    "bartender": ["beverage_service", "mixology", "inventory_management", "customer_interaction"],
    "room_service_agent": ["in_room_dining", "tray_delivery", "order_coordination", "guest_privacy_maintenance"],
    "security_guard": ["patrol", "access_control", "emergency_response", "incident_response"],
    "massage_therapist": ["wellness_treatments", "guest_consultation", "treatment_planning", "sanitation"],
    "fitness_trainer": ["fitness_instruction", "safety_monitoring", "health_assessment", "program_design"],
    # Apartment-specific role mappings
    "property_manager": ["property_overview", "tenant_relations", "lease_management", "vendor_coordination", "maintenance_approval", "financial_reporting"],
    "leasing_agent": ["apartment_tours", "lease_application", "tenant_screening", "market_analysis", "closing_process"],
    "maintenance_coordinator": ["maintenance_coordination", "vendor_management", "work_order_approval", "preventive_maintenance", "facility_inspection"],
    "community_manager": ["community_events", "resident_relations", "amenities_management", "conflict_resolution", "resident_communication"],
    "facility_coordinator": ["facility_booking", "amenities_scheduling", "space_management", "vendor_coordination", "resident_services"],
    "lease_administrator": ["lease_processing", "document_management", "compliance_checking", "renewal_management", "tenant_communication"]
}


# Skill requirements for different task types
TASK_SKILL_REQUIREMENTS = {
    "room_cleaning": {
        "required_skills": ["room_cleaning", "attention_to_detail"],
        "preferred_skills": ["safety_procedures", "guest_interaction"],
        "min_skill_level": "junior",
        "preferred_skill_level": "senior"
    },
    "luxury_room_preparation": {
        "required_skills": ["room_cleaning", "attention_to_detail", "guest_interaction"],
        "preferred_skills": ["vip_services", "executive_floor_management"],
        "min_skill_level": "senior",
        "preferred_skill_level": "expert"
    },
    "guest_check_in": {
        "required_skills": ["guest_registration", "customer_service"],
        "preferred_skills": ["multilingual", "upselling", "payment_processing"],
        "min_skill_level": "junior",
        "preferred_skill_level": "senior"
    },
    "maintenance_repair": {
        "required_skills": ["electrical_systems", "equipment_repair"],
        "preferred_skills": ["preventive_maintenance", "safety_procedures"],
        "min_skill_level": "senior",
        "preferred_skill_level": "expert"
    },
    "guest_services": {
        "required_skills": ["local_knowledge", "service_coordination"],
        "preferred_skills": ["problem_solving", "vendor_coordination", "multilingual"],
        "min_skill_level": "senior",
        "preferred_skill_level": "expert"
    },
    # Apartment-specific task skill requirements
    "apartment_tours": {
        "required_skills": ["apartment_tours", "customer_service"],
        "preferred_skills": ["market_knowledge", "closing_techniques", "customer_service"],
        "min_skill_level": "junior",
        "preferred_skill_level": "senior"
    },
    "lease_application": {
        "required_skills": ["lease_creation", "application_processing"],
        "preferred_skills": ["tenant_screening", "market_knowledge", "document_management"],
        "min_skill_level": "junior",
        "preferred_skill_level": "senior"
    },
    "tenant_screening": {
        "required_skills": ["tenant_screening", "compliance_management"],
        "preferred_skills": ["background_checking", "financial_analysis", "risk_assessment"],
        "min_skill_level": "senior",
        "preferred_skill_level": "expert"
    },
    "maintenance_coordination": {
        "required_skills": ["maintenance_coordination", "vendor_management"],
        "preferred_skills": ["preventive_maintenance", "budget_tracking", "safety_compliance"],
        "min_skill_level": "senior",
        "preferred_skill_level": "expert"
    },
    "community_events": {
        "required_skills": ["event_planning", "resident_relations"],
        "preferred_skills": ["community_building", "conflict_resolution", "amenities_management"],
        "min_skill_level": "junior",
        "preferred_skill_level": "senior"
    },
    "lease_renewal": {
        "required_skills": ["renewal_management", "tenant_communication"],
        "preferred_skills": ["market_analysis", "financial_management", "customer_retention"],
        "min_skill_level": "senior",
        "preferred_skill_level": "expert"
    }
}


# Default agent counts for production initialization
PRODUCTION_AGENT_COUNTS = {
    "small_hotel": {"agents_per_division": 2, "management_scaling": 0.5},
    "medium_hotel": {"agents_per_division": 3, "management_scaling": 0.7},
    "large_hotel": {"agents_per_division": 5, "management_scaling": 1.0},
    "resort": {"agents_per_division": 8, "management_scaling": 1.5},
    # Apartment-specific configurations
    "small_apartment_complex": {"agents_per_division": 2, "management_scaling": 0.5},
    "medium_apartment_complex": {"agents_per_division": 3, "management_scaling": 0.7},
    "large_apartment_complex": {"agents_per_division": 5, "management_scaling": 1.0},
    "mixed_use_property": {"agents_per_division": 4, "management_scaling": 0.8}
}


def get_division_config(department: StaffDepartment, division: str) -> Dict[str, Any]:
    """Get division configuration for department"""
    if department not in DEPARTMENT_HIERARCHY:
        raise ValueError(f"Unknown department: {department}")
    
    for div_config in DEPARTMENT_HIERARCHY[department]["divisions"]:
        if div_config["name"] == division:
            return div_config
    
    raise ValueError(f"Division '{division}' not found in department '{department}'")


def get_skill_distribution(division_config: Dict[str, Any], total_agents: int) -> Dict[str, int]:
    """Calculate skill level distribution for division"""
    skill_levels = division_config.get("skill_levels", {"junior": total_agents})
    
    # Normalize to match total_agents if needed
    total_configured = sum(skill_levels.values())
    if total_configured == 0:
        return {"junior": total_agents}
    
    if total_configured != total_agents:
        scaling_factor = total_agents / total_configured
        return {level: int(count * scaling_factor) for level, count in skill_levels.items()}
    
    return skill_levels


def get_role_for_task(task_type: str) -> List[str]:
    """Get preferred roles for a specific task type"""
    roles = []
    for role, tasks in ROLE_TASK_MAPPING.items():
        if task_type in tasks:
            roles.append(role)
    return roles


def calculate_skill_match_score(
    agent_skills: List[str], 
    task_requirements: Dict[str, Any]
) -> float:
    """Calculate skill match score for agent vs task"""
    
    required_skills = task_requirements.get("required_skills", [])
    preferred_skills = task_requirements.get("preferred_skills", [])
    
    if not required_skills:
        return 1.0  # Task has no skill requirements
    
    # Check required skills
    required_met = sum(1 for skill in required_skills if skill in agent_skills)
    required_score = required_met / len(required_skills) if required_skills else 1.0
    
    # Check preferred skills
    preferred_met = sum(1 for skill in preferred_skills if skill in agent_skills)
    preferred_score = preferred_met / len(preferred_skills) if preferred_skills else 0.0
    
    # Weighted average (70% required, 30% preferred)
    total_score = (required_score * 0.7) + (preferred_score * 0.3)
    
    return min(total_score, 1.0)