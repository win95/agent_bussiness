"""
Simplified test for staff models
"""
from datetime import date

def test_imports():
    """Test basic imports"""
    print("🧪 Testing Staff Model Imports...")
    
    try:
        from app.models.staff import DepartmentType, EmploymentStatus, AvailabilityStatus
        print("✅ Basic enums imported successfully")
    except Exception as e:
        print(f"❌ Basic enum import failed: {e}")
        return False
    
    try:
        from app.models.staff import Department
        print("✅ Department model imported successfully")
    except Exception as e:
        print(f"❌ Department model import failed: {e}")
        return False
    
    try:
        from app.models.staff import Employee
        print("✅ Employee model imported successfully")
    except Exception as e:
        print(f"❌ Employee model import failed: {e}")
        return False
    
    try:
        # Test creating a simple employee with minimal data
        employee = Employee(
            employee_id="TEST001",
            first_name="John",
            last_name="Doe",
            email="john.doe@test.com",
            phone="+1234567890",
            department="test",
            job_title="Test Role",
            hire_date=date(2024, 1, 1)
        )
        print(f"✅ Basic employee created: {employee.full_name}")
        return True
    except Exception as e:
        print(f"❌ Basic employee creation failed: {e}")
        return False

if __name__ == "__main__":
    test_imports()