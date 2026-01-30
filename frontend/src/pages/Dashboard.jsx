import React from 'react'
import { 
  Users, 
  Cpu, 
  CheckCircle,
  XCircle,
  BarChart 
} from 'lucide-react'
import { useQuery } from '@tanstack/react-query'
import { agentsAPI } from '../services/agents.js'

function Dashboard() {
  const { data: stats, isLoading, error } = useQuery({
    queryKey: ['agent-stats'],
    queryFn: () => agentsAPI.getStats(),
    refetchInterval: 30000, // Refresh every 30 seconds
  })

  const statCards = [
    {
      name: 'Total Agents',
      value: stats?.total || 0,
      icon: Users,
      color: 'bg-blue-500',
    },
    {
      name: 'Active Agents',
      value: stats?.active || 0,
      icon: Cpu,
      color: 'bg-green-500',
    },
    {
      name: 'Tasks Completed',
      value: stats?.tasks_completed_today || 0,
      icon: CheckCircle,
      color: 'bg-indigo-500',
    },
    {
      name: 'Failed Tasks',
      value: stats?.tasks_failed_today || 0,
      icon: XCircle,
      color: 'bg-red-500',
    }
  ]

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-center">
          <BarChart className="mx-auto h-12 w-12 text-gray-400" />
          <h3 className="mt-2 text-sm font-medium text-gray-900">Dashboard Error</h3>
          <p className="mt-1 text-sm text-gray-500">Unable to load dashboard data.</p>
        </div>
      </div>
    )
  }

  return (
    <div className="p-6">
      <div className="mb-8">
        <h1 className="text-2xl font-semibold text-gray-900">Dashboard</h1>
        <p className="mt-1 text-sm text-gray-600">
          Welcome to the Hotel AI Admin Dashboard. Here's an overview of your system.
        </p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4 mb-8">
        {statCards.map((stat) => (
          <div key={stat.name} className="card">
            <div className="p-6">
              <div className="flex items-center">
                <div className={`flex-shrink-0 rounded-lg p-3 ${stat.color}`}>
                  <stat.icon className="h-6 w-6 text-white" />
                </div>
                <div className="ml-5 w-0 flex-1">
                  <dl>
                    <dt className="text-sm font-medium text-gray-500 truncate">
                      {stat.name}
                    </dt>
                    <dd className="text-lg font-semibold text-gray-900">
                      {stat.value.toLocaleString()}
                    </dd>
                  </dl>
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Quick Actions */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="card">
          <div className="card-header">
            <h3 className="text-lg leading-6 font-medium text-gray-900">
              Quick Actions
            </h3>
          </div>
          <div className="card-body">
            <div className="space-y-3">
              <button className="btn btn-primary w-full">
                Create New Agent
              </button>
              <button className="btn btn-secondary w-full">
                View System Logs
              </button>
              <button className="btn btn-secondary w-full">
                Export Analytics
              </button>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <h3 className="text-lg leading-6 font-medium text-gray-900">
              System Status
            </h3>
          </div>
          <div className="card-body">
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium text-gray-500">Overall System</span>
                <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-success-100 text-success-800">
                  Healthy
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium text-gray-500">Active Services</span>
                <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800">
                  6/6
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium text-gray-500">System Uptime</span>
                <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-success-100 text-success-800">
                  99.9%
                </span>
              </div>
              <div className="pt-2">
                <a 
                  href="/health" 
                  className="btn btn-secondary w-full"
                >
                  View Detailed Health
                </a>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

export default Dashboard