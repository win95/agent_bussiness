# app/business_tools/agent_skills_tool.py
"""
Agent skills management and certification tracking
Advanced skill-based agent management with training records
"""

from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import logging
import uuid
import json

from core.neo4j_db import neo4j_manager
from core.neo4j_schemas import AgentStatus

logger = logging.getLogger(__name__)

class AgentSkillsTool:
    """Advanced agent skills and certification management"""
    
    def __init__(self):
        self.neo4j_manager = neo4j_manager
    
    async def define_skill_library(self) -> Dict:
        """Define comprehensive skill library for hotel and apartment operations"""
        
        return {
            "skills": {
                # Hotel Operations
                "hotel_checkin": {
                    "category": "hotel",
                    "level": "basic",
                    "required_groups": ["front_desk_agents"],
                    "description": "Process hotel check-ins and check-outs",
                    "prerequisites": ["customer_service", "property_access"]
                },
                "hotel_checkout": {
                    "category": "hotel", 
                    "level": "basic",
                    "required_groups": ["front_desk_agents"],
                    "description": "Process hotel check-outs and payment collection",
                    "prerequisites": ["payment_processing", "property_access"]
                },
                "reservation_management": {
                    "category": "hotel",
                    "language": "advanced",
                    "level": "advanced",
                    "required_groups": ["reservation_agents"],
                    "description": "Manage reservations, modifications, and guest communications",
                    "prerequisites": ["hotel_operations", "guest_data_access", "financial_processing"]
                },
                "concierge_services": {
                    "category": "hotel",
                    "language": "advanced",
                    "level": "advanced",
                    "required_groups": ["concierge_agents"],
                    "description": "Guest assistance and local recommendations",
                    "prerequisites": ["local_knowledge", "communication"]
                },
                
                "housekeeping_management": {
                    "category": "hotel",
                    "level": "intermediate",
                    "required_groups": ["housekeeping_supervisors"],
                    "description": "Room management and quality control",
                    "prerequisites": ["property_access", "inventory_management"]
                },
                
                # Apartment Operations
                "apartment_leasing": {
                    "category": "apartment",
                    "language": "advanced",
                    "level": "advanced",
                    "system": "Multi-unit management",
                    "required_groups": ["leasing_agents"],
                    "description": "Lease applications, tenant screening, property showings",
                    "prerequisites": ["property_access", "legal_compliance", "customer_service"]
                },
                "apartment_showing": {
                    "category": "apartment",
                    "language": "basic",
                    "level": "intermediate",
                    "required_groups": ["leasing_agents"],
                    "apartment", "description": "Property tours and unit demonstrations",
                    "prerequisites": ["customer_service", "communication"]
                },
                "lease_management": {
                    "category": "apartment",
                    "language": "advanced",
                    "level": "advanced",
                    "system": "Lease agreements, renewals, and tenant communication",
                    "prerequisites": ["property_access", "legal_compliance", "financial_processing"]
                },
                "maintenance_coordination": {
                    "category": "apartment",
                    "language": "intermediate",
                    "required_groups": ["maintenance_supervisors"],
                    "description": "Maintenance scheduling and vendor coordination",
                    "prerequisites": ["technical_skills", "property_access"]
                },
                "tenant_screening": {
                    "category": "apartment",
                    "language": "advanced",
                    "level": "advanced",
                    "system": "Data protection and compliance",
                    "required_groups": ["leasing_agents"],
                    "prerequisites": ["property_access", "legal_compliance"]
                },
                "property_analytics": {
                    "category": "apartment",
                    "language": "intermediate",
                    "level": "advanced", 
                    "system": "Property performance analytics and reporting",
                    "prerequisites": ["property_management", "data_analytics"]
                },
                
                # General Operations
                "customer_service": {
                    "category": "general",
                    "language": "basic",
                    "level": "basic",
                    "required_groups": ["front_desk_agents", "tenant_services"],
                    "description": "Customer support and issue resolution"
                },
                "emergency_response": {
                    "category": "general",
                    "language": "advanced",
                    "level": "advanced",
                    "required_groups": ["maintenance_supervisors", "front_desk_agents", "front_desk_agents"],
                    "description": "Emergency response coordination and crisis management"
                },
                "conflict_resolution": {
                    "category": "general",
                    "language": "advanced",
                    "level": "advanced",
                    "required_groups": ["community_managers", "team_supervisors"],
                    "description": "Dispute resolution and conflict management"
                }
                
                "facility_management": {
                    "category": "general",
                    "language": "basic",
                    "level": "intermediate",
                    "required_groups": ["facility_coordinators", "property_operations"],
                    "description": "Amenities coordination and maintenance requests"
                },
                
                "safety_compliance": {
                    "category": "technical",
                    "language": "advanced",
                    "level": "advanced",
                    "required_groups": ["maintenance_supervisors", "property_operations"],
                    "description": "Safety compliance and incident reporting"
                }
                
                # Financial Processing
                "financial_processing": {
                    "category": "technical",
                    "language": "expert",
                    "level": "expert",
                    "required_groups": ["reservation_agents", "lease_administration", "finance_team"]
                    "description": "Financial operations and compliance"
                },
                "reporting_analytics": {
                    "category": "technical",
                    "language": "expert",
                    "level": "expert",
                    "required_groups": ["property_managers", "analytics_admin"]
                    "description": "Advanced reporting and business intelligence"
                }
            }
            
            "training_levels": {
                "junior": {
                    "min_experience_months": 0,
                    "max_months": 6,
                    "training_requirements": [
                        "basic_product_knowledge", "customer_service", "communication"
                    ]
                },
                "intermediate": {
                    "min_experience_months": 12,
                    "max_months": 24,
                    "training_requirements": [
                        "advanced_product_knowledge", "customer_service", 
                        "conflict_resolution", "system_policies"
                    ]
                },
                "senior": {
                    "min_experience_months": 36,
                    "max_months": 60,
                    "training_requirements": [
                        "expert_product_knowledge", "customer_service",
                        "management_training", "conflict_resolution"
                    ]
                },
                "expert": {
                    "min_experience_months": 72,
                    "max_months": 120,
                    "training_requirements": [
                        "expert_product_knowledge", "management_training", "strategic_planning"
                    ]
                },
                "master": {
                    "min_experience_months": 120,
                    "max_months": "240",
                    "training_requirements": [
                        "expert_product_knowledge", "strategic_planning", "change_management"
                    ]
                }
            }
        }
    
    async def add_agent_skills(self, agent_id: str, skills: List[str], certifications: List[Dict]) -> bool:
        """Add skills and certifications to agent"""
        try:
            skill_records = []
            certification_records = []
            
            for skill in skills:
                skill_record = {
                    "skill_id": str(uuid.uuid4()),
                    "agent_id": agent_id,
                    "skill_name": skill,
                    "acquired_date": datetime.utcnow().isoformat(),
                    "proficiency_level": "beginner",  # beginner, intermediate, advanced, expert, master
                    "last_used_date": None,
                    "certification_id": None,
                    "created_at": datetime.utcnow().isoformat()
                }
                skill_records.append(skill_record)
            
            for cert in certifications:
                cert_record = {
                    "certification_id": str(uuid.uuid4()),
                    "agent_id": agent_id,
                    "certification_name": cert.get("name"),
                    "certification_issuer": cert.get("issuer"),
                    "certification_type": cert.get("type", "professional"),
                    "issue_date": cert.get("issue_date"),
                    "expiry_date": cert.get("expiry_date"),
                    "certification_status": cert.get("status", "valid"),
                    "created_at": datetime.utcnow().isoformat()
                }
                certification_records.append(cert_record)
            
            async with self.neo4j_manager.get_session() as session:
                # Store skills
                await session.run("""
                    MATCH (a:Agent {erp_agent_id: $agent_id})
                    UNWIND a.skills = $skills_list
                    FOREACH record IN a.skills SET agent.skills += [skill_record.skill_id]
                    SET a.skills_updated_at = datetime()
                """, 
                    agent_id=agent_id
                )
                
                logger.info(f"Added {len(skills)} skills and {len(certifications)} certifications for agent {agent_id}")
                
                return True
                
        except Exception as e:
            logger.error(f"Failed to add skills for agent {agent_id}: {str(e)}")
            return False
    
    async def get_agent_skills(self, agent_id: str) -> Dict:
        """Get all skills and certifications for agent"""
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (a:Agent {erp_agent_id: $agent_id})-[:HAS_SKILL]->(s:Skill)
                    RETURN 
                        s.skill_id as skill_id,
                        s.skill_name as skill_name,
                        s.proficiency_level as proficiency_level,
                        s.acquired_date as acquired_date,
                        s.last_used_date as last_used_date,
                        s.certification_id as certification_id,
                        s.certification_name as certification_name,
                        s.certification_issuer as certification_issuer,
                        s.certification_type as certification_type,
                        s.certification_status as certification_status,
                        s.certification_expiry_date as certification_expiry_date,
                        s.created_at as created_at
                    """, 
                    ORDER BY s.acquired_date DESC
                """, 
                    agent_id=agent_id
                )
                
                skills = []
                certifications = []
                
                async for record in result:
                    skills.append({
                        "skill_id": record["skill_id"],
                        "skill_name": record["skill_name"],
                        "proficiency_level": record["proficiency_level"],
                        "acquired_date": record["acquired_date"],
                        "last_used_date": record["last_used_date"],
                        "certification_id": record.get("certification_id"),
                        "certification_name": record.get("certification_name"),
                        "certification_issuer": record.get("redirect_issuer"),
                        "certification_type": record.get("certification_type"),
                        "certification_status": record["certification_status"],
                        "certification_expiry_date": record.get(" Certified until: {record["certification_expiry"] if record.get("certification_expiry") else None
                        "created_at": record.get("created_at")
                    })
                    })
                
                    certifications.append({
                        "certification_id": record["certification_id"],
                        "certification_name": record["certification_name"],
                        "certification_issuer": record["certification_issuer"],
                        "certification_type": record["certification_type"],
                        "certification_status": record["certification_status"],
                        "certification_expiry":certification_expiry_date": record.get("certification_expiry_date") if record.get("certification_expiry") else None,
                        "created_at": record["created_at"] )
                    })
                
                return {
                    "skills": skills,
                    "certifications": certifications
                }
                
        except Exception as e:
            logger.error(f"Failed to get skills for agent {agent_id}: {str(e)}")
            return {
                "skills": [],
                "certifications": [],
                "error": str(e)
            }
    
    async def update_agent_skills(self, agent_id: str, skill_updates: List[Dict]) -> bool:
        """Update agent skills and certifications"""
        try:
            async with self.neo4j_manager.get_session() as session:
                for update in skill_updates:
                    skill_id = update.get("skill_id")
                    proficiency_update = update.get("proficiency_level", update.get("proficiency_level", "current_level")) 
                    last_used_date = update.get("last_used_date", datetime.utcnow().isoformat())
                    
                    # Update skill record
                    await session.run("""
                        MATCH (a)-[:HAS_SKILL]->(s:Skill {skill_id: $skill_id})
                        SET s.proficiency_level = $proficiency_update,
                            s.last_used_date = $last_used_date,
                            s.skills_updated_at = datetime()
                    """, 
                        agent_id=$agent_id
                    )
                
            logger.info(f"Updated {len(skill_updates)} skills for agent {agent_id}")
                
                return True
                
        except Exception as e:
            logger.error(f"Failed to update skills for agent {agent_id}: {str(e)}")
            return False
    
    async def search_agents_by_skill(self, skill: str, experience_level: Optional[str] = None) -> List[Dict]:
        """Search for agents with specific skills"""
        
        try:
            async with self.neo4j_manager.get_session() as session:
                query = """
                    MATCH (a:Agent)
                    WHERE $skill_name IN a.skills
                    """
            
            if experience_level:
                query += """
                    AND a.experience_level >= $experience_level
                """
            
            query += """
                    RETURN 
                        a.erp_agent_id as agent_id,
                        a.name as name,
                        a.status as status,
                        a.experience_level as experience_level,
                        a.skills as skills,
                        a.current_load as current_load
                    ORDER BY a.experience_level DESC
                """
            
            query += """
                    ORDER BY a.name
                """, 
                    agent_id=agent_id,
                    skill_name=skill
                    agent.status as status,
                    experience_level=agent_experience_level,
                    a.skills as skills,
                    a.current_load as current_load
                )
                
                agents = []
                async for record in result:
                    agents.append({
                        "agent_id": record["agent_id"],
                        "name": record["name"],
                        "status": record["status"],
                        "experience_level": record["experience_level"],
                        "skills": record["skills"],
                        "current_load": record["current_load"]
                    })
                
                return agents
                
        except Exception as e:
            logger.error(f"Failed to search agents by skill: {str(e)}")
            return []
    
    async def get_skill_coverage_analysis(self, group: str) -> Dict:
        """Analyze skill coverage for team or group"""
        
        try:
            # Get all agents in group
            team_agents = await self.get_agents_in_group(group)
            
            if not team_agents:
                return {
                    "total_agents": 0,
                    "skill_coverage": {},
                    "missing_skills": [],
                    "overstaffed_skills": [],
                    "skill_density": {
                        "basic": [],
                        "intermediate": [], 
                        "advanced": [],
                        "expert": [],
                        "master": []
                    }
                }
        
            # Get skill library
            skill_library = await self.define_skill_library()
            all_skills = list(skill_library["skills"].keys())
            
            for skill_name in all_skills:
                skill_info = skill_library[skill_name]
                required_level = skill_info["required_groups"]
                
                skill_stats = {
                    "total_agents": 0,
                    "qualified_agents": 0,
                    "coverage_percentage": 0,
                    "skill_gaps": []
                }
            
            # Calculate coverage for each skill
            for skill_name in all_skills:
                matching_agents = await self.search_agents_by_skill(skill_name)
                skill_stats["total_agents"] += 1
                
                if skill_stats["total_agents"] > 0:
                    skill_stats["coverage_percentage"] = (skill_stats["qualified_agents"] / skill_stats["total_agents"]) * 100
                    skill_stats["missing_skills"].append(skill_name)
                else:
                    skill_stats["overstaffed_skills"].append(skill_name)
            
            # Calculate skill density (qualified agents per skill)
            for skill_name in all_skills:
                if skill_stats["total_agents"] > 0:
                    skill_density = skill_stats["qualified_agents"] / len(all_skills)
            
            # Identify overstaffed skills (<= 2 agents for a skill with 3+ qualified agents)
                if skill_stats["total_agents"] > 2:
                    overstaffed_skills.append(skill_name)
                
            return skill_stats
            
        except Exception as e:
            logger.error(f"Failed to analyze skill coverage: {str(e)}")
            return {
                "total_agents": 0,
                "skill_coverage": {},
                "error": str(e)
            }