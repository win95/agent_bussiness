"""
Department Code Mapping Utilities
Provides mapping between 2-letter department codes and department types
Integrates with existing department system
"""

from typing import Optional, Dict, List
from models.core.staff.department import DepartmentType
from models.domain.staff_agent import Department as DomainDepartment


class DepartmentCodes:
    """Constants for 2-letter department codes"""
    
    # Hotel Operations - Core Departments
    FD = "FD"  # Front Desk
    HK = "HK"  # Housekeeping
    MT = "MT"  # Maintenance
    FB = "FB"  # Food & Beverage
    SEC = "SEC"  # Security
    MG = "MG"  # Management
    CONC = "CONC"  # Concierge
    
    # Extended Operations
    HR = "HR"  # Human Resources
    FN = "FN"  # Finance
    MK = "MK"  # Marketing
    IT = "IT"  # Information Technology
    RES = "RES"  # Reservations


# Mapping from 2-letter codes to DepartmentType enum (using core model)
DEPARTMENT_CODE_MAPPING = {
    DepartmentCodes.FD: DepartmentType.FRONT_OFFICE,
    DepartmentCodes.HK: DepartmentType.HOUSEKEEPING,
    DepartmentCodes.MT: DepartmentType.MAINTENANCE,
    DepartmentCodes.FB: DepartmentType.FOOD_BEVERAGE,
    DepartmentCodes.SEC: DepartmentType.SECURITY,
    DepartmentCodes.MG: DepartmentType.MANAGEMENT,
    DepartmentCodes.HR: DepartmentType.HR,
    DepartmentCodes.FN: DepartmentType.FINANCE,
    DepartmentCodes.MK: DepartmentType.MARKETING,
    DepartmentCodes.IT: DepartmentType.IT,
}

# Reverse mapping from DepartmentType to 2-letter codes
DEPARTMENT_TYPE_TO_CODE = {
    DepartmentType.FRONT_OFFICE: DepartmentCodes.FD,
    DepartmentType.HOUSEKEEPING: DepartmentCodes.HK,
    DepartmentType.MAINTENANCE: DepartmentCodes.MT,
    DepartmentType.FOOD_BEVERAGE: DepartmentCodes.FB,
    DepartmentType.SECURITY: DepartmentCodes.SEC,
    DepartmentType.MANAGEMENT: DepartmentCodes.MG,
    DepartmentType.HR: DepartmentCodes.HR,
    DepartmentType.FINANCE: DepartmentCodes.FN,
    DepartmentType.MARKETING: DepartmentCodes.MK,
    DepartmentType.IT: DepartmentCodes.IT,
}

# Additional mapping using domain model with RESERVATIONS and CONCIERGE
DEPARTMENT_CODE_MAPPING_EXTRA = {
    DepartmentCodes.CONC: DomainDepartment.RESERVATIONS,
    DepartmentCodes.RES: DomainDepartment.RESERVATIONS,
}

DEPARTMENT_TYPE_TO_CODE_EXTRA = {
    DomainDepartment.RESERVATIONS: DepartmentCodes.CONC,
    DomainDepartment.CONCIERGE: DepartmentCodes.CONC,
}


def map_department_code(code: str) -> Optional[DepartmentType]:
    """
    Map 2-letter department code to DepartmentType enum
    
    Args:
        code: 2-letter department code (FD, HK, MT, etc.)
    
    Returns:
        DepartmentType enum or None if invalid code
    """
    if not code or len(code) != 2:
        return None
        
    normalized_code = code.upper()
    
    # Check standard mappings first
    if normalized_code in DEPARTMENT_CODE_MAPPING:
        return DEPARTMENT_CODE_MAPPING[normalized_code]
    
    # Check extra mappings (reservations/concierge)
    if normalized_code in DEPARTMENT_CODE_MAPPING_EXTRA:
        return DEPARTMENT_CODE_MAPPING_EXTRA[normalized_code]
        
    return None


def get_department_code(department: DepartmentType) -> Optional[str]:
    """
    Get 2-letter code from DepartmentType enum
    
    Args:
        department: DepartmentType enum value
    
    Returns:
        2-letter department code or None if not found
    """
    # Check standard mappings first
    if department in DEPARTMENT_TYPE_TO_CODE:
        return DEPARTMENT_TYPE_TO_CODE[department]
    
    # Check extra mappings
    if department in DEPARTMENT_TYPE_TO_CODE_EXTRA:
        return DEPARTMENT_TYPE_TO_CODE_EXTRA[department]
        
    return None


def is_valid_department_code(code: str) -> bool:
    """
    Check if department code is valid
    
    Args:
        code: 2-letter department code
    
    Returns:
        True if valid, False otherwise
    """
    return code.upper() in [attr for attr in dir(DepartmentCodes) if not attr.startswith('_')]


def get_department_name(code: str) -> str:
    """
    Get full department name from 2-letter code
    
    Args:
        code: 2-letter department code
    
    Returns:
        Full department name
    """
    dept_type = map_department_code(code)
    if dept_type:
        return dept_type.value.replace("_", " ").title()
    return "Unknown Department"


def get_all_department_codes() -> Dict[str, Dict[str, str]]:
    """
    Get all valid department codes with names
    
    Returns:
        Dictionary mapping codes to department information
    """
    result = {}
    
    # Add standard mappings
    for code, dept_type in DEPARTMENT_CODE_MAPPING.items():
        result[code] = {
            "code": code,
            "name": dept_type.value.replace("_", " ").title(),
            "type": dept_type.value
        }
    
    # Add extra mappings
    for code, dept_type in DEPARTMENT_CODE_MAPPING_EXTRA.items():
        result[code] = {
            "code": code,
            "name": dept_type.value.replace("_", " ").title(),
            "type": dept_type.value
        }
    
    return result


def get_hotel_department_codes() -> List[str]:
    """
    Get core hotel department codes only
    
    Returns:
        List of hotel operations department codes
    """
    hotel_codes = [
        DepartmentCodes.FD,
        DepartmentCodes.HK,
        DepartmentCodes.MT,
        DepartmentCodes.FB,
        DepartmentCodes.SEC,
        DepartmentCodes.MG,
        DepartmentCodes.CONC,
        DepartmentCodes.RES
    ]
    return hotel_codes


def get_extended_department_codes() -> List[str]:
    """
    Get extended operations department codes
    
    Returns:
        List of extended operations department codes
    """
    extended_codes = [
        DepartmentCodes.HR,
        DepartmentCodes.FN,
        DepartmentCodes.MK,
        DepartmentCodes.IT
    ]
    return extended_codes


def get_department_priority(code: str) -> int:
    """
    Get priority level for department (lower number = higher priority)
    
    Args:
        code: 2-letter department code
    
    Returns:
        Priority level (1-10, 1 = highest priority)
    """
    priority_map = {
        DepartmentCodes.FD: 2,  # Front Desk - high priority
        DepartmentCodes.SEC: 2,  # Security - high priority
        DepartmentCodes.MT: 3,  # Maintenance - high priority
        DepartmentCodes.HK: 4,  # Housekeeping - medium-high priority
        DepartmentCodes.FB: 5,  # Food & Beverage - medium priority
        DepartmentCodes.CONC: 5,  # Concierge - medium priority
        DepartmentCodes.RES: 5,  # Reservations - medium priority
        DepartmentCodes.MG: 7,  # Management - lower priority
        DepartmentCodes.HR: 8,  # HR - lower priority
        DepartmentCodes.FN: 9,  # Finance - lower priority
        DepartmentCodes.MK: 10, # Marketing - lowest priority
        DepartmentCodes.IT: 6,  # IT - medium priority
    }
    return priority_map.get(code.upper(), 10)


# Export for easy importing
__all__ = [
    "DepartmentCodes",
    "map_department_code", 
    "get_department_code", 
    "is_valid_department_code",
    "get_department_name",
    "get_all_department_codes",
    "get_hotel_department_codes",
    "get_extended_department_codes",
    "get_department_priority"
]