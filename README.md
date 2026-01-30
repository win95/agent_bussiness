# Hotel AI System - Dynamic AI-Powered Operations

## 🎯 **SYSTEM OVERVIEW**

The Hotel AI System transforms hotel operations through **intelligent conversational booking** powered by advanced AI workflow automation. Following comprehensive restructuring, the system now features a modern, maintainable architecture with dependency injection, circuit breakers, and domain-driven workflows.

### **🚀 KEY FEATURES**

- **🤖 Natural Language Booking**: Book rooms using simple conversation ("I want a deluxe room for next weekend")
- **📊 Dynamic Pricing**: AI-powered pricing based on demand, seasonality, and occupancy analytics
- **🔄 Multi-Step Workflow**: Availability → Pricing → Booking → Confirmation automation
- **📈 Real-time Analytics**: Live dashboard with conversion tracking and revenue optimization
- **🌐 Multi-Channel Integration**: Email, SMS, web, and voice booking support
- **🔒 Enterprise Security**: Comprehensive validation, authentication, and data protection
- **🏗️ Modern Architecture**: Dependency injection, circuit breakers, domain-driven design

---

## 🏗️ **ARCHITECTURE (POST-RESTRUCTURING)**

### **Directory Structure**
```
ai-pms-app/
├── main.py                     # ✅ Single consolidated entry point
├── requirements.txt             # ✅ Unified dependencies  
├── core/                      # Configuration, DI, security
│   ├── config.py              # Application settings
│   ├── dependency_injection.py # ✅ New DI container
│   ├── neo4j_db.py           # Neo4j database management
│   └── ...
├── workflows/                  # Domain-specific workflows
│   ├── reservations/           # ✅ New domain structure
│   │   └── reservation_state.py
│   ├── housekeeping/          # ✅ New domain structure
│   │   └── housekeeping_state.py
│   └── dynamic/               # Existing workflows
├── infrastructure/            # External integrations
│   ├── erp_gateway.py       # ✅ New resilient gateway
│   ├── erp_adapters/         # ERP system adapters
│   └── business_tools/        # Business logic tools
├── tools/                     # Business tools
│   ├── tool_registry.py       # Legacy (compatibility)
│   └── di_tool_registry.py   # ✅ New DI-based registry
├── services/                  # Business services
├── models/                    # Data models
└── api/routes/               # FastAPI routes
```

### **Architecture Patterns**
- **Dependency Injection**: Proper DI container with singleton/transient/scoped lifetimes
- **Circuit Breaker Pattern**: Resilient ERP integration with automatic failover
- **Domain-Driven Design**: Workflows organized by business domain
- **Event-Driven**: Real-time updates via event bus
- **Clean Architecture**: Clear separation between infrastructure and business logic

---

## 🚀 **QUICK START**

### **Prerequisites**
- Docker & Docker Compose
- Node.js 16+ (for frontend)
- Python 3.9+ (for backend)
- Neo4j 5.0+ (for graph database)

### **Installation & Setup**

```bash
# 1. Clone the repository
git clone https://github.com/your-org/hotel-ai.git
cd hotel-ai/ai-pms-app

# 2. Set up Python environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# 3. Start services with Docker Compose
docker-compose up -d neo4j redis

# 4. Run the application
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### **Access Points**
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Frontend Dashboard**: http://localhost:3000
- **Health Check**: http://localhost:8000/health

---

## 🎯 **DYNAMIC AI REQUEST BOOKING**

### **Natural Language Examples**

**Availability Check:**
```bash
"Check available rooms for tomorrow to next Friday for 2 guests"
"Are there any deluxe rooms available for Jan 15-17?"
"I need to find a room for this weekend, 3 people"
```

**Pricing Inquiry:**
```bash
"How much would a deluxe room cost for Jan 20-22 for a couple?"
"What's the price for a suite this weekend?"
"I need pricing for 3 guests, 2 nights, room type standard"
```

**Complete Booking:**
```bash
"I want to book a deluxe room for next weekend, Jan 25-27, for 2 guests. 
My name is John Smith, email john@example.com, phone 555-0123"
"Book room 201 for tomorrow night, single guest, Jane Doe, jane@example.com"
```

### **API Endpoints**

**Primary Hotel Endpoints:**
```bash
POST /api/dynamic/request          # Native hotel format
POST /api/dynamic/invoke          # OpenAI-compatible format
GET  /api/dynamic/tools           # Available business tools
```

**OpenAI-Compatible Endpoints:**
```bash
POST /api/dynamic/invoke           # Chat completion
POST /api/dynamic/chat/completions # Alternative endpoint
GET  /v1/models                   # List available models
```

---

## 🤖 **AGENT MANAGEMENT SYSTEM**

### **Enhanced Agent Architecture**

The Hotel AI System features a **Neo4j-based agent management platform** with modern dependency injection and resilient task assignment.

#### **Core Agent Features**
- **🗄️ Graph-Based Storage**: Neo4j database for agent relationships and capabilities
- **📊 Real-Time Status**: READY/BUSY/OFFLINE states with live updates
- **🎯 Skill-Based Assignment**: Junior → Senior → Expert → Master levels
- **🏢 Department Organization**: 7 core departments with hierarchical structure
- **⚡ Dynamic Task Routing**: Automatic agent selection with circuit breaker protection
- **📈 Performance Analytics**: Agent productivity and task completion metrics

#### **Department Structure**
- **Housekeeping**: Room attendants, supervisors, specialists
- **Front Office**: Check-in/out agents, concierge
- **Maintenance**: Technicians and supervisors
- **Food & Beverage**: Restaurant service, room service, kitchen staff
- **Management**: Department heads and executives
- **Security**: Security officers and supervisors

---

## 🔧 **DEVELOPMENT**

### **Code Quality Tools**
```bash
# Format code
black ai-pms-app/ tests/

# Sort imports  
isort ai-pms-app/ tests/

# Lint code
flake8 ai-pms-app/ tests/

# Type checking
mypy ai-pms-app/

# Run all checks together
black ai-pms-app/ && isort ai-pms-app/ && flake8 ai-pms-app/ && mypy ai-pms-app/
```

### **Testing**
```bash
# Run all tests
pytest tests/ -v

# Run single test file
pytest tests/test_api_endpoints.py -v

# Run specific test function
pytest tests/test_api_endpoints.py::TestAPIEndpoints::test_dynamic_request -v

# Run with coverage
pytest tests/ -v --cov=ai_pms_app --cov-report=html
```

### **Environment Variables**

Create a `.env` file:
```env
# Database
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_password
REDIS_URL=redis://localhost:6379

# Application
DEBUG=true
ERP_TYPE=tryton
LANGCHAIN_API_KEY=your_langsmith_key
AI_MODEL_NAME=hotel-ai

# Security
SECRET_KEY=your_secret_key
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

---

## 🏢 **DEPLOYMENT**

### **Docker Development**
```bash
# Start all services in development mode
docker-compose up --build

# Start specific services
docker-compose up ai-app neo4j redis

# View logs
docker-compose logs -f ai-app

# Stop all services
docker-compose down
```

### **Production Deployment**
```bash
# 1. Build production image
docker build -t hotel-ai:latest .

# 2. Run with environment variables
docker run -d \
  --name hotel-ai \
  -p 8000:8000 \
  -e NEO4J_URI=bolt://neo4j:7687 \
  -e NEO4J_PASSWORD=${NEO4J_PASSWORD} \
  hotel-ai:latest
```

---

## 🔌 **INTEGRATIONS**

### **ERP System Support**
- **Tryton**: Full ERP integration with reservation and room management
- **ERPNext**: Comprehensive business management system support
- **Custom Adapters**: Extensible adapter pattern for any ERP system

### **Communication Channels**
- **Email**: SMTP integration for booking confirmations
- **SMS**: Twilio integration for text notifications  
- **Webhook**: Real-time webhooks for external systems
- **API**: RESTful API for third-party integrations

---

## 📊 **MONITORING & OBSERVABILITY**

### **Health Checks**
```bash
# System health
GET /health

# Component-specific health
GET /health/components/neo4j
GET /health/components/redis
GET /health/components/erp
```

### **Circuit Breaker Monitoring**
- **ERP Gateway**: Automatic failover on ERP failures
- **Retry Logic**: Configurable retry policies
- **Health Tracking**: Real-time status of external systems
- **Recovery**: Automatic recovery when systems come back online

---

## 🔒 **SECURITY**

### **Authentication & Authorization**
- **JWT Tokens**: Secure token-based authentication
- **RBAC**: Role-based access control
- **API Keys**: Secure API key management
- **Session Management**: Secure session handling

### **Data Protection**
- **Input Validation**: Comprehensive input sanitization
- **Encryption**: Data encryption at rest and in transit
- **Audit Trail**: Complete audit logging
- **Compliance**: GDPR and industry standard compliance

---

## 📈 **RECENT IMPROVEMENTS**

### **Architecture Restructuring (Latest)**
✅ **Eliminated 50% code duplication**
✅ **Single entry point** for simplified deployment
✅ **Dependency injection** for better testability
✅ **Circuit breaker pattern** for resilience
✅ **Domain-driven workflows** for maintainability
✅ **Standardized imports** for consistency

### **Key Technical Improvements**
- **Dependency Injection Container**: Modern DI with lifetime management
- **Resilient ERP Gateway**: Circuit breaker + transaction management
- **Domain-Specific Workflows**: Separated reservations, housekeeping, guest services
- **Unified Tool Registry**: DI-based with validation and metadata
- **Clean Architecture**: Proper separation of concerns

---

## 🤝 **CONTRIBUTING**

### **Development Workflow**
1. Fork the repository
2. Create feature branch: `git checkout -b feature/amazing-feature`
3. Make your changes
4. Run tests and code quality checks
5. Commit your changes: `git commit -m 'feat: add amazing feature'`
6. Push to fork: `git push origin feature/amazing-feature`
7. Open Pull Request

### **Code Style Guidelines**
- Use absolute imports from project root
- Follow existing naming conventions
- Add type hints for all functions
- Include docstrings for new modules
- Use dependency injection for service dependencies

---

## 📄 **DOCUMENTATION**

- **[API Documentation](http://localhost:8000/docs)**: Interactive Swagger/OpenAPI docs
- **[Architecture Guide](./AGENTS.md)**: Detailed agent system documentation
- **[Restructuring Summary](./ai-pms-app/RESTRUCTURING_SUMMARY.md)**: Latest architecture changes

---

## 📞 **SUPPORT**

### **Troubleshooting**
- **Import Errors**: Ensure virtual environment is activated
- **Database Connection**: Check Neo4j service status
- **Circuit Breaker**: Monitor ERP system health
- **Performance**: Check Redis connection and memory usage

### **Common Issues**
- **Dependencies**: Use `pip install -r requirements.txt` in activated venv
- **Database**: Verify Neo4j is running and accessible
- **Authentication**: Check environment variables and keys

---

## 📜 **LICENSE**

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

**🎉 The Hotel AI System represents the future of hospitality technology - combining intelligent automation, modern architecture, and enterprise-grade reliability to transform hotel operations.**