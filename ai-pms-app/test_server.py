#!/usr/bin/env python3
"""
Ultra-simple local test server for Hotel AI
"""

from fastapi import FastAPI
import uvicorn

app = FastAPI(title="Hotel AI - Simple Test")

@app.get("/")
def read_root():
    return {"message": "Hotel AI is running!", "status": "OK"}

@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "hotel-ai"}

if __name__ == "__main__":
    print("🚀 Starting simple Hotel AI server...")
    print("📍 http://localhost:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000)