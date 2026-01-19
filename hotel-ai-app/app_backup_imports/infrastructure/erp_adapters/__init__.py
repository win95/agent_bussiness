# app/erp_adapters/__init__.py
from app.core.config import settings
from .erpnext_adapter import ERPNextAdapter

# Cache instance
_adapter_instance = None

def get_erp_adapter() -> ERPNextAdapter:
    global _adapter_instance
    if _adapter_instance is None:
        _adapter_instance = ERPNextAdapter(
            base_url=settings.ERPNEXT_URL,
            api_key=settings.ERPNEXT_API_KEY,
            api_secret=settings.ERPNEXT_API_SECRET
        )
        print("ERPNextAdapter initialized")
    return _adapter_instance

__all__ = ["get_erp_adapter"]