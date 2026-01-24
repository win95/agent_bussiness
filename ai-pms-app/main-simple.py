"""
Minimal FastAPI app to get basic deployment working
"""
from fastapi import FastAPI

app = FastAPI(title="Hotel AI System")

@app.get("/")
async def root():
    """Root endpoint - health check"""
    return {
        "message": "Hotel AI System is running",
        "version": "1.0.0"
    }

@app.get("/health")
async def health():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": "2024-01-23"
    }

if __name__ == "__main__":
    import uvicorn

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)