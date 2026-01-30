import api from './api.js'

export const agentsAPI = {
  // List agents with pagination and filtering
  list: async (params = {}) => {
    return await api.get('/api/admin/agents', { params })
  },

  // Get single agent by ID
  getById: async (id) => {
    return await api.get(`/api/admin/agents/${id}`)
  },

  // Create new agent
  create: async (agentData) => {
    return await api.post('/api/admin/agents', agentData)
  },

  // Update existing agent
  update: async (id, agentData) => {
    return await api.put(`/api/admin/agents/${id}`, agentData)
  },

  // Delete agent
  delete: async (id) => {
    return await api.delete(`/api/admin/agents/${id}`)
  },

  // Update agent status
  updateStatus: async (id, status) => {
    return await api.put(`/api/admin/agents/${id}/status`, { status })
  },

  // Bulk operations on agents
  bulkOperation: async (operation, agentIds) => {
    return await api.post('/api/admin/agents/bulk', {
      operation,
      agent_ids: agentIds
    })
  },

  // Assign task to agent
  assignTask: async (id, taskData) => {
    return await api.post(`/api/admin/agents/${id}/assign-task`, taskData)
  },

  // Get agent statistics
  getStats: async (params = {}) => {
    return await api.get('/api/admin/agents/stats', { params })
  },

  // Search agents
  search: async (searchParams) => {
    return await api.post('/api/admin/agents/search', searchParams)
  },

  // Get agent groups
  getGroups: async (id) => {
    return await api.get(`/api/admin/agents/${id}/groups`)
  },

  // Add agent to group
  addToGroup: async (id, groupName) => {
    return await api.post(`/api/admin/agents/${id}/groups`, { group_name: groupName })
  },

  // Remove agent from group
  removeFromGroup: async (id, groupName) => {
    return await api.delete(`/api/admin/agents/${id}/groups/${groupName}`)
  }
}