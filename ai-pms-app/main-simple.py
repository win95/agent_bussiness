# Simple main.py for testing
from fastapi import FastAPI

app = FastAPI(title="Hotel AI System")

@app.get("/")
async def root():
    return {"message": "Hotel AI System is running"}

@app.get("/health")
async def health():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)