import React from 'react'

function Agents() {
  return (
    <div className="p-6">
      <div className="mb-8">
        <h1 className="text-2xl font-semibold text-gray-900">Agent Management</h1>
        <p className="mt-1 text-sm text-gray-600">
          Manage AI agents, their status, assignments, and performance.
        </p>
      </div>
      
      <div className="card">
        <div className="card-body">
          <div className="text-center py-12">
            <div className="text-gray-400">
              <h3 className="text-lg font-medium">Agent Management</h3>
              <p className="mt-2">Coming soon - Full agent CRUD interface</p>
              <p className="mt-1 text-sm">Features will include:</p>
              <ul className="mt-2 text-sm text-left inline-block">
                <li>• Agent list with filtering</li>
                <li>• Create/Edit agents</li>
                <li>• Status management</li>
                <li>• Performance monitoring</li>
                <li>• Bulk operations</li>
              </ul>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

export default Agents