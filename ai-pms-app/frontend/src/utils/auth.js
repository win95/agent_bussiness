// Token storage utilities
const TOKEN_KEY = 'auth_token'
const USER_KEY = 'auth_user'
const EXPIRES_KEY = 'auth_expires'

export const getToken = () => {
  return localStorage.getItem(TOKEN_KEY)
}

export const setToken = (token, expiresAt) => {
  localStorage.setItem(TOKEN_KEY, token)
  localStorage.setItem(EXPIRES_KEY, expiresAt.toString())
}

export const removeToken = () => {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(USER_KEY)
  localStorage.removeItem(EXPIRES_KEY)
}

export const getUser = () => {
  const userStr = localStorage.getItem(USER_KEY)
  return userStr ? JSON.parse(userStr) : null
}

export const setUser = (user) => {
  localStorage.setItem(USER_KEY, JSON.stringify(user))
}

export const isTokenExpired = () => {
  const expiresAt = localStorage.getItem(EXPIRES_KEY)
  if (!expiresAt) return true
  
  return Date.now() > parseInt(expiresAt)
}

export const hasValidToken = () => {
  const token = getToken()
  return token && !isTokenExpired()
}