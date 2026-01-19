# Hotel AI System

A sophisticated AI-powered hotel management system built with FastAPI, LangGraph, and Neo4j. The system follows clean architecture principles with clear separation of concerns.

## 🏗️ Architecture

The project has been restructured to follow clean architecture principles:

```
Hotel-ai/
├── hotel-ai-app/
│   ├── app/
│   │   ├── core/                    # Infrastructure layer (config, db, security)
│   │   ├── domain/                  # Domain models & business rules
│   │   ├── application/             # Use cases & application services
│   │   ├── infrastructure/          # External integrations
│   │   ├── presentation/            # API & interfaces
│   │   ├── shared/                  # Shared utilities
│   │   └── main.py                  # FastAPI entry point
│   ├── tests/                       # All test files
│   └── requirements.txt
├── docker/                          # Docker configurations
├── docs/                            # All documentation
└── scripts/                         # Utility scripts
```

## 🚀 Quick Start

### Using Docker (Recommended)

1. **Clone and setup:**
   ```bash
   git clone <repository>
   cd Hotel-ai
   ```

2. **Configure environment:**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

3. **Start services:**
   ```bash
   docker-compose up -d
   ```

4. **Access the application:**
   - API: http://localhost:8000
   - Neo4j Browser: http://localhost:7474
   - API Docs: http://localhost:8000/docs

### Development Mode

1. **Install dependencies:**
   ```bash
   cd hotel-ai-app
   pip install -r requirements.txt
   ```

2. **Start Neo4j and Redis:**
   ```bash
   docker-compose -f docker/docker-compose-dev.yml up -d redis neo4j
   ```

3. **Run the application:**
   ```bash
   uvicorn app.main:app --reload
   ```

## 🧠 Key Features

- **AI-Powered Workflows**: Dynamic workflow engine using LangGraph
- **Knowledge Graph**: Neo4j-based knowledge management with Graphiti
- **Multi-ERP Integration**: Support for ERPNext and Tryton
- **Real-time Processing**: Redis-based caching and event streaming
- **Agent Management**: Neo4j-backed agent orchestration
- **Analytics Engine**: Multi-source data analytics
- **SAGA Pattern**: Distributed transaction management

## 📚 Documentation

- [Development Guide](docs/AGENTS.md)
- [Deployment Guide](docs/DEPLOYMENT_GUIDE.md)
- [API Documentation](http://localhost:8000/docs)

## 🔧 Configuration

Key environment variables:

```bash
# Neo4j Database
NEO4J_URI=neo4j://neo4j:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_strong_password

# ERP Integration
ERP_TYPE=erpnext
ERPNEXT_URL=http://erpnext:8000
ERPNEXT_API_KEY=your_api_key

# LLM Configuration
LLM_MODEL=llama3
OLLAMA_HOST=http://ollama:11434

# Tracing
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your_langsmith_key
```

## 🧪 Testing

```bash
# Run all tests
python -m pytest

# Run with coverage
python -m pytest --cov=app

# Run specific test categories
python -m pytest tests/unit/
python -m pytest tests/integration/
python -m pytest tests/e2e/
```

## 🏛️ Architecture Layers

### Core Layer
- Configuration management
- Database connections (Neo4j)
- Security and authentication
- External service integrations

### Domain Layer
- Business entities and models
- Domain services
- Business rules and validation

### Application Layer
- Use cases and workflows
- Agent management
- Analytics processing
- Distributed transactions

### Infrastructure Layer
- ERP adapters
- External integrations
- Business tools
- Template management

### Presentation Layer
- FastAPI routes
- API schemas
- Middleware and authentication

### Shared Layer
- Utility functions
- Constants
- Custom exceptions

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Run the test suite
6. Submit a pull request

## 📄 License

[License information]

---

Built with ❤️ using FastAPI, LangGraph, Neo4j, and modern Python architecture.