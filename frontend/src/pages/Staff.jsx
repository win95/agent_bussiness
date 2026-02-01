import React, { useState } from 'react'
import { ScheduleTable } from '../components/scheduling/ScheduleTable.jsx'
import { ScheduleFilters } from '../components/scheduling/ScheduleFilters.jsx'
import { ShiftTemplateSelector } from '../components/scheduling/ShiftTemplateSelector.jsx'

function Staff() {
  const [selectedDepartment, setSelectedDepartment] = useState('all')
  const [selectedWeek, setSelectedWeek] = useState(0) // 0 = current week
  const [refreshTrigger, setRefreshTrigger] = useState(0)
  const [showTemplates, setShowTemplates] = useState(false)

  const handleDepartmentChange = (department) => {
    setSelectedDepartment(department)
  }

  const handleWeekChange = (week) => {
    setSelectedWeek(week)
  }

  const handleShiftUpdate = () => {
    // Trigger a refresh of schedule
    setRefreshTrigger(prev => prev + 1)
  }

  const handleTemplateApplied = () => {
    setRefreshTrigger(prev => prev + 1)
  }

  return (
    <div className="p-6">
      <div className="mb-8">
        <h1 className="text-2xl font-semibold text-gray-900">Staff Management</h1>
        <p className="mt-1 text-sm text-gray-600">
          Manage employee schedules, departments, and assignments.
        </p>
      </div>

      {/* Quick Actions */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <button
            onClick={() => setShowTemplates(!showTemplates)}
            className={`px-4 py-2 text-sm rounded-md transition-colors ${
              showTemplates 
                ? 'bg-primary-600 text-white' 
                : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
            }`}
          >
            {showTemplates ? 'Hide Templates' : 'Show Templates'}
          </button>
        </div>
        
        <div className="text-sm text-gray-600">
          {refreshTrigger > 0 && (
            <span className="text-green-600">✓ Schedule updated</span>
          )}
        </div>
      </div>

      {/* Schedule Filters */}
      <ScheduleFilters
        selectedDepartment={selectedDepartment}
        selectedWeek={selectedWeek}
        onDepartmentChange={handleDepartmentChange}
        onWeekChange={handleWeekChange}
      />

      {/* Shift Templates */}
      {showTemplates && (
        <div className="mb-6">
          <ShiftTemplateSelector onTemplateSelect={handleTemplateApplied} />
        </div>
      )}

      {/* Schedule Table */}
      <div className="card">
        <div className="card-body">
          <div className="mb-4">
            <h3 className="text-lg font-semibold text-gray-900">Weekly Schedule</h3>
            <p className="text-sm text-gray-600">
              Click on any cell to assign or edit shifts. Green cells indicate scheduled shifts.
            </p>
          </div>
          
          <ScheduleTable
            key={`${selectedDepartment}-${selectedWeek}-${refreshTrigger}`}
            selectedDepartment={selectedDepartment}
            selectedWeek={selectedWeek}
            onShiftUpdate={handleShiftUpdate}
          />
        </div>
      </div>

        {/* Enhanced Coverage Summary */}
        <div className="mt-6 grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="card">
            <div className="card-body">
              <h3 className="text-sm font-medium text-gray-700 mb-2">Shift Legend</h3>
              <div className="space-y-2">
                <div className="flex items-center space-x-2">
                  <div className="w-4 h-4 bg-blue-100 border border-blue-200 rounded"></div>
                  <span className="text-sm text-gray-600">Morning Shift (6AM-2PM)</span>
                </div>
                <div className="flex items-center space-x-2">
                  <div className="w-4 h-4 bg-green-100 border border-green-200 rounded"></div>
                  <span className="text-sm text-gray-600">Afternoon Shift (2PM-10PM)</span>
                </div>
                <div className="flex items-center space-x-2">
                  <div className="w-4 h-4 bg-orange-100 border border-orange-200 rounded"></div>
                  <span className="text-sm text-gray-600">Evening Shift (10PM-6AM)</span>
                </div>
                <div className="flex items-center space-x-2">
                  <div className="w-4 h-4 bg-gray-50 border-2 border-dashed border-gray-300 rounded flex items-center justify-center">
                    <span className="text-gray-400 text-xs">+</span>
                  </div>
                  <span className="text-sm text-gray-600">Available (Click to assign)</span>
                </div>
                <div className="flex items-center space-x-2">
                  <div className="w-4 h-4 bg-red-100 border border-red-200 rounded"></div>
                  <span className="text-sm text-gray-600">Conflict (Time overlap)</span>
                </div>
              </div>
            </div>
          </div>

        <div className="card">
          <div className="card-body">
            <h3 className="text-sm font-medium text-gray-700 mb-2">Department Colors</h3>
            <div className="space-y-2">
              <div className="flex items-center space-x-2">
                <div className="w-4 h-4 bg-indigo-100 rounded"></div>
                <span className="text-sm text-gray-600">Front Desk</span>
              </div>
              <div className="flex items-center space-x-2">
                <div className="w-4 h-4 bg-cyan-100 rounded"></div>
                <span className="text-sm text-gray-600">Housekeeping</span>
              </div>
              <div className="flex items-center space-x-2">
                <div className="w-4 h-4 bg-yellow-100 rounded"></div>
                <span className="text-sm text-gray-600">Maintenance</span>
              </div>
              <div className="flex items-center space-x-2">
                <div className="w-4 h-4 bg-pink-100 rounded"></div>
                <span className="text-sm text-gray-600">Food & Beverage</span>
              </div>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="card-body">
            <h3 className="text-sm font-medium text-gray-700 mb-2">Quick Stats</h3>
            <div className="space-y-1 text-sm text-gray-600">
              <div>Total Employees: <span className="font-medium">24</span></div>
              <div>Scheduled Today: <span className="font-medium text-green-600">18</span></div>
              <div>Off Today: <span className="font-medium text-gray-500">6</span></div>
              <div>Coverage: <span className="font-medium text-blue-600">95%</span></div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

export default Staff