import React, { useState } from 'react'
import { TaskAssignmentPanel } from '../components/manager/TaskAssignmentPanel.jsx'
import { TeamOverview } from '../components/manager/TeamOverview.jsx'
import { AgentPerformanceCard } from '../components/manager/AgentPerformanceCard.jsx'

function ManagerDashboard() {
  const [activeTab, setActiveTab] = useState('overview')
  const [selectedAgentId, setSelectedAgentId] = useState(null)

  const tabs = [
    { id: 'overview', name: 'Team Overview', icon: '👥' },
    { id: 'assignments', name: 'Task Assignment', icon: '📋' },
    { id: 'performance', name: 'Performance', icon: '📊' },
  ]

  return (
    <div className="p-6">
      <div className="mb-8">
        <h1 className="text-2xl font-semibold text-gray-900">Manager Dashboard</h1>
        <p className="mt-1 text-sm text-gray-600">
          Manage your team, assign tasks, and monitor performance.
        </p>
      </div>

      {/* Tab Navigation */}
      <div className="border-b border-gray-200 mb-6">
        <nav className="-mb-px flex space-x-8">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`
                py-2 px-1 border-b-2 font-medium text-sm transition-colors
                ${activeTab === tab.id
                  ? 'border-primary-500 text-primary-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                }
              `}
            >
              <span className="mr-2">{tab.icon}</span>
              {tab.name}
            </button>
          ))}
        </nav>
      </div>

      {/* Tab Content */}
      <div>
        {activeTab === 'overview' && <TeamOverview onAgentSelect={setSelectedAgentId} />}
        {activeTab === 'assignments' && <TaskAssignmentPanel />}
        {activeTab === 'performance' && (
          <div className="space-y-6">
            {selectedAgentId ? (
              <div>
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-lg font-semibold text-gray-900">Agent Performance Details</h3>
                  <button
                    onClick={() => setSelectedAgentId(null)}
                    className="px-4 py-2 bg-gray-100 text-gray-700 rounded-md hover:bg-gray-200 transition-colors"
                  >
                    Back to List
                  </button>
                </div>
                <AgentPerformanceCard agentId={selectedAgentId} />
              </div>
            ) : (
              <TeamOverview showPerformanceMode={true} onAgentSelect={setSelectedAgentId} />
            )}
          </div>
        )}
      </div>
    </div>
  )
}

export default ManagerDashboard