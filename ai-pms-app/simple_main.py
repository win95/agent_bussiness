#!/usr/bin/env python3
"""
Simple local runner for Hotel AI System
Runs with minimal dependencies for basic functionality
"""

import os
import sys
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

# Set up basic logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create minimal FastAPI app
app = FastAPI(
    title="Hotel AI System - Local",
    description="Hotel AI Management System - Local Development",
    version="2.0.0-local",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

# Basic endpoints
@app.get("/")
async def root():
    """Root endpoint - health check"""
    return {
        "message": "Hotel AI System is running locally",
        "version": "2.0.0-local",
        "status": "running",
        "features": [
            "Basic API Framework",
            "CORS Support",
            "Auto-reload in development"
        ],
        "endpoints": {
            "api": "/api",
            "docs": "/docs",
            "health": "/health"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": str(os.times()),
        "environment": "local"
    }

@app.get("/api/dynamic/invoke")
async def dynamic_invoke_test():
    """Test dynamic invoke endpoint"""
    return {
        "message": "Dynamic invoke endpoint is available (mock implementation)",
        "status": "ready"
    }

@app.get("/api/test")
async def test_endpoint():
    """Simple test endpoint"""
    return {
        "message": "Hotel AI System is working!",
        "python_version": sys.version,
        "environment": "local"
    }

if __name__ == "__main__":
    print("🚀 Starting Hotel AI Local Development Server")
    print("=============================================")
    print("📍 Server will be available at: http://localhost:8000")
    print("📚 API Documentation: http://localhost:8000/docs")
    print("🔍 Health Check: http://localhost:8000/health")
    print("🧪 Test Endpoint: http://localhost:8000/api/test")
    print("⏹️  Press Ctrl+C to stop the server")
    print("")
    
    # Run the server
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )