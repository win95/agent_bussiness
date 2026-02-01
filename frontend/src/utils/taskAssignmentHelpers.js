export const taskStatuses = {
  PENDING: 'pending',
  IN_PROGRESS: 'in_progress', 
  COMPLETED: 'completed',
  CANCELLED: 'cancelled'
}

export const taskPriorities = {
  LOW: 'low',
  MEDIUM: 'medium',
  HIGH: 'high',
  URGENT: 'urgent'
}

export const agentStatuses = {
  READY: 'ready',
  BUSY: 'busy',
  OFFLINE: 'offline'
}

export const statusColors = {
  ready: 'bg-green-100 text-green-800',
  busy: 'bg-red-100 text-red-800', 
  offline: 'bg-gray-100 text-gray-800',
  pending: 'bg-yellow-100 text-yellow-800',
  in_progress: 'bg-blue-100 text-blue-800',
  completed: 'bg-green-100 text-green-800',
  cancelled: 'bg-gray-100 text-gray-800'
}

export const priorityColors = {
  low: 'bg-gray-100 text-gray-800',
  medium: 'bg-blue-100 text-blue-800',
  high: 'bg-orange-100 text-orange-800',
  urgent: 'bg-red-100 text-red-800'
}

export const formatPriority = (priority) => {
  return priority?.charAt(0).toUpperCase() + priority?.slice(1) || 'Medium'
}

export const formatStatus = (status) => {
  return status?.split('_').map(word => 
    word.charAt(0).toUpperCase() + word.slice(1)
  ).join(' ') || 'Unknown'
}

export const calculateWorkload = (tasks) => {
  const activeTasks = tasks?.filter(task => 
    task.status === taskStatuses.IN_PROGRESS || task.status === taskStatuses.PENDING
  ) || []
  
  const totalPriority = activeTasks.reduce((sum, task) => {
    const weights = { [taskPriorities.LOW]: 1, [taskPriorities.MEDIUM]: 2, [taskPriorities.HIGH]: 3, [taskPriorities.URGENT]: 4 }
    return sum + (weights[task.priority] || 2)
  }, 0)
  
  return {
    taskCount: activeTasks.length,
    workloadScore: totalPriority,
    capacity: Math.max(0, 100 - (totalPriority * 10))
  }
}

export const assignTaskToAgent = async (agentId, taskData) => {
  try {
    // Validate required fields
    if (!taskData.title || taskData.title.trim() === '') {
      throw new Error('Task title is required')
    }

    const response = await fetch(`/api/admin/agents/${agentId}/assign-task`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        title: taskData.title.trim(),
        description: taskData.description?.trim() || '',
        priority: taskData.priority || taskPriorities.MEDIUM,
        due_date: taskData.dueDate || null,
        estimated_duration: taskData.estimatedDuration ? parseFloat(taskData.estimatedDuration) : 2.0,
        assigned_by: taskData.assignedBy || 'system',
        agent_id: agentId
      })
    })
    
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}))
      throw new Error(errorData.message || `Failed to assign task: ${response.statusText}`)
    }
    
    return await response.json()
  } catch (error) {
    console.error('Error assigning task:', error)
    // Re-throw with more user-friendly message
    throw new Error(error.message || 'Failed to assign task. Please try again.')
  }
}

export const getAgentTasks = async (agentId) => {
  try {
    const response = await fetch(`/api/admin/agents/${agentId}/tasks`)
    if (!response.ok) throw new Error('Failed to fetch agent tasks')
    return await response.json()
  } catch (error) {
    console.error('Error fetching agent tasks:', error)
    return []
  }
}

export const updateTaskStatus = async (taskId, status, notes = '') => {
  try {
    const response = await fetch(`/api/admin/tasks/${taskId}/status`, {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ status, notes })
    })
    
    if (!response.ok) throw new Error('Failed to update task status')
    return await response.json()
  } catch (error) {
    console.error('Error updating task status:', error)
    throw error
  }
}