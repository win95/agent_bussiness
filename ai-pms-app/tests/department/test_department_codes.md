# Test Cases for Department Code Mapping

## Test Categories

### 1. Basic Code Validation
- **Valid 2-letter codes**: FD, HK, MT, FB, SEC, MG, HR, FN, MK, IT, CONC, RES
- **Invalid codes**: Empty strings, single letters, special characters
- **Case sensitivity**: fd, hk, fd should map correctly
- **Code completeness**: All supported codes should map to departments

### 2. Mapping Accuracy
- **Core departments**: Front Desk, Housekeeping, Maintenance, Food & Beverage, Security, Management
- **Extended departments**: HR, Finance, Marketing, IT
- **Special mappings**: CONC/RES (concierge/reservations)

### 3. Department Type Integration
- **Core model compatibility**: Mapping to `DepartmentType` from `models.core.staff.department`
- **Domain model compatibility**: Mapping to `Department` from `models.domain.staff_agent`
- **Bidirectional mapping**: Both directions (code → type, type → code)

### 4. Priority Mapping
- **Priority levels**: 1-10 scale for routing decisions
- **Department priorities**: Front Desk (2), Security (2), Maintenance (3), etc.
- **Priority validation**: Correct priority levels for critical departments

### 5. Error Handling
- **Invalid codes**: Graceful handling of unknown department codes
- **Missing mappings**: Proper null returns for unmapped codes
- **Type validation**: Ensure proper string input types

## Test Data

### Valid Code Samples

```python
VALID_CODES = [
    "FD", "HK", "MT", "FB", "SEC", "MG", 
    "HR", "FN", "MK", "IT", "CONC", "RES"
]

INVALID_CODES = [
    "", "F", "HKD", "ABC", "123", "fd", 
    "X", "@", " ", "FD-HK", "null"
]
```

### Department Type Samples

```python
CORE_DEPARTMENTS = {
    "FRONT_OFFICE": "Handles check-in, check-out, reservations",
    "HOUSEKEEPING": "Manages room cleaning, amenities", 
    "MAINTENANCE": "Repairs, maintenance, technical issues",
    "FOOD_BEVERAGE": "Restaurant, bar, room service",
    "SECURITY": "Safety, emergency response, loss prevention",
    "MANAGEMENT": "Oversight, policy, complaints"
}

EXTENDED_DEPARTMENTS = {
    "HR": "Employee management, training, hiring",
    "FINANCE": "Billing, payments, financial reporting",
    "MARKETING": "Promotions, advertising, events",
    "IT": "Technical support, systems, infrastructure"
}
```

## Expected Results

### Mapping Success Criteria

```python
SUCCESS_CRITERIA = {
    "code_validation": "100% valid codes accepted, invalid rejected",
    "mapping_accuracy": "100% codes map to correct departments",
    "bidirectional": "Perfect round-trip mapping success",
    "priority_assignment": "Correct priority levels (1-10)",
    "type_integration": "Seamless integration with both department models"
}
```

## Test Execution

### Command Line

```bash
# Run all department code tests
pytest tests/department/test_department_codes.py -v

# Run specific validation tests
pytest tests/department/test_department_codes.py::test_valid_codes -v
pytest tests/department/test_department_codes.py::test_invalid_codes -v
pytest tests/department/test_department_codes.py::test_bidirectional_mapping -v

# Run with coverage
pytest tests/department/ --cov=api.chat.department_codes --cov-report=html

# Run performance tests
pytest tests/department/test_department_codes.py::test_performance_large_dataset -v
```

### Expected Test Results

```python
EXPECTED_RESULTS = {
    "valid_code_mapping": {
        "FD": "FRONT_OFFICE",
        "HK": "HOUSEKEEPING", 
        "MT": "MAINTENANCE",
        "FB": "FOOD_BEVERAGE"
        # ... all 11 core departments
    },
    "priority_mapping": {
        "FRONT_OFFICE": 2,  # High priority
        "HOUSEKEEPING": 4,  # Medium-high priority
        "MAINTENANCE": 3,  # High priority
        "MANAGEMENT": 7,   # Lower priority
    },
    "error_handling": {
        "invalid_code_400": True,
        "null_code_graceful": True,
        "type_validation_strict": True
    }
}
```

## Edge Cases to Test

### Special Characters and Encoding

```python
SPECIAL_CASES = [
    ("FD-ABC", "Should handle hyphens"),
    ("FD_HK", "Should handle underscores"),
    ("FD HK", "Should handle spaces"),
    ("ñ", "Should handle unicode characters"),
    ("🏨", "Should handle emojis (should fail)")
]
```

### Performance Considerations

```python
PERFORMANCE_TARGETS = {
    "mapping_lookup_time_ms": "< 1",  # Should be instant
    "code_validation_time_ms": "< 5",  # Should be fast
    "large_dataset_processing": "10000 codes in < 100ms",
    "memory_usage": "< 1MB",  # Minimal memory footprint
}
```

### Integration Tests

```python
# Test integration with chat service
def test_chat_service_integration():
    from api.chat.department_codes import map_department_code
    from api.chat.chat_service import lean_chat_service
    
    # Test that chat service can use department codes
    assert map_department_code("HK") == "HOUSEKEEPING"
    assert lean_chat_service.department_selector != None
```

---

*This test suite ensures the department code mapping system is robust, accurate, and performs well under all conditions before production deployment.*