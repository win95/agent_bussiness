# Simple startup test for restructured Hotel AI application

import os
import sys

print("=" * 50)
print("🚀 TESTING RESTRUCTURED HOTEL AI APPLICATION")
print("=" * 50)

def test_basic_imports():
    """Test basic imports without external dependencies"""
    print("\n📦 Testing basic Python imports...")
    
    try:
        import sys
        import os
        print("✅ Basic Python imports work")
        return True
    except Exception as e:
        print(f"❌ Basic imports failed: {e}")
        return False

def test_file_structure():
    """Test that key files exist"""
    print("\n📁 Testing file structure...")
    
    import os
    base_path = "/home/vm1/Hotel-ai/hotel-ai-app/app"
    key_files = [
        "main.py",
        "core/config.py", 
        "core/neo4j_db.py",
        "infrastructure/business_tools/tool_registry.py",
        "infrastructure/templates/loader.py",
        "application/workflows/neo4j_checkpointer.py",
        "presentation/routes/router.py"
    ]
    
    all_exist = True
    for file_path in key_files:
        full_path = f"{base_path}/{file_path}"
        if os.path.exists(full_path):
            print(f"✅ {file_path}")
        else:
            print(f"❌ {file_path} - MISSING")
            all_exist = False
    
    return all_exist

def test_python_syntax():
    """Test Python syntax of key files"""
    print("\n🐍 Testing Python syntax...")
    
    key_files = [
        "/home/vm1/Hotel-ai/hotel-ai-app/app/main.py",
        "/home/vm1/Hotel-ai/hotel-ai-app/app/core/config.py",
        "/home/vm1/Hotel-ai/hotel-ai-app/app/infrastructure/business_tools/tool_registry.py"
    ]
    
    all_good = True
    for file_path in key_files:
        try:
            with open(file_path, 'r') as f:
                compile(f.read(), file_path, 'exec')
            print(f"✅ {os.path.basename(file_path)} syntax OK")
        except SyntaxError as e:
            print(f"❌ {os.path.basename(file_path)} - Syntax Error: {e}")
            all_good = False
        except Exception as e:
            print(f"❌ {os.path.basename(file_path)} - Error: {e}")
            all_good = False
    
    return all_good

def test_import_structure():
    """Test that import structure is correct"""
    print("\n🔍 Testing import structure...")
    
    import os
    # Check __init__.py files exist
    init_files = [
        "/home/vm1/Hotel-ai/hotel-ai-app/app/__init__.py",
        "/home/vm1/Hotel-ai/hotel-ai-app/app/core/__init__.py",
        "/home/vm1/Hotel-ai/hotel-ai-app/app/infrastructure/__init__.py",
        "/home/vm1/Hotel-ai/hotel-ai-app/app/application/__init__.py",
        "/home/vm1/Hotel-ai/hotel-ai-app/app/presentation/__init__.py"
    ]
    
    for init_file in init_files:
        if os.path.exists(init_file):
            print(f"✅ {os.path.relpath(init_file, '/home/vm1/Hotel-ai/hotel-ai-app/app/')}")
        else:
            print(f"❌ {os.path.relpath(init_file, '/home/vm1/Hotel-ai/hotel-ai-app/app/')} - MISSING")

def main():
    import os
    print("Starting comprehensive application test...")
    
    # Run all tests
    basic_ok = test_basic_imports()
    structure_ok = test_file_structure()
    syntax_ok = test_python_syntax()
    imports_ok = test_import_structure()
    
    print("\n" + "=" * 50)
    print("🎯 TEST SUMMARY")
    print("=" * 50)
    
    if basic_ok and structure_ok and syntax_ok and imports_ok:
        print("🎉 ALL TESTS PASSED!")
        print("\n✅ Application is ready for:")
        print("   → Python dependency installation")
        print("   → Docker container build")
        print("   → Development server startup")
        print("   → Feature development")
        
        print("\n🐳 Next steps:")
        print("   1. pip install -r requirements.txt")
        print("   2. docker-compose up -d")
        print("   3. uvicorn app.main:app --reload")
        
    else:
        print("⚠️  SOME TESTS FAILED")
        print("\n❌ Issues to fix:")
        if not basic_ok:
            print("   → Basic Python environment issues")
        if not structure_ok:
            print("   → Missing files - check directory structure")
        if not syntax_ok:
            print("   → Python syntax errors in key files")
        if not imports_ok:
            print("   → Missing __init__.py files")
    
    print("=" * 50)

if __name__ == "__main__":
    main()