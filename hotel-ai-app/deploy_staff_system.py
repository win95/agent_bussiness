"""
Neo4j Database Setup and Deployment Configuration
Complete setup for staff relationship analytics
"""
import asyncio
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional

# Neo4j Configuration
NEO4J_CONFIG = {
    "uri": "bolt://localhost:7687",
    "username": "neo4j", 
    "password": "password",
    "database": "hotel_ai_staff",
    "max_connection_lifetime": 3600,
    "max_connection_pool_size": 50,
    "connection_acquisition_timeout": 60
}

# Index Configuration for Performance
STAFF_INDEXES = [
    # Employee indexes
    {"name": "idx_employee_id", "label": "Employee", "property": "employee_id", "unique": True},
    {"name": "idx_employee_email", "label": "Employee", "property": "email", "unique": True},
    {"name": "idx_employee_department", "label": "Employee", "property": "department"},
    {"name": "idx_employee_status", "label": "Employee", "property": "employment_status"},
    {"name": "idx_employee_efficiency", "label": "Employee", "property": "efficiency_score"},
    {"name": "idx_employee_workload", "label": "Employee", "property": "current_workload"},
    
    # Department indexes
    {"name": "idx_department_id", "label": "Department", "property": "department_id", "unique": True},
    {"name": "idx_department_type", "label": "Department", "property": "department_type"},
    {"name": "idx_department_status", "label": "Department", "property": "status"},
    
    # Skill and certification indexes
    {"name": "idx_skill_name", "label": "Skill", "property": "name", "unique": True},
    {"name": "idx_certification_name", "label": "Certification", "property": "name", "unique": True},
    
    # Composite relationship indexes
    {"name": "idx_employee_dept_rel", "label": "Employee", "properties": ["department", "efficiency_score"]}
]

class Neo4jDeploymentManager:
    """Complete Neo4j deployment and configuration manager"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.neo4j_driver = None
        
    async def setup_database(self, config: Dict[str, Any] = None):
        """Setup Neo4j database with indexes and constraints"""
        config = config or NEO4J_CONFIG
        
        try:
            # Import neo4j driver
            from neo4j import GraphDatabase
            self.neo4j_driver = GraphDatabase.driver(
                config["uri"],
                auth=(config["username"], config["password"]),
                max_connection_lifetime=config["max_connection_lifetime"],
                max_connection_pool_size=config["max_connection_pool_size"],
                connection_acquisition_timeout=config["connection_acquisition_timeout"]
            )
            
            await self._create_database_if_not_exists(config["database"])
            await self._setup_indexes_and_constraints()
            await self._setup_sample_data()
            
            self.logger.info("Neo4j database setup completed successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Neo4j setup failed: {e}")
            return False
    
    async def _create_database_if_not_exists(self, database_name: str):
        """Create database if it doesn't exist"""
        with self.neo4j_driver.session(database="system") as session:
            try:
                session.run(f"CREATE DATABASE `{database_name}` IF NOT EXISTS")
                self.logger.info(f"Database '{database_name}' created or already exists")
            except Exception as e:
                self.logger.warning(f"Database creation warning: {e}")
    
    async def _setup_indexes_and_constraints(self):
        """Setup indexes and constraints for performance"""
        with self.neo4j_driver.session(database=NEO4J_CONFIG["database"]) as session:
            # Create constraints for uniqueness
            constraints = [
                "CREATE CONSTRAINT employee_id_unique IF NOT EXISTS FOR (e:Employee) REQUIRE e.employee_id IS UNIQUE",
                "CREATE CONSTRAINT employee_email_unique IF NOT EXISTS FOR (e:Employee) REQUIRE e.email IS UNIQUE", 
                "CREATE CONSTRAINT department_id_unique IF NOT EXISTS FOR (d:Department) REQUIRE d.department_id IS UNIQUE",
                "CREATE CONSTRAINT skill_name_unique IF NOT EXISTS FOR (s:Skill) REQUIRE s.name IS UNIQUE",
                "CREATE CONSTRAINT certification_name_unique IF NOT EXISTS FOR (c:Certification) REQUIRE c.name IS UNIQUE"
            ]
            
            for constraint in constraints:
                try:
                    session.run(constraint)
                    self.logger.info(f"Created constraint: {constraint.split()[-1]}")
                except Exception as e:
                    self.logger.debug(f"Constraint may already exist: {e}")
            
            # Create performance indexes
            for index_config in STAFF_INDEXES:
                try:
                    if index_config.get("unique"):
                        index_query = f"""
                        CREATE INDEX {index_config['name']} IF NOT EXISTS 
                        FOR (n:{index_config['label']}) REQUIRE (n.{index_config['property']}) IS UNIQUE
                        """
                    else:
                        if index_config.get("properties"):
                            props = ", ".join([f"n.{p}" for p in index_config["properties"]])
                            index_query = f"""
                            CREATE INDEX {index_config['name']} IF NOT EXISTS 
                            FOR (n:{index_config['label']}) ON ({props})
                            """
                        else:
                            index_query = f"""
                            CREATE INDEX {index_config['name']} IF NOT EXISTS 
                            FOR (n:{index_config['label']}) ON (n.{index_config['property']})
                            """
                    
                    session.run(index_query)
                    self.logger.info(f"Created index: {index_config['name']}")
                except Exception as e:
                    self.logger.debug(f"Index creation warning: {e}")
    
    async def _setup_sample_data(self):
        """Setup sample organizational data"""
        with self.neo4j_driver.session(database=NEO4J_CONFIG["database"]) as session:
            # Create departments
            departments = [
                {
                    "department_id": "HK",
                    "name": "Housekeeping",
                    "department_type": "housekeeping",
                    "budgeted_positions": 25,
                    "filled_positions": 22,
                    "status": "active",
                    "location": "Basement Level"
                },
                {
                    "department_id": "FB", 
                    "name": "Food & Beverage",
                    "department_type": "food_beverage",
                    "budgeted_positions": 30,
                    "filled_positions": 28,
                    "status": "active",
                    "location": "Main Floor & Kitchen"
                },
                {
                    "department_id": "FO",
                    "name": "Front Office", 
                    "department_type": "front_office",
                    "budgeted_positions": 20,
                    "filled_positions": 19,
                    "status": "active",
                    "location": "Lobby Area"
                }
            ]
            
            for dept in departments:
                query = """
                MERGE (d:Department {department_id: $dept_id})
                SET d += $properties
                SET d.last_updated = datetime()
                """
                session.run(query, {
                    "dept_id": dept["department_id"],
                    "properties": {
                        **dept,
                        "efficiency_score": 7.5,
                        "staffing_level": (dept["filled_positions"] / dept["budgeted_positions"]) * 100
                    }
                })
            
            # Create skills
            skills = [
                {"name": "Room Cleaning", "category": "housekeeping"},
                {"name": "Food Service", "category": "service"},
                {"name": "Customer Service", "category": "front_office"},
                {"name": "Laundry Operations", "category": "housekeeping"},
                {"name": "Bartending", "category": "service"},
                {"name": "Reception", "category": "front_office"},
                {"name": "Cooking", "category": "kitchen"},
                {"name": "Concierge Services", "category": "front_office"},
                {"name": "Chemical Handling", "category": "housekeeping"},
                {"name": "Wine Knowledge", "category": "service"}
            ]
            
            for skill in skills:
                session.run("""
                    MERGE (s:Skill {name: $name})
                    SET s += $properties
                    """, {
                        "name": skill["name"],
                        "properties": skill
                    })
            
            self.logger.info("Sample data setup completed")

class DepartmentLogicCustomizer:
    """Customizer for department-specific business logic and metrics"""
    
    @staticmethod
    def get_housekeeping_metrics(employee_data: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate housekeeping-specific KPIs"""
        skills = employee_data.get("skills", {})
        performance = employee_data.get("performance", {})
        
        return {
            "rooms_per_hour": performance.get("rooms_cleaned_today", 0) / max(1, performance.get("hours_worked_today", 8)),
            "quality_score": performance.get("quality_score_average", 0),
            "inspection_pass_rate": performance.get("inspection_pass_rate", 0),
            "efficiency_multiplier": 1.2 if skills.get("chemical_handling_certified", False) else 1.0,
            "expertise_bonus": len(skills.get("expert_room_types", [])) * 0.5,
            "recommended_daily_rooms": 12 + skills.get("years_experience", 0) // 2
        }
    
    @staticmethod
    def get_fb_metrics(employee_data: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate F&B-specific KPIs"""
        is_service = employee_data.get("is_service_staff", True)
        
        if is_service:
            skills = employee_data.get("service_skills", {})
            performance = employee_data.get("performance", {})
            
            return {
                "tables_per_hour": performance.get("orders_served_today", 0) / max(1, performance.get("hours_worked_today", 8)),
                "upselling_rate": performance.get("upselling_success_rate", 0),
                "customer_satisfaction": performance.get("customer_satisfaction_score", 0),
                "tips_per_hour": performance.get("tips_received_today", 0) / max(1, performance.get("hours_worked_today", 8)),
                "language_bonus": len(skills.get("languages_spoken", [])) * 0.3,
                "recommended_orders_per_shift": 15 + skills.get("years_experience", 0)
            }
        else:
            skills = employee_data.get("kitchen_skills", {})
            return {
                "dishes_per_hour": employee_data.get("dishes_per_hour", 10),
                "quality_consistency": skills.get("quality_consistency_score", 0),
                "menu_coverage": len(skills.get("cuisine_specialties", [])),
                "efficiency_multiplier": 1.3 if skills.get("cost_control_knowledge", False) else 1.0,
                "recommended_dishes_per_shift": 40 + skills.get("years_experience", 0) * 2
            }
    
    @staticmethod
    def get_front_office_metrics(employee_data: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate Front Office-specific KPIs"""
        skills = employee_data.get("skills", {})
        performance = employee_data.get("performance", {})
        
        return {
            "checkins_per_hour": performance.get("checkins_processed_today", 0) / max(1, performance.get("hours_worked_today", 8)),
            "checkouts_per_hour": performance.get("checkouts_processed_today", 0) / max(1, performance.get("hours_worked_today", 8)),
            "average_checkin_time": performance.get("average_checkin_time", 3),  # minutes
            "complaint_resolution": performance.get("complaint_resolution_rate", 0),
            "upselling_revenue": performance.get("upselling_revenue_today", 0),
            "language_bonus": len(skills.get("languages_spoken", [])) * 0.4,
            "authority_level": skills.get("financial_authority_level", 0) / 1000,  # normalize to 0-1
            "recommended_interactions_per_shift": 20 + skills.get("years_experience", 0)
        }
    
    @staticmethod
    def get_department_rules(department_type: str) -> Dict[str, Any]:
        """Get department-specific business rules"""
        rules = {
            "housekeeping": {
                "max_consecutive_rooms": 5,
                "required_certifications": ["chemical_handling", "safety_training"],
                "quality_threshold": 4.0,  # minimum quality score
                "max_workload_capacity": 8,
                "break_frequency_minutes": 120,
                "efficiency_formula": "rooms_per_hour * quality_score * skill_multiplier"
            },
            "food_beverage": {
                "service": {
                    "max_tables_concurrent": 6,
                    "required_certifications": ["food_safety", "alcohol_serving"],
                    "quality_threshold": 4.2,
                    "max_workload_capacity": 7,
                    "break_frequency_minutes": 90,
                    "efficiency_formula": "orders_per_hour * satisfaction_score * tip_rate"
                },
                "kitchen": {
                    "max_orders_concurrent": 4,
                    "required_certifications": ["food_safety", "kitchen_safety"],
                    "quality_threshold": 4.5,
                    "max_workload_capacity": 6,
                    "break_frequency_minutes": 60,
                    "efficiency_formula": "dishes_per_hour * quality_consistency * waste_reduction"
                }
            },
            "front_office": {
                "max_guests_concurrent": 8,
                "required_certifications": ["cpr", "first_aid", "hospitality_training"],
                "quality_threshold": 4.3,
                "max_workload_capacity": 6,
                "break_frequency_minutes": 120,
                "efficiency_formula": "checkins_per_hour * satisfaction_score * resolution_rate"
            }
        }
        
        return rules.get(department_type, {})

class PerformanceAnalyticsEngine:
    """Advanced performance analytics and reporting engine"""
    
    def __init__(self, neo4j_manager):
        self.neo4j = neo4j_manager
        self.logger = logging.getLogger(__name__)
    
    async def generate_department_report(self, department_id: str, period_days: int = 30) -> Dict[str, Any]:
        """Generate comprehensive department performance report"""
        end_date = datetime.utcnow()
        start_date = end_date.replace(day=end_date.day - period_days)
        
        query = """
        MATCH (d:Department {department_id: $dept_id})
        MATCH (e:Employee)-[:EMPLOYEE_OF]->(d)
        OPTIONAL MATCH (e)-[:PERFORMANCE_METRICS]->(m:Metrics)
        WHERE m.date >= $start_date AND m.date <= $end_date
        WITH d, collect(e) as employees, collect(m) as metrics
        
        RETURN {
            department: d.name,
            total_employees: size(employees),
            avg_efficiency: avg(e.efficiency_score),
            avg_workload: avg(e.current_workload),
            avg_performance: avg(m.performance_rating),
            readiness_rate: size([e in employees WHERE e.availability_status = 'available']) / toFloat(size(employees)),
            top_performers: [e in employees | ORDER BY e.efficiency_score DESC LIMIT 5],
            skill_distribution: [ (skill_name) - [(e)-[:HAS_SKILL]->(s:Skill) | collect DISTINCT s.name] | ORDER BY size(skill_list) DESC LIMIT 10] as skill_name],
            trend_analysis: {
                period_start: $start_date,
                period_end: $end_date,
                total_tasks: sum(m.tasks_completed),
                avg_quality: avg(m.quality_score),
                satisfaction_trend: avg(m.customer_satisfaction)
            }
        } as report
        """
        
        try:
            result = await self.neo4j.run_query(query, {
                "dept_id": department_id,
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat()
            })
            
            if result:
                report = result[0]["report"]
                # Add department-specific analytics
                dept_customizer = DepartmentLogicCustomizer()
                
                if department_id == "HK":
                    report["housekeeping_metrics"] = dept_customizer.get_housekeeping_metrics(report)
                elif department_id == "FB":
                    report["fb_metrics"] = dept_customizer.get_fb_metrics(report)
                elif department_id == "FO":
                    report["front_office_metrics"] = dept_customizer.get_front_office_metrics(report)
                
                return report
            
            return {}
        except Exception as e:
            self.logger.error(f"Report generation failed: {e}")
            return {}
    
    async def get_collaboration_insights(self, employee_id: str) -> Dict[str, Any]:
        """Generate collaboration network insights for an employee"""
        query = """
        MATCH (e:Employee {employee_id: $emp_id})
        MATCH (e)-[:EMPLOYEE_OF]->(d:Department)<-[:EMPLOYEE_OF]-(colleague:Employee)
        WHERE colleague.employee_id <> $emp_id
        
        OPTIONAL MATCH (e)-[:REPORTS_TO]->(supervisor:Employee)
        OPTIONAL MATCH (subordinate:Employee)-[:REPORTS_TO]->(e)
        OPTIONAL MATCH (e)-[:COLLABORATES_WITH]-(collab:Employee)
        OPTIONAL MATCH (e)-[:HAS_SKILL]->(e_skill:Skill)<-[:HAS_SKILL]-(colleague:Employee)
        
        RETURN {
            employee: e.full_name,
            department: d.name,
            immediate_team: collect(DISTINCT colleague),
            supervisor: supervisor.full_name,
            direct_reports: collect(DISTINCT subordinate),
            close_collaborators: collect(DISTINCT collab),
            skill_overlap: collect(DISTINCT colleague),
            network_metrics: {
                team_size: size(collect(DISTINCT colleague)),
                management_level: case 
                    WHEN subordinate IS NOT NULL THEN 'manager'
                    WHEN supervisor IS NOT NULL THEN 'staff'
                    ELSE 'individual' END,
                skill_diversity: size((e)-[:HAS_SKILL]->()),
                collaboration_score: size(collect(DISTINCT collab))
            }
        } as insights
        """
        
        try:
            result = await self.neo4j.run_query(query, {"emp_id": employee_id})
            return result[0]["insights"] if result else {}
        except Exception as e:
            self.logger.error(f"Collaboration insights failed: {e}")
            return {}

# Deployment utilities
async def deploy_complete_system():
    """Deploy complete staff management system"""
    print("🚀 DEPLOYING COMPLETE STAFF MANAGEMENT SYSTEM")
    print("=" * 60)
    
    # Step 1: Setup Neo4j Database
    print("\n1️⃣  Setting up Neo4j Database...")
    neo4j_manager = Neo4jDeploymentManager()
    success = await neo4j_manager.setup_database()
    
    if success:
        print("✅ Neo4j database setup completed")
        print("   - Database: hotel_ai_staff")
        print("   - Indexes created for performance")
        print("   - Constraints applied for data integrity")
        print("   - Sample data loaded")
    else:
        print("❌ Neo4j setup failed")
        return False
    
    # Step 2: Test Analytics Engine
    print("\n2️⃣  Testing Performance Analytics Engine...")
    try:
        from app.models.staff.neo4j_schema import StaffNeo4jManager
        analytics = PerformanceAnalyticsEngine(StaffNeo4jManager(neo4j_manager))
        
        # Generate sample reports
        hk_report = await analytics.generate_department_report("HK", 30)
        print(f"✅ Housekeeping report generated: {len(hk_report)} sections")
        
        collab_insights = await analytics.get_collaboration_insights("HK001")
        print(f"✅ Collaboration insights generated: {len(collab_insights)} metrics")
        
    except Exception as e:
        print(f"❌ Analytics engine test failed: {e}")
    
    # Step 3: Show Customization Options
    print("\n3️⃣  Department Logic Customization Options...")
    customizer = DepartmentLogicCustomizer()
    
    for dept_type in ["housekeeping", "food_beverage", "front_office"]:
        rules = customizer.get_department_rules(dept_type)
        print(f"\n📋 {dept_type.upper()} Rules:")
        for key, value in rules.items():
            if isinstance(value, dict):
                print(f"   {key}:")
                for sub_key, sub_value in value.items():
                    print(f"     - {sub_key}: {sub_value}")
            else:
                print(f"   {key}: {value}")
    
    print("\n🎉 DEPLOYMENT COMPLETE!")
    print("\n📋 Next Steps:")
    print("1. Configure Neo4j connection settings in your environment")
    print("2. Customize department rules for your hotel's specific needs")
    print("3. Set up automated performance reporting schedules")
    print("4. Integrate with existing ERP system (Tryton/ERPNext)")
    print("5. Configure real-time dashboard alerts and notifications")
    
    return True

# Configuration validation
def validate_deployment_config():
    """Validate deployment configuration"""
    print("\n🔍 VALIDATING DEPLOYMENT CONFIGURATION")
    
    # Check Neo4j configuration
    required_neo4j_keys = ["uri", "username", "password", "database"]
    for key in required_neo4j_keys:
        if key not in NEO4J_CONFIG:
            print(f"❌ Missing Neo4j config: {key}")
            return False
    
    print("✅ Neo4j configuration valid")
    
    # Check indexes configuration
    if not STAFF_INDEXES:
        print("❌ No indexes configured")
        return False
    
    print(f"✅ {len(STAFF_INDEXES)} indexes configured")
    
    return True

if __name__ == "__main__":
    # Validate configuration first
    if validate_deployment_config():
        import asyncio
        asyncio.run(deploy_complete_system())