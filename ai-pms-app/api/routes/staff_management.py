"""
Staff management API routes
Integrates staff ontology with existing FastAPI application
"""
from datetime import datetime, date
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Depends, Query
from fastapi.responses import JSONResponse

from models.staff import (
    Employee, Department, DepartmentType, 
    create_housekeeping_employee, create_fb_employee, create_front_office_employee,
    AvailabilityStatus, EmploymentStatus
)

router = APIRouter(prefix="/api/staff", tags=["Staff Management"])

# In-memory storage for demonstration (replace with database integration)
employees_db = {}
departments_db = {}

@router.post("/employees", response_model=Dict[str, Any])
async def create_employee(employee_data: Dict[str, Any]):
    """Create a new employee"""
    try:
        # Validate required fields
        required_fields = ['employee_id', 'first_name', 'last_name', 'email', 'phone', 'department', 'job_title', 'hire_date']
        for field in required_fields:
            if field not in employee_data:
                raise HTTPException(status_code=400, detail=f"Missing required field: {field}")
        
        # Check if employee already exists
        if employee_data['employee_id'] in employees_db:
            raise HTTPException(status_code=409, detail="Employee already exists")
        
        # Create employee based on department type
        department = employee_data['department']
        if department == DepartmentType.HOUSEKEEPING:
            employee = create_housekeeping_employee(**employee_data)
        elif department == DepartmentType.FOOD_BEVERAGE:
            employee = create_fb_employee(**employee_data)
        elif department == DepartmentType.FRONT_OFFICE:
            employee = create_front_office_employee(**employee_data)
        else:
            raise HTTPException(status_code=400, detail=f"Unsupported department type: {department}")
        
        # Store employee
        employees_db[employee.employee_id] = employee
        
        return {
            "status": "success",
            "message": "Employee created successfully",
            "data": {
                "employee_id": employee.employee_id,
                "name": employee.full_name,
                "department": employee.department,
                "job_title": employee.job_title,
                "efficiency_score": employee.efficiency_score
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/employees", response_model=List[Dict[str, Any]])
async def get_employees(
    department: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200)
):
    """Get employees with optional filtering"""
    try:
        employees = list(employees_db.values())
        
        # Apply filters
        if department:
            employees = [e for e in employees if e.department == department]
        
        if status:
            employees = [e for e in employees if e.employment_status == status]
        
        # Limit results
        employees = employees[:limit]
        
        # Convert to response format
        result = []
        for emp in employees:
            result.append({
                "employee_id": emp.employee_id,
                "name": emp.full_name,
                "department": emp.department,
                "job_title": emp.job_title,
                "email": emp.email,
                "status": emp.employment_status,
                "availability": emp.availability_status,
                "efficiency_score": emp.efficiency_score,
                "workload": emp.current_workload,
                "performance_rating": emp.performance_rating
            })
        
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/employees/{employee_id}", response_model=Dict[str, Any])
async def get_employee(employee_id: str):
    """Get specific employee by ID"""
    try:
        if employee_id not in employees_db:
            raise HTTPException(status_code=404, detail="Employee not found")
        
        employee = employees_db[employee_id]
        return employee.to_dict()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/employees/{employee_id}", response_model=Dict[str, Any])
async def update_employee(employee_id: str, update_data: Dict[str, Any]):
    """Update employee information"""
    try:
        if employee_id not in employees_db:
            raise HTTPException(status_code=404, detail="Employee not found")
        
        employee = employees_db[employee_id]
        
        # Update allowed fields
        allowed_fields = ['availability_status', 'current_workload', 'efficiency_score', 'performance_rating']
        for field, value in update_data.items():
            if field in allowed_fields and hasattr(employee, field):
                setattr(employee, field, value)
                employee.updated_at = datetime.utcnow()
        
        # Update performance metrics if efficiency changed
        if 'efficiency_score' in update_data:
            employee.update_performance_metrics()
        
        return {
            "status": "success",
            "message": "Employee updated successfully",
            "data": {
                "employee_id": employee.employee_id,
                "updated_fields": list(update_data.keys()),
                "efficiency_score": employee.efficiency_score
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/employees/{employee_id}/assign-task")
async def assign_task(employee_id: str, task_data: Dict[str, Any]):
    """Assign task to employee"""
    try:
        if employee_id not in employees_db:
            raise HTTPException(status_code=404, detail="Employee not found")
        
        employee = employees_db[employee_id]
        
        # Validate task data
        if 'task_type' not in task_data:
            raise HTTPException(status_code=400, detail="Missing task_type")
        
        # Assign task using employee's method
        success = employee.assign_task(task_data)
        
        if not success:
            raise HTTPException(status_code=400, detail="Failed to assign task")
        
        return {
            "status": "success",
            "message": "Task assigned successfully",
            "data": {
                "employee_id": employee_id,
                "task_type": task_data['task_type'],
                "new_workload": employee.current_workload
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/departments", response_model=Dict[str, Any])
async def create_department(department_data: Dict[str, Any]):
    """Create a new department"""
    try:
        # Validate required fields
        required_fields = ['department_id', 'name', 'department_type']
        for field in required_fields:
            if field not in department_data:
                raise HTTPException(status_code=400, detail=f"Missing required field: {field}")
        
        # Check if department already exists
        if department_data['department_id'] in departments_db:
            raise HTTPException(status_code=409, detail="Department already exists")
        
        # Create department
    from models.staff import Department
    housekeeping_dept = Department(**housekeeping_data)
    fb_dept = Department(**fb_data)
    fo_dept = Department(**fo_data)
    
    departments_db.update({
        "HK": housekeeping_dept,
        "FB": fb_dept,
        "FO": fo_dept
    })
    
    # Sample employees
    hk_employee = create_housekeeping_employee(
        employee_id="HK001",
        first_name="Maria",
        last_name="Garcia",
        email="maria.garcia@hotel.com",
        phone="+1234567890",
        department="HOUSEKEEPING",
        job_title="Housekeeper",
        hire_date="2024-01-15"
    )
    
    fb_employee = create_fb_employee(
        employee_id="FB001",
        first_name="John",
        last_name="Smith",
        email="john.smith@hotel.com",
        phone="+1234567891",
        department="FOOD_BEVERAGE",
        job_title="Waiter",
        hire_date="2024-02-01"
    )
    
    fo_employee = create_front_office_employee(
        employee_id="FO001",
        first_name="Sarah",
        last_name="Johnson",
        email="sarah.johnson@hotel.com",
        phone="+1234567892",
        department="FRONT_OFFICE",
        job_title="Front Desk Agent",
        hire_date="2024-03-10"
    )
    
    employees_db.update({
        "HK001": hk_employee,
        "FB001": fb_employee,
        "FO001": fo_employee
    })

# Initialize sample data - commented out due to initialization issues
# init_sample_data()