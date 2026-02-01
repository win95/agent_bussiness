import React, { useState, useEffect } from 'react'
import { departments, shiftTypes } from '../../utils/schedulingHelpers.js'

export function ShiftTemplateSelector({ onTemplateSelect }) {
  const [templates, setTemplates] = useState([])
  const [showTemplateForm, setShowTemplateForm] = useState(false)
  const [templateForm, setTemplateForm] = useState({
    name: '',
    department: '',
    shiftType: 'morning',
    startTime: '',
    endTime: '',
    daysOfWeek: ['monday', 'tuesday', 'wednesday', 'thursday', 'friday'] // Default weekdays
  })

  useEffect(() => {
    fetchTemplates()
  }, [])

  const fetchTemplates = async () => {
    try {
      const response = await fetch('/api/staff/shift-templates')
      const data = await response.json()
      setTemplates(data || [])
    } catch (error) {
      console.error('Failed to fetch shift templates:', error)
    }
  }

  const saveTemplate = async () => {
    try {
      const response = await fetch('/api/staff/shift-templates', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(templateForm)
      })
      
      if (!response.ok) {
        throw new Error('Failed to save template')
      }
      
      setShowTemplateForm(false)
      setTemplateForm({
        name: '',
        department: '',
        shiftType: 'morning',
        startTime: '',
        endTime: '',
        daysOfWeek: ['monday', 'tuesday', 'wednesday', 'thursday', 'friday']
      })
      fetchTemplates()
    } catch (error) {
      console.error('Failed to save template:', error)
      alert('Failed to save template. Please try again.')
    }
  }

  const deleteTemplate = async (templateId) => {
    if (!confirm('Are you sure you want to delete this template?')) return
    
    try {
      await fetch(`/api/staff/shift-templates/${templateId}`, {
        method: 'DELETE'
      })
      fetchTemplates()
    } catch (error) {
      console.error('Failed to delete template:', error)
      alert('Failed to delete template. Please try again.')
    }
  }

  const applyTemplate = async (template) => {
    try {
      // Apply template for the current week
      const today = new Date()
      const weekStart = new Date(today)
      weekStart.setDate(today.getDate() - today.getDay())
      
      const promises = template.days_of_week.map((day, index) => {
        const targetDate = new Date(weekStart)
        targetDate.setDate(weekStart.getDate() + index)
        const dateStr = targetDate.toISOString().split('T')[0]
        
        return fetch('/api/staff/shifts/apply-template', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            template_id: template.id,
            date: dateStr,
            apply_to_all: false // Could be extended for bulk application
          })
        })
      })
      
      await Promise.all(promises)
      
      if (onTemplateSelect) {
        onTemplateSelect(template)
      }
      
      alert(`Template "${template.name}" applied successfully!`)
    } catch (error) {
      console.error('Failed to apply template:', error)
      alert('Failed to apply template. Please try again.')
    }
  }

  return (
    <div className="space-y-4">
      {/* Template Selection */}
      <div className="card">
        <div className="card-body">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-semibold text-gray-900">Shift Templates</h3>
            <button
              onClick={() => setShowTemplateForm(true)}
              className="px-4 py-2 bg-primary-600 text-white text-sm rounded-md hover:bg-primary-700 transition-colors"
            >
              Create Template
            </button>
          </div>
          
          {templates.length === 0 ? (
            <div className="text-center py-8 text-gray-500">
              <div className="text-2xl mb-2">📋</div>
              <div className="text-sm">No shift templates found. Create one to quickly assign recurring shifts.</div>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {templates.map((template) => (
                <div key={template.id} className="border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow">
                  <div className="flex items-start justify-between mb-2">
                    <div>
                      <h4 className="font-medium text-gray-900">{template.name}</h4>
                      <div className="text-sm text-gray-600">
                        {formatDepartment(template.department)} • {formatShiftType(template.shift_type)}
                      </div>
                    </div>
                    <button
                      onClick={() => deleteTemplate(template.id)}
                      className="text-red-500 hover:text-red-700 text-sm"
                    >
                      ×
                    </button>
                  </div>
                  
                  <div className="text-sm text-gray-600 mb-3">
                    Time: {template.start_time} - {template.end_time}
                  </div>
                  
                  <div className="text-sm text-gray-600 mb-3">
                    Days: {template.days_of_week.map(day => 
                      day.charAt(0).toUpperCase() + day.slice(1, 3)
                    ).join(', ')}
                  </div>
                  
                  <button
                    onClick={() => applyTemplate(template)}
                    className="w-full px-3 py-2 bg-gray-100 text-gray-700 text-sm rounded-md hover:bg-gray-200 transition-colors"
                  >
                    Apply to This Week
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Template Creation Modal */}
      {showTemplateForm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50">
          <div className="bg-white rounded-lg p-6 w-full max-w-md">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Create Shift Template</h3>
            
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Template Name</label>
                <input
                  type="text"
                  value={templateForm.name}
                  onChange={(e) => setTemplateForm(prev => ({ ...prev, name: e.target.value }))}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
                  placeholder="e.g., Morning Front Desk Shift"
                />
              </div>
              
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Department</label>
                <select
                  value={templateForm.department}
                  onChange={(e) => setTemplateForm(prev => ({ ...prev, department: e.target.value }))}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
                >
                  <option value="">Select Department</option>
                  <option value={departments.FRONT_DESK}>Front Desk</option>
                  <option value={departments.HOUSEKEEPING}>Housekeeping</option>
                  <option value={departments.MAINTENANCE}>Maintenance</option>
                  <option value={departments.FOOD_BEVERAGE}>Food & Beverage</option>
                  <option value={departments.SECURITY}>Security</option>
                </select>
              </div>
              
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Shift Type</label>
                <select
                  value={templateForm.shiftType}
                  onChange={(e) => setTemplateForm(prev => ({ ...prev, shiftType: e.target.value }))}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
                >
                  <option value={shiftTypes.MORNING}>Morning</option>
                  <option value={shiftTypes.AFTERNOON}>Afternoon</option>
                  <option value={shiftTypes.EVENING}>Evening</option>
                  <option value={shiftTypes.NIGHT}>Night</option>
                </select>
              </div>
              
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Start Time</label>
                  <input
                    type="time"
                    value={templateForm.startTime}
                    onChange={(e) => setTemplateForm(prev => ({ ...prev, startTime: e.target.value }))}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">End Time</label>
                  <input
                    type="time"
                    value={templateForm.endTime}
                    onChange={(e) => setTemplateForm(prev => ({ ...prev, endTime: e.target.value }))}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
                  />
                </div>
              </div>
              
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Days of Week</label>
                <div className="space-y-2">
                  {['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday'].map(day => (
                    <label key={day} className="flex items-center">
                      <input
                        type="checkbox"
                        checked={templateForm.daysOfWeek.includes(day)}
                        onChange={(e) => {
                          if (e.target.checked) {
                            setTemplateForm(prev => ({ 
                              ...prev, 
                              daysOfWeek: [...prev.daysOfWeek, day] 
                            }))
                          } else {
                            setTemplateForm(prev => ({ 
                              ...prev, 
                              daysOfWeek: prev.daysOfWeek.filter(d => d !== day) 
                            }))
                          }
                        }}
                        className="h-4 w-4 text-primary-600 border-gray-300 rounded focus:ring-primary-500 mr-2"
                      />
                      <span className="text-sm text-gray-700">
                        {day.charAt(0).toUpperCase() + day.slice(1)}
                      </span>
                    </label>
                  ))}
                </div>
              </div>
            </div>
            
            <div className="flex gap-3 mt-6">
              <button
                onClick={() => setShowTemplateForm(false)}
                className="flex-1 px-4 py-2 bg-gray-100 text-gray-700 rounded-md hover:bg-gray-200 transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={saveTemplate}
                disabled={!templateForm.name || !templateForm.department || !templateForm.startTime || !templateForm.endTime}
                className="flex-1 px-4 py-2 bg-primary-600 text-white rounded-md hover:bg-primary-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Save Template
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}