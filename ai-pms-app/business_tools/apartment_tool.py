# app/business_tools/apartment_tool.py
"""
ApartmentTool - Comprehensive tool for apartment and residential property management
Provides standalone functionality without ERP dependencies
"""

from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import uuid
import json
from core.neo4j_db import neo4j_manager
from core.neo4j_schemas import (
    NodeFactory, 
    RelationshipFactory,
    PropertyType,
    UnitType,
    LeaseStatus,
    MaintenancePriority,
    TenantStatus
)


class ApartmentTool:
    """Standalone apartment management tool with Neo4j integration"""
    
    def __init__(self):
        self.neo4j_manager = neo4j_manager
    
    # ==================== PROPERTY MANAGEMENT ====================
    
    async def create_property(self, property_data: Dict) -> Dict:
        """Create new apartment property"""
        try:
            property_id = property_data.get("property_id", f"prop_{uuid.uuid4().hex[:8]}")
            
            # Create property node
            property_node = NodeFactory.create_property_node(
                id=property_id,
                name=property_data["name"],
                property_type=PropertyType(property_data.get("property_type", "apartment")),
                address=property_data["address"],
                city=property_data["city"],
                state=property_data["state"],
                postal_code=property_data["postal_code"],
                total_units=property_data["total_units"],
                amenities=property_data.get("amenities", []),
                year_built=property_data.get("year_built"),
                management_company=property_data.get("management_company"),
                contact_phone=property_data.get("contact_phone"),
                contact_email=property_data.get("contact_email")
            )
            
            async with self.neo4j_manager.get_session() as session:
                await session.run("""
                    CREATE (p:Property $properties)
                """, properties=property_node["properties"])
                
                return {
                    "success": True,
                    "property_id": property_id,
                    "message": "Property created successfully"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to create property"
            }
    
    async def search_properties(self, search_criteria: Optional[Dict] = None) -> List[Dict]:
        """Search for properties based on criteria"""
        try:
            search_criteria = search_criteria or {}
            
            query = """
                MATCH (p:Property)
                WHERE 1=1
            """
            
            params = {}
            
            # Add filters
            if search_criteria.get("property_type"):
                query += " AND p.property_type = $property_type"
                params["property_type"] = search_criteria["property_type"]
            
            if search_criteria.get("city"):
                query += " AND p.city = $city"
                params["city"] = search_criteria["city"]
            
            if search_criteria.get("min_units"):
                query += " AND p.total_units >= $min_units"
                params["min_units"] = search_criteria["min_units"]
            
            query += " RETURN p ORDER BY p.name"
            
            async with self.neo4j_manager.get_session() as session:
                result = await session.run(query, params)
                records = []
                async for record in result:
                    properties = dict(record["p"])
                    records.append(properties)
                
                return {
                    "success": True,
                    "properties": records,
                    "count": len(records)
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "properties": []
            }
    
    # ==================== UNIT MANAGEMENT ====================
    
    async def create_unit(self, unit_data: Dict) -> Dict:
        """Create new apartment unit"""
        try:
            unit_id = unit_data.get("unit_id", f"unit_{uuid.uuid4().hex[:8]}")
            
            # Create unit node
            unit_node = NodeFactory.create_unit_node(
                id=unit_id,
                property_id=unit_data["property_id"],
                unit_number=unit_data["unit_number"],
                unit_type=UnitType(unit_data["unit_type"]),
                bedrooms=unit_data["bedrooms"],
                bathrooms=unit_data["bathrooms"],
                square_footage=unit_data["square_footage"],
                base_rent=unit_data["base_rent"],
                is_furnished=unit_data.get("is_furnished", False),
                floor_level=unit_data.get("floor_level"),
                max_occupants=unit_data.get("max_occupants", 2),
                amenities=unit_data.get("amenities"),
                description=unit_data.get("description")
            )
            
            async with self.neo4j_manager.get_session() as session:
                # Create unit node
                await session.run("""
                    CREATE (u:Unit $properties)
                """, properties=unit_node["properties"])
                
                # Create relationship to property
                relationship = RelationshipFactory.create_property_has_units_relationship(
                    unit_data["property_id"], unit_id
                )
                
                await session.run("""
                    MATCH (p:Property {id: $property_id})
                    MATCH (u:Unit {id: $unit_id})
                    CREATE (p)-[:HAS_UNIT]->(u)
                """, property_id=unit_data["property_id"], unit_id=unit_id)
                
                return {
                    "success": True,
                    "unit_id": unit_id,
                    "message": "Unit created successfully"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to create unit"
            }
    
    async def search_available_units(self, search_criteria: Optional[Dict] = None) -> List[Dict]:
        """Search for available apartment units"""
        try:
            search_criteria = search_criteria or {}
            
            query = """
                MATCH (p:Property)-[:HAS_UNIT]->(u:Unit)
                WHERE u.is_available = true
            """
            
            params = {}
            
            # Add filters
            if search_criteria.get("bedrooms"):
                query += " AND u.bedrooms = $bedrooms"
                params["bedrooms"] = search_criteria["bedrooms"]
            
            if search_criteria.get("max_rent"):
                query += " AND u.base_rent <= $max_rent"
                params["max_rent"] = search_criteria["max_rent"]
            
            if search_criteria.get("property_id"):
                query += " AND u.property_id = $property_id"
                params["property_id"] = search_criteria["property_id"]
            
            if search_criteria.get("unit_type"):
                query += " AND u.unit_type = $unit_type"
                params["unit_type"] = search_criteria["unit_type"]
            
            query += """
                RETURN u, p as property
                ORDER BY u.base_rent ASC
            """
            
            async with self.neo4j_manager.get_session() as session:
                result = await session.run(query, params)
                units = []
                async for record in result:
                    unit_data = dict(record["u"])
                    property_data = dict(record["property"])
                    
                    units.append({
                        **unit_data,
                        "property": property_data
                    })
                
                return {
                    "success": True,
                    "units": units,
                    "count": len(units),
                    "search_criteria": search_criteria
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "units": []
            }
    
    async def update_unit_availability(self, unit_id: str, is_available: bool) -> Dict:
        """Update unit availability status"""
        try:
            async with self.neo4j_manager.get_session() as session:
                await session.run("""
                    MATCH (u:Unit {id: $unit_id})
                    SET u.is_available = $is_available, u.updated_at = datetime()
                """, unit_id=unit_id, is_available=is_available)
                
                return {
                    "success": True,
                    "unit_id": unit_id,
                    "is_available": is_available,
                    "message": "Unit availability updated"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to update unit availability"
            }
    
    # ==================== TENANT MANAGEMENT ====================
    
    async def create_tenant(self, tenant_data: Dict) -> Dict:
        """Create new tenant profile"""
        try:
            tenant_id = tenant_data.get("tenant_id", f"tenant_{uuid.uuid4().hex[:8]}")
            
            # Create tenant node
            tenant_node = NodeFactory.create_tenant_node(
                id=tenant_id,
                first_name=tenant_data["first_name"],
                last_name=tenant_data["last_name"],
                email=tenant_data["email"],
                phone=tenant_data["phone"],
                date_of_birth=tenant_data["date_of_birth"],
                emergency_contact_name=tenant_data["emergency_contact_name"],
                emergency_contact_phone=tenant_data["emergency_contact_phone"],
                annual_income=tenant_data.get("annual_income"),
                employer=tenant_data.get("employer"),
                status=TenantStatus(tenant_data.get("status", "prospective")),
                credit_score=tenant_data.get("credit_score"),
                background_check_status=tenant_data.get("background_check_status")
            )
            
            async with self.neo4j_manager.get_session() as session:
                await session.run("""
                    CREATE (t:Tenant $properties)
                """, properties=tenant_node["properties"])
                
                return {
                    "success": True,
                    "tenant_id": tenant_id,
                    "message": "Tenant created successfully"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to create tenant"
            }
    
    async def screen_tenant(self, tenant_data: Dict) -> Dict:
        """Perform tenant screening with basic scoring algorithm"""
        try:
            screening_score = 0
            max_score = 100
            screening_details = {}
            
            # Credit score check (40% weight)
            credit_score = tenant_data.get("credit_score", 0)
            if credit_score >= 700:
                credit_score_rating = 40
            elif credit_score >= 650:
                credit_score_rating = 30
            elif credit_score >= 600:
                credit_score_rating = 20
            else:
                credit_score_rating = 0
            
            screening_score += credit_score_rating
            screening_details["credit_score"] = {
                "score": credit_score,
                "rating": credit_score_rating,
                "weight": "40%"
            }
            
            # Income check (30% weight)
            annual_income = tenant_data.get("annual_income", 0)
            rent_amount = tenant_data.get("monthly_rent", 1000)
            income_to_rent_ratio = (annual_income / 12) / rent_amount if rent_amount > 0 else 0
            
            if income_to_rent_ratio >= 3:
                income_rating = 30
            elif income_to_rent_ratio >= 2.5:
                income_rating = 25
            elif income_to_rent_ratio >= 2:
                income_rating = 20
            else:
                income_rating = 0
            
            screening_score += income_rating
            screening_details["income_analysis"] = {
                "annual_income": annual_income,
                "monthly_rent": rent_amount,
                "income_to_rent_ratio": income_to_rent_ratio,
                "rating": income_rating,
                "weight": "30%"
            }
            
            # Employment stability (20% weight)
            employer = tenant_data.get("employer")
            if employer and len(employer) > 0:
                employment_rating = 20
            else:
                employment_rating = 0
            
            screening_score += employment_rating
            screening_details["employment_stability"] = {
                "has_employer": bool(employer),
                "rating": employment_rating,
                "weight": "20%"
            }
            
            # Background check (10% weight)
            background_status = tenant_data.get("background_check_status", "pending")
            if background_status == "clear":
                background_rating = 10
            elif background_status == "review":
                background_rating = 5
            else:
                background_rating = 0
            
            screening_score += background_rating
            screening_details["background_check"] = {
                "status": background_status,
                "rating": background_rating,
                "weight": "10%"
            }
            
            # Determine approval
            approved = screening_score >= 70
            recommendation = "APPROVED" if approved else "DENIED"
            
            if screening_score >= 90:
                risk_level = "LOW"
            elif screening_score >= 70:
                risk_level = "MEDIUM"
            else:
                risk_level = "HIGH"
            
            return {
                "success": True,
                "screening_score": screening_score,
                "max_score": max_score,
                "recommendation": recommendation,
                "approved": approved,
                "risk_level": risk_level,
                "screening_details": screening_details,
                "message": f"Tenant screening complete: {recommendation} ({screening_score}/{max_score})"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to complete tenant screening"
            }
    
    # ==================== LEASE MANAGEMENT ====================
    
    async def create_lease(self, lease_data: Dict) -> Dict:
        """Create new lease agreement"""
        try:
            lease_id = lease_data.get("lease_id", f"lease_{uuid.uuid4().hex[:8]}")
            
            # Create lease node
            lease_node = NodeFactory.create_lease_node(
                id=lease_id,
                unit_id=lease_data["unit_id"],
                tenant_id=lease_data["tenant_id"],
                lease_start=lease_data["lease_start"],
                lease_end=lease_data["lease_end"],
                monthly_rent=lease_data["monthly_rent"],
                security_deposit=lease_data["security_deposit"],
                status=LeaseStatus(lease_data.get("status", "pending")),
                lease_type=lease_data.get("lease_type", "standard"),
                renewal_option=lease_data.get("renewal_option", False)
            )
            
            async with self.neo4j_manager.get_session() as session:
                # Create lease node
                await session.run("""
                    CREATE (l:Lease $properties)
                """, properties=lease_node["properties"])
                
                # Create relationships
                await session.run("""
                    MATCH (u:Unit {id: $unit_id})
                    MATCH (l:Lease {id: $lease_id})
                    MATCH (t:Tenant {id: $tenant_id})
                    CREATE (u)-[:CURRENT_LEASE]->(l)
                    CREATE (l)-[:LEASED_TO]->(t)
                """, unit_id=lease_data["unit_id"], lease_id=lease_id, tenant_id=lease_data["tenant_id"])
                
                # Update unit availability
                await self.update_unit_availability(lease_data["unit_id"], False)
                
                return {
                    "success": True,
                    "lease_id": lease_id,
                    "message": "Lease created successfully"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to create lease"
            }
    
    async def process_lease_application(self, application_data: Dict) -> Dict:
        """Process complete lease application workflow"""
        try:
            # Step 1: Create tenant if not exists
            tenant_result = await self.create_tenant(application_data["tenant_info"])
            if not tenant_result["success"]:
                return tenant_result
            
            tenant_id = tenant_result["tenant_id"]
            
            # Step 2: Perform tenant screening
            screening_result = await self.screen_tenant(application_data["tenant_info"])
            
            if not screening_result["approved"]:
                return {
                    "success": False,
                    "application_status": "DENIED",
                    "screening_result": screening_result,
                    "message": "Lease application denied based on screening results"
                }
            
            # Step 3: Create lease if approved
            lease_data = {
                "unit_id": application_data["unit_id"],
                "tenant_id": tenant_id,
                "lease_start": application_data["lease_start"],
                "lease_end": application_data["lease_end"],
                "monthly_rent": application_data["monthly_rent"],
                "security_deposit": application_data["security_deposit"],
                "status": "pending"
            }
            
            lease_result = await self.create_lease(lease_data)
            
            return {
                "success": True,
                "application_status": "APPROVED",
                "tenant_id": tenant_id,
                "lease_id": lease_result.get("lease_id"),
                "screening_result": screening_result,
                "lease_result": lease_result,
                "message": "Lease application approved and processed successfully"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to process lease application"
            }
    
    async def get_lease_details(self, lease_id: str) -> Dict:
        """Get comprehensive lease details"""
        try:
            query = """
                MATCH (l:Lease {id: $lease_id})
                OPTIONAL MATCH (u:Unit)-[:CURRENT_LEASE]->(l)
                OPTIONAL MATCH (l)-[:LEASED_TO]->(t:Tenant)
                OPTIONAL MATCH (p:Property)-[:HAS_UNIT]->(u)
                RETURN l, u, t, p as property
            """
            
            async with self.neo4j_manager.get_session() as session:
                result = await session.run(query, lease_id=lease_id)
                record = await result.single()
                
                if record:
                    lease_data = dict(record["l"]) if record["l"] else {}
                    unit_data = dict(record["u"]) if record["u"] else {}
                    tenant_data = dict(record["t"]) if record["t"] else {}
                    property_data = dict(record["property"]) if record["property"] else {}
                    
                    return {
                        "success": True,
                        "lease": lease_data,
                        "unit": unit_data,
                        "tenant": tenant_data,
                        "property": property_data
                    }
                else:
                    return {
                        "success": False,
                        "message": "Lease not found"
                    }
                    
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to get lease details"
            }
    
    # ==================== MAINTENANCE MANAGEMENT ====================
    
    async def create_maintenance_request(self, request_data: Dict) -> Dict:
        """Create maintenance request"""
        try:
            maintenance_id = request_data.get("maintenance_id", f"mr_{uuid.uuid4().hex[:8]}")
            
            # Create maintenance request node
            maintenance_node = NodeFactory.create_maintenance_request_node(
                id=maintenance_id,
                unit_id=request_data["unit_id"],
                tenant_id=request_data["tenant_id"],
                issue_type=request_data["issue_type"],
                description=request_data["description"],
                priority=MaintenancePriority(request_data.get("priority", "medium")),
                assigned_agent_id=request_data.get("assigned_agent_id"),
                status=request_data.get("status", "open")
            )
            
            async with self.neo4j_manager.get_session() as session:
                # Create maintenance node
                await session.run("""
                    CREATE (mr:MaintenanceRequest $properties)
                """, properties=maintenance_node["properties"])
                
                # Create relationships
                await session.run("""
                    MATCH (u:Unit {id: $unit_id})
                    MATCH (mr:MaintenanceRequest {id: $maintenance_id})
                    MATCH (t:Tenant {id: $tenant_id})
                    CREATE (u)-[:HAS_MAINTENANCE]->(mr)
                    CREATE (t)-[:SUBMITTED]->(mr)
                """, unit_id=request_data["unit_id"], maintenance_id=maintenance_id, tenant_id=request_data["tenant_id"])
                
                return {
                    "success": True,
                    "maintenance_id": maintenance_id,
                    "message": "Maintenance request created successfully"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to create maintenance request"
            }
    
    async def assign_maintenance_request(self, maintenance_id: str, agent_id: str) -> Dict:
        """Assign maintenance request to agent"""
        try:
            async with self.neo4j_manager.get_session() as session:
                await session.run("""
                    MATCH (mr:MaintenanceRequest {id: $maintenance_id})
                    MATCH (a:Agent {id: $agent_id})
                    CREATE (mr)-[:ASSIGNED_TO]->(a)
                    SET mr.assigned_agent_id = $agent_id, mr.status = 'assigned', mr.updated_at = datetime()
                """, maintenance_id=maintenance_id, agent_id=agent_id)
                
                return {
                    "success": True,
                    "maintenance_id": maintenance_id,
                    "assigned_agent_id": agent_id,
                    "message": "Maintenance request assigned successfully"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to assign maintenance request"
            }
    
    # ==================== ANALYTICS ====================
    
    async def get_property_occupancy_rate(self, property_id: str) -> Dict:
        """Calculate property occupancy rate"""
        try:
            query = """
                MATCH (p:Property {id: $property_id})-[:HAS_UNIT]->(u:Unit)
                OPTIONAL MATCH (u)-[:CURRENT_LEASE]->(l:Lease {status: 'active'})
                WITH p, COUNT(u) as total_units, COUNT(l) as occupied_units
                RETURN p.name as property_name, total_units, occupied_units, 
                       (toFloat(occupied_units) / total_units * 100) as occupancy_rate
            """
            
            async with self.neo4j_manager.get_session() as session:
                result = await session.run(query, property_id=property_id)
                record = await result.single()
                
                if record:
                    return {
                        "success": True,
                        "property_id": property_id,
                        "property_name": record["property_name"],
                        "total_units": record["total_units"],
                        "occupied_units": record["occupied_units"],
                        "occupancy_rate": round(record["occupancy_rate"], 2)
                    }
                else:
                    return {
                        "success": False,
                        "message": "Property not found"
                    }
                    
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to calculate occupancy rate"
            }
    
    async def get_average_rent_by_unit_type(self, property_id: str = None) -> Dict:
        """Get average rent by unit type"""
        try:
            where_clause = ""
            params = {}
            
            if property_id:
                where_clause = "WHERE u.property_id = $property_id"
                params["property_id"] = property_id
            
            query = f"""
                MATCH (u:Unit)
                {where_clause}
                RETURN u.unit_type, AVG(u.base_rent) as avg_rent, COUNT(u) as unit_count
                ORDER BY avg_rent ASC
            """
            
            async with self.neo4j_manager.get_session() as session:
                result = await session.run(query, params)
                rent_data = []
                async for record in result:
                    rent_data.append({
                        "unit_type": record["unit_type"],
                        "average_rent": round(record["avg_rent"], 2),
                        "unit_count": record["unit_count"]
                    })
                
                return {
                    "success": True,
                    "rent_by_unit_type": rent_data,
                    "property_id": property_id
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to get average rent data"
            }

    # ==================== HYBRID ACCOMMODATION SEARCH ====================
    
    async def search_hybrid_accommodations(
        self,
        criteria: Dict[str, Any],
        stay_duration: int
    ) -> Dict[str, Any]:
        """Search both extended stay hotel rooms and apartments"""
        
        results = {
            "extended_stay_rooms": [],
            "apartment_units": [],
            "comparison_analysis": {},
            "recommendations": []
        }
        
        try:
            # Search extended stay rooms if duration >= 14 nights
            if stay_duration >= 14:
                room_results = await self._search_extended_stay_rooms(criteria, stay_duration)
                results["extended_stay_rooms"] = room_results
            
            # Search apartments
            apartment_results = await self.search_available_units(criteria)
            results["apartment_units"] = apartment_results.get("units", [])
            
            # Generate comparison analysis
            results["comparison_analysis"] = await self._compare_accommodation_types(
                results["extended_stay_rooms"],
                results["apartment_units"],
                stay_duration
            )
            
            # Generate recommendations
            results["recommendations"] = await self._generate_recommendations(
                results["comparison_analysis"],
                criteria,
                stay_duration
            )
            
            return {
                "success": True,
                "results": results,
                "stay_duration_days": stay_duration,
                "search_timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def _search_extended_stay_rooms(self, criteria: Dict, stay_duration: int) -> List[Dict]:
        """Search extended stay hotel rooms"""
        try:
            async with self.neo4j_manager.get_session() as session:
                # Query for extended stay compatible rooms
                query = """
                MATCH (r:Room)
                WHERE r.supports_extended_stay = true OR r.room_type IN ['extended_stay', 'corporate_suite', 'serviced_apartment']
                AND r.status = 'available'
                OPTIONAL MATCH (r)-[:IN_PROPERTY]->(p:Property)
                RETURN r.room_number as room_number,
                       r.room_type as room_type,
                       r.base_rate as nightly_rate,
                       r.max_occupancy as max_occupancy,
                       r.bed_configuration as bed_configuration,
                       r.amenities as amenities,
                       r.extended_stay_config as extended_stay_config,
                       p.name as property_name,
                       p.id as property_id
                """
                
                if "bedrooms" in criteria:
                    query += " AND r.max_occupancy >= $min_occupancy"
                
                if "max_rent" in criteria:
                    query += " AND r.base_rate <= $max_nightly_rate"
                
                # Calculate monthly equivalent for comparison
                query += """
                ORDER BY r.base_rate ASC
                LIMIT 10
                """
                
                params = {
                    "min_occupancy": criteria.get("bedrooms", 0) + 1,
                    "max_nightly_rate": criteria.get("max_rent", 1000) / 30  # Convert monthly to nightly
                }
                
                result = await session.run(query, params)
                rooms = []
                
                for record in result:
                    room_data = dict(record)
                    # Calculate pricing for extended stay
                    nightly_rate = room_data["nightly_rate"]
                    weekly_rate = nightly_rate * 7 * 0.85  # 15% weekly discount
                    monthly_rate = nightly_rate * 30 * 0.75  # 25% monthly discount
                    
                    # Calculate total for stay duration
                    if stay_duration >= 30:
                        months = stay_duration // 30
                        remaining_days = stay_duration % 30
                        total_cost = months * monthly_rate + remaining_days * nightly_rate * 0.85
                    elif stay_duration >= 14:
                        weeks = stay_duration // 7
                        remaining_days = stay_duration % 7
                        total_cost = weeks * weekly_rate + remaining_days * nightly_rate * 0.90
                    else:
                        total_cost = stay_duration * nightly_rate * 0.90  # 10% extended stay discount
                    
                    room_data.update({
                        "weekly_rate": round(weekly_rate, 2),
                        "monthly_rate": round(monthly_rate, 2),
                        "total_cost": round(total_cost, 2),
                        "avg_daily_cost": round(total_cost / stay_duration, 2),
                        "accommodation_type": "extended_stay_hotel"
                    })
                    rooms.append(room_data)
                
                return rooms
                
        except Exception as e:
            return []

    async def _compare_accommodation_types(
        self,
        rooms: List[Dict],
        apartments: List[Dict],
        duration: int
    ) -> Dict[str, Any]:
        """Compare extended stay rooms vs apartments"""
        
        # Calculate average costs
        avg_room_monthly = sum(r.get("monthly_rate", r.get("total_cost", 0) / duration * 30) for r in rooms) / len(rooms) if rooms else 0
        avg_apartment_monthly = sum(a.get("base_rent", 0) for a in apartments) / len(apartments) if apartments else 0
        
        return {
            "cost_comparison": {
                "extended_stay_avg_monthly": round(avg_room_monthly, 2),
                "apartment_avg_monthly": round(avg_apartment_monthly, 2),
                "savings_potential": round(avg_apartment_monthly - avg_room_monthly, 2) if avg_room_monthly > 0 else 0
            },
            "amenities_comparison": {
                "hotel_services": ["daily_housekeeping", "room_service", "concierge", "maintenance_included"],
                "apartment_features": ["full_kitchen", "more_space", "privacy", "laundry_facilities"],
                "shared_features": ["wifi", "utilities_included", "parking_available"]
            },
            "flexibility_comparison": {
                "extended_stay": {
                    "pros": ["shorter_commitment", "hotel_services", "no_lease_application"],
                    "cons": ["higher_cost", "less_space", "limited_kitchen"]
                },
                "apartment": {
                    "pros": ["more_space", "full_kitchen", "better_value", "home_environment"],
                    "cons": ["lease_commitment", "application_process", "fewer_services"]
                }
            },
            "recommendation_factors": {
                "duration_optimal": duration >= 30,  # Apartments better for longer stays
                "space_priority": True,  # Apartments generally offer more space
                "service_priority": duration < 21,  # Hotel services better for shorter stays
                "budget_sensitivity": avg_apartment_monthly < avg_room_monthly if both_available else None
            }
        }

    async def _generate_recommendations(
        self,
        comparison: Dict[str, Any],
        criteria: Dict[str, Any],
        duration: int
    ) -> List[Dict[str, Any]]:
        """Generate personalized accommodation recommendations"""
        recommendations = []
        
        duration_optimal = comparison["recommendation_factors"]["duration_optimal"]
        cost_comparison = comparison["cost_comparison"]["savings_potential"]
        
        if duration >= 30 and cost_comparison > 100:
            recommendations.append({
                "type": "apartment",
                "priority": "high",
                "title": "Best Value: Apartment Rental",
                "reasoning": f"For {duration}+ days, apartments offer significant savings (${cost_comparison}/month) with more space and full kitchen facilities.",
                "pros": ["cost_effective", "more_space", "full_kitchen", "home_environment"],
                "cons": ["lease_commitment", "application_required"]
            })
        elif duration >= 14 and duration < 30:
            recommendations.append({
                "type": "hybrid",
                "priority": "medium",
                "title": "Flexible Option: Extended Stay Hotel",
                "reasoning": f"For {duration} days, extended stay hotels offer convenience with shorter commitment and hotel services.",
                "pros": ["no_long_term_commitment", "hotel_services", "easy_booking"],
                "cons": ["higher_cost", "limited_space"]
            })
        else:
            recommendations.append({
                "type": "hotel",
                "priority": "high",
                "title": "Recommended: Standard Hotel",
                "reasoning": f"For {duration} days, standard hotel booking is most cost-effective and convenient.",
                "pros": ["most_flexible", "no_commitment", "full_services"],
                "cons": ["higher_daily_rate", "limited_kitchen"]
            })
        
        # Add business traveler recommendation if relevant
        if "business" in criteria.get("request_type", "").lower():
            recommendations.append({
                "type": "corporate_suite",
                "priority": "high",
                "title": "Business Traveler: Corporate Suite",
                "reasoning": "Corporate suites offer business amenities, workspace, and flexible billing for extended business trips.",
                "pros": ["business_amenities", "workspace", "flexible_billing", "hotel_services"],
                "cons": ["premium_pricing"]
            })
        
        return recommendations