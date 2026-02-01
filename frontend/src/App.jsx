import React from 'react'
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom'
import { Layout } from './components/common/Layout.jsx'
import ProtectedRoute from './components/auth/ProtectedRoute.jsx'
import { AuthProvider, useAuth } from './hooks/useAuth.jsx'
import { NotificationProvider } from './hooks/useNotifications.jsx'

// Import pages
import Login from './pages/Login.jsx'
import Dashboard from './pages/Dashboard.jsx'
import ManagerDashboard from './pages/ManagerDashboard.jsx'
import Agents from './pages/Agents.jsx'
import Staff from './pages/Staff.jsx'
import Health from './pages/Health.jsx'
import Analytics from './pages/Analytics.jsx'
import Integrations from './pages/Integrations.jsx'
import Settings from './pages/Settings.jsx'

function App() {
  const { isAuthenticated, isLoading } = useAuth()

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    )
  }

  return (
    <NotificationProvider>
      <AuthProvider>
        <Router>
          <div className="App">
            <Routes>
            {/* Public routes */}
            <Route 
              path="/login" 
              element={!isAuthenticated ? <Login /> : <Navigate to="/dashboard" replace />} 
            />
              
            {/* Protected routes */}
            <Route path="/" element={<Layout />}>
              <Route index element={<Navigate to="/dashboard" replace />} />
              <Route 
                path="dashboard" 
                element={
                  <ProtectedRoute>
                    <Dashboard />
                  </ProtectedRoute>
                } 
              />
              <Route 
                path="manager" 
                element={
                  <ProtectedRoute>
                    <ManagerDashboard />
                  </ProtectedRoute>
                } 
              />
              <Route 
                path="agents" 
                element={
                  <ProtectedRoute>
                    <Agents />
                  </ProtectedRoute>
                } 
              />
<Route 
                path="staff" 
                element={
                  <ProtectedRoute>
                    <Staff />
                  </ProtectedRoute>
                } 
              />
              <Route 
                path="health" 
                element={
                  <ProtectedRoute>
                    <Health />
                  </ProtectedRoute>
                } 
              />
              <Route 
                path="analytics" 
                element={
                  <ProtectedRoute>
                    <Analytics />
                  </ProtectedRoute>
                } 
              />
              <Route 
                path="health" 
                element={
                  <ProtectedRoute>
                    <Health />
                  </ProtectedRoute>
                } 
              />
              <Route 
                path="analytics" 
                element={
                  <ProtectedRoute>
                    <Analytics />
                  </ProtectedRoute>
                } 
              />
              <Route 
                path="integrations" 
                element={
                  <ProtectedRoute>
                    <Integrations />
                  </ProtectedRoute>
                } 
              />
              <Route 
                path="settings" 
                element={
                  <ProtectedRoute>
                    <Settings />
                  </ProtectedRoute>
                } 
              />
            </Route>

            {/* Fallback route */}
            <Route path="*" element={<Navigate to="/dashboard" replace />} />
          </Routes>
          </div>
        </Router>
      </AuthProvider>
    </NotificationProvider>
  )
}

export default App