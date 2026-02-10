# app/knowledge/__init__.py
"""
Knowledge Graph Module for Hotel AI System

This module provides comprehensive knowledge graph functionality using Graphiti
to replace LLM responses with structured hotel knowledge.

Key Components:
- GraphitiManager: Core knowledge graph service
- Extractors: Real-time data source connectors
- KnowledgeTool: Business tool for knowledge retrieval
"""

from .graphiti_manager import GraphitiManager

# Global singleton instance for easy import
graphiti_manager = GraphitiManager()

__all__ = ["GraphitiManager", "graphiti_manager"]
