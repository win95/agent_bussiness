#!/usr/bin/env python3
"""
Simple FastAPI test server to verify basic functionality
"""

import logging
from fastapi import FastAPI
from contextlib import asynccontextmanager

# Configure basic logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Hotel AI System - Simple Test",
    description="Minimal test version of Hotel AI System",
    version="1.0.0-simple",
    docs_url="/docs",
    redoc_url="/redoc",
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management"""
    logger.info("Starting Hotel AI System (Simple Test Version)...")
    logger.info("✅ Basic FastAPI application started successfully")
    logger.info("✅ Documentation available at http://localhost:8000/docs")
    
    yield
    
    logger.info("Hotel AI System shutdown complete")

app.router.lifespan_context = lifespan

@app.get("/")
async def root():
    """Root endpoint - health check"""
    return {
        "message": "Hotel AI System (Simple Test Version) is running",
        "version": "1.0.0-simple",
        "status": "healthy",
        "features": [
            "Basic FastAPI server",
            "Health check endpoint",
            "API documentation",
        ],
        "endpoints": {
            "api": "/api",
            "docs": "/docs", 
            "health": "/health",
            "redoc": "/redoc"
        },
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "hotel-ai-simple-test",
        "version": "1.0.0-simple",
    }

if __name__ == "__main__":
    import uvicorn
    
    logger.info("Starting simple test server...")
    uvicorn.run(
        "simple_main:app", 
        host="0.0.0.0", 
        port=8000, 
        reload=True, 
        log_level="info"
    )