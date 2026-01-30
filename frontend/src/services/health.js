import api from './api.js'

export const healthAPI = {
  // Main system health endpoint
  getSystemHealth: () => api.get('/health'),
  
  // Analytics service health
  getAnalyticsHealth: () => api.get('/api/analytics/health'),
  
  // Graphiti knowledge graph health
  getGraphitiHealth: () => api.get('/graphiti-admin/health'),
  
  // Integration system health
  getIntegrationsHealth: () => api.get('/integrations/stats'),
  
  // Admin system health (requires admin permissions)
  getAdminHealth: () => api.get('/api/admin/system/health'),
  
  // Agent statistics
  getAgentStats: () => api.get('/api/admin/agents/stats'),
  
  // ML models status
  getModelsStatus: () => api.get('/api/analytics/models/status'),
  
  // Performance metrics
  getPerformanceMetrics: () => api.get('/graphiti-admin/performance'),
  
  // Error analysis
  getErrorAnalysis: () => api.get('/graphiti-admin/errors'),
  
  // Cache statistics
  getCacheStats: () => api.get('/graphiti-admin/cache/stats'),
  
  // Staff dashboard status
  getStaffDashboard: () => api.get('/api/staff/dashboard'),
}