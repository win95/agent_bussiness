import React, { useState, useEffect } from 'react'

export function AdvancedFilter({ 
  data = [], 
  onFilter, 
  fields = [],
  placeholder = "Search..." 
}) {
  const [searchTerm, setSearchTerm] = useState('')
  const [filters, setFilters] = useState({})
  const [showAdvanced, setShowAdvanced] = useState(false)
  const [savedFilters, setSavedFilters] = useState([])

  // Apply filters when they change
  useEffect(() => {
    applyFilters()
  }, [searchTerm, filters, data])

  const applyFilters = () => {
    let filteredData = [...data]

    // Apply search term
    if (searchTerm) {
      filteredData = filteredData.filter(item => {
        return fields.some(field => {
          const value = getNestedValue(item, field.key)
          return value && value.toString().toLowerCase().includes(searchTerm.toLowerCase())
        })
      })
    }

    // Apply advanced filters
    Object.entries(filters).forEach(([key, value]) => {
      if (value && value !== '') {
        filteredData = filteredData.filter(item => {
          const itemValue = getNestedValue(item, key)
          
          if (typeof value === 'object' && value.type === 'range') {
            return itemValue >= value.min && itemValue <= value.max
          }
          
          if (Array.isArray(value)) {
            return value.includes(itemValue)
          }
          
          return itemValue === value
        })
      }
    })

    onFilter(filteredData)
  }

  const getNestedValue = (obj, path) => {
    return path.split('.').reduce((current, key) => current && current[key], obj)
  }

  const setNestedValue = (obj, path, value) => {
    const keys = path.split('.')
    const lastKey = keys.pop()
    const target = keys.reduce((current, key) => {
      if (!current[key]) current[key] = {}
      return current[key]
    }, obj)
    target[lastKey] = value
  }

  const handleFilterChange = (fieldKey, value) => {
    setFilters(prev => {
      const newFilters = { ...prev }
      if (value === '' || (Array.isArray(value) && value.length === 0)) {
        delete newFilters[fieldKey]
      } else {
        setNestedValue(newFilters, fieldKey, value)
      }
      return newFilters
    })
  }

  const clearFilters = () => {
    setSearchTerm('')
    setFilters({})
  }

  const saveFilter = () => {
    const filterName = prompt('Enter a name for this filter:')
    if (filterName) {
      setSavedFilters(prev => [
        ...prev,
        { name: filterName, searchTerm, filters }
      ])
    }
  }

  const loadSavedFilter = (savedFilter) => {
    setSearchTerm(savedFilter.searchTerm)
    setFilters(savedFilter.filters)
  }

  const deleteSavedFilter = (index) => {
    setSavedFilters(prev => prev.filter((_, i) => i !== index))
  }

  const renderFilterField = (field) => {
    const value = getNestedValue(filters, field.key) || ''

    switch (field.type) {
      case 'select':
        return (
          <select
            value={value}
            onChange={(e) => handleFilterChange(field.key, e.target.value)}
            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
          >
            <option value="">{field.placeholder}</option>
            {field.options.map(option => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        )

      case 'multiselect':
        return (
          <select
            multiple
            value={Array.isArray(value) ? value : []}
            onChange={(e) => {
              const selected = Array.from(e.target.selectedOptions, option => option.value)
              handleFilterChange(field.key, selected)
            }}
            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
            size="4"
          >
            {field.options.map(option => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        )

      case 'range':
        const rangeValue = value || { min: '', max: '' }
        return (
          <div className="flex space-x-2">
            <input
              type="number"
              placeholder="Min"
              value={rangeValue.min || ''}
              onChange={(e) => handleFilterChange(field.key, {
                ...rangeValue,
                min: parseFloat(e.target.value) || ''
              })}
              className="flex-1 px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
            />
            <input
              type="number"
              placeholder="Max"
              value={rangeValue.max || ''}
              onChange={(e) => handleFilterChange(field.key, {
                ...rangeValue,
                max: parseFloat(e.target.value) || ''
              })}
              className="flex-1 px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
            />
          </div>
        )

      case 'date':
      case 'datetime-local':
        return (
          <input
            type={field.type}
            value={value || ''}
            onChange={(e) => handleFilterChange(field.key, e.target.value)}
            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
          />
        )

      case 'checkbox':
        return (
          <input
            type="checkbox"
            checked={value || false}
            onChange={(e) => handleFilterChange(field.key, e.target.checked)}
            className="h-4 w-4 text-primary-600 border-gray-300 rounded focus:ring-primary-500"
          />
        )

      default:
        return (
          <input
            type="text"
            value={value || ''}
            onChange={(e) => handleFilterChange(field.key, e.target.value)}
            placeholder={field.placeholder}
            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
          />
        )
    }
  }

  const getActiveFilterCount = () => {
    const searchActive = searchTerm.length > 0 ? 1 : 0
    const advancedActive = Object.keys(filters).length
    return searchActive + advancedActive
  }

  return (
    <div className="space-y-4">
      {/* Search Bar */}
      <div className="flex items-center space-x-4">
        <div className="flex-1 relative">
          <input
            type="text"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder={placeholder}
            className="w-full px-4 py-2 pl-10 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
          />
          <span className="absolute left-3 top-2.5 text-gray-400">🔍</span>
        </div>
        
        <button
          onClick={() => setShowAdvanced(!showAdvanced)}
          className={`px-4 py-2 rounded-md transition-colors ${
            showAdvanced 
              ? 'bg-primary-600 text-white' 
              : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
          }`}
        >
          Advanced {getActiveFilterCount() > 0 && `(${getActiveFilterCount()})`}
        </button>

        <button
          onClick={clearFilters}
          className="px-4 py-2 bg-gray-100 text-gray-700 rounded-md hover:bg-gray-200 transition-colors"
        >
          Clear
        </button>

        <button
          onClick={saveFilter}
          disabled={getActiveFilterCount() === 0}
          className="px-4 py-2 bg-gray-100 text-gray-700 rounded-md hover:bg-gray-200 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
        >
          Save Filter
        </button>
      </div>

      {/* Saved Filters */}
      {savedFilters.length > 0 && (
        <div className="flex items-center space-x-2">
          <span className="text-sm text-gray-600">Saved:</span>
          {savedFilters.map((savedFilter, index) => (
            <button
              key={index}
              onClick={() => loadSavedFilter(savedFilter)}
              className="px-3 py-1 bg-gray-100 text-gray-700 text-sm rounded-md hover:bg-gray-200 transition-colors group"
            >
              {savedFilter.name}
              <button
                onClick={(e) => {
                  e.stopPropagation()
                  deleteSavedFilter(index)
                }}
                className="ml-2 text-red-500 hover:text-red-700"
              >
                ×
              </button>
            </button>
          ))}
        </div>
      )}

      {/* Advanced Filters */}
      {showAdvanced && fields.length > 0 && (
        <div className="card">
          <div className="card-body">
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {fields.map(field => (
                <div key={field.key}>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    {field.label}
                  </label>
                  {renderFilterField(field)}
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Quick Stats */}
      {data.length > 0 && (
        <div className="text-sm text-gray-600">
          Showing {data.length} items
        </div>
      )}
    </div>
  )
}