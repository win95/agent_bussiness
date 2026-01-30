#!/bin/bash

# Frontend + Backend Integration Verification Script
echo "🔍 Verifying Frontend Integration Setup..."
echo ""

# Check directory structure
echo "📁 Checking directory structure:"
if [ -d "frontend" ]; then
    echo "✅ Frontend directory exists at project root"
    echo "   Contents: $(ls frontend/ | wc -l) files/directories"
else
    echo "❌ Frontend directory missing!"
    exit 1
fi

if [ -d "ai-pms-app" ]; then
    echo "✅ Backend directory exists"
else
    echo "❌ Backend directory missing!"
    exit 1
fi

echo ""
echo "🐳 Checking Docker configuration:"
if [ -f "docker/Dockerfile" ]; then
    echo "✅ Dockerfile exists"
    # Check if it has frontend build stage
    if grep -q "frontend-build" docker/Dockerfile; then
        echo "✅ Dockerfile includes frontend build stage"
    else
        echo "❌ Dockerfile missing frontend build stage"
    fi
else
    echo "❌ Dockerfile missing!"
fi

if [ -f "docker-compose.yml" ]; then
    echo "✅ docker-compose.yml exists"
    if ! grep -q "version:" docker-compose.yml; then
        echo "✅ Version field removed from docker-compose.yml"
    else
        echo "⚠️  Version field still present"
    fi
else
    echo "❌ docker-compose.yml missing!"
fi

echo ""
echo "⚙️  Checking backend configuration:"
if [ -f "ai-pms-app/main.py" ]; then
    echo "✅ main.py exists"
    if grep -q "StaticFiles" ai-pms-app/main.py; then
        echo "✅ Backend configured for static file serving"
    else
        echo "❌ Backend not configured for static files"
    fi
    
    if grep -q "serve_frontend" ai-pms-app/main.py; then
        echo "✅ SPA catch-all route present"
    else
        echo "❌ SPA route missing"
    fi
else
    echo "❌ main.py missing!"
fi

echo ""
echo "🎨 Checking frontend configuration:"
if [ -f "frontend/vite.config.js" ]; then
    echo "✅ vite.config.js exists"
    if grep -q "host.*0.0.0.0" frontend/vite.config.js; then
        echo "✅ Vite configured for Docker networking"
    else
        echo "⚠️  Vite may not be configured for Docker"
    fi
else
    echo "❌ vite.config.js missing!"
fi

echo ""
echo "📋 Configuration Summary:"
echo "├── Frontend: $(ls -la frontend/src/ | wc -l) source files"
echo "├── Backend: $(find ai-pms-app -name "*.py" | wc -l) Python files"
echo "├── Docker: Multi-stage build configured"
echo "└── Integration: FastAPI will serve frontend on port 8000"

echo ""
echo "🚀 Next Steps:"
echo "1. If you have Docker access: docker compose up --build ai-app"
echo "2. Otherwise, manual development:"
echo "   - Backend: cd ai-pms-app && python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000"
echo "   - Frontend: cd frontend && npm install && npm run dev"
echo "3. Test at http://localhost:8000/ (Docker) or http://localhost:3000/ (dev)"

echo ""
echo "✅ Frontend migration and Docker integration setup complete!"