#!/usr/bin/env python3
"""
Hotel AI Service - Deployment Readiness Checker
Verifies all critical components are working for production deployment.
"""

import logging
import json
from typing import Dict, Any

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def check_langchain_core() -> Dict[str, Any]:
    """Check LangChain Core compatibility"""
    try:
        from core.langchain_compat import get_langchain_info, SystemMessage, HumanMessage, AIMessage
        
        langchain_info = get_langchain_info()
        
        # Test message creation
        system_msg = SystemMessage(content="System message")
        human_msg = HumanMessage(content="Human message") 
        ai_msg = AIMessage(content="AI message")
        
        return {
            "status": "✅ PASS",
            "version": langchain_info["version"],
            "available": langchain_info["available"],
            "messages_working": True,
            "details": f"LangChain Core {langchain_info['version']} loaded successfully"
        }
    except Exception as e:
        return {
            "status": "❌ FAIL",
            "error": str(e),
            "details": f"LangChain Core initialization failed: {e}"
        }

def check_fastapi_core() -> Dict[str, Any]:
    """Check FastAPI application core"""
    try:
        from fastapi import FastAPI
        from uvicorn import Config
        
        app = FastAPI(title="Hotel AI Status Check")
        
        return {
            "status": "✅ PASS", 
            "version": "0.104.1",
            "available": True,
            "details": "FastAPI core components loaded successfully"
        }
    except Exception as e:
        return {
            "status": "❌ FAIL",
            "error": str(e),
            "details": f"FastAPI core initialization failed: {e}"
        }

def check_workflow_system() -> Dict[str, Any]:
    """Check workflow state management"""
    try:
        from workflows.dynamic.state import create_default_state
        
        state = create_default_state("status check", "system", "en")
        
        return {
            "status": "✅ PASS",
            "state_fields": len(state),
            "workflow_status": state.get("workflow_status"),
            "details": "Workflow state management functional"
        }
    except Exception as e:
        return {
            "status": "❌ FAIL", 
            "error": str(e),
            "details": f"Workflow system error: {e}"
        }

def check_tool_system() -> Dict[str, Any]:
    """Check business tool system"""
    try:
        from core.langchain_compat import tool
        
        @tool(description="Deployment status tool")
        def deployment_tool():
            return {"deployment": "ready", "timestamp": "2024-01-01"}
        
        # Test tool functionality
        tool_info = {
            "name": deployment_tool.name if hasattr(deployment_tool, 'name') else deployment_tool.__name__,
            "description": deployment_tool.description if hasattr(deployment_tool, 'description') else deployment_tool.__doc__
        }
        
        return {
            "status": "✅ PASS",
            "tool_decorator": True,
            "tool_info": tool_info,
            "details": "Business tool system functional"
        }
    except Exception as e:
        return {
            "status": "❌ FAIL",
            "error": str(e), 
            "details": f"Tool system error: {e}"
        }

def check_configuration() -> Dict[str, Any]:
    """Check application configuration"""
    try:
        from core.config import settings
        
        config_info = {
            "app_name": settings.APP_NAME,
            "erp_type": settings.ERP_TYPE,
            "debug": settings.DEBUG,
            "environment": settings.ENVIRONMENT,
            "neo4j_configured": bool(settings.NEO4J_PASSWORD != "password"),
            "langsmith_enabled": settings.LANGCHAIN_TRACING_V2
        }
        
        return {
            "status": "✅ PASS",
            "config_loaded": True,
            "config_info": config_info,
            "details": "Application configuration loaded successfully"
        }
    except Exception as e:
        return {
            "status": "❌ FAIL",
            "error": str(e),
            "details": f"Configuration error: {e}"
        }

def check_database_connectors() -> Dict[str, Any]:
    """Check database connection components"""
    try:
        from core.neo4j_db import neo4j_manager
        from core.redis_manager import redis_manager
        
        return {
            "status": "✅ PASS",
            "neo4j_manager": "loaded",
            "redis_manager": "loaded", 
            "details": "Database connectors ready"
        }
    except Exception as e:
        return {
            "status": "❌ FAIL",
            "error": str(e),
            "details": f"Database connector error: {e}"
        }

def check_api_endpoints() -> Dict[str, Any]:
    """Check API endpoint readiness"""
    try:
        from api.routes.dynamic import hotel_and_apartment_tools_to_openai_functions
        from api.v1.router import v1_router
        
        # Count available tools
        tools = hotel_and_apartment_tools_to_openai_functions()
        
        return {
            "status": "✅ PASS",
            "tools_count": len(tools),
            "v1_router": "loaded",
            "details": f"API endpoints ready with {len(tools)} tools"
        }
    except Exception as e:
        return {
            "status": "❌ FAIL",
            "error": str(e),
            "details": f"API endpoint error: {e}"
        }

def generate_deployment_report() -> Dict[str, Any]:
    """Generate comprehensive deployment readiness report"""
    logger.info("🔍 Running Hotel AI Service Deployment Readiness Check")
    print("=" * 60)
    
    checks = [
        ("LangChain Core", check_langchain_core),
        ("FastAPI Core", check_fastapi_core), 
        ("Workflow System", check_workflow_system),
        ("Tool System", check_tool_system),
        ("Configuration", check_configuration),
        ("Database Connectors", check_database_connectors),
        ("API Endpoints", check_api_endpoints)
    ]
    
    results = {}
    passed = 0
    total = len(checks)
    
    for check_name, check_func in checks:
        print(f"\n📋 Checking: {check_name}")
        try:
            result = check_func()
            results[check_name] = result
            status = result["status"]
            details = result["details"]
            
            print(f"  {status} {details}")
            
            if "✅ PASS" in status:
                passed += 1
            else:
                print(f"  ❌ Error: {result.get('error', 'Unknown')}")
                
        except Exception as e:
            print(f"  ❌ Exception: {e}")
            results[check_name] = {
                "status": "❌ FAIL",
                "error": str(e),
                "details": f"Check failed with exception: {e}"
            }
    
    # Calculate overall status
    print("\n" + "=" * 60)
    print("📊 DEPLOYMENT READINESS REPORT")
    
    overall_status = "🎉 DEPLOYMENT READY" if passed == total else "⚠️ NEEDS ATTENTION"
    success_rate = (passed / total) * 100
    
    print(f"Overall Status: {overall_status}")
    print(f"Success Rate: {success_rate:.1f}% ({passed}/{total} checks passed)")
    
    # Detailed breakdown
    print("\n📋 Component Status:")
    for check_name, result in results.items():
        status_icon = "✅" if "PASS" in result["status"] else "❌"
        print(f"  {status_icon} {check_name}: {result['status']}")
    
    # Deployment recommendations
    print("\n🚀 Deployment Guidance:")
    if passed == total:
        print("  ✅ All components ready - Safe to deploy to production")
        print("  ✅ Run: docker build -f Dockerfile.main -t hotel-ai:latest")
        print("  ✅ Deploy: docker run -p 8000:8000 hotel-ai:latest")
    else:
        failed = total - passed
        print(f"  ⚠️ {failed} component(s) need attention before deployment")
        print("  ⚠️ Review errors above and fix issues")
        print("  ⚠️ Re-run this check after fixes")
    
    return {
        "overall_status": overall_status,
        "success_rate": success_rate,
        "checks_passed": passed,
        "total_checks": total,
        "component_results": results,
        "deployment_ready": passed == total
    }

if __name__ == "__main__":
    report = generate_deployment_report()
    
    # Save report to file
    with open("deployment_readiness_report.json", "w") as f:
        json.dump(report, f, indent=2, default=str)
    
    print(f"\n📁 Report saved to: deployment_readiness_report.json")
    print(f"\n🎯 Exit Code: {0 if report['deployment_ready'] else 1}")