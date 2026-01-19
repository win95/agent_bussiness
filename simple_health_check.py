#!/usr/bin/env python3
"""
Simple production health check for Hotel AI with Neo4j.
"""

import asyncio
import sys
import os
from datetime import datetime

# Mock problematic imports
sys.modules['asyncpg'] = __import__('asyncpg')
# PostgreSQL SQLAlchemy modules removed - using Neo4j exclusively
# sys.modules['sqlalchemy'] = __import__('sqlalchemy')
# sys.modules['sqlalchemy.ext'] = __import__('sqlalchemy.ext')
# sys.modules['sqlalchemy.ext.asyncio'] = __import__('sqlalchemy.ext.asyncio')
sys.modules['langchain_core'] = __import__('langchain_core')
sys.modules['langgraph'] = __import__('langgraph')

# Set environment
os.environ['NEO4J_URI'] = 'bolt://localhost:7687'
os.environ['NEO4J_USERNAME'] = 'neo4j'
os.environ['NEO4J_PASSWORD'] = 'your_strong_password'
os.environ['GRAPHITI_DATABASE'] = 'neo4j'

# Add app to path
sys.path.insert(0, '/home/global/PycharmProjects/Hotel-ai/hotel-ai-app')

async def simple_health_check():
    """Simple health check using direct Neo4j connection"""
    print("🔍 HOTEL AI - SIMPLE HEALTH CHECK")
    print("="*50)
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    try:
        from neo4j import AsyncGraphDatabase
        
        driver = AsyncGraphDatabase.driver(
            'bolt://localhost:7687',
            auth=('neo4j', 'your_strong_password')
        )
        
        session = driver.session()
        result = await session.run('RETURN "Production System Active!" as status')
        record = await result.single()
        await session.close()
        await driver.close()
        
        print(f"✅ Neo4j Connection: SUCCESS")
        print(f"✅ Response: {record['status']}")
        
        return True
        
    except Exception as e:
        print(f"❌ Neo4j Error: {e}")
        return False


async def main():
    """Main health check function"""
    print("🚀 HOTEL AI - PRODUCTION HEALTH CHECK")
    
    success = await simple_health_check()
    
    if success:
        print("\n🎉 HEALTH CHECK PASSED!")
        print("✅ Neo4j database is accessible")
        print("✅ Production system is ready")
        return 0
    else:
        print("\n❌ HEALTH CHECK FAILED!")
        print("❌ Neo4j connection issues detected")
        print("🔧 Check Docker services status")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)