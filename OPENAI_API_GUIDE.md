# OpenAI-Compatible API Usage Guide

The Hotel AI system now supports OpenAI-compatible endpoints while maintaining all hotel-specific functionality.

## New Endpoints

### 1. Primary OpenAI-Compatible Endpoint
```
POST /dynamic/invoke
```

### 2. Alternative Standard Format
```
POST /dynamic/chat/completions
```

### 3. Streaming Support
```
POST /dynamic/invoke/stream
```

### 4. Available Tools
```
GET /dynamic/tools
```

## Request Format

### Basic Chat Completion
```bash
curl -X POST "http://localhost:8000/dynamic/invoke" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "hotel-ai",
    "messages": [
      {"role": "user", "content": "I need to book a room for 2 guests from Feb 1-3"}
    ],
    "temperature": 0.1,
    "max_tokens": 500
  }'
```

### With Conversation History
```bash
curl -X POST "http://localhost:8000/dynamic/invoke" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "hotel-ai",
    "messages": [
      {"role": "system", "content": "You are a helpful hotel assistant."},
      {"role": "user", "content": "What rooms do you have available?"},
      {"role": "assistant", "content": "We have deluxe, standard, and suite rooms available."},
      {"role": "user", "content": "Book a deluxe room for 2 guests this weekend."}
    ],
    "thread_id": "conversation-123"
  }'
```

### With Function Calling
```bash
curl -X POST "http://localhost:8000/dynamic/invoke" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "hotel-ai",
    "messages": [
      {"role": "user", "content": "I want to create a reservation"}
    ],
    "tools": [
      {
        "type": "function",
        "function": {
          "name": "create_reservation",
          "description": "Create a new hotel reservation",
          "parameters": {
            "type": "object",
            "properties": {
              "guest_name": {"type": "string"},
              "checkin_date": {"type": "string"},
              "checkout_date": {"type": "string"},
              "number_of_guests": {"type": "integer"}
            }
          }
        }
      }
    ],
    "tool_choice": "auto"
  }'
```

### Streaming Request
```bash
curl -X POST "http://localhost:8000/dynamic/invoke/stream" \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [
      {"role": "user", "content": "Tell me about your hotel amenities"}
    ],
    "stream": true
  }'
```

## Response Format

### Standard Response
```json
{
  "id": "chatcmpl-abc123",
  "object": "chat.completion",
  "created": 1677652288,
  "model": "hotel-ai",
  "choices": [{
    "index": 0,
    "message": {
      "role": "assistant",
      "content": "I'll help you book a room for 2 guests from February 1-3. Let me check our availability...",
      "hotel_context": {
        "thread_id": "thread-456",
        "assigned_agent": "Front Desk Agent",
        "workflow_status": "completed",
        "executed_tasks": ["Room availability checked", "Pricing calculated", "Booking created"]
      }
    },
    "finish_reason": "stop"
  }],
  "usage": {
    "prompt_tokens": 15,
    "completion_tokens": 25,
    "total_tokens": 40
  },
  "thread_id": "thread-456",
  "hotel_metadata": {
    "workflow_status": "completed",
    "assigned_agent": "Front Desk Agent",
    "executed_tasks": ["Room availability checked", "Pricing calculated"]
  }
}
```

### Streaming Response
```
data: {"id":"chatcmpl-abc123","object":"chat.completion.chunk","created":1677652288,"model":"hotel-ai","choices":[{"index":0,"delta":{"role":"assistant"}}]}

data: {"id":"chatcmpl-def456","object":"chat.completion.chunk","created":1677652290,"model":"hotel-ai","choices":[{"index":0,"delta":{"content":"I"}}]}

data: {"id":"chatcmpl-ghi789","object":"chat.completion.chunk","created":1677652292,"model":"hotel-ai","choices":[{"index":0,"delta":{"content":"'ll"}}]}

data: {"id":"chatcmpl-jkl012","object":"chat.completion.chunk","created":1677652294,"model":"hotel-ai","choices":[{"index":0,"delta":{"content":" help"}}]}

data: {"id":"chatcmpl-mno345","object":"chat.completion.chunk","created":1677652296,"model":"hotel-ai","choices":[{"index":0,"delta":{},"finish_reason":"stop"},"usage":{"prompt_tokens":15,"completion_tokens":25,"total_tokens":40}]}

data: [DONE]
```

## Available Tools

### Get Hotel Functions
```bash
curl -X GET "http://localhost:8000/dynamic/tools"
```

**Response includes:**
- `create_reservation` - Book a new reservation
- `search_rooms` - Find available rooms
- `get_booking_details` - Retrieve booking information

Each tool includes:
- Function name and description
- Required parameters with types
- Parameter descriptions

## Integration Examples

### Python with OpenAI Client
```python
from openai import OpenAI

client = OpenAI(
    api_key="your-api-key",
    base_url="http://localhost:8000/dynamic"
)

response = client.chat.completions.create(
    model="hotel-ai",
    messages=[
        {"role": "user", "content": "I need a room for 2 guests this weekend"}
    ]
)

print(response.choices[0].message.content)
```

### JavaScript with fetch
```javascript
const response = await fetch('http://localhost:8000/dynamic/invoke', {
    method: 'POST',
    headers: {
        'Content-Type': 'application/json',
    },
    body: JSON.stringify({
        model: 'hotel-ai',
        messages: [
            { role: 'user', content: 'Book a deluxe room for Feb 1-3' }
        ]
    })
});

const data = await response.json();
console.log(data.choices[0].message.content);
```

## Backward Compatibility

### Original Hotel Format Still Works
```bash
curl -X POST "http://localhost:8000/dynamic/request" \
  -H "Content-Type: application/json" \
  -d '{
    "request_text": "I need to book a room",
    "request_source": "client",
    "guest_language": "en"
  }'
```

**Original response format maintained:**
```json
{
  "thread_id": "thread-456",
  "status": "completed",
  "result_message": "Your room has been booked successfully",
  "assigned_agent": "Front Desk Agent",
  "messages": ["Request received", "Room booked"]
}
```

## Hotel-Specific Features Preserved

✅ **Multi-Step Workflows**: Complex operations still work through OpenAI interface  
✅ **Agent Assignment**: Hotel agents are assigned and tracked  
✅ **Workflow Persistence**: Thread-based conversation continuation  
✅ **Parallel Execution**: Multiple hotel operations can run simultaneously  
✅ **Vietnamese Support**: Automatic language detection and response  
✅ **Business Logic**: Hotel validation, pricing, availability checking  
✅ **Analytics Integration**: All interactions tracked for optimization  

## Error Handling

### OpenAI-Compatible Errors
```json
{
  "id": "error-abc123",
  "object": "chat.completion",
  "created": 1677652288,
  "model": "hotel-ai",
  "choices": [{
    "index": 0,
    "message": {
      "role": "assistant",
      "content": "I apologize, but I encountered an error while processing your request: Invalid dates. Please check your check-in and check-out dates and try again."
    },
    "finish_reason": "error"
  }],
  "usage": null
}
```

## Migration Guide

### For Existing Hotel AI Users
1. **No changes required** - existing `/dynamic/request` endpoints continue working
2. **Optional upgrade** - use OpenAI format for standard client compatibility
3. **Enhanced integration** - leverage function calling for structured interactions

### For OpenAI API Users
1. **Change base URL** - point to `http://your-hotel-ai.com/dynamic`
2. **Use standard format** - same as OpenAI chat completions
3. **Access hotel features** - thread_id for persistence, hotel_context for metadata

### For New Integrations
1. **Use OpenAI format** - familiar API structure with hotel-specific extensions
2. **Leverage streaming** - real-time responses for better UX
3. **Implement function calling** - structured hotel operations via tools

This dual compatibility approach ensures smooth migration while adding powerful OpenAI ecosystem integration to Hotel AI.