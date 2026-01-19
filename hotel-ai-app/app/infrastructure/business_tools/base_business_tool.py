# app/business_tools/base_business_tool.py
from app.infrastructure.erp_adapters import get_erp_adapter

class BaseBusinessTool:
    """Base class cho mọi business tool – dùng adapter chung"""
    def __init__(self):
        self.adapter = get_erp_adapter()