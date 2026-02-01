import React, { useState, useEffect } from 'react'
import { 
  formatShiftType, 
  formatDepartment,
  shiftColors,
  departmentColors,
  calculateCoverage,
  getDepartmentSchedule,
  assignShift
} from '../../utils/schedulingHelpers.js'

export function ScheduleTable({ 
  selectedDepartment = 'all', 
  selectedWeek,
  onShiftUpdate 
}) {
  const [schedule, setSchedule] = useState([])
  const [employees, setEmployees] = useState([])
  const [loading, setLoading] = useState(true)
  const [showShiftModal, setShowShiftModal] = useState(false)
  const [selectedCell, setSelectedCell] = useState(null)
  const [shiftForm, setShiftForm] = useState({
    employeeId: '',
    shiftType: 'morning',
    date: '',
    startTime: '',
    endTime: '',
    department: ''
  })
  const [savingShift, setSavingShift] = useState(false)
  const [shiftError, setShiftError] = useState('')

  useEffect(() => {
    fetchScheduleData()
  }, [selectedDepartment, selectedWeek])

  const fetchScheduleData = async () => {
    try {
      setLoading(true)
      
      // Calculate date range for the selected week
      const today = new Date()
      const weekStart = new Date(today)
      weekStart.setDate(today.getDate() - today.getDay() + (selectedWeek * 7))
      
      const weekEnd = new Date(weekStart)
      weekEnd.setDate(weekStart.getDate() + 6)
      
      const startDate = weekStart.toISOString().split('T')[0]
      const endDate = weekEnd.toISOString().split('T')[0]
      
      // Fetch schedule data
      let scheduleData = []
      if (selectedDepartment === 'all') {
        // Fetch all departments
        const departments = ['front_desk', 'housekeeping', 'maintenance', 'food_beverage']
        for (const dept of departments) {
          const response = await getDepartmentSchedule(dept, startDate, endDate)
          scheduleData = [...scheduleData, ...(response.data || [])]
        }
      } else {
        const response = await getDepartmentSchedule(selectedDepartment, startDate, endDate)
        scheduleData = response.data || []
      }
      
      // Get unique employees from schedule
      const uniqueEmployees = [...new Set(scheduleData.map(shift => shift.employee_id))]
        .map(id => {
          const emp = scheduleData.find(s => s.employee_id === id)
          return {
            id: emp.employee_id,
            name: emp.employee_name,
            department: emp.department,
            role: emp.role
          }
        })
      
      setSchedule(scheduleData)
      setEmployees(uniqueEmployees)
    } catch (error) {
      console.error('Failed to fetch schedule:', error)
    } finally {
      setLoading(false)
    }
  }

  const getWeekDates = () => {
    const today = new Date()
    const weekStart = new Date(today)
    weekStart.setDate(today.getDate() - today.getDay() + (selectedWeek * 7))
    
    const dates = []
    for (let i = 0; i < 7; i++) {
      const date = new Date(weekStart)
      date.setDate(weekStart.getDate() + i)
      dates.push(date)
    }
    
    return dates
  }

  const getShiftForCell = (employeeId, date, shiftType) => {
    return schedule.find(shift => 
      shift.employee_id === employeeId &&
      shift.date === date &&
      shift.shift_type === shiftType
    )
  }

  const handleCellClick = (employee, date, shiftType) => {
    const existingShift = getShiftForCell(employee.id, date, shiftType)
    
    setSelectedCell({
      employee,
      date,
      shiftType,
      existingShift
    })
    
    setShiftForm({
      employeeId: employee.id,
      shiftType: shiftType,
      date: date,
      startTime: existingShift?.start_time || '',
      endTime: existingShift?.end_time || '',
      department: employee.department
    })
    
    setShowShiftModal(true)
  }

  const checkForConflicts = (employeeId, date, startTime, endTime, excludeShiftId = null) => {
    const conflicts = []
    
    schedule.forEach(shift => {
      // Skip the same shift if we're updating
      if (excludeShiftId && shift.id === excludeShiftId) return
      
      // Check for same employee and date
      if (shift.employee_id === employeeId && shift.date === date) {
        const shiftStart = shift.start_time
        const shiftEnd = shift.end_time
        
        // Check for time overlap
        if (
          (startTime < shiftEnd && endTime > shiftStart) ||
          (startTime === shiftStart || endTime === shiftEnd)
        ) {
          conflicts.push({
            id: shift.id,
            type: 'time_conflict',
            message: `Conflicts with existing shift: ${shift.start_time} - ${shift.end_time}`,
            existingShift: shift
          })
        }
      }
    })
    
    return conflicts
  }

  const handleShiftSave = async () => {
    try {
      setSavingShift(true)
      setShiftError('')
      
      // Validation
      if (!shiftForm.startTime || !shiftForm.endTime) {
        throw new Error('Start time and end time are required')
      }
      
      if (shiftForm.startTime >= shiftForm.endTime) {
        throw new Error('End time must be after start time')
      }

      // Check for conflicts
      const conflicts = checkForConflicts(
        shiftForm.employeeId,
        shiftForm.date,
        shiftForm.startTime,
        shiftForm.endTime,
        selectedCell.existingShift?.id
      )

      if (conflicts.length > 0) {
        throw new Error(`Schedule conflict detected: ${conflicts[0].message}`)
      }
      
      if (selectedCell.existingShift) {
        // Update existing shift
        const response = await fetch(`/api/staff/shifts/${selectedCell.existingShift.id}`, {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            start_time: shiftForm.startTime,
            end_time: shiftForm.endTime,
            shift_type: shiftForm.shiftType
          })
        })
        
        if (!response.ok) {
          const errorData = await response.json().catch(() => ({}))
          throw new Error(errorData.message || 'Failed to update shift')
        }
      } else {
        // Create new shift
        await assignShift(shiftForm.employeeId, shiftForm)
      }
      
      setShowShiftModal(false)
      fetchScheduleData()
      if (onShiftUpdate) onShiftUpdate()
      
      // Show success feedback
      alert(selectedCell.existingShift ? 'Shift updated successfully!' : 'Shift created successfully!')
    } catch (error) {
      console.error('Failed to save shift:', error)
      setShiftError(error.message || 'Failed to save shift. Please try again.')
    } finally {
      setSavingShift(false)
    }
  }

  const handleShiftDelete = async () => {
    if (!selectedCell.existingShift) return
    
    try {
      setSavingShift(true)
      
      const response = await fetch(`/api/staff/shifts/${selectedCell.existingShift.id}`, {
        method: 'DELETE'
      })
      
      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}))
        throw new Error(errorData.message || 'Failed to delete shift')
      }
      
      setShowShiftModal(false)
      fetchScheduleData()
      if (onShiftUpdate) onShiftUpdate()
      
      alert('Shift deleted successfully!')
    } catch (error) {
      console.error('Failed to delete shift:', error)
      setShiftError(error.message || 'Failed to delete shift. Please try again.')
    } finally {
      setSavingShift(false)
    }
  }

  const weekDates = getWeekDates()

  const calculateShiftDuration = (startTime, endTime) => {
    if (!startTime || !endTime) return '0 hours'
    
    const [startHour, startMin] = startTime.split(':').map(Number)
    const [endHour, endMin] = endTime.split(':').map(Number)
    
    let totalMinutes = (endHour * 60 + endMin) - (startHour * 60 + startMin)
    
    // Handle overnight shifts
    if (totalMinutes < 0) {
      totalMinutes += 24 * 60
    }
    
    const hours = Math.floor(totalMinutes / 60)
    const minutes = totalMinutes % 60
    
    return `${hours}h ${minutes}m`
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
      </div>
    )
  }

  const isMobile = typeof window !== 'undefined' && window.innerWidth < 768

  if (isMobile) {
    return (
      <div className="space-y-4">
        {/* Mobile Schedule View */}
        {employees.map((employee) => (
          <div key={employee.id} className="card mb-4">
            <div className="card-body">
              <div className="flex items-center justify-between mb-3">
                <div>
                  <h4 className="font-medium text-gray-900">{employee.name}</h4>
                  <span className={`px-2 py-1 text-xs rounded-full ${departmentColors[employee.department]}`}>
                    {formatDepartment(employee.department)}
                  </span>
                </div>
              </div>
              
              <div className="space-y-2">
                {weekDates.map((date) => {
                  const dateStr = date.toISOString().split('T')[0]
                  const morningShift = getShiftForCell(employee.id, dateStr, 'morning')
                  const afternoonShift = getShiftForCell(employee.id, dateStr, 'afternoon')
                  const eveningShift = getShiftForCell(employee.id, dateStr, 'evening')
                  
                  return (
                    <div key={dateStr} className="border border-gray-200 rounded-lg p-3">
                      <div className="font-medium text-sm text-gray-700 mb-2">
                        {date.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' })}
                      </div>
                      
                      <div className="space-y-2">
                        {/* Morning Shift */}
                        <div className="flex items-center">
                          <span className="w-20 text-xs text-gray-600">Morning:</span>
                          <button
                            onClick={() => handleCellClick(employee, dateStr, 'morning')}
                            className={`flex-1 text-xs p-2 rounded ${
                              morningShift 
                                ? `${shiftColors[morningShift.shift_type]} border border-gray-300` 
                                : 'bg-gray-50 hover:bg-gray-100 border border-dashed border-gray-300'
                            }`}
                          >
                            {morningShift ? (
                              `${morningShift.start_time} - ${morningShift.end_time}`
                            ) : (
                              '+ Add Shift'
                            )}
                          </button>
                        </div>

                        {/* Afternoon Shift */}
                        <div className="flex items-center">
                          <span className="w-20 text-xs text-gray-600">Afternoon:</span>
                          <button
                            onClick={() => handleCellClick(employee, dateStr, 'afternoon')}
                            className={`flex-1 text-xs p-2 rounded ${
                              afternoonShift 
                                ? `${shiftColors[afternoonShift.shift_type]} border border-gray-300` 
                                : 'bg-gray-50 hover:bg-gray-100 border border-dashed border-gray-300'
                            }`}
                          >
                            {afternoonShift ? (
                              `${afternoonShift.start_time} - ${afternoonShift.end_time}`
                            ) : (
                              '+ Add Shift'
                            )}
                          </button>
                        </div>

                        {/* Evening Shift */}
                        <div className="flex items-center">
                          <span className="w-20 text-xs text-gray-600">Evening:</span>
                          <button
                            onClick={() => handleCellClick(employee, dateStr, 'evening')}
                            className={`flex-1 text-xs p-2 rounded ${
                              eveningShift 
                                ? `${shiftColors[eveningShift.shift_type]} border border-gray-300` 
                                : 'bg-gray-50 hover:bg-gray-100 border border-dashed border-gray-300'
                            }`}
                          >
                            {eveningShift ? (
                              `${eveningShift.start_time} - ${eveningShift.end_time}`
                            ) : (
                              '+ Add Shift'
                            )}
                          </button>
                        </div>
                      </div>
                    </div>
                  )
                })}
              </div>
            </div>
          </div>
        ))}

        {/* Mobile Shift Modal */}
        {showShiftModal && selectedCell && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50 p-4">
            <div className="bg-white rounded-lg p-6 w-full max-w-md">
              {/* Same modal content as desktop */}
              <h3 className="text-lg font-semibold text-gray-900 mb-4">
                {selectedCell.existingShift ? 'Edit Shift' : 'Assign Shift'}
              </h3>
              
              {shiftError && (
                <div className="p-3 bg-red-50 border border-red-200 rounded-md mb-4">
                  <div className="text-sm text-red-800">{shiftError}</div>
                </div>
              )}

              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Employee</label>
                  <input
                    type="text"
                    value={selectedCell.employee.name}
                    disabled
                    className="w-full px-3 py-2 bg-gray-50 border border-gray-300 rounded-md"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Date</label>
                  <input
                    type="date"
                    value={shiftForm.date}
                    disabled
                    className="w-full px-3 py-2 bg-gray-50 border border-gray-300 rounded-md"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Shift Type</label>
                  <select
                    value={shiftForm.shiftType}
                    disabled
                    className="w-full px-3 py-2 bg-gray-50 border border-gray-300 rounded-md"
                  >
                    <option value="morning">Morning</option>
                    <option value="afternoon">Afternoon</option>
                    <option value="evening">Evening</option>
                    <option value="night">Night</option>
                  </select>
                </div>
                
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Start Time</label>
                    <input
                      type="time"
                      value={shiftForm.startTime}
                      onChange={(e) => {
                        setShiftForm(prev => ({ ...prev, startTime: e.target.value }))
                        setShiftError('')
                      }}
                      disabled={savingShift}
                      className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
                    />
                  </div>
                  
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">End Time</label>
                    <input
                      type="time"
                      value={shiftForm.endTime}
                      onChange={(e) => {
                        setShiftForm(prev => ({ ...prev, endTime: e.target.value }))
                        setShiftError('')
                      }}
                      disabled={savingShift}
                      className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
                    />
                  </div>
                </div>

                {shiftForm.startTime && shiftForm.endTime && (
                  <div className="p-3 bg-blue-50 border border-blue-200 rounded-md">
                    <div className="text-sm text-blue-800">
                      Shift Duration: {calculateShiftDuration(shiftForm.startTime, shiftForm.endTime)}
                    </div>
                  </div>
                )}
              </div>
              
              <div className="flex gap-3 mt-6">
                <button
                  onClick={() => {
                    setShowShiftModal(false)
                    setShiftError('')
                  }}
                  disabled={savingShift}
                  className="flex-1 px-4 py-2 bg-gray-100 text-gray-700 rounded-md hover:bg-gray-200 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  Cancel
                </button>
                
                {selectedCell.existingShift && (
                  <button
                    onClick={handleShiftDelete}
                    disabled={savingShift}
                    className="px-4 py-2 bg-red-100 text-red-700 rounded-md hover:bg-red-200 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    {savingShift ? 'Deleting...' : 'Delete'}
                  </button>
                )}
                
                <button
                  onClick={handleShiftSave}
                  disabled={!shiftForm.startTime || !shiftForm.endTime || savingShift}
                  className="flex-1 px-4 py-2 bg-primary-600 text-white rounded-md hover:bg-primary-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {savingShift ? (
                    <div className="flex items-center justify-center">
                      <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
                      {selectedCell.existingShift ? 'Updating...' : 'Assigning...'}
                    </div>
                  ) : (
                    (selectedCell.existingShift ? 'Update' : 'Assign')
                  )}
                </button>
              </div>
            </div>
          </div>
        )}

        {employees.length === 0 && !loading && (
          <div className="text-center py-12">
            <div className="text-gray-400">
              <h3 className="text-lg font-medium">No staff found</h3>
              <p className="mt-2">Try selecting a different department or date range.</p>
            </div>
          </div>
        )}
      </div>
    )
  }

  // Desktop view
  return (
    <div className="space-y-4">
      {/* Schedule Table */}
      <div className="overflow-x-auto">
        <table className="min-w-full border-collapse">
          <thead>
            <tr className="bg-gray-50">
              <th className="border border-gray-200 px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Employee
              </th>
              <th className="border border-gray-200 px-2 py-3 text-center text-xs font-medium text-gray-500 uppercase tracking-wider">
                Department
              </th>
              {weekDates.map((date, index) => (
                <th key={index} className="border border-gray-200 px-2 py-3 text-center text-xs font-medium text-gray-500 uppercase tracking-wider">
                  <div>{date.toLocaleDateString('en-US', { weekday: 'short' })}</div>
                  <div className="text-xs text-gray-400">{date.getDate()}</div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="bg-white divide-y divide-gray-200">
            {employees.map((employee) => (
              <React.Fragment key={employee.id}>
                {/* Morning Shift Row */}
                <tr className="hover:bg-gray-50">
                  <td className="border border-gray-200 px-4 py-2 text-sm font-medium text-gray-900">
                    {employee.name}
                  </td>
                  <td className="border border-gray-200 px-2 py-2 text-center">
                    <span className={`px-2 py-1 text-xs rounded-full ${departmentColors[employee.department]}`}>
                      {formatDepartment(employee.department)}
                    </span>
                  </td>
                  {weekDates.map((date) => {
                    const shift = getShiftForCell(employee.id, date.toISOString().split('T')[0], 'morning')
                    return (
                      <td
                        key={`${employee.id}-${date.getDate()}-morning`}
                        className="border border-gray-200 px-1 py-1"
                      >
                        <div
                          onClick={() => handleCellClick(employee, date.toISOString().split('T')[0], 'morning')}
                          className={`h-12 rounded cursor-pointer flex items-center justify-center text-xs transition-all duration-200 transform hover:scale-105 ${
                            shift 
                              ? `${shiftColors[shift.shift_type]} border border-gray-300 shadow-sm hover:shadow-md`
                              : 'bg-gray-50 hover:bg-gray-100 border-2 border-dashed border-gray-300 hover:border-gray-400'
                          }`}
                          role="button"
                          tabIndex={0}
                          onKeyDown={(e) => {
                            if (e.key === 'Enter' || e.key === ' ') {
                              e.preventDefault()
                              handleCellClick(employee, date.toISOString().split('T')[0], 'morning')
                            }
                          }}
                          aria-label={`${shift ? 'Edit' : 'Add'} morning shift for ${employee.name} on ${date.toLocaleDateString()}`}
                        >
                          {shift ? (
                            <div className="text-center font-medium">
                              <div>{shift.start_time}</div>
                              <div>-</div>
                              <div>{shift.end_time}</div>
                            </div>
                          ) : (
                            <div className="text-gray-400 text-lg hover:text-primary-600 transition-colors">
                              <span aria-hidden="true">+</span>
                            </div>
                          )}
                        </div>
                      </td>
                    )
                  })}
                </tr>

                {/* Afternoon Shift Row */}
                <tr className="hover:bg-gray-50">
                  <td className="border border-gray-200 px-4 py-2 text-sm text-gray-400">
                    Afternoon
                  </td>
                  <td className="border border-gray-200 px-2 py-2"></td>
                  {weekDates.map((date) => {
                    const shift = getShiftForCell(employee.id, date.toISOString().split('T')[0], 'afternoon')
                    return (
                      <td
                        key={`${employee.id}-${date.getDate()}-afternoon`}
                        className="border border-gray-200 px-1 py-1"
                      >
                        <div
                          onClick={() => handleCellClick(employee, date.toISOString().split('T')[0], 'afternoon')}
                          className={`h-12 rounded cursor-pointer flex items-center justify-center text-xs transition-colors ${
                            shift 
                              ? `${shiftColors[shift.shift_type]} border border-gray-300`
                              : 'bg-gray-50 hover:bg-gray-100 border border-dashed border-gray-300'
                          }`}
                        >
                          {shift ? (
                            <div className="text-center">
                              <div>{shift.start_time}</div>
                              <div>-</div>
                              <div>{shift.end_time}</div>
                            </div>
                          ) : (
                            <span className="text-gray-400">+</span>
                          )}
                        </div>
                      </td>
                    )
                  })}
                </tr>

                {/* Evening Shift Row */}
                <tr className="hover:bg-gray-50">
                  <td className="border border-gray-200 px-4 py-2 text-sm text-gray-400">
                    Evening
                  </td>
                  <td className="border border-gray-200 px-2 py-2"></td>
                  {weekDates.map((date) => {
                    const shift = getShiftForCell(employee.id, date.toISOString().split('T')[0], 'evening')
                    return (
                      <td
                        key={`${employee.id}-${date.getDate()}-evening`}
                        className="border border-gray-200 px-1 py-1"
                      >
                        <div
                          onClick={() => handleCellClick(employee, date.toISOString().split('T')[0], 'evening')}
                          className={`h-12 rounded cursor-pointer flex items-center justify-center text-xs transition-colors ${
                            shift 
                              ? `${shiftColors[shift.shift_type]} border border-gray-300`
                              : 'bg-gray-50 hover:bg-gray-100 border border-dashed border-gray-300'
                          }`}
                        >
                          {shift ? (
                            <div className="text-center">
                              <div>{shift.start_time}</div>
                              <div>-</div>
                              <div>{shift.end_time}</div>
                            </div>
                          ) : (
                            <span className="text-gray-400">+</span>
                          )}
                        </div>
                      </td>
                    )
                  })}
                </tr>
              </React.Fragment>
            ))}
          </tbody>
        </table>
      </div>

      {/* Shift Modal */}
      {showShiftModal && selectedCell && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50">
          <div className="bg-white rounded-lg p-6 w-full max-w-md">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">
              {selectedCell.existingShift ? 'Edit Shift' : 'Assign Shift'}
            </h3>
            
            {/* Error Message */}
            {shiftError && (
              <div className="p-3 bg-red-50 border border-red-200 rounded-md">
                <div className="text-sm text-red-800">{shiftError}</div>
              </div>
            )}

            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Employee</label>
                <input
                  type="text"
                  value={selectedCell.employee.name}
                  disabled
                  className="w-full px-3 py-2 bg-gray-50 border border-gray-300 rounded-md"
                />
              </div>
              
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Date</label>
                <input
                  type="date"
                  value={shiftForm.date}
                  disabled
                  className="w-full px-3 py-2 bg-gray-50 border border-gray-300 rounded-md"
                />
              </div>
              
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Shift Type</label>
                <select
                  value={shiftForm.shiftType}
                  disabled
                  className="w-full px-3 py-2 bg-gray-50 border border-gray-300 rounded-md"
                >
                  <option value="morning">Morning</option>
                  <option value="afternoon">Afternoon</option>
                  <option value="evening">Evening</option>
                  <option value="night">Night</option>
                </select>
              </div>
              
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Start Time</label>
                  <input
                    type="time"
                    value={shiftForm.startTime}
                    onChange={(e) => {
                      setShiftForm(prev => ({ ...prev, startTime: e.target.value }))
                      setShiftError('') // Clear error when user makes changes
                    }}
                    disabled={savingShift}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">End Time</label>
                  <input
                    type="time"
                    value={shiftForm.endTime}
                    onChange={(e) => {
                      setShiftForm(prev => ({ ...prev, endTime: e.target.value }))
                      setShiftError('') // Clear error when user makes changes
                    }}
                    disabled={savingShift}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
                  />
                </div>
              </div>

              {/* Shift Duration Display */}
              {shiftForm.startTime && shiftForm.endTime && (
                <div className="p-3 bg-blue-50 border border-blue-200 rounded-md">
                  <div className="text-sm text-blue-800">
                    Shift Duration: {calculateShiftDuration(shiftForm.startTime, shiftForm.endTime)}
                  </div>
                </div>
              )}
            </div>
            
            <div className="flex gap-3 mt-6">
              <button
                onClick={() => {
                  setShowShiftModal(false)
                  setShiftError('')
                }}
                disabled={savingShift}
                className="flex-1 px-4 py-2 bg-gray-100 text-gray-700 rounded-md hover:bg-gray-200 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Cancel
              </button>
              
              {selectedCell.existingShift && (
                <button
                  onClick={handleShiftDelete}
                  disabled={savingShift}
                  className="px-4 py-2 bg-red-100 text-red-700 rounded-md hover:bg-red-200 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {savingShift ? (
                    <div className="flex items-center">
                      <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-red-600 mr-2"></div>
                      Deleting...
                    </div>
                  ) : (
                    'Delete'
                  )}
                </button>
              )}
              
              <button
                onClick={handleShiftSave}
                disabled={!shiftForm.startTime || !shiftForm.endTime || savingShift}
                className="flex-1 px-4 py-2 bg-primary-600 text-white rounded-md hover:bg-primary-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {savingShift ? (
                  <div className="flex items-center">
                    <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
                    {selectedCell.existingShift ? 'Updating...' : 'Assigning...'}
                  </div>
                ) : (
                  (selectedCell.existingShift ? 'Update' : 'Assign')
                )}
              </button>
            </div>
          </div>
        </div>
      )}

      {employees.length === 0 && !loading && (
        <div className="text-center py-12">
          <div className="text-gray-400">
            <h3 className="text-lg font-medium">No staff found</h3>
            <p className="mt-2">Try selecting a different department or date range.</p>
          </div>
        </div>
      )}
    </div>
  )
}