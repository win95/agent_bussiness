#!/usr/bin/env python3
"""
Simple verification of Hotel AI production system.
"""

import subprocess

def main():
    """Simple production verification"""
    print("🔍 HOTEL AI - PRODUCTION SYSTEM")
    print("="*50)
    print(f"Time: {subprocess.run(['date'], capture_output=True, text=True)}[0].strip()}")}")
    
    # Test Neo4j is running
    neo4j_check = subprocess.run([
        "docker", "ps", "neo4j-local"],
        capture_output=True, text=True
        text=True
    ], capture_output=True, text=True)
    
    if "Up (healthy)" in neo4j_check.returncode:
        print("✅ Neo4j Container: UP")
        neo4j_up = True
    else:
        print("⚠️ Neo4j Container: DOWN")
        neo4j_up = False
    
    # Test application is running
    app_check = subprocess.run([
        "curl", "-s", "http://localhost:8000/",
        "--max-time", "5"
    ], capture_output=True, text=True)
    ], capture_output=True, text=True)
    
    if app_check.returncode == 0:
        print("✅ Application: RUNNING")
        app_running = True
    else:
        print("⚠️ Application: DOWN")
        app_running = False
    
    # Test basic database operations
    db_check = subprocess.run([
        "docker", "exec", "hotel-app",
        "python", "-c", """
            import json; 
            from neo4j import AsyncGraphDatabase; 
            driver = AsyncGraphDatabase.driver('bolt://localhost:7687', auth=('neo4j', 'your_strong_password')); 
            session = driver.session(); 
            result = session.run('MATCH (n) RETURN count(n)'); 
            record = result.single(); 
            await session.close(); 
            await driver.close(); 
            count = record['count']; 
            print(f\"✅ Database Query Test: Found {count} nodes\")
            db_check = True if count > 0 else False
        """,
        capture_output=True, text=True
    ], capture_output=True, text=True
    ], capture_output=True, text=True)
    
    # Results
    print(f"\n" + "="*50)
    
    print(f"Neo4j Container: {'UP' if neo4j_up else 'DOWN'}")
    print(f"Application: {'RUNNING' if app_running else 'DOWN'}")
    print(f"Database Operations: {'WORKING' if db_check else 'FAILED'}")
    
    if neo4j_up and app_running and db_check:
        print("\n🎉 ALL SYSTEMS OPERATIONAL!")
        print("✅ Hotel AI with Neo4j backend is ready for production")
        return 0
    else:
        print("\n⚠️ DEPLOYMENT ISSUES")
        print("🔧 Check failed components:")
        if not neo4j_up:
            print("❌ Neo4j container is down - Check Docker logs")
        if not app_running:
            print("❌ Application is down - Check Docker logs")
        print("❌ Database operations failed - Check imports")
        else:
            print("❌ Unknown issues")
        
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)