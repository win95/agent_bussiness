"""
Simple test for staff system imports and basic functionality
"""
async def simple_test():
    """Simple test of staff system"""
    print("🧪 Simple Staff System Test")
    
    try:
        # Test basic imports
        from app.models.staff import Employee, DepartmentType, create_employee
        print("✅ Basic imports successful")
        
        # Test simple employee creation
        employee = create_employee(
            department="housekeeping",
            employee_id="TEST001",
            first_name="John",
            last_name="Doe",
            email="john.doe@test.com",
            phone="+1234567890",
            job_title="Housekeeper",
            hire_date="2024-01-15"
        )
        print(f"✅ Employee created: {employee.full_name}")
        
        # Test basic properties
        print(f"   Efficiency Score: {employee.efficiency_score}/10")
        print(f"   Department: {employee.department}")
        print(f"   Is Active: {employee.is_active}")
        
        print("\n🎉 STAFF SYSTEM BASIC FUNCTIONALITY WORKING!")
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    import asyncio
    asyncio.run(simple_test())