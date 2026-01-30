import React, { useState, useEffect, useContext, createContext } from 'react'
import { getToken, removeToken, getUser, setUser, isTokenExpired } from '../utils/auth.js'
import { authAPI } from '../services/auth.js'

const AuthContext = createContext()

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}

export function AuthProvider({ children }) {
  const [user, setUserState] = useState(getUser())
  const [isAuthenticated, setIsAuthenticated] = useState(false)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    const initAuth = async () => {
      try {
        const token = getToken()
        
        if (token && !isTokenExpired()) {
          // Token exists and is not expired, validate with server
          try {
            const currentUser = await authAPI.getCurrentUser()
            setUserState(currentUser)
            setUser(currentUser)
            setIsAuthenticated(true)
          } catch (error) {
            // Token is invalid, clear it
            removeToken()
            setUserState(null)
            setIsAuthenticated(false)
          }
        } else {
          // No valid token
          removeToken()
          setUserState(null)
          setIsAuthenticated(false)
        }
      } catch (error) {
        console.error('Auth initialization error:', error)
        removeToken()
        setUserState(null)
        setIsAuthenticated(false)
      } finally {
        setIsLoading(false)
      }
    }

    initAuth()
  }, [])

  const login = async (credentials) => {
    setIsLoading(true)
    try {
      const { token, user, expiresAt } = await authAPI.login(credentials)
      
      // Store authentication data
      setToken(token, expiresAt)
      setUser(user)
      setUserState(user)
      setIsAuthenticated(true)
      
      return { success: true }
    } catch (error) {
      console.error('Login error:', error)
      return { success: false, error: error.message }
    } finally {
      setIsLoading(false)
    }
  }

  const logout = async () => {
    setIsLoading(true)
    try {
      await authAPI.logout()
    } catch (error) {
      console.error('Logout error:', error)
    } finally {
      // Clear local storage regardless of API call success
      removeToken()
      setUserState(null)
      setIsAuthenticated(false)
      setIsLoading(false)
    }
  }

  const value = {
    user,
    isAuthenticated,
    isLoading,
    login,
    logout
  }

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  )
}