import api from './api.js'

export const authAPI = {
  // Login with username/password
  login: async (credentials) => {
    const response = await api.post('/api/admin/login', credentials)
    return {
      token: response.access_token,
      user: response.user,
      expiresAt: response.expires_at
    }
  },

  // Logout current user
  logout: async () => {
    try {
      await api.post('/api/admin/logout')
    } catch (error) {
      // Even if logout fails on backend, we should clear local session
      console.warn('Logout API call failed:', error)
    }
  },

  // Refresh token
  refreshToken: async () => {
    const response = await api.post('/api/admin/refresh')
    return {
      token: response.access_token,
      expiresAt: response.expires_at
    }
  },

  // Get current user profile
  getCurrentUser: async () => {
    return await api.get('/api/admin/me')
  },

  // Change password
  changePassword: async (passwordData) => {
    return await api.post('/api/admin/change-password', passwordData)
  }
}