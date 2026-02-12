"""
Mock pyneo4j_ogm module
Fallback implementation when the real module is not available
"""

from typing import Any, Dict, Optional, List

class MockNeo4jOGMManager:
    """Mock Neo4j OGM Manager"""
    
    def __init__(self):
        self.is_available = False
        self.mock_data = {}
    
    async def initialize(self):
        """Mock initialization"""
        return True
    
    async def connect(self):
        """Mock connection"""
        return True
    
    async def close(self):
        """Mock close"""
        pass

# Create mock instance
neo4j_ogm_manager = MockNeo4jOGMManager()