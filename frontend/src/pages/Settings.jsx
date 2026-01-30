import React from 'react'
import { useAuth } from '../hooks/useAuth.jsx'

function Settings() {
  const { user, logout } = useAuth()

  return (
    <div className="p-6">
      <div className="mb-8">
        <h1 className="text-2xl font-semibold text-gray-900">Settings</h1>
        <p className="mt-1 text-sm text-gray-600">
          Account settings and system configuration.
        </p>
      </div>
      
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* User Profile */}
        <div className="card">
          <div className="card-header">
            <h3 className="text-lg leading-6 font-medium text-gray-900">
              User Profile
            </h3>
          </div>
          <div className="card-body">
            <div className="space-y-4">
              <div>
                <label className="label">Name</label>
                <input
                  type="text"
                  className="input"
                  value={user?.name || ''}
                  disabled
                />
              </div>
              <div>
                <label className="label">Email</label>
                <input
                  type="email"
                  className="input"
                  value={user?.email || ''}
                  disabled
                />
              </div>
              <div>
                <label className="label">Role</label>
                <input
                  type="text"
                  className="input"
                  value={user?.role || ''}
                  disabled
                />
              </div>
            </div>
          </div>
        </div>

        {/* Quick Actions */}
        <div className="card">
          <div className="card-header">
            <h3 className="text-lg leading-6 font-medium text-gray-900">
              Quick Actions
            </h3>
          </div>
          <div className="card-body">
            <div className="space-y-3">
              <button className="btn btn-secondary w-full">
                Change Password
              </button>
              <button className="btn btn-secondary w-full">
                Download Data
              </button>
              <button
                onClick={logout}
                className="btn btn-danger w-full"
              >
                Sign Out
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

export default Settings