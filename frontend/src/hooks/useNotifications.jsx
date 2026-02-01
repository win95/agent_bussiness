import React, { createContext, useContext, useState, useEffect, useCallback } from 'react'
import { wsService } from '../services/websocket.js'

const NotificationContext = createContext()

export const useNotifications = () => {
  const context = useContext(NotificationContext)
  if (!context) {
    throw new Error('useNotifications must be used within a NotificationProvider')
  }
  return context
}

export const NotificationProvider = ({ children }) => {
  const [notifications, setNotifications] = useState([])
  const [unreadCount, setUnreadCount] = useState(0)
  const [showNotifications, setShowNotifications] = useState(false)

  // WebSocket message handlers
  const handleAgentStatusChange = useCallback((payload) => {
    const notification = {
      id: Date.now(),
      type: 'agent_status',
      title: 'Agent Status Updated',
      message: `${payload.agent_name} is now ${payload.new_status}`,
      timestamp: new Date(),
      read: false,
      data: payload
    }
    
    addNotification(notification)
  }, [])

  const handleTaskAssignment = useCallback((payload) => {
    const notification = {
      id: Date.now(),
      type: 'task_assignment',
      title: 'Task Assigned',
      message: `${payload.task_title} assigned to ${payload.agent_name}`,
      timestamp: new Date(),
      read: false,
      data: payload
    }
    
    addNotification(notification)
  }, [])

  const handleTaskCompletion = useCallback((payload) => {
    const notification = {
      id: Date.now(),
      type: 'task_completion',
      title: 'Task Completed',
      message: `${payload.task_title} completed by ${payload.agent_name}`,
      timestamp: new Date(),
      read: false,
      data: payload
    }
    
    addNotification(notification)
  }, [])

  const handleScheduleChange = useCallback((payload) => {
    const notification = {
      id: Date.now(),
      type: 'schedule_change',
      title: 'Schedule Updated',
      message: `${payload.employee_name}'s schedule has been updated`,
      timestamp: new Date(),
      read: false,
      data: payload
    }
    
    addNotification(notification)
  }, [])

  const addNotification = useCallback((notification) => {
    setNotifications(prev => [notification, ...prev].slice(0, 50)) // Keep only last 50
    setUnreadCount(prev => prev + 1)
    
    // Play notification sound (optional)
    try {
      const audio = new Audio('/notification.mp3')
      audio.volume = 0.3
      audio.play().catch(() => {}) // Ignore errors if sound not available
    } catch (error) {
      // Ignore sound errors
    }
  }, [])

  const markAsRead = useCallback((id) => {
    setNotifications(prev => 
      prev.map(n => n.id === id ? { ...n, read: true } : n)
    )
    setUnreadCount(prev => Math.max(0, prev - 1))
  }, [])

  const markAllAsRead = useCallback(() => {
    setNotifications(prev => prev.map(n => ({ ...n, read: true })))
    setUnreadCount(0)
  }, [])

  const clearNotifications = useCallback(() => {
    setNotifications([])
    setUnreadCount(0)
  }, [])

  // Connect to WebSocket on mount
  useEffect(() => {
    // Only connect if not already connected
    if (!wsService.isConnected()) {
      wsService.connect()
    }
    
    // Subscribe to WebSocket events
    wsService.subscribe('agent_status_change', handleAgentStatusChange)
    wsService.subscribe('task_assigned', handleTaskAssignment)
    wsService.subscribe('task_completed', handleTaskCompletion)
    wsService.subscribe('schedule_changed', handleScheduleChange)
    
    // Periodic connection check
    const checkConnection = setInterval(() => {
      if (!wsService.isConnected()) {
        console.log('WebSocket disconnected, attempting to reconnect...')
        wsService.connect()
      }
    }, 30000) // Check every 30 seconds
    
    return () => {
      clearInterval(checkConnection)
      wsService.unsubscribe('agent_status_change', handleAgentStatusChange)
      wsService.unsubscribe('task_assigned', handleTaskAssignment)
      wsService.unsubscribe('task_completed', handleTaskCompletion)
      wsService.unsubscribe('schedule_changed', handleScheduleChange)
    }
  }, [handleAgentStatusChange, handleTaskAssignment, handleTaskCompletion, handleScheduleChange])

  const value = {
    notifications,
    unreadCount,
    showNotifications,
    setShowNotifications,
    markAsRead,
    markAllAsRead,
    clearNotifications
  }

  return (
    <NotificationContext.Provider value={value}>
      {children}
    </NotificationContext.Provider>
  )
}