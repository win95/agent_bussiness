"""
Test script to verify staff models work correctly
"""
from datetime import date, datetime
from app.models.staff import (
    Employee, 
    create_housekeeping_employee, 
    create_fb_employee, 
    create_front_office_employee,
    DepartmentType,
    EmploymentStatus
)

def test_employee_creation():
    """Test creating employees for different departments"""
    print("🧪 Testing Staff Models...")
    
    # Test housekeeping employee
    try:
        hk_employee = create_housekeeping_employee(
            employee_id="HK001",
            first_name="Maria",
            last_name="Garcia",
            email="maria.garcia@hotel.com",
            phone="+1234567890",
            job_title="Housekeeper",
            hire_date=date(2024, 1, 15),
            skills={
                "expert_room_types": ["standard", "deluxe"],
                "years_experience": 5,
                "chemical_handling_certified": True
            }
        )
        print(f"✅ Housekeeping employee created: {hk_employee.full_name}")
        print(f"   Efficiency Score: {hk_employee.efficiency_score}/10")
        print(f"   Recommended Daily Rooms: {hk_employee.get_department_specific_data().recommended_daily_rooms}")
    except Exception as e:
        print(f"❌ Housekeeping employee creation failed: {e}")
    
    # Test F&B employee
    try:
        fb_employee = create_fb_employee(
            employee_id="FB001",
            first_name="John",
            last_name="Smith",
            email="john.smith@hotel.com",
            phone="+1234567891",
            job_title="Waiter",
            hire_date=date(2024, 2, 1),
            is_service_staff=True,
            service_skills={
                "service_roles": ["waiter"],
                "languages_spoken": ["en", "es"],
                "years_experience": 3
            }
        )
        print(f"✅ F&B employee created: {fb_employee.full_name}")
        print(f"   Efficiency Score: {fb_employee.efficiency_score}/10")
        print(f"   Recommended Workload: {fb_employee.get_department_specific_data().recommended_workload} interactions/shift")
    except Exception as e:
        print(f"❌ F&B employee creation failed: {e}")
    
    # Test Front Office employee
    try:
        fo_employee = create_front_office_employee(
            employee_id="FO001",
            first_name="Sarah",
            last_name="Johnson",
            email="sarah.johnson@hotel.com",
            phone="+1234567892",
            job_title="Front Desk Agent",
            hire_date=date(2024, 3, 10),
            skills={
                "roles": ["front_desk_agent"],
                "languages_spoken": ["en", "fr", "de"],
                "years_experience": 4
            }
        )
        print(f"✅ Front Office employee created: {fo_employee.full_name}")
        print(f"   Efficiency Score: {fo_employee.efficiency_score}/10")
        print(f"   Recommended Workload: {fo_employee.get_department_specific_data().recommended_workload} interactions/shift")
    except Exception as e:
        print(f"❌ Front Office employee creation failed: {e}")
    
    print("\n🎉 Staff models test completed!")

if __name__ == "__main__":
    test_employee_creation()