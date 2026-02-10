# app/workflows/dynamic/__init__.py
# Import with fallback to avoid startup failures
try:
    from .graph import dynamic_app

    __all__ = ["dynamic_app"]
except ImportError as e:
    import logging

    logger = logging.getLogger(__name__)
    logger.warning(f"Dynamic workflow graph not available: {e}")
    dynamic_app = None
    __all__ = []
