"""
Mock neo4j_db.neo4j_manager module
Fallback implementation when the real module is not available
"""

from typing import Any, Dict, Optional, List

class MockNeo4jManager:
    """Mock Neo4j Manager"""
    
    def __init__(self):
        self.is_connected = False
        self.mock_data = {}
    
    async def connect(self):
        """Mock connection"""
        self.is_connected = True
        return True
    
    async def close(self):
        """Mock close"""
        self.is_connected = False
    
    async def run(self, query: str, parameters: Dict[str, Any] = None):
        """Mock query execution"""
        return {"mock": "result"}

# Create mock instance
neo4j_manager = MockNeo4jManager()