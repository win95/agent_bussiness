# Minimal FastAPI app with langchain fixes
from fastapi import FastAPI
import uvicorn
import os

# Import langchain compatibility
from core.langchain_compat import get_langchain_info, SystemMessage, warn_if_unavailable

app = FastAPI(title="Hotel AI - LangChain Core Fixed")

@app.get("/health")
async def health():
    """Health check endpoint"""
    langchain_info = get_langchain_info()
    return {
        "status": "healthy",
        "langchain_available": langchain_info["available"],
        "langchain_version": langchain_info["version"],
        "message": "LangChain Core bug fix working!"
    }

@app.get("/")
async def root():
    """Root endpoint"""
    langchain_info = get_langchain_info()
    return {
        "message": "Hotel AI Backend Running",
        "langchain_core": langchain_info,
        "status": "operational",
        "docs": "/docs"
    }

if __name__ == "__main__":
    langchain_info = get_langchain_info()
    print(f"🚀 Starting Hotel AI with LangChain Core {langchain_info['version']}")
    print(f"📊 Available: {langchain_info['available']}")
    print("🌐 Server will start on http://0.0.0.0:8000")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )