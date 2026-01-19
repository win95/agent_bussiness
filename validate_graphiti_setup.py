#!/usr/bin/env python3
"""
Simple Neo4j Connection Validator
Quick test to verify Neo4j and Graphiti setup
"""
import os
import sys
import asyncio
from pathlib import Path

# Add the app directory to Python path
app_dir = Path(__file__).parent / "hotel-ai-app"
sys.path.insert(0, str(app_dir))

async def test_neo4j_connection():
    """Test basic Neo4j connection"""
    print("🔍 Testing Neo4j Connection...")
    
    try:
        # Import the Neo4j manager
        from app.core.neo4j_db import Neo4jManager
        from neo4j import GraphDatabase
        
        # Test configuration
        neo4j_uri = os.getenv("NEO4J_URI", "neo4j://localhost:7687")
        neo4j_username = os.getenv("NEO4J_USERNAME", "neo4j")
        neo4j_password = os.getenv("NEO4J_PASSWORD", "password")
        
        print(f"📡 Connecting to Neo4j at: {neo4j_uri}")
        
        # Test direct Neo4j connection
        driver = GraphDatabase.driver(neo4j_uri, auth=(neo4j_username, neo4j_password))
        
        with driver.session() as session:
            result = session.run("RETURN 'Hello Neo4j!' as message, 1 as test_number")
            record = result.single()
            
            print(f"✅ Direct Neo4j Query: {record['message']}")
            print(f"✅ Test Number: {record['test_number']}")
        
        driver.close()
        print("✅ Direct Neo4j connection successful!")
        
        # Test Neo4jManager wrapper
        neo4j_manager = Neo4jManager()
        await neo4j_manager.connect()
        
        result = await neo4j_manager.execute_query("RETURN 1 as test")
        print(f"✅ Neo4jManager Query: {result}")
        
        await neo4j_manager.close()
        print("✅ Neo4jManager connection successful!")
        
        return True
        
    except Exception as e:
        print(f"❌ Neo4j connection failed: {e}")
        return False

async def test_redis_connection():
    """Test Redis connection"""
    print("\n🔍 Testing Redis Connection...")
    
    try:
        import redis
        
        redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
        print(f"📡 Connecting to Redis at: {redis_url}")
        
        # Parse Redis URL
        if "://" in redis_url:
            # Simple parsing for redis://host:port
            url_parts = redis_url.replace("redis://", "").split(":")
            host = url_parts[0]
            port = int(url_parts[1]) if len(url_parts) > 1 else 6379
        else:
            host = "localhost"
            port = 6379
        
        r = redis.Redis(host=host, port=port, decode_responses=True)
        
        # Test Redis operations
        r.set("test_key", "Hello Redis!")
        value = r.get("test_key")
        print(f"✅ Redis Set/Get: {value}")
        
        # Delete test key
        r.delete("test_key")
        
        print("✅ Redis connection successful!")
        return True
        
    except Exception as e:
        print(f"❌ Redis connection failed: {e}")
        print("💡 Make sure Redis is running: docker run -d -p 6379:6379 redis:latest")
        return False

async def test_environment_variables():
    """Check required environment variables"""
    print("\n🔍 Checking Environment Variables...")
    
    required_vars = {
        "NEO4J_URI": "neo4j://localhost:7687",
        "NEO4J_USERNAME": "neo4j", 
        "NEO4J_PASSWORD": "password",
        "REDIS_URL": "redis://localhost:6379",
        "ERP_TYPE": "tryton"
    }
    
    missing_vars = []
    
    for var_name, default_value in required_vars.items():
        value = os.getenv(var_name, default_value)
        if value:
            print(f"✅ {var_name}: {value}")
        else:
            missing_vars.append(var_name)
            print(f"❌ {var_name}: Not set")
    
    if missing_vars:
        print(f"\n💡 Set missing environment variables:")
        for var in missing_vars:
            print(f"   export {var}='{required_vars[var]}'")
        return False
    
    return True

async def test_graphiti_imports():
    """Test Graphiti module imports"""
    print("\n🔍 Testing Graphiti Module Imports...")
    
    try:
        # Check if the knowledge_graph directory exists
        knowledge_graph_dir = Path(app_dir) / "app" / "knowledge_graph"
        if not knowledge_graph_dir.exists():
            print("⚠️  Knowledge graph directory not found - modules need to be created")
            return False
        
        from app.knowledge_graph.graphiti_client import GraphitiClient, GraphitiConfig
        from app.knowledge_graph.graphiti_manager import GraphitiManager
        from app.knowledge_graph.graphiti_cache import GraphitiCacheManager
        from app.knowledge_graph.graphiti_admin import GraphitiAdminManager
        
        print("✅ All Graphiti modules imported successfully!")
        
        # Test configuration
        config = GraphitiConfig(
            neo4j_uri=os.getenv("NEO4J_URI", "neo4j://localhost:7687"),
            neo4j_username=os.getenv("NEO4J_USERNAME", "neo4j"),
            neo4j_password=os.getenv("NEO4J_PASSWORD", "password"),
            redis_url=os.getenv("REDIS_URL", "redis://localhost:6379")
        )
        
        print(f"✅ Graphiti config created: {config}")
        
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("💡 Graphiti modules need to be created")
        return False
    except Exception as e:
        print(f"❌ Configuration error: {e}")
        return False

async def main():
    """Main validation function"""
    print("🚀 Graphiti Connection Validator")
    print("=" * 50)
    
    tests = [
        ("Environment Variables", test_environment_variables),
        ("Neo4j Connection", test_neo4j_connection),
        ("Redis Connection", test_redis_connection),
        ("Graphiti Imports", test_graphiti_imports)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        try:
            result = await test_func()
            if result:
                passed += 1
            else:
                print(f"❌ {test_name} failed")
        except Exception as e:
            print(f"❌ {test_name} error: {e}")
    
    print("\n" + "=" * 50)
    print(f"📊 Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All validations passed! Your Graphiti setup is ready.")
        print("\n🚀 Next steps:")
        print("   1. Start the FastAPI app: cd hotel-ai-app && uvicorn app.main:app --reload")
        print("   2. Run the full test suite: python run_graphiti_tests.py")
        print("   3. Test API endpoints at http://localhost:8000/docs")
        return 0
    else:
        print("❌ Some validations failed. Please fix the issues above.")
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)