# Hotel AI System - Minimal OpenAI-Compatible API
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any, List, Union
from uuid import uuid4
import time
import json

app = FastAPI(title="Hotel AI System - OpenAI Compatible API")

# OpenAI-compatible request/response models
class OpenAIMessage(BaseModel):
    role: str
    content: str
    name: Optional[str] = None

class OpenAIRequest(BaseModel):
    model: Optional[str] = "hotel-ai"
    messages: List[OpenAIMessage]
    temperature: Optional[float] = 0.1
    max_tokens: Optional[int] = 4000
    stream: Optional[bool] = False
    thread_id: Optional[str] = None
    tools: Optional[List[Dict[str, Any]]] = None
    tool_choice: Optional[Union[str, Dict[str, Any]]] = None

class OpenAIChoice(BaseModel):
    index: int
    message: Dict[str, Any]
    finish_reason: str
    logprobs: Optional[Dict[str, Any]] = None

class OpenAIUsage(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int

class OpenAIResponse(BaseModel):
    id: str
    object: str = "chat.completion"
    created: int
    model: str
    choices: List[OpenAIChoice]
    usage: Optional[OpenAIUsage] = None
    thread_id: Optional[str] = None
    hotel_metadata: Optional[Dict[str, Any]] = None

# Hotel business tools
def hotel_tools_to_openai_functions():
    """Convert hotel business tools to OpenAI function calling format"""
    return [
        {
            "type": "function",
            "function": {
                "name": "create_reservation",
                "description": "Create a new hotel reservation",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "guest_name": {"type": "string", "description": "Full name of the guest"},
                        "guest_email": {"type": "string", "description": "Email address of the guest"},
                        "checkin_date": {"type": "string", "description": "Check-in date (YYYY-MM-DD format)"},
                        "checkout_date": {"type": "string", "description": "Check-out date (YYYY-MM-DD format)"},
                        "number_of_guests": {"type": "integer", "description": "Number of guests"},
                        "room_type": {"type": "string", "description": "Type of room (deluxe, standard, suite)"}
                    },
                    "required": ["guest_name", "guest_email", "checkin_date", "checkout_date", "number_of_guests"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "search_rooms",
                "description": "Search for available rooms",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "checkin_date": {"type": "string", "description": "Check-in date (YYYY-MM-DD format)"},
                        "checkout_date": {"type": "string", "description": "Check-out date (YYYY-MM-DD format)"},
                        "number_of_guests": {"type": "integer", "description": "Number of guests"},
                        "room_type": {"type": "string", "description": "Preferred room type"}
                    },
                    "required": ["checkin_date", "checkout_date", "number_of_guests"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "get_booking_details",
                "description": "Get details of an existing booking",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "booking_id": {"type": "string", "description": "Booking ID or confirmation number"},
                        "guest_email": {"type": "string", "description": "Email address associated with booking"}
                    },
                    "required": ["booking_id"]
                }
            }
        }
    ]

def detect_language(text: str) -> str:
    """Simple language detection"""
    vietnamese_chars = set('àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹ')
    return "vi" if any(char in vietnamese_chars for char in text.lower()) else "en"

def estimate_tokens(text: str) -> int:
    """Rough token estimation"""
    return max(1, len(text) // 4)

# API Endpoints
@app.get("/")
async def root():
    return {"message": "Hotel AI System - OpenAI Compatible API", "version": "1.0.0"}

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "hotel-ai-api"}

@app.get("/dynamic/tools")
async def get_available_tools():
    """Get available hotel tools in OpenAI format"""
    return {
        "tools": hotel_tools_to_openai_functions(),
        "count": len(hotel_tools_to_openai_functions()),
        "hotel_ai_version": "1.0.0"
    }

@app.post("/dynamic/invoke")
async def openai_compatible_invoke(request: OpenAIRequest):
    """OpenAI-compatible chat completion endpoint"""
    
    # Generate thread_id if not provided
    thread_id = request.thread_id or str(uuid4())
    
    # Extract the last user message
    user_message = ""
    for msg in reversed(request.messages):
        if msg.role == "user":
            user_message = msg.content
            break
    
    # Detect language
    language = detect_language(user_message)
    
    # Simulate processing
    time.sleep(0.5)
    
    # Create response
    response_text = f"Hotel AI received your request in {language}. "
    if "book" in user_message.lower() or "reservation" in user_message.lower():
        response_text += "I can help you create a reservation. Please provide guest details."
    elif "search" in user_message.lower() or "available" in user_message.lower():
        response_text += "I can search for available rooms. Please provide dates and number of guests."
    else:
        response_text += "How can I help you with your hotel needs today?"
    
    # Create OpenAI-compatible response
    response = OpenAIResponse(
        id=f"chat-{uuid4().hex[:8]}",
        created=int(time.time()),
        model=request.model or "hotel-ai",
        choices=[OpenAIChoice(
            index=0,
            message={
                "role": "assistant",
                "content": response_text
            },
            finish_reason="stop"
        )],
        usage=OpenAIUsage(
            prompt_tokens=estimate_tokens(user_message),
            completion_tokens=estimate_tokens(response_text),
            total_tokens=estimate_tokens(user_message + response_text)
        ),
        thread_id=thread_id,
        hotel_metadata={
            "language": language,
            "request_type": "hotel_booking",
            "processing_time": 0.5,
            "agent_assigned": "hotel-assistant-001"
        }
    )
    
    return response

@app.post("/dynamic/chat/completions")
async def openai_chat_completions(request: OpenAIRequest):
    """Alternative OpenAI chat completions endpoint"""
    return await openai_compatible_invoke(request)

@app.post("/dynamic/invoke/stream")
async def openai_compatible_stream(request: OpenAIRequest):
    """Streaming OpenAI-compatible endpoint"""
    
    thread_id = request.thread_id or str(uuid4())
    
    async def generate_stream():
        # Simulate streaming response
        response_text = "Hotel AI is processing your request..."
        for word in response_text.split():
            yield f"data: {json.dumps({'choices': [{'delta': {'content': word + ' '}}]})}\n\n"
            time.sleep(0.1)
        
        yield f"data: [DONE]\n\n"
    
    return StreamingResponse(
        generate_stream(),
        media_type="text/plain",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"}
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)