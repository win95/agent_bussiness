# app/knowledge/extractors/__init__.py
"""
Knowledge extraction module for hotel data sources.

Provides real-time extraction capabilities for:
- ERP system data (reservations, guests, rooms)
- Conversation data (WhatsApp, chat logs)
- Document processing (policies, manuals, guides)
"""

from .erp_extractor import ERPExtractor
from .conversation_extractor import ConversationExtractor
from .document_processor import DocumentProcessor

__all__ = ["ERPExtractor", "ConversationExtractor", "DocumentProcessor"]