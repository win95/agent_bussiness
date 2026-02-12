"""
Mock graphiti_core module
Fallback implementation when the real module is not available
"""

from typing import Any, Dict, Optional, List

class MockGraphitiManager:
    """Mock Graphiti Manager"""
    
    def __init__(self):
        self.is_available = False
        self.mock_knowledge = {}
    
    async def initialize(self):
        """Mock initialization"""
        return True
    
    async def close(self):
        """Mock close"""
        pass

class MockGraphitiIndexManager:
    """Mock Graphiti Index Manager"""
    
    def __init__(self):
        self.is_available = False
    
    async def initialize(self):
        """Mock initialization"""
        return True

# Create mock instances
GraphitiManager = MockGraphitiManager
GraphitiIndexManager = MockGraphitiIndexManager