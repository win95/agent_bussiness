import React, { useState, useEffect } from 'react'
import { agentsAPI } from '../services/agents.js'
import { AdvancedFilter } from '../components/common/AdvancedFilter.jsx'
import { 
  formatStatus, 
  formatPriority, 
  statusColors, 
  priorityColors,
  calculateWorkload,
  assignTaskToAgent,
  agentStatuses
} from '../utils/taskAssignmentHelpers.js'

function Agents() {
  const [agents, setAgents] = useState([])
  const [allAgents, setAllAgents] = useState([])
  const [loading, setLoading] = useState(true)
  const [selectedAgent, setSelectedAgent] = useState(null)
  const [showTaskModal, setShowTaskModal] = useState(false)
  const [taskForm, setTaskForm] = useState({
    title: '',
    description: '',
    priority: 'medium',
    dueDate: '',
    estimatedDuration: ''
  })

  const filterFields = [
    {
      key: 'status',
      label: 'Status',
      type: 'select',
      options: [
        { value: 'ready', label: 'Ready' },
        { value: 'busy', label: 'Busy' },
        { value: 'offline', label: 'Offline' }
      ],
      placeholder: 'All Status'
    },
    {
      key: 'group',
      label: 'Group',
      type: 'select',
      options: [
        { value: 'front_desk', label: 'Front Desk' },
        { value: 'housekeeping', label: 'Housekeeping' },
        { value: 'maintenance', label: 'Maintenance' },
        { value: 'concierge', label: 'Concierge' }
      ],
      placeholder: 'All Groups'
    },
    {
      key: 'efficiency_score',
      label: 'Efficiency Score',
      type: 'range',
      placeholder: 'Score Range'
    },
    {
      key: 'type',
      label: 'Agent Type',
      type: 'select',
      options: [
        { value: 'chat_agent', label: 'Chat Agent' },
        { value: 'voice_agent', label: 'Voice Agent' },
        { value: 'task_agent', label: 'Task Agent' },
        { value: 'manager_agent', label: 'Manager Agent' }
      ],
      placeholder: 'All Types'
    }
  ]

  useEffect(() => {
    fetchAgents()
  }, [])

  const fetchAgents = async () => {
    try {
      setLoading(true)
      const response = await agentsAPI.list()
      const agentsList = response.data || []
      setAllAgents(agentsList)
      setAgents(agentsList)
    } catch (error) {
      console.error('Failed to fetch agents:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleAgentFilter = (filteredAgents) => {
    setAgents(filteredAgents)
  }

  const [savingTask, setSavingTask] = useState(false)
  const [taskError, setTaskError] = useState('')

  const handleTaskAssignment = async (agentId) => {
    try {
      setSavingTask(true)
      setTaskError('')
      
      await assignTaskToAgent(agentId, {
        ...taskForm,
        assignedBy: 'current_user' // This should come from auth context
      })
      
      setShowTaskModal(false)
      setTaskForm({
        title: '',
        description: '',
        priority: 'medium',
        dueDate: '',
        estimatedDuration: ''
      })
      
      fetchAgents() // Refresh agents list
      
      // Show success message
      alert('Task assigned successfully!')
    } catch (error) {
      console.error('Failed to assign task:', error)
      setTaskError(error.message || 'Failed to assign task. Please try again.')
    } finally {
      setSavingTask(false)
    }
  }

  const updateAgentStatus = async (agentId, newStatus) => {
    try {
      await agentsAPI.updateStatus(agentId, newStatus)
      fetchAgents()
    } catch (error) {
      console.error('Failed to update agent status:', error)
    }
  }

  const getWorkloadInfo = (agent) => {
    const workload = calculateWorkload(agent.tasks)
    const workloadLevel = workload.capacity > 70 ? 'Low' : workload.capacity > 30 ? 'Medium' : 'High'
    const workloadColor = workload.capacity > 70 ? 'text-green-600' : workload.capacity > 30 ? 'text-yellow-600' : 'text-red-600'
    
    return { ...workload, workloadLevel, workloadColor }
  }

  if (loading) {
    return (
      <div className="p-6">
        <div className="flex items-center justify-center h-64">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
        </div>
      </div>
    )
  }

  return (
    <div className="p-6">
      <div className="mb-8">
        <h1 className="text-2xl font-semibold text-gray-900">Agent Management</h1>
        <p className="mt-1 text-sm text-gray-600">
          Manage AI agents, their status, assignments, and performance.
        </p>
      </div>

      {/* Advanced Filters */}
      <div className="mb-6">
        <AdvancedFilter
          data={allAgents}
          onFilter={handleAgentFilter}
          fields={filterFields}
          placeholder="Search agents by name, type, or skills..."
        />
      </div>

      {/* Agents Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {agents.map((agent) => {
          const workload = getWorkloadInfo(agent)
          
          return (
            <div key={agent.id} className="card hover:shadow-lg transition-shadow">
              <div className="card-body">
                <div className="flex items-start justify-between mb-4">
                  <div>
                    <h3 className="text-lg font-semibold text-gray-900">{agent.name}</h3>
                    <p className="text-sm text-gray-500">{agent.type}</p>
                  </div>
                  <span className={`px-2 py-1 text-xs font-medium rounded-full ${statusColors[agent.status]}`}>
                    {formatStatus(agent.status)}
                  </span>
                </div>

                <div className="space-y-2 mb-4">
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-600">Group:</span>
                    <span className="font-medium">{agent.group || 'Unassigned'}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-600">Workload:</span>
                    <span className={`font-medium ${workload.workloadColor}`}>
                      {workload.workloadLevel} ({workload.taskCount} tasks)
                    </span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-600">Efficiency:</span>
                    <span className="font-medium">{agent.efficiency_score || 85}%</span>
                  </div>
                </div>

                <div className="w-full bg-gray-200 rounded-full h-2 mb-4">
                  <div 
                    className={`h-2 rounded-full ${
                      workload.capacity > 70 ? 'bg-green-500' : 
                      workload.capacity > 30 ? 'bg-yellow-500' : 'bg-red-500'
                    }`}
                    style={{ width: `${workload.capacity}%` }}
                  ></div>
                </div>

                <div className="flex gap-2">
                  <button
                    onClick={() => {
                      setSelectedAgent(agent)
                      setShowTaskModal(true)
                    }}
                    className="flex-1 px-3 py-2 bg-primary-600 text-white text-sm rounded-md hover:bg-primary-700 transition-colors"
                    disabled={agent.status !== 'ready'}
                  >
                    Assign Task
                  </button>
                  <select
                    value={agent.status}
                    onChange={(e) => updateAgentStatus(agent.id, e.target.value)}
                    className="flex-1 px-2 py-2 text-sm border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
                  >
                    <option value="ready">Ready</option>
                    <option value="busy">Busy</option>
                    <option value="offline">Offline</option>
                  </select>
                </div>

                {/* Recent Tasks */}
                {agent.tasks && agent.tasks.length > 0 && (
                  <div className="mt-4 pt-4 border-t border-gray-200">
                    <h4 className="text-sm font-medium text-gray-700 mb-2">Recent Tasks</h4>
                    <div className="space-y-1">
                      {agent.tasks.slice(0, 3).map((task) => (
                        <div key={task.id} className="flex items-center justify-between text-xs">
                          <span className="text-gray-600 truncate">{task.title}</span>
                          <span className={`px-1 py-0.5 rounded ${priorityColors[task.priority]}`}>
                            {formatPriority(task.priority)}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          )
        })}
      </div>

      {/* Task Assignment Modal */}
      {showTaskModal && selectedAgent && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50">
          <div className="bg-white rounded-lg p-6 w-full max-w-md">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">
              Assign Task to {selectedAgent.name}
            </h3>
            
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Task Title</label>
                <input
                  type="text"
                  value={taskForm.title}
                  onChange={(e) => setTaskForm(prev => ({ ...prev, title: e.target.value }))}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
                  placeholder="Enter task title"
                />
              </div>
              
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Description</label>
                <textarea
                  value={taskForm.description}
                  onChange={(e) => setTaskForm(prev => ({ ...prev, description: e.target.value }))}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
                  rows={3}
                  placeholder="Enter task description"
                />
              </div>
              
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Priority</label>
                  <select
                    value={taskForm.priority}
                    onChange={(e) => setTaskForm(prev => ({ ...prev, priority: e.target.value }))}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
                  >
                    <option value="low">Low</option>
                    <option value="medium">Medium</option>
                    <option value="high">High</option>
                    <option value="urgent">Urgent</option>
                  </select>
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Due Date</label>
                  <input
                    type="datetime-local"
                    value={taskForm.dueDate}
                    onChange={(e) => setTaskForm(prev => ({ ...prev, dueDate: e.target.value }))}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
                  />
                </div>
              </div>
              
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Estimated Duration (hours)</label>
                <input
                  type="number"
                  value={taskForm.estimatedDuration}
                  onChange={(e) => setTaskForm(prev => ({ ...prev, estimatedDuration: e.target.value }))}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
                  placeholder="2"
                  min="0.5"
                  step="0.5"
                />
              </div>
            </div>
            
            {/* Error Message */}
            {taskError && (
              <div className="p-3 bg-red-50 border border-red-200 rounded-md">
                <div className="text-sm text-red-800">{taskError}</div>
              </div>
            )}
            
            <div className="flex gap-3 mt-6">
              <button
                onClick={() => {
                  setShowTaskModal(false)
                  setTaskError('')
                }}
                disabled={savingTask}
                className="flex-1 px-4 py-2 bg-gray-100 text-gray-700 rounded-md hover:bg-gray-200 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Cancel
              </button>
              <button
                onClick={() => handleTaskAssignment(selectedAgent.id)}
                disabled={!taskForm.title || savingTask}
                className="flex-1 px-4 py-2 bg-primary-600 text-white rounded-md hover:bg-primary-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {savingTask ? (
                  <div className="flex items-center justify-center">
                    <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
                    Assigning...
                  </div>
                ) : (
                  'Assign Task'
                )}
              </button>
            </div>
          </div>
        </div>
      )}

      {agents.length === 0 && !loading && (
        <div className="text-center py-12">
          <div className="text-gray-400">
            <h3 className="text-lg font-medium">No agents found</h3>
            <p className="mt-2">Try adjusting your filters or check back later.</p>
          </div>
        </div>
      )}
    </div>
  )
}

export default Agents