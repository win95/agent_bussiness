# AI-PMS-App API Specification

## Overview
This document defines the API interfaces for the Advanced Reservation Management Tool, including REST endpoints, service methods, and integration points.

---

## 1. Group Reservation Service API

### 1.1 Create Business Block

**Endpoint**: `POST /api/v1/group-reservations/blocks`

**Request Body**:
```json
{
  "block_name": "string",
  "group_name": "string",
  "contact_person": "string",
  "contact_email": "string",
  "contact_phone": "string",
  "block_type": "corporate|tour_group|conference|wedding|sports_team|government|other",
  "room_type": "string",
  "room_count": "integer",
  "checkin_date": "YYYY-MM-DD",
  "checkout_date": "YYYY-MM-DD",
  "rate_per_room": "float",
  "currency": "string (default: USD)",
  "cut_off_date": "YYYY-MM-DD (optional)",
  "payment_terms": "string (default: direct_bill)",
  "commission_rate": "float (default: 0.0)",
  "special_instructions": "string (optional)",
  "guaranteed_rooms": "integer (default: 0)",
  "release_back_days": "integer (default: 30)"
}
```

**Response**:
```json
{
  "success": true,
  "block_id": "string",
  "status": "draft|active",
  "created_at": "ISO-8601 timestamp",
  "message": "string"
}
```

**Status Codes**:
- `201`: Block created successfully
- `400`: Invalid request data
- `409`: Insufficient inventory
- `500`: Internal server error

---

### 1.2 Modify Business Block

**Endpoint**: `PATCH /api/v1/group-reservations/blocks/{block_id}`

**Request Body**:
```json
{
  "amendment_type": "room_count|dates|rates|status|details",
  "amendment_data": {
    "field": "value"
  },
  "reason": "string",
  "requested_by": "string"
}
```

**Response**:
```json
{
  "success": true,
  "block_id": "string",
  "amendment_id": "string",
  "previous_state": {},
  "new_state": {},
  "audit_trail": []
}
```

---

### 1.3 Create Rooming List

**Endpoint**: `POST /api/v1/group-reservations/blocks/{block_id}/rooming-list`

**Request Body**:
```json
{
  "guest_entries": [
    {
      "guest_name": "string",
      "guest_email": "string",
      "guest_phone": "string",
      "room_type": "string",
      "adults": "integer (default: 2)",
      "children": "integer (default: 0)",
      "special_requests": "string (optional)",
      "dietary_requirements": "string (optional)",
      "accessibility_needs": "string (optional)",
      "arrival_time": "HH:MM (optional)",
      "departure_time": "HH:MM (optional)"
    }
  ]
}
```

**Response**:
```json
{
  "success": true,
  "rooming_list_id": "string",
  "reservations_created": [
    {
      "guest_name": "string",
      "reservation_id": "string",
      "room_number": "string"
    }
  ],
  "total_guests": "integer",
  "total_rooms_assigned": "integer"
}
```

---

### 1.4 Get Block Summary

**Endpoint**: `GET /api/v1/group-reservations/blocks/{block_id}`

**Response**:
```json
{
  "block_id": "string",
  "block_name": "string",
  "status": "string",
  "group_details": {},
  "room_allocation": {
    "total_rooms": "integer",
    "reserved_rooms": "integer",
    "available_rooms": "integer",
    "pickup_percentage": "float"
  },
  "financial_summary": {
    "total_revenue": "float",
    "commission": "float",
    "outstanding_balance": "float"
  },
  "key_dates": {
    "created_date": "ISO-8601",
    "checkin_date": "ISO-8601",
    "checkout_date": "ISO-8601",
    "cut_off_date": "ISO-8601"
  }
}
```

---

### 1.5 Get Block Analytics

**Endpoint**: `GET /api/v1/group-reservations/analytics`

**Query Parameters**:
- `date_from`: Start date for analytics (YYYY-MM-DD)
- `date_to`: End date for analytics (YYYY-MM-DD)
- `block_type`: Filter by block type (optional)
- `status`: Filter by status (optional)

**Response**:
```json
{
  "summary": {
    "total_blocks": "integer",
    "active_blocks": "integer",
    "total_revenue": "float",
    "total_room_nights": "integer"
  },
  "performance_metrics": {
    "average_pickup_rate": "float",
    "conversion_rate": "float",
    "average_revenue_per_block": "float"
  },
  "trends": {
    "block_volume_by_type": {},
    "revenue_by_month": {},
    "pickup_trends": []
  }
}
```

---

## 2. Inventory Control Service API

### 2.1 Check Block Availability

**Endpoint**: `POST /api/v1/inventory/check-availability`

**Request Body**:
```json
{
  "room_type": "string",
  "checkin_date": "YYYY-MM-DD",
  "checkout_date": "YYYY-MM-DD",
  "room_count": "integer",
  "exclude_block_id": "string (optional)"
}
```

**Response**:
```json
{
  "available": "boolean",
  "available_rooms": "integer",
  "total_rooms": "integer",
  "daily_breakdown": {
    "YYYY-MM-DD": {
      "available": "integer",
      "occupied": "integer",
      "blocked": "integer"
    }
  },
  "alternatives": [
    {
      "room_type": "string",
      "available_rooms": "integer",
      "price_difference": "float"
    }
  ]
}
```

---

### 2.2 Update Inventory Control

**Endpoint**: `PATCH /api/v1/inventory/controls/{room_type}`

**Request Body**:
```json
{
  "overbooking_limit": "integer (optional)",
  "minimum_sellable": "integer (optional)",
  "stop_sell_threshold": "integer (optional)",
  "channel_allocation": {
    "channel_name": "integer"
  }
}
```

**Response**:
```json
{
  "success": true,
  "room_type": "string",
  "updated_controls": {},
  "effective_date": "ISO-8601"
}
```

---

### 2.3 Set Overbooking Control

**Endpoint**: `POST /api/v1/inventory/overbooking`

**Request Body**:
```json
{
  "room_type": "string",
  "strategy": "percentage|fixed|historical|seasonal|dynamic",
  "percentage_limit": "float (default: 10.0)",
  "fixed_limit": "integer (default: 2)",
  "no_show_rate": "float (default: 5.0)",
  "seasonal_adjustments": {
    "season_name": "float"
  },
  "enable_dynamic": "boolean (default: true)",
  "forecast_days": "integer (default: 30)"
}
```

**Response**:
```json
{
  "success": true,
  "room_type": "string",
  "strategy": "string",
  "calculated_limit": "integer",
  "effective_date": "ISO-8601"
}
```

---

### 2.4 Get Inventory Analytics

**Endpoint**: `GET /api/v1/inventory/analytics`

**Query Parameters**:
- `room_type`: Filter by room type (optional)
- `date_from`: Start date (YYYY-MM-DD)
- `date_to`: End date (YYYY-MM-DD)

**Response**:
```json
{
  "utilization": {
    "average_occupancy_rate": "float",
    "peak_occupancy_days": [],
    "low_occupancy_days": []
  },
  "bottlenecks": [
    {
      "room_type": "string",
      "constraint_type": "string",
      "impact": "string"
    }
  ],
  "opportunities": [
    {
      "opportunity_type": "string",
      "potential_revenue": "float",
      "recommendation": "string"
    }
  ]
}
```

---

### 2.5 Sync Inventory Channels

**Endpoint**: `POST /api/v1/inventory/sync-channels`

**Request Body**:
```json
{
  "room_type": "string (optional, syncs all if omitted)",
  "force_sync": "boolean (default: false)"
}
```

**Response**:
```json
{
  "success": true,
  "synced_channels": [
    {
      "channel_name": "string",
      "status": "success|failed",
      "inventory_updated": "integer",
      "sync_timestamp": "ISO-8601"
    }
  ]
}
```

---

## 3. Advanced Reservation Management Tool API

### 3.1 Get Advanced Availability

**Endpoint**: `POST /api/v1/reservations/advanced-availability`

**Request Body**:
```json
{
  "room_type": "string",
  "checkin_date": "YYYY-MM-DD",
  "checkout_date": "YYYY-MM-DD",
  "occupancy": "integer",
  "preferences": {
    "floor": "integer (optional)",
    "view": "string (optional)",
    "accessibility": "boolean (optional)"
  }
}
```

**Response**:
```json
{
  "available": "boolean",
  "exact_match": {
    "room_type": "string",
    "available_rooms": "integer",
    "rate": "float"
  },
  "alternatives": [
    {
      "room_type": "string",
      "available_rooms": "integer",
      "rate": "float",
      "upgrade": "boolean",
      "match_score": "float"
    }
  ],
  "inventory_controls": {
    "stop_sell": "boolean",
    "minimum_sellable_met": "boolean"
  }
}
```

---

### 3.2 Intelligent Room Assignment

**Endpoint**: `POST /api/v1/reservations/intelligent-assignment`

**Request Body**:
```json
{
  "reservation_id": "string",
  "preferences": {
    "floor": "integer (optional)",
    "view": "ocean|city|garden|mountain (optional)",
    "accessibility": "boolean (optional)",
    "preferred_rooms": ["room_number"]
  }
}
```

**Response**:
```json
{
  "success": true,
  "assigned_room": "string",
  "assignment_score": "float",
  "upgrade_applied": "boolean",
  "rationale": {
    "preference_matches": [],
    "upgrade_value": "float",
    "guest_satisfaction_prediction": "float"
  }
}
```

---

### 3.3 Get Reservation Insights

**Endpoint**: `GET /api/v1/reservations/{reservation_id}/insights`

**Response**:
```json
{
  "performance_insights": {
    "cancellation_risk": "low|medium|high",
    "revenue_impact": "float",
    "loyalty_score": "float"
  },
  "predictive_insights": {
    "no_show_probability": "float",
    "upsell_opportunities": [],
    "optimal_pricing": "float"
  },
  "behavioral_insights": {
    "booking_pattern": "string",
    "preference_profile": {},
    "historical_behavior": {}
  }
}
```

---

## 4. Common Data Types

### 4.1 Block Status Enumeration
- `draft`: Block created but not confirmed
- `active`: Block confirmed and active
- `partial`: Some rooms booked, some available
- `released`: Block released back to inventory
- `expired`: Block passed cut-off date
- `cancelled`: Block cancelled

### 4.2 Block Type Enumeration
- `corporate`: Corporate business block
- `tour_group`: Tour group booking
- `conference`: Conference or event
- `wedding`: Wedding party
- `sports_team`: Sports team accommodation
- `government`: Government booking
- `other`: Other group types

### 4.3 Inventory Status Enumeration
- `available`: Room available for booking
- `occupied`: Room currently occupied
- `out_of_order`: Room not operational
- `maintenance`: Room under maintenance
- `blocked`: Room blocked for group
- `reserved`: Room reserved but not occupied
- `cleaning`: Room being cleaned
- `inspection`: Room under inspection

### 4.4 Overbooking Strategy Enumeration
- `percentage`: Percentage-based overbooking
- `fixed`: Fixed number overbooking
- `historical`: Based on historical no-show data
- `seasonal`: Seasonal adjustments
- `dynamic`: AI-driven dynamic overbooking

---

## 5. Error Responses

All API endpoints return errors in the following format:

```json
{
  "success": false,
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable error message",
    "details": {},
    "timestamp": "ISO-8601"
  }
}
```

### Common Error Codes
- `VALIDATION_ERROR`: Invalid request data
- `INSUFFICIENT_INVENTORY`: Not enough rooms available
- `BLOCK_NOT_FOUND`: Block ID not found
- `UNAUTHORIZED`: Authentication required
- `FORBIDDEN`: Insufficient permissions
- `CONFLICT`: Resource conflict
- `INTERNAL_ERROR`: Internal server error

---

## 6. Authentication

All API endpoints require authentication using Bearer tokens:

```http
Authorization: Bearer <token>
```

Token should be obtained through the authentication service and included in all requests.

---

## 7. Rate Limiting

- **Rate Limit**: 1000 requests per hour per API key
- **Burst Limit**: 100 requests per minute
- Headers returned:
  - `X-RateLimit-Limit`: Maximum requests allowed
  - `X-RateLimit-Remaining`: Remaining requests
  - `X-RateLimit-Reset`: Time when limit resets (Unix timestamp)

---

## 8. Versioning

API versioning is handled through the URL path (`/api/v1/`). Breaking changes will result in a new version (`/api/v2/`).

---

*Last Updated: 2026-02-06*
