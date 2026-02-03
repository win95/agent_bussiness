# Quick fix for langchain_core import issues
# Add langchain compatibility import to main file

from core.langchain_compat import LANGCHAIN_AVAILABLE, warn_if_unavailable

# Add this at the top of main.py before other imports
warn_if_unavailable("LangChain Core compatibility check")