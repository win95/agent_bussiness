import React, { useState, useEffect } from 'react'
import { agentsAPI } from '../../services/agents.js'
import { 
  formatStatus, 
  statusColors,
  calculateWorkload
} from '../../utils/taskAssignmentHelpers.js'

export function AgentPerformanceCard({ agentId }) {
  const [agent, setAgent] = useState(null)
  const [performance, setPerformance] = useState(null)
  const [loading, setLoading] = useState(true)
  const [timeRange, setTimeRange] = useState('week') // 'day', 'week', 'month'

  useEffect(() => {
    if (agentId) {
      fetchAgentData()
    }
  }, [agentId, timeRange])

  const fetchAgentData = async () => {
    try {
      setLoading(true)
      const [agentResponse, performanceResponse] = await Promise.all([
        agentsAPI.getById(agentId),
        agentsAPI.getPerformance(agentId, { timeRange })
      ])
      
      setAgent(agentResponse.data)
      setPerformance(performanceResponse.data)
    } catch (error) {
      console.error('Failed to fetch agent performance:', error)
    } finally {
      setLoading(false)
    }
  }

  const getPerformanceColor = (score) => {
    if (score >= 90) return 'text-green-600'
    if (score >= 80) return 'text-blue-600'
    if (score >= 70) return 'text-yellow-600'
    return 'text-red-600'
  }

  const getPerformanceLabel = (score) => {
    if (score >= 90) return 'Excellent'
    if (score >= 80) return 'Good'
    if (score >= 70) return 'Average'
    return 'Needs Improvement'
  }

  if (loading) {
    return (
      <div className="card">
        <div className="card-body">
          <div className="animate-pulse space-y-4">
            <div className="h-4 bg-gray-200 rounded w-3/4"></div>
            <div className="h-4 bg-gray-200 rounded w-1/2"></div>
            <div className="h-4 bg-gray-200 rounded w-2/3"></div>
          </div>
        </div>
      </div>
    )
  }

  if (!agent || !performance) {
    return (
      <div className="card">
        <div className="card-body text-center text-gray-500">
          Performance data not available
        </div>
      </div>
    )
  }

  const workload = calculateWorkload(agent.tasks)
  const overallScore = performance.overall_score || 0

  return (
    <div className="card">
      <div className="card-body">
        {/* Header */}
        <div className="flex items-center justify-between mb-6">
          <div>
            <h3 className="text-lg font-semibold text-gray-900">{agent.name}</h3>
            <p className="text-sm text-gray-600">{agent.type} • {agent.group}</p>
          </div>
          <div className="text-right">
            <div className={`text-2xl font-bold ${getPerformanceColor(overallScore)}`}>
              {overallScore}%
            </div>
            <div className="text-sm text-gray-600">{getPerformanceLabel(overallScore)}</div>
          </div>
        </div>

        {/* Time Range Selector */}
        <div className="flex space-x-2 mb-6">
          {['day', 'week', 'month'].map((range) => (
            <button
              key={range}
              onClick={() => setTimeRange(range)}
              className={`px-3 py-1 text-sm rounded-md transition-colors ${
                timeRange === range
                  ? 'bg-primary-600 text-white'
                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
              }`}
            >
              {range.charAt(0).toUpperCase() + range.slice(1)}
            </button>
          ))}
        </div>

        {/* Performance Metrics */}
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <div className="text-sm text-gray-600">Tasks Completed</div>
              <div className="text-xl font-semibold text-gray-900">
                {performance.tasks_completed || 0}
              </div>
            </div>
            <div>
              <div className="text-sm text-gray-600">Average Time</div>
              <div className="text-xl font-semibold text-gray-900">
                {performance.avg_completion_time || 0}m
              </div>
            </div>
            <div>
              <div className="text-sm text-gray-600">Success Rate</div>
              <div className="text-xl font-semibold text-gray-900">
                {performance.success_rate || 0}%
              </div>
            </div>
            <div>
              <div className="text-sm text-gray-600">Current Workload</div>
              <div className="text-xl font-semibold text-gray-900">
                {workload.taskCount} tasks
              </div>
            </div>
          </div>

          {/* Progress Bars */}
          <div className="space-y-3">
            <div>
              <div className="flex justify-between text-sm mb-1">
                <span className="text-gray-600">Efficiency</span>
                <span className="font-medium">{performance.efficiency_score || 0}%</span>
              </div>
              <div className="w-full bg-gray-200 rounded-full h-2">
                <div 
                  className="bg-blue-500 h-2 rounded-full transition-all duration-300"
                  style={{ width: `${performance.efficiency_score || 0}%` }}
                ></div>
              </div>
            </div>

            <div>
              <div className="flex justify-between text-sm mb-1">
                <span className="text-gray-600">Quality Score</span>
                <span className="font-medium">{performance.quality_score || 0}%</span>
              </div>
              <div className="w-full bg-gray-200 rounded-full h-2">
                <div 
                  className="bg-green-500 h-2 rounded-full transition-all duration-300"
                  style={{ width: `${performance.quality_score || 0}%` }}
                ></div>
              </div>
            </div>

            <div>
              <div className="flex justify-between text-sm mb-1">
                <span className="text-gray-600">Response Time</span>
                <span className="font-medium">{performance.response_time_score || 0}%</span>
              </div>
              <div className="w-full bg-gray-200 rounded-full h-2">
                <div 
                  className="bg-purple-500 h-2 rounded-full transition-all duration-300"
                  style={{ width: `${performance.response_time_score || 0}%` }}
                ></div>
              </div>
            </div>
          </div>

          {/* Recent Activity */}
          <div>
            <h4 className="text-sm font-medium text-gray-700 mb-2">Recent Activity</h4>
            <div className="space-y-2 max-h-32 overflow-y-auto">
              {(performance.recent_activity || []).slice(0, 5).map((activity, index) => (
                <div key={index} className="flex items-center justify-between text-sm">
                  <span className="text-gray-600">{activity.task_title}</span>
                  <span className="text-gray-500">
                    {new Date(activity.completed_at).toLocaleDateString()}
                  </span>
                </div>
              ))}
            </div>
          </div>

          {/* Skills Assessment */}
          <div>
            <h4 className="text-sm font-medium text-gray-700 mb-2">Skills Performance</h4>
            <div className="flex flex-wrap gap-2">
              {(performance.skills || []).map((skill, index) => (
                <div
                  key={index}
                  className={`px-2 py-1 text-xs rounded-full ${
                    skill.score >= 90 ? 'bg-green-100 text-green-800' :
                    skill.score >= 80 ? 'bg-blue-100 text-blue-800' :
                    skill.score >= 70 ? 'bg-yellow-100 text-yellow-800' :
                    'bg-red-100 text-red-800'
                  }`}
                >
                  {skill.name}: {skill.score}%
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}