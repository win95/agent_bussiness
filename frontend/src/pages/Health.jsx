import React from 'react'
import { 
  Heart,
  Server,
  Database,
  Cpu,
  BarChart,
  AlertTriangle,
  CheckCircle,
  Clock
} from 'lucide-react'
import { useQuery } from '@tanstack/react-query'
import { healthAPI } from '../services/health.js'

// Status configuration
const STATUS_CONFIG = {
  healthy: { 
    color: 'success', 
    label: 'Healthy',
    icon: CheckCircle,
    bgColor: 'bg-success-100',
    textColor: 'text-success-800'
  },
  warning: { 
    color: 'warning', 
    label: 'Warning',
    icon: AlertTriangle,
    bgColor: 'bg-warning-100',
    textColor: 'text-warning-800'
  },
  error: { 
    color: 'error', 
    label: 'Error',
    icon: AlertTriangle,
    bgColor: 'bg-error-100',
    textColor: 'text-error-800'
  },
  unknown: { 
    color: 'gray', 
    label: 'Unknown',
    icon: Clock,
    bgColor: 'bg-gray-100',
    textColor: 'text-gray-800'
  }
}

// Service icon mapping
const SERVICE_ICONS = {
  neo4j: Database,
  redis: Server,
  llm: Cpu,
  api: Heart,
  analytics: BarChart,
  graphiti: BarChart,
  integrations: Server
}

// Health Card Component
function HealthCard({ service }) {
  const StatusIcon = STATUS_CONFIG[service.status]?.icon || STATUS_CONFIG.unknown.icon
  const ServiceIcon = SERVICE_ICONS[service.name.toLowerCase()] || ServerIcon
  const statusConfig = STATUS_CONFIG[service.status] || STATUS_CONFIG.unknown

  return (
    <div className="card">
      <div className="p-6">
        <div className="flex items-center justify-between mb-4">
          <div className={`flex-shrink-0 rounded-lg p-3 ${
            service.status === 'healthy' ? 'bg-success-500' :
            service.status === 'warning' ? 'bg-warning-500' :
            service.status === 'error' ? 'bg-error-500' : 'bg-gray-500'
          }`}>
            <ServiceIcon className="h-6 w-6 text-white" />
          </div>
          <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${statusConfig.bgColor} ${statusConfig.textColor}`}>
            <StatusIcon className="mr-1 h-3 w-3" />
            {statusConfig.label}
          </span>
        </div>
        
        <div className="space-y-2">
          <h3 className="text-lg font-semibold text-gray-900 capitalize">{service.name}</h3>
          
          {service.metrics && (
            <div className="space-y-1">
              {Object.entries(service.metrics).map(([key, value]) => (
                <div key={key} className="flex justify-between text-sm">
                  <span className="text-gray-500 capitalize">
                    {key.replace('_', ' ')}:
                  </span>
                  <span className="font-medium text-gray-900">{value}</span>
                </div>
              ))}
            </div>
          )}
          
          {service.response_time && (
            <div className="flex justify-between text-sm">
              <span className="text-gray-500">Response Time:</span>
              <span className="font-medium text-gray-900">{service.response_time}ms</span>
            </div>
          )}
          
          <div className="flex justify-between text-xs text-gray-400 pt-2 border-t border-gray-100">
            <span>Last checked:</span>
            <span>{formatTimeAgo(service.last_check)}</span>
          </div>
        </div>
      </div>
    </div>
  )
}

// Service Details Component
function ServiceDetails({ services }) {
  return (
    <div className="card">
      <div className="card-header">
        <h3 className="text-lg leading-6 font-medium text-gray-900">
          Service Details
        </h3>
      </div>
      <div className="card-body">
        <div className="overflow-hidden shadow ring-1 ring-black ring-opacity-5 md:rounded-lg">
          <table className="min-w-full divide-y divide-gray-300">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Service
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Status
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Response Time
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Last Check
                </th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {services.map((service) => {
                const statusConfig = STATUS_CONFIG[service.status] || STATUS_CONFIG.unknown
                return (
                  <tr key={service.name}>
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900 capitalize">
                      {service.name}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${statusConfig.bgColor} ${statusConfig.textColor}`}>
                        {statusConfig.label}
                      </span>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                      {service.response_time ? `${service.response_time}ms` : 'N/A'}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                      {formatTimeAgo(service.last_check)}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}

// System Overview Component
function SystemOverview({ healthData }) {
  const overallStatus = healthData.overall_status || 'unknown'
  const statusConfig = STATUS_CONFIG[overallStatus] || STATUS_CONFIG.unknown
  
  return (
    <div className="card">
      <div className="card-header">
        <h3 className="text-lg leading-6 font-medium text-gray-900">
          System Overview
        </h3>
      </div>
      <div className="card-body">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div className="text-center">
            <div className={`inline-flex items-center justify-center w-16 h-16 rounded-full ${statusConfig.bgColor} ${statusConfig.textColor} mb-3`}>
              <Heart className="h-8 w-8" />
            </div>
            <h4 className="text-lg font-semibold text-gray-900">Overall Status</h4>
            <p className={`text-sm font-medium ${statusConfig.textColor} mt-1`}>
              {statusConfig.label}
            </p>
          </div>
          
          <div className="text-center">
            <div className="inline-flex items-center justify-center w-16 h-16 rounded-full bg-blue-100 text-blue-800 mb-3">
              <Server className="h-8 w-8" />
            </div>
            <h4 className="text-lg font-semibold text-gray-900">Active Services</h4>
            <p className="text-sm font-medium text-gray-600 mt-1">
              {healthData.services?.filter(s => s.status === 'healthy').length || 0} / {healthData.services?.length || 0}
            </p>
          </div>
          
          <div className="text-center">
            <div className="inline-flex items-center justify-center w-16 h-16 rounded-full bg-green-100 text-green-800 mb-3">
              <Clock className="h-8 w-8" />
            </div>
            <h4 className="text-lg font-semibold text-gray-900">System Uptime</h4>
            <p className="text-sm font-medium text-gray-600 mt-1">
              {healthData.uptime || '99.9%'}
            </p>
          </div>
        </div>
        
        {healthData.alerts && healthData.alerts.length > 0 && (
          <div className="mt-6 p-4 bg-warning-50 border border-warning-200 rounded-md">
            <div className="flex">
              <AlertTriangle className="h-5 w-5 text-warning-600" />
              <div className="ml-3">
                <h3 className="text-sm font-medium text-warning-800">Active Alerts</h3>
                <div className="mt-2 text-sm text-warning-700">
                  <ul className="list-disc list-inside space-y-1">
                    {healthData.alerts.map((alert, index) => (
                      <li key={index}>{alert}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

// Utility function to format time ago
function formatTimeAgo(timestamp) {
  if (!timestamp) return 'Never'
  
  const now = new Date()
  const time = new Date(timestamp)
  const diffMs = now - time
  const diffMins = Math.floor(diffMs / 60000)
  
  if (diffMins < 1) return 'Just now'
  if (diffMins < 60) return `${diffMins} minute${diffMins > 1 ? 's' : ''} ago`
  
  const diffHours = Math.floor(diffMins / 60)
  if (diffHours < 24) return `${diffHours} hour${diffHours > 1 ? 's' : ''} ago`
  
  const diffDays = Math.floor(diffHours / 24)
  return `${diffDays} day${diffDays > 1 ? 's' : ''} ago`
}

// Main Health Component
function Health() {
  const { data: healthData, isLoading, error, refetch } = useQuery({
    queryKey: ['system-health'],
    queryFn: () => healthAPI.getSystemHealth(),
    refetchInterval: 30000, // Refresh every 30 seconds
    retry: 3,
    retryDelay: 1000,
  })

  // Mock data for development
  const mockHealthData = {
    timestamp: new Date().toISOString(),
    overall_status: 'healthy',
    uptime: '99.9%',
    services: [
      {
        name: 'Neo4j',
        status: 'healthy',
        response_time: 45,
        last_check: new Date().toISOString(),
        metrics: {
          agent_count: 15,
          active_agents: 8,
          query_performance: '1.2s'
        }
      },
      {
        name: 'Redis',
        status: 'healthy',
        response_time: 12,
        last_check: new Date(Date.now() - 5000).toISOString(),
        metrics: {
          cache_hit_rate: '94%',
          memory_usage: '256MB'
        }
      },
      {
        name: 'LLM',
        status: 'warning',
        response_time: 2340,
        last_check: new Date(Date.now() - 60000).toISOString(),
        metrics: {
          model_status: 'Available',
          provider: 'Ollama'
        }
      },
      {
        name: 'API',
        status: 'healthy',
        response_time: 23,
        last_check: new Date(Date.now() - 2000).toISOString(),
        metrics: {
          endpoints_count: 42,
          active_requests: 3
        }
      },
      {
        name: 'Analytics',
        status: 'healthy',
        response_time: 67,
        last_check: new Date(Date.now() - 10000).toISOString(),
        metrics: {
          models_loaded: 3,
          prediction_accuracy: '96.5%'
        }
      },
      {
        name: 'Graphiti',
        status: 'healthy',
        response_time: 89,
        last_check: new Date(Date.now() - 15000).toISOString(),
        metrics: {
          nodes_count: 1234,
          relationships_count: 5678
        }
      }
    ],
    alerts: []
  }

  const data = healthData || mockHealthData

  if (isLoading && !healthData) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    )
  }

  if (error && !healthData) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-center">
          <Heart className="mx-auto h-12 w-12 text-gray-400" />
          <h3 className="mt-2 text-sm font-medium text-gray-900">Health Check Error</h3>
          <p className="mt-1 text-sm text-gray-500">Unable to load health data.</p>
          <button 
            onClick={() => refetch()}
            className="mt-3 btn btn-primary"
          >
            Retry
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="p-6">
      <div className="mb-8">
        <h1 className="text-2xl font-semibold text-gray-900">System Health</h1>
        <p className="mt-1 text-sm text-gray-600">
          Monitor the status and performance of all Hotel AI system services.
        </p>
      </div>

      {/* System Overview */}
      <div className="mb-8">
        <SystemOverview healthData={data} />
      </div>

      {/* Service Status Grid */}
      <div className="mb-8">
        <h2 className="text-lg font-medium text-gray-900 mb-4">Service Status</h2>
        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {data.services?.map((service) => (
            <HealthCard key={service.name} service={service} />
          ))}
        </div>
      </div>

      {/* Service Details Table */}
      <div className="mb-8">
        <ServiceDetails services={data.services || []} />
      </div>

      {/* Last Updated */}
      <div className="text-center text-sm text-gray-400">
        Last updated: {formatTimeAgo(data.timestamp)} • Auto-refresh every 30 seconds
      </div>
    </div>
  )
}

export default Health