#!/usr/bin/env python3
"""
Simple import test for Hotel AI Virtualization System
"""

import sys
import os

# Add the mock-data-generator to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_imports():
    """Test all virtualization module imports"""
    print("🏨 Hotel AI Virtualization System Import Test")
    print("=" * 50)
    
    modules = [
        ("Virtual Data Architecture", "virtualization.virtual_data_architecture"),
        ("Multi-Agent Coordination", "virtualization.multi_agent_coordination"),
        ("Guest Interaction System", "virtualization.guest_interaction_system"),
        ("Scalability Testing", "virtualization.scalability_testing"),
        ("Integration Layer", "virtualization.integration_layer"),
        ("Simulation Dashboard", "virtualization.simulation_dashboard"),
        ("Performance Metrics", "virtualization.metrics_analysis"),
        ("Time Acceleration", "virtualization.time_acceleration"),
        ("Main Engine", "virtualization")
    ]
    
    success_count = 0
    
    for name, module_path in modules:
        try:
            __import__(module_path)
            print(f"✅ {name}")
            success_count += 1
        except Exception as e:
            print(f"❌ {name}: {str(e)[:100]}...")
    
    print("\n" + "=" * 50)
    print(f"Results: {success_count}/{len(modules)} modules imported successfully")
    
    if success_count == len(modules):
        print("🎉 All virtualization components are ready!")
        print("\nAvailable CLI Commands:")
        print("  virtualize     - Start virtual environment")
        print("  stress-test    - Run scalability tests")
        print("  scenario       - Manage simulation scenarios")
        print("  metrics        - View performance metrics")
        print("  replay         - Replay recorded simulations")
        print("\nExample Usage:")
        print("  python3 main.py virtualize --agents 20 --guests 50")
        print("  python3 main.py stress-test --concurrent-users 100")
        print("  python3 main.py scenario create --name 'Test' --type peak_demand")
        print("  python3 main.py metrics dashboard")
        return True
    else:
        print("⚠️  Some components failed to import. Check dependencies.")
        return False

if __name__ == "__main__":
    success = test_imports()
    sys.exit(0 if success else 1)