import React, { useState, useEffect } from 'react'
import { agentsAPI } from '../../services/agents.js'
import { 
  formatStatus, 
  statusColors,
  calculateWorkload,
  agentStatuses
} from '../../utils/taskAssignmentHelpers.js'

export function TeamOverview({ showPerformanceMode = false, onAgentSelect }) {
  const [agents, setAgents] = useState([])
  const [stats, setStats] = useState({
    total: 0,
    ready: 0,
    busy: 0,
    offline: 0,
    avgEfficiency: 0
  })
  const [selectedGroup, setSelectedGroup] = useState('all')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchTeamData()
  }, [selectedGroup])

  const fetchTeamData = async () => {
    try {
      setLoading(true)
      const params = selectedGroup !== 'all' ? { group: selectedGroup } : {}
      const response = await agentsAPI.list(params)
      const agentsList = response.data || []
      
      setAgents(agentsList)
      
      // Calculate stats
      const newStats = {
        total: agentsList.length,
        ready: agentsList.filter(a => a.status === 'ready').length,
        busy: agentsList.filter(a => a.status === 'busy').length,
        offline: agentsList.filter(a => a.status === 'offline').length,
        avgEfficiency: agentsList.reduce((sum, a) => sum + (a.efficiency_score || 0), 0) / agentsList.length || 0
      }
      
      setStats(newStats)
    } catch (error) {
      console.error('Failed to fetch team data:', error)
    } finally {
      setLoading(false)
    }
  }

  const getWorkloadStats = () => {
    const workloadData = agents.map(agent => calculateWorkload(agent.tasks))
    return {
      lowWorkload: workloadData.filter(w => w.capacity > 70).length,
      mediumWorkload: workloadData.filter(w => w.capacity > 30 && w.capacity <= 70).length,
      highWorkload: workloadData.filter(w => w.capacity <= 30).length
    }
  }

  const getGroupDistribution = () => {
    const distribution = {}
    agents.forEach(agent => {
      const group = agent.group || 'unassigned'
      distribution[group] = (distribution[group] || 0) + 1
    })
    return distribution
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
      </div>
    )
  }

  const workloadStats = getWorkloadStats()
  const groupDistribution = getGroupDistribution()

  return (
    <div className="space-y-6">
      {/* Team Stats */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
        <div className="card">
          <div className="card-body text-center">
            <div className="text-2xl font-bold text-gray-900">{stats.total}</div>
            <div className="text-sm text-gray-600">Total Agents</div>
          </div>
        </div>
        
        <div className="card">
          <div className="card-body text-center">
            <div className="text-2xl font-bold text-green-600">{stats.ready}</div>
            <div className="text-sm text-gray-600">Ready</div>
          </div>
        </div>
        
        <div className="card">
          <div className="card-body text-center">
            <div className="text-2xl font-bold text-blue-600">{stats.busy}</div>
            <div className="text-sm text-gray-600">Busy</div>
          </div>
        </div>
        
        <div className="card">
          <div className="card-body text-center">
            <div className="text-2xl font-bold text-gray-600">{stats.offline}</div>
            <div className="text-sm text-gray-600">Offline</div>
          </div>
        </div>
        
        <div className="card">
          <div className="card-body text-center">
            <div className="text-2xl font-bold text-purple-600">{Math.round(stats.avgEfficiency)}%</div>
            <div className="text-sm text-gray-600">Avg Efficiency</div>
          </div>
        </div>
      </div>

      {/* Team Analysis */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Workload Distribution */}
        <div className="card">
          <div className="card-body">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Workload Distribution</h3>
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium text-gray-700">Low Workload</span>
                <span className="text-sm text-gray-600">{workloadStats.lowWorkload} agents</span>
              </div>
              <div className="w-full bg-green-100 rounded-full h-2">
                <div 
                  className="bg-green-500 h-2 rounded-full"
                  style={{ width: `${(workloadStats.lowWorkload / stats.total) * 100}%` }}
                ></div>
              </div>
              
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium text-gray-700">Medium Workload</span>
                <span className="text-sm text-gray-600">{workloadStats.mediumWorkload} agents</span>
              </div>
              <div className="w-full bg-yellow-100 rounded-full h-2">
                <div 
                  className="bg-yellow-500 h-2 rounded-full"
                  style={{ width: `${(workloadStats.mediumWorkload / stats.total) * 100}%` }}
                ></div>
              </div>
              
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium text-gray-700">High Workload</span>
                <span className="text-sm text-gray-600">{workloadStats.highWorkload} agents</span>
              </div>
              <div className="w-full bg-red-100 rounded-full h-2">
                <div 
                  className="bg-red-500 h-2 rounded-full"
                  style={{ width: `${(workloadStats.highWorkload / stats.total) * 100}%` }}
                ></div>
              </div>
            </div>
          </div>
        </div>

        {/* Group Distribution */}
        <div className="card">
          <div className="card-body">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Group Distribution</h3>
            <div className="space-y-3">
              {Object.entries(groupDistribution).map(([group, count]) => (
                <div key={group} className="flex items-center justify-between">
                  <span className="text-sm font-medium text-gray-700 capitalize">
                    {group.replace('_', ' ')}
                  </span>
                  <span className="text-sm text-gray-600">{count} agents</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Group Filter */}
      <div className="card">
        <div className="card-body">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-semibold text-gray-900">Team Members</h3>
            <select
              value={selectedGroup}
              onChange={(e) => setSelectedGroup(e.target.value)}
              className="px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
            >
              <option value="all">All Groups</option>
              <option value="front_desk">Front Desk</option>
              <option value="housekeeping">Housekeeping</option>
              <option value="maintenance">Maintenance</option>
              <option value="concierge">Concierge</option>
            </select>
          </div>

          <div className="space-y-3 max-h-96 overflow-y-auto">
            {agents.map((agent) => {
              const workload = calculateWorkload(agent.tasks)
              
              return (
                <div key={agent.id} className="flex items-center justify-between p-3 border border-gray-200 rounded-lg">
                <div className="flex-1">
                  <div className="flex items-center gap-3">
                    <h4 className="font-medium text-gray-900">{agent.name}</h4>
                    <span className={`px-2 py-1 text-xs font-medium rounded-full ${statusColors[agent.status]}`}>
                      {formatStatus(agent.status)}
                    </span>
                    <span className="text-sm text-gray-500">{agent.group}</span>
                  </div>
                  <div className="flex items-center gap-4 mt-2 text-sm text-gray-600">
                    <span>Efficiency: {agent.efficiency_score || 85}%</span>
                    <span>Tasks: {workload.taskCount}</span>
                    <span>Capacity: {workload.capacity}%</span>
                  </div>
                </div>
                
                {showPerformanceMode && onAgentSelect && (
                  <button
                    onClick={() => onAgentSelect(agent.id)}
                    className="px-3 py-1 bg-primary-600 text-white text-sm rounded-md hover:bg-primary-700 transition-colors"
                  >
                    View Performance
                  </button>
                )}
                  
                  <div className="w-32">
                    <div className="w-full bg-gray-200 rounded-full h-2">
                      <div 
                        className={`h-2 rounded-full ${
                          workload.capacity > 70 ? 'bg-green-500' : 
                          workload.capacity > 30 ? 'bg-yellow-500' : 'bg-red-500'
                        }`}
                        style={{ width: `${workload.capacity}%` }}
                      ></div>
                    </div>
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      </div>
    </div>
  )
}