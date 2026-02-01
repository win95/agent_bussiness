import React, { useState, useEffect } from 'react'
import { agentsAPI } from '../../services/agents.js'
import { 
  formatStatus, 
  formatPriority, 
  statusColors, 
  priorityColors,
  calculateWorkload,
  assignTaskToAgent,
  agentStatuses
} from '../../utils/taskAssignmentHelpers.js'

export function TaskAssignmentPanel() {
  const [agents, setAgents] = useState([])
  const [tasks, setTasks] = useState([])
  const [loading, setLoading] = useState(true)
  const [assignmentMode, setAssignmentMode] = useState('auto') // 'auto' or 'manual'
  const [selectedTask, setSelectedTask] = useState(null)
  const [selectedAgent, setSelectedAgent] = useState(null)

  useEffect(() => {
    fetchAgents()
    fetchTasks()
  }, [])

  const fetchAgents = async () => {
    try {
      const response = await agentsAPI.list({ status: 'ready' })
      setAgents(response.data || [])
    } catch (error) {
      console.error('Failed to fetch agents:', error)
    }
  }

  const fetchTasks = async () => {
    try {
      // This would fetch unassigned tasks from the backend
      const response = await fetch('/api/admin/tasks/unassigned')
      const data = await response.json()
      setTasks(data || [])
    } catch (error) {
      console.error('Failed to fetch tasks:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleAutoAssignment = async () => {
    try {
      const response = await fetch('/api/admin/tasks/auto-assign', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
      })
      const result = await response.json()
      
      if (result.success) {
        fetchTasks()
        fetchAgents()
        // Show success notification
      }
    } catch (error) {
      console.error('Auto assignment failed:', error)
    }
  }

  const handleManualAssignment = async () => {
    if (!selectedTask || !selectedAgent) return
    
    try {
      await assignTaskToAgent(selectedAgent.id, {
        title: selectedTask.title,
        description: selectedTask.description,
        priority: selectedTask.priority,
        dueDate: selectedTask.due_date,
        estimatedDuration: selectedTask.estimated_duration
      })
      
      fetchTasks()
      fetchAgents()
      setSelectedTask(null)
      setSelectedAgent(null)
    } catch (error) {
      console.error('Manual assignment failed:', error)
    }
  }

  const getAgentRecommendation = (task) => {
    // Simple recommendation logic - would be more sophisticated in production
    const availableAgents = agents.filter(agent => 
      agent.status === 'ready' && 
      agent.group === task.department
    )
    
    return availableAgents.sort((a, b) => 
      (b.efficiency_score || 0) - (a.efficiency_score || 0)
    )[0]
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Assignment Controls */}
      <div className="card">
        <div className="card-body">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-semibold text-gray-900">Task Assignment</h3>
            <div className="flex items-center space-x-2">
              <button
                onClick={() => setAssignmentMode('auto')}
                className={`px-3 py-1 rounded-md text-sm ${
                  assignmentMode === 'auto' 
                    ? 'bg-primary-600 text-white' 
                    : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                }`}
              >
                Auto
              </button>
              <button
                onClick={() => setAssignmentMode('manual')}
                className={`px-3 py-1 rounded-md text-sm ${
                  assignmentMode === 'manual' 
                    ? 'bg-primary-600 text-white' 
                    : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                }`}
              >
                Manual
              </button>
            </div>
          </div>

          {assignmentMode === 'auto' ? (
            <div className="text-center py-6">
              <p className="text-gray-600 mb-4">
                Automatically assign tasks to the best-suited agents based on skills, workload, and performance.
              </p>
              <button
                onClick={handleAutoAssignment}
                disabled={tasks.length === 0}
                className="px-6 py-2 bg-primary-600 text-white rounded-md hover:bg-primary-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Assign All Tasks ({tasks.length} pending)
              </button>
            </div>
          ) : (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {/* Tasks List */}
              <div>
                <h4 className="font-medium text-gray-900 mb-3">Unassigned Tasks</h4>
                <div className="space-y-2 max-h-64 overflow-y-auto">
                  {tasks.map((task) => {
                    const recommendedAgent = getAgentRecommendation(task)
                    
                    return (
                      <div
                        key={task.id}
                        onClick={() => setSelectedTask(task)}
                        className={`p-3 border rounded-lg cursor-pointer transition-colors ${
                          selectedTask?.id === task.id
                            ? 'border-primary-500 bg-primary-50'
                            : 'border-gray-200 hover:border-gray-300'
                        }`}
                      >
                        <div className="flex items-start justify-between">
                          <div className="flex-1">
                            <h5 className="font-medium text-sm text-gray-900">{task.title}</h5>
                            <p className="text-xs text-gray-600 mt-1">{task.description}</p>
                            <div className="flex items-center gap-2 mt-2">
                              <span className={`px-1.5 py-0.5 text-xs rounded ${priorityColors[task.priority]}`}>
                                {formatPriority(task.priority)}
                              </span>
                              <span className="text-xs text-gray-500">{task.department}</span>
                            </div>
                          </div>
                        </div>
                        {recommendedAgent && (
                          <div className="mt-2 text-xs text-gray-600">
                            Recommended: <span className="font-medium">{recommendedAgent.name}</span>
                          </div>
                        )}
                      </div>
                    )
                  })}
                </div>
              </div>

              {/* Agents List */}
              <div>
                <h4 className="font-medium text-gray-900 mb-3">Available Agents</h4>
                <div className="space-y-2 max-h-64 overflow-y-auto">
                  {agents.map((agent) => {
                    const workload = calculateWorkload(agent.tasks)
                    
                    return (
                      <div
                        key={agent.id}
                        onClick={() => setSelectedAgent(agent)}
                        className={`p-3 border rounded-lg cursor-pointer transition-colors ${
                          selectedAgent?.id === agent.id
                            ? 'border-primary-500 bg-primary-50'
                            : 'border-gray-200 hover:border-gray-300'
                        }`}
                      >
                        <div className="flex items-center justify-between">
                          <div>
                            <h5 className="font-medium text-sm text-gray-900">{agent.name}</h5>
                            <div className="flex items-center gap-2 mt-1">
                              <span className={`px-1.5 py-0.5 text-xs rounded ${statusColors[agent.status]}`}>
                                {formatStatus(agent.status)}
                              </span>
                              <span className="text-xs text-gray-500">{agent.group}</span>
                            </div>
                          </div>
                          <div className="text-right">
                            <div className="text-xs text-gray-600">Efficiency</div>
                            <div className="text-sm font-medium">{agent.efficiency_score || 85}%</div>
                          </div>
                        </div>
                        <div className="mt-2">
                          <div className="flex items-center justify-between text-xs text-gray-600">
                            <span>Workload: {workload.taskCount} tasks</span>
                            <span>Capacity: {workload.capacity}%</span>
                          </div>
                        </div>
                      </div>
                    )
                  })}
                </div>
              </div>
            </div>
          )}

          {assignmentMode === 'manual' && selectedTask && selectedAgent && (
            <div className="mt-4 pt-4 border-t border-gray-200">
              <div className="flex items-center justify-between">
                <div className="text-sm">
                  <span className="font-medium">Selected:</span> {selectedTask.title} → {selectedAgent.name}
                </div>
                <button
                  onClick={handleManualAssignment}
                  className="px-4 py-2 bg-primary-600 text-white rounded-md hover:bg-primary-700 transition-colors"
                >
                  Confirm Assignment
                </button>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Recent Assignments */}
      <div className="card">
        <div className="card-body">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Recent Assignments</h3>
          <div className="space-y-3">
            {/* This would show recent task assignments */}
            <div className="text-center py-4 text-gray-500">
              No recent assignments to display
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}