# Hotel AI Admin Dashboard

A modern React-based admin dashboard for Hotel AI System with comprehensive system health monitoring.

## 🚀 Features

- 🎯 **Modern React SPA** built with Vite and Tailwind CSS
- 🔐 **Authentication System** with token-based auth and RBAC
- 📊 **Real-time Dashboard** with system metrics
- 🏥 **System Health Monitoring** - Real-time service health dashboard (NEW)
- 🤖 **Agent Management** (Full CRUD interface coming soon)
- 👥 **Staff Management** (Employee and department management)
- 📈 **Analytics** (Performance metrics and charts)
- 🔌 **Integration Management** (Third-party platform connections)
- ⚙️ **Settings** (User preferences and system configuration)

## Tech Stack

- **React 18** with functional components and hooks
- **Vite** for fast development and optimized builds
- **Tailwind CSS** for utility-first styling
- **React Query** for server state management
- **Axios** for API communication
- **React Router** for navigation

## Development

### Prerequisites
- Node.js >= 16.0.0
- npm or yarn

### Setup

1. **Install dependencies:**
   ```bash
   cd frontend
   npm install
   ```

2. **Start development server:**
    ```bash
    npm run dev
    ```

3. **Build for production:**
    ```bash
    npm run build
    ```

4. **Code Quality:**
    ```bash
    npm run lint         # Run ESLint
    npm run lint:fix     # Fix ESLint issues automatically
    ```

### Docker Development
    ```bash
    # Full stack deployment
    docker-compose up --build

    # Frontend development only
    docker-compose -f docker-compose-frontend.yml up
    ```

### Environment Variables

Create a `.env` file in frontend directory:

```env
VITE_API_URL=http://localhost:8000
VITE_APP_NAME=Hotel AI Admin
VITE_APP_VERSION=1.0.0
NODE_ENV=development
```

3. **Build for production:**
   ```bash
   npm run build
   ```

### Environment Variables

Create a `.env` file in the frontend directory:

```env
VITE_API_URL=http://localhost:8000
VITE_APP_NAME=Hotel AI Admin
VITE_APP_VERSION=1.0.0
```

## API Integration

The frontend connects to the existing FastAPI backend at:
- **API Base URL**: `http://localhost:8000`
- **Admin UI**: `http://localhost:8000/admin` (when built and served by FastAPI)
- **Development**: `http://localhost:3000` (Vite dev server)

### Key Endpoints Used

- `POST /api/admin/login` - Authentication
- `GET /api/admin/agents` - Agent management
- `GET /api/admin/agents/stats` - Agent statistics
- `GET /api/staff/employees` - Staff management
- `GET /analytics/health` - System analytics
- `GET /health` - Main system health
- `GET /api/analytics/health` - Analytics service health
- `GET /graphiti-admin/health` - Knowledge graph health
- `GET /integrations/stats` - Integration system health

## Architecture

### Authentication Flow
1. Login with username/password → Get JWT token
2. Token stored in localStorage with expiration
3. Auto-refresh before token expiration
4. Redirect to login on 401/403 errors

### State Management
- **Server State**: React Query (caching, background updates)
- **Client State**: React Context (auth, UI state)
- **Real-time**: Server-Sent Events (SSE)

### Responsive Design
- **Mobile First**: Breakpoints at 768px and 1024px
- **Progressive Enhancement**: Works on all screen sizes
- **Touch Friendly**: Optimized for mobile interactions

## Deployment

### Production Build

1. **Build the application:**
   ```bash
   cd frontend
   npm run build
   ```

2. **Static files are built to**: `frontend/dist/`
3. **FastAPI serves static files** from `/admin` route

### Integration with Backend

The FastAPI backend automatically serves the frontend:
- Static files mounted at `/admin`
- SPA fallback routes all `/admin/*` to index.html
- API endpoints remain at `/api/*`

## Current Status

✅ **Completed Features:**
- Project structure and build setup
- Authentication system with JWT tokens
- Dashboard with real-time stats
- Responsive layout with sidebar navigation
- API service layer with error handling
- Route protection and user management
- **System Health Dashboard** - Real-time monitoring of all services (NEW)
- Mobile-responsive design with touch interactions
- Comprehensive error handling and retry logic

🚧 **Coming Soon:**
- Full agent CRUD operations
- Staff management interface
- Analytics charts and visualizations
- Integration management tools
- Real-time SSE integration
- Performance metrics and alerting

## Security

- Token-based authentication
- Automatic token refresh
- Route protection
- Input validation
- XSS prevention
- CORS configuration

The frontend is designed to consume the existing FastAPI backend without requiring any backend modifications.