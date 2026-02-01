import React from 'react'
import { departments } from '../../utils/schedulingHelpers.js'

export function ScheduleFilters({ 
  selectedDepartment, 
  selectedWeek,
  onDepartmentChange,
  onWeekChange 
}) {
  const handlePrevWeek = () => {
    onWeekChange(selectedWeek - 1)
  }

  const handleNextWeek = () => {
    onWeekChange(selectedWeek + 1)
  }

  const getCurrentWeekDisplay = () => {
    const today = new Date()
    const weekStart = new Date(today)
    weekStart.setDate(today.getDate() - today.getDay() + (selectedWeek * 7))
    
    const weekEnd = new Date(weekStart)
    weekEnd.setDate(weekStart.getDate() + 6)
    
    return `${weekStart.toLocaleDateString('en-US', { month: 'short', day: 'numeric' })} - ${weekEnd.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })}`
  }

  return (
    <div className="card">
      <div className="card-body">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-4">
            {/* Department Filter */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Department</label>
              <select
                value={selectedDepartment}
                onChange={(e) => onDepartmentChange(e.target.value)}
                className="px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
              >
                <option value="all">All Departments</option>
                <option value={departments.FRONT_DESK}>Front Desk</option>
                <option value={departments.HOUSEKEEPING}>Housekeeping</option>
                <option value={departments.MAINTENANCE}>Maintenance</option>
                <option value={departments.FOOD_BEVERAGE}>Food & Beverage</option>
                <option value={departments.SECURITY}>Security</option>
                <option value={departments.MANAGEMENT}>Management</option>
              </select>
            </div>

            {/* Week Navigation */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Week</label>
              <div className="flex items-center space-x-2">
                <button
                  onClick={handlePrevWeek}
                  className="px-2 py-1 bg-gray-100 text-gray-700 rounded hover:bg-gray-200 transition-colors"
                >
                  ←
                </button>
                <div className="px-3 py-1 bg-gray-50 border border-gray-300 rounded min-w-[200px] text-center text-sm">
                  {getCurrentWeekDisplay()}
                </div>
                <button
                  onClick={handleNextWeek}
                  className="px-2 py-1 bg-gray-100 text-gray-700 rounded hover:bg-gray-200 transition-colors"
                >
                  →
                </button>
              </div>
            </div>
          </div>

          {/* Quick Actions */}
          <div className="flex items-center space-x-2">
            <button className="px-3 py-2 bg-gray-100 text-gray-700 text-sm rounded-md hover:bg-gray-200 transition-colors">
              Export Schedule
            </button>
            <button className="px-3 py-2 bg-gray-100 text-gray-700 text-sm rounded-md hover:bg-gray-200 transition-colors">
              Print Schedule
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}