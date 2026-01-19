#!/usr/bin/env python3
"""
Simple test script to check if imports work
"""

print("Testing imports...")

try:
    from app.core.config import settings
    print("✓ config import works")
except Exception as e:
    print(f"✗ config import failed: {e}")

try:
    from app.infrastructure.templates.loader import TemplateLoader
    print("✓ TemplateLoader import works")
except Exception as e:
    print(f"✗ TemplateLoader import failed: {e}")

try:
    from app.infrastructure.business_tools.tool_registry import tool_registry
    print("✓ tool_registry import works")
except Exception as e:
    print(f"✗ tool_registry import failed: {e}")

try:
    from app.presentation.routes import api_router
    print("✓ api_router import works")
except Exception as e:
    print(f"✗ api_router import failed: {e}")

print("Basic import test complete!")