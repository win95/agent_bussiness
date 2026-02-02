# Hotel AI Local Development Guide - OpenAI v1 Compatible

## 🚀 Quick Start

### Method 1: Using Docker (Recommended for Full Features)

```bash
# Clone and setup
cd /home/vm22/agent_bussiness

# Start with Docker (requires Docker access)
chmod +x setup-local.sh
./setup-local.sh
```

### Method 2: Simple Local Python (Current Working State)

```bash
# Navigate to app directory
cd ai-pms-app

# Activate virtual environment
source venv/bin/activate

# Run the core application (with some features disabled)
python main.py
```

## 📍 Access Points

Once running, the system will be available at:

- **OpenAI v1 API**: http://localhost:8000/v1/chat/completions
- **Models**: http://localhost:8000/v1/models
- **Tools**: http://localhost:8000/v1/tools
- **Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/v1/health
- **Interactive API**: http://localhost:8000/redoc

## 🔧 System Status

### ✅ Working Features
- Core FastAPI application framework
- OpenAI v1 compatible API endpoints (/v1/*)
- Sophisticated function calling with hotel business logic
- Server-Sent Events streaming support
- LangGraph workflow engine with hotel business tools
- Agent management with Neo4j integration
- Multi-model support (hotel-ai variants)
- Comprehensive error handling
- Tool management and validation endpoints

### ⚠️ Temporarily Disabled (due to dependency issues)
- Staff management routes (employee/department models)
- Real-time SSE events (dependency conflicts)
- Advanced analytics (missing numpy)
- Admin authentication (missing auth modules)
- Integration system (missing aiohttp)
- Full Neo4j/Redis integration

## 🛠️ Development Commands

### Local Development
```bash
# Start core app
cd ai-pms-app
source venv/bin/activate
python main.py

# Start with environment variables
export DEBUG=true
export LOG_LEVEL=DEBUG
python main.py
```

### Docker Development
```bash
# Start all services
./setup-local.sh

# View logs
./setup-local.sh logs

# Stop services
./setup-local.sh stop

# Restart with rebuild
./setup-local.sh rebuild

# Add development tools
./setup-local.sh tools
```

## 🧪 API Testing

### Health Check
```bash
curl http://localhost:8000/health
```

### Root Endpoint
```bash
curl http://localhost:8000/
```

### OpenAI-Compatible Dynamic Request
```bash
curl -X POST 'http://localhost:8000/api/dynamic/invoke' \
  -H 'Content-Type: application/json' \
  -d '{
    "messages": [
      {
        "role": "user", 
        "content": "Hello, I need help with hotel management"
      }
    ],
    "temperature": 0.1,
    "max_tokens": 1000
  }'
```

## 🔍 Troubleshooting

### Common Issues

1. **Port 8000 already in use**
   ```bash
   # Kill existing processes
   pkill -f "python.*main.py"
   lsof -ti:8000 | xargs kill -9
   ```

2. **Missing dependencies**
   ```bash
   cd ai-pms-app
   source venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Virtual environment issues**
   ```bash
   # Create fresh environment
   rm -rf venv
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

4. **Permission denied with Docker**
   ```bash
   # Add user to docker group (requires restart)
   sudo usermod -aG docker $USER
   # Or use sudo
   sudo docker ps
   ```

## 📁 Project Structure

```
ai-pms-app/
├── main.py                 # Main FastAPI application
├── requirements.txt         # Python dependencies
├── venv/                  # Virtual environment
├── api/                   # API routes
├── core/                  # Core configuration
├── models/                # Data models
├── workflows/             # LangGraph workflows
├── business_tools/         # Hotel management tools
└── templates/             # Template system
```

## 🎯 Next Steps

### To Re-enable Disabled Features:

1. **Install Missing Dependencies**
   ```bash
   pip install numpy aiohttp graphiti-core
   ```

2. **Fix Import Issues**
   - Fix `models/configuration/templates.py` Field import
   - Resolve `api/routes/staff_management.py` initialization
   - Fix `integration/api_gateway.py` syntax issues

3. **Configure External Services**
   - Set up Neo4j database
   - Configure Redis cache
   - Connect to ERP systems

### For Full Docker Setup:
1. Ensure Docker has proper permissions
2. Run `./setup-local.sh` for complete environment
3. Access additional services at:
   - Neo4j Browser: http://localhost:7474
   - Redis Commander: http://localhost:8081

## 📞 Support

The system is currently running in **development mode** with core functionality available. 
For production deployment, ensure all dependencies are properly configured and 
external services (Neo4j, Redis, ERP) are accessible.