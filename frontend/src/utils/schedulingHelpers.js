export const shiftTypes = {
  MORNING: 'morning',
  AFTERNOON: 'afternoon', 
  EVENING: 'evening',
  NIGHT: 'night',
  ON_CALL: 'on_call'
}

export const departments = {
  FRONT_DESK: 'front_desk',
  HOUSEKEEPING: 'housekeeping',
  MAINTENANCE: 'maintenance',
  FOOD_BEVERAGE: 'food_beverage',
  SECURITY: 'security',
  MANAGEMENT: 'management'
}

export const weekDays = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

export const shiftColors = {
  morning: 'bg-blue-100 text-blue-800 border-blue-200',
  afternoon: 'bg-green-100 text-green-800 border-green-200', 
  evening: 'bg-orange-100 text-orange-800 border-orange-200',
  night: 'bg-purple-100 text-purple-800 border-purple-200',
  on_call: 'bg-gray-100 text-gray-800 border-gray-200'
}

export const departmentColors = {
  front_desk: 'bg-indigo-100 text-indigo-800',
  housekeeping: 'bg-cyan-100 text-cyan-800',
  maintenance: 'bg-yellow-100 text-yellow-800',
  food_beverage: 'bg-pink-100 text-pink-800',
  security: 'bg-red-100 text-red-800',
  management: 'bg-gray-100 text-gray-800'
}

export const formatShiftType = (shift) => {
  return shift?.split('_').map(word => 
    word.charAt(0).toUpperCase() + word.slice(1)
  ).join(' ') || 'Unknown'
}

export const formatDepartment = (dept) => {
  return dept?.split('_').map(word => 
    word.charAt(0).toUpperCase() + word.slice(1)
  ).join(' ') || 'Unknown'
}

export const generateTimeSlots = () => {
  const slots = []
  for (let hour = 0; hour < 24; hour++) {
    const time = hour.toString().padStart(2, '0') + ':00'
    slots.push(time)
  }
  return slots
}

export const calculateCoverage = (shifts, department) => {
  const filteredShifts = shifts?.filter(shift => 
    shift.department === department && shift.status === 'scheduled'
  ) || []
  
  const requiredCoverage = {
    [shiftTypes.MORNING]: 3,
    [shiftTypes.AFTERNOON]: 4, 
    [shiftTypes.EVENING]: 3,
    [shiftTypes.NIGHT]: 2,
    [shiftTypes.ON_CALL]: 1
  }
  
  const coverage = {}
  Object.keys(shiftTypes).forEach(shiftType => {
    const scheduledCount = filteredShifts.filter(shift => 
      shift.shift_type === shiftType
    ).length
    const required = requiredCoverage[shiftType] || 0
    coverage[shiftType] = {
      scheduled: scheduledCount,
      required: required,
      gap: Math.max(0, required - scheduledCount),
      percentage: required > 0 ? Math.round((scheduledCount / required) * 100) : 0
    }
  })
  
  return coverage
}

export const getEmployeeSchedule = async (employeeId, startDate, endDate) => {
  try {
    const params = new URLSearchParams({
      start_date: startDate,
      end_date: endDate
    })
    
    const response = await fetch(`/api/staff/employees/${employeeId}/schedule?${params}`)
    if (!response.ok) throw new Error('Failed to fetch employee schedule')
    return await response.json()
  } catch (error) {
    console.error('Error fetching employee schedule:', error)
    return []
  }
}

export const getDepartmentSchedule = async (departmentId, startDate, endDate) => {
  try {
    const params = new URLSearchParams({
      start_date: startDate,
      end_date: endDate
    })
    
    const response = await fetch(`/api/staff/departments/${departmentId}/schedule?${params}`)
    if (!response.ok) throw new Error('Failed to fetch department schedule')
    return await response.json()
  } catch (error) {
    console.error('Error fetching department schedule:', error)
    return []
  }
}

export const assignShift = async (employeeId, shiftData) => {
  try {
    const response = await fetch(`/api/staff/employees/${employeeId}/assign-shift`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        shift_type: shiftData.shiftType,
        date: shiftData.date,
        start_time: shiftData.startTime,
        end_time: shiftData.endTime,
        department: shiftData.department,
        assigned_by: shiftData.assignedBy
      })
    })
    
    if (!response.ok) throw new Error('Failed to assign shift')
    return await response.json()
  } catch (error) {
    console.error('Error assigning shift:', error)
    throw error
  }
}

export const swapShifts = async (shiftId1, shiftId2, reason = '') => {
  try {
    const response = await fetch('/api/staff/shifts/swap', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        shift_id_1: shiftId1,
        shift_id_2: shiftId2,
        reason: reason
      })
    })
    
    if (!response.ok) throw new Error('Failed to swap shifts')
    return await response.json()
  } catch (error) {
    console.error('Error swapping shifts:', error)
    throw error
  }
}

export const getScheduleConflicts = async (shiftData) => {
  try {
    const response = await fetch('/api/staff/schedule/conflicts', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(shiftData)
    })
    
    if (!response.ok) throw new Error('Failed to check conflicts')
    return await response.json()
  } catch (error) {
    console.error('Error checking conflicts:', error)
    return []
  }
}