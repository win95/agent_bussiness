"""
Staff management API routes
Integrates staff ontology with existing FastAPI application
"""
from datetime import datetime, date
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Depends, Query
from fastapi.responses import JSONResponse

from app.models.staff import (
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
        from app.models.staff import create_department
        department = create_department(**department_data)
        
        # Store department
        departments_db[department.department_id] = department
        
        return {
            "status": "success",
            "message": "Department created successfully",
            "data": {
                "department_id": department.department_id,
                "name": department.name,
                "type": department.department_type,
                "status": department.status
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/departments", response_model=List[Dict[str, Any]])
async def get_departments():
    """Get all departments"""
    try:
        result = []
        for dept in departments_db.values():
            result.append({
                "department_id": dept.department_id,
                "name": dept.name,
                "type": dept.department_type,
                "status": dept.status,
                "display_name": dept.display_name,
                "staffing_level": dept.staffing_level,
                "filled_positions": dept.filled_positions,
                "budgeted_positions": dept.budgeted_positions
            })
        
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/departments/{department_id}/employees", response_model=List[Dict[str, Any]])
async def get_department_employees(department_id: str):
    """Get employees in a specific department"""
    try:
        if department_id not in departments_db:
            raise HTTPException(status_code=404, detail="Department not found")
        
        department = departments_db[department_id]
        employees = [e for e in employees_db.values() if e.department == department_id]
        
        result = []
        for emp in employees:
            result.append({
                "employee_id": emp.employee_id,
                "name": emp.full_name,
                "job_title": emp.job_title,
                "status": emp.employment_status,
                "availability": emp.availability_status,
                "efficiency_score": emp.efficiency_score,
                "workload": emp.current_workload
            })
        
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/dashboard", response_model=Dict[str, Any])
async def get_staff_dashboard():
    """Get staff dashboard data"""
    try:
        total_employees = len(employees_db)
        ready_employees = len([e for e in employees_db.values() if e.availability_status == AvailabilityStatus.AVAILABLE])
        busy_employees = len([e for e in employees_db.values() if e.availability_status == AvailabilityStatus.BUSY])
        
        # Group by department
        dept_stats = {}
        for emp in employees_db.values():
            dept = emp.department
            if dept not in dept_stats:
                dept_stats[dept] = {
                    "total": 0,
                    "ready": 0,
                    "busy": 0,
                    "avg_efficiency": 0
                }
            
            dept_stats[dept]["total"] += 1
            if emp.availability_status == AvailabilityStatus.AVAILABLE:
                dept_stats[dept]["ready"] += 1
            elif emp.availability_status == AvailabilityStatus.BUSY:
                dept_stats[dept]["busy"] += 1
            
            dept_stats[dept]["avg_efficiency"] += emp.efficiency_score
        
        # Calculate averages
        for stats in dept_stats.values():
            if stats["total"] > 0:
                stats["avg_efficiency"] = stats["avg_efficiency"] / stats["total"]
        
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "summary": {
                "total_employees": total_employees,
                "ready_employees": ready_employees,
                "busy_employees": busy_employees,
                "readiness_percentage": (ready_employees / max(1, total_employees)) * 100
            },
            "by_department": dept_stats,
            "total_departments": len(departments_db)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/search", response_model=List[Dict[str, Any]])
async def search_employees(search_criteria: Dict[str, Any]):
    """Search employees by various criteria"""
    try:
        employees = list(employees_db.values())
        
        # Apply search filters
        if 'skills' in search_criteria:
            required_skills = search_criteria['skills']
            employees = [e for e in employees 
                        if any(skill in e.skills for skill in required_skills)]
        
        if 'min_efficiency' in search_criteria:
            min_eff = search_criteria['min_efficiency']
            employees = [e for e in employees if e.efficiency_score >= min_eff]
        
        if 'max_workload' in search_criteria:
            max_workload = search_criteria['max_workload']
            employees = [e for e in employees if e.current_workload <= max_workload]
        
        if 'department' in search_criteria:
            dept = search_criteria['department']
            employees = [e for e in employees if e.department == dept]
        
        # Convert to response format
        result = []
        for emp in employees[:50]:  # Limit to 50 results
            result.append({
                "employee_id": emp.employee_id,
                "name": emp.full_name,
                "department": emp.department,
                "job_title": emp.job_title,
                "efficiency_score": emp.efficiency_score,
                "workload": emp.current_workload,
                "skills": emp.skills,
                "availability": emp.availability_status
            })
        
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Sample data initialization
def init_sample_data():
    """Initialize with sample data for demonstration"""
    # Sample departments
    housekeeping_dept = create_department(
        department_id="HK",
        name="Housekeeping",
        department_type=DepartmentType.HOUSEKEEPING,
        budgeted_positions=20,
        filled_positions=18
    )
    
    fb_dept = create_department(
        department_id="FB",
        name="Food & Beverage",
        department_type=DepartmentType.FOOD_BEVERAGE,
        budgeted_positions=25,
        filled_positions=22
    )
    
    fo_dept = create_department(
        department_id="FO",
        name="Front Office",
        department_type=DepartmentType.FRONT_OFFICE,
        budgeted_positions=15,
        filled_positions=14
    )
    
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
        department=DepartmentType.HOUSEKEEPING,
        job_title="Housekeeper",
        hire_date=date(2024, 1, 15),
        skills={
            "expert_room_types": ["standard", "deluxe"],
            "years_experience": 5,
            "chemical_handling_certified": True
        }
    )
    
    fb_employee = create_fb_employee(
        employee_id="FB001",
        first_name="John",
        last_name="Smith",
        email="john.smith@hotel.com",
        phone="+1234567891",
        department=DepartmentType.FOOD_BEVERAGE,
        job_title="Waiter",
        hire_date=date(2024, 2, 1),
        is_service_staff=True,
        skills={
            "service_roles": ["waiter"],
            "languages_spoken": ["en", "es"],
            "years_experience": 3
        }
    )
    
    fo_employee = create_front_office_employee(
        employee_id="FO001",
        first_name="Sarah",
        last_name="Johnson",
        email="sarah.johnson@hotel.com",
        phone="+1234567892",
        department=DepartmentType.FRONT_OFFICE,
        job_title="Front Desk Agent",
        hire_date=date(2024, 3, 10),
        skills={
            "roles": ["front_desk_agent"],
            "languages_spoken": ["en", "fr", "de"],
            "years_experience": 4
        }
    )
    
    employees_db.update({
        "HK001": hk_employee,
        "FB001": fb_employee,
        "FO001": fo_employee
    })

# Initialize sample data
init_sample_data()