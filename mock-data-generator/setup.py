# mock-data-generator/setup.py
"""
Setup script for Hotel AI Mock Data Generator
Creates directory structure and initial configuration
"""

import os
import sys
import json
from pathlib import Path

def create_directory_structure():
    """Create complete directory structure for mock data generator"""
    
    base_dir = Path("mock-data-generator")
    
    directories = [
        "config",
        "generators",
        "neo4j_integration",
        "workflows",
        "export",
        "api_mocks",
        "utils",
        "tests"
    ]
    
    # Create main directories
    for directory in directories:
        (base_dir / directory).mkdir(parents=True, exist_ok=True)
        (base_dir / directory / "__init__.py").touch()
    
    # Create subdirectories
    subdirs = [
        "generators/base_generator",
        "generators/hotel_generator",
        "generators/guest_generator", 
        "generators/staff_generator",
        "generators/reservation_generator",
        "generators/operations_generator",
        "generators/mobile_app_generator",
        "neo4j_integration/connection_management",
        "neo4j_integration/schema_validator",
        "neo4j_integration/bulk_importer",
        "neo4j_integration/relationship_builder",
        "neo4j_integration/data_refresher",
        "workflows/test_scenario_generator",
        "workflows/workflow_validator",
        "workflows/integration_tester",
        "export/neo4j_exporter",
        "export/json_exporter",
        "export/migration_packager",
        "api_mocks/mock_server",
        "api_mocks/endpoints",
        "utils/cli_tools",
        "utils/data_validator",
        "utils/pattern_generator"
    ]
    
    for subdir in subdirs:
        (base_dir / subdir).mkdir(parents=True, exist_ok=True)
        (base_dir / subdir / "__init__.py").touch()
    
    print("✅ Directory structure created successfully")
    return base_dir

def create_base_configuration():
    """Create base configuration files"""
    
    base_dir = Path("mock-data-generator")
    
    # Generator configuration
    generator_config = {
        "data_generation": {
            "scale": {
                "hotel_count": 1,
                "room_count": 50,
                "guest_count": 80,
                "staff_count": 25,
                "reservation_count": 60,
                "mobile_accounts": True,
                "history_months": 24
            },
            "realism": {
                "seasonality": True,
                "realistic_patterns": True,
                "behavioral_modeling": True,
                "mobile_app_patterns": True
            },
            "export": {
                "neo4j": True,
                "json": True,
                "csv": True,
                "migration_package": True
            }
        },
        "neo4j": {
            "connection": {
                "uri": "bolt://localhost:7687",
                "username": "neo4j",
                "password": "hotel_mock_password",
                "database": "neo4j"
            },
            "optimization": {
                "batch_size": 100,
                "create_constraints": True,
                "create_indexes": True,
                "max_connection_lifetime": 3600,
                "max_connection_pool_size": 100
            },
            "isolation": {
                "mock_labels": "MockData",
                "namespace": "MOCK_DATA",
                "backup_before_clear": True
            }
        },
        "mock_api": {
            "server": {
                "host": "0.0.0.0",
                "port": 8001,
                "cors_enabled": True,
                "request_logging": True
            },
            "endpoints": {
                "authentication": {
                    "enabled": True,
                    "mock_tokens": True,
                    "session_duration": 3600
                },
                "rate_limiting": {
                    "enabled": True,
                    "requests_per_minute": 1000,
                    "burst_size": 100
                }
            }
        },
        "workflow_integration": {
            "validate_compatibility": True,
            "generate_test_scenarios": True,
            "test_categories": [
                "staff_management",
                "guest_processing",
                "inventory_management",
                "cross_departmental"
            ]
        },
        "testing": {
            "performance_benchmarks": True,
            "api_endpoint_tests": True,
            "workflow_integration_tests": True,
            "data_integrity_tests": True
        }
    }
    
    # Save configuration
    config_file = base_dir / "config" / "generator_config.yaml"
    with open(config_file, 'w') as f:
        f.write("# Hotel AI Mock Data Generator Configuration\n\n")
        import yaml
        yaml.dump(generator_config, f, default_flow_style=False, indent=2)
    
    print(f"✅ Configuration saved to {config_file}")
    return config_file

def create_requirements_file():
    """Create requirements.txt file"""
    
    requirements = [
        "fastapi>=0.104.0",
        "uvicorn[standard]>=0.24.0",
        "neo4j>=5.25.0",
        "pydantic>=2.4.0",
        "faker>=18.0.0",
        "pyyaml>=6.0",
        "aiohttp>=3.8.0",
        "pytest>=7.4.0",
        "pytest-asyncio>=0.21.0",
        "httpx>=0.24.0",
        "jinja2>=3.1.0",
        "click>=8.0.0",
        "rich>=13.0.0",
        "typer>=0.7.0"
    ]
    
    requirements_file = Path("mock-data-generator/requirements.txt")
    with open(requirements_file, 'w') as f:
        for requirement in requirements:
            f.write(f"{requirement}\n")
    
    print(f"✅ Requirements saved to {requirements_file}")
    return requirements_file

def create_main_entry_point():
    """Create main CLI entry point"""
    
    main_script = '''#!/usr/bin/env python3
"""
Main entry point for Hotel AI Mock Data Generator

This module provides comprehensive mock data generation capabilities for the Hotel AI system.
It supports:

- Static dataset generation with realistic hotel operations
- Neo4j persistence with relationship modeling  
- Mobile app data simulation
- Workflow integration with LangGraph
- Export and migration capabilities
- API mock server for testing

Usage:
    python -m mock_data_generator generate-static --config config/generator_config.yaml --neo4j
    python -m mock_data-generator refresh --backup-path ./backups --neo4j
    python -m mock_data-generator export --format neo4j --destination ./exports
    python -m mock_data-generator serve --neo4j-backend --port 8001
    python -m mock_data-generator validate --schema --workflows --neo4j
    python -m mock-data-generator test-workflows --scenarios staff_management,guest_processing --neo4j

For detailed help:
    python -m mock_data-generator --help
"""

if __name__ == "__main__":
    print("🏨 Setting up Hotel AI Mock Data Generator...")
    
    # Create directory structure
    base_dir = create_directory_structure()
    
    # Create configuration
    config_file = create_base_configuration()
    
    # Create requirements
    requirements_file = create_requirements_file()
    
    # Create __init__.py files
    init_file = base_dir / "__init__.py"
    with open(init_file, 'w') as f:
        f.write('"""')
        f.write('Hotel AI Mock Data Generator')
        f.write('"""')
        f.write('from .generators.base_generator import BaseDataGenerator')
        f.write('from .generators.hotel_generator import HotelGenerator')
        f.write('from .generators.guest_generator import GuestGenerator')
        f.write('from .generators.staff_generator import StaffGenerator')
        f.write('from .generators.reservation_generator import ReservationGenerator')
        f.write('from .generators.operations_generator import OperationsGenerator')
        f.write('from .generators.mobile_app_generator import MobileAppGenerator')
        f.write('from .neo4j_integration.neo4j_connection_manager import Neo4jConnectionManager')
        f.write('from .api_mocks.mock_server import MockAPIServer')
        f.write('')
        f.write('all_generators = [')
        f.write('    HotelGenerator,')
        f.write('    GuestGenerator,')
        f.write('    StaffGenerator,')
        f.write('    ReservationGenerator,')
        f.write('    OperationsGenerator,')
        f.write('    MobileAppGenerator')
        f.write(']')
        f.write('')
        f.write('__all__ = [')
        f.write('    "BaseDataGenerator",')
        f.write('    "HotelGenerator",')
        f.write('    "GuestGenerator",')
        f.write('    "StaffGenerator",')
        f.write('    "ReservationGenerator",')
        f.write('    "OperationsGenerator",')
        f.write('    "MobileAppGenerator",')
        f.write('    "Neo4jConnectionManager",')
        f.write('    "MockAPIServer"')
        f.write(']')
        f.write('"""')
    
    # Create main.py
    main_py = base_dir / "main.py"
    with open(main_py, 'w') as f:
        f.write(main_script)
    
    # Make main.py executable
    os.chmod(main_py, 0o755)
    
    print("\n✅ Setup completed successfully!")
    print(f"📁 Base directory: {base_dir.absolute()}")
    print(f"⚙️ Configuration: {config_file.absolute()}")
    print(f"📦 Requirements: {requirements_file.absolute()}")
    print(f"🚀 Main script: {main_py.absolute()}")
    
    print("\n📋 Next steps:")
    print("1. cd mock-data-generator")
    print("2. pip install -r requirements.txt")
    print("3. python -m mock_data_generator --help")
    print("4. Run your first generation: python -m mock_data_generator generate-static --neo4j")
    
    print("\n🎯 Ready to generate comprehensive Hotel AI mock data!")