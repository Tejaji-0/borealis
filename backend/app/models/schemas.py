from typing import Optional, Any, List
from pydantic import BaseModel, Field
from enum import Enum


class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class Message(BaseModel):
    role: MessageRole
    content: str
    timestamp: Optional[str] = None


class ChatRequest(BaseModel):
    messages: List[Message]
    model: str = Field(default="mistral", description="Ollama model name")
    temperature: float = Field(default=0.7, ge=0, le=1)
    max_tokens: Optional[int] = None
    tools: Optional[List[str]] = None


class ChatResponse(BaseModel):
    id: str
    message: Message
    model: str
    stop_reason: Optional[str] = None
    usage: Optional[dict] = None


class StreamingMessage(BaseModel):
    id: str
    delta: str
    model: str
    done: bool = False


class ToolDefinition(BaseModel):
    name: str
    description: str
    parameters: dict
    required_params: List[str] = []


class ToolCall(BaseModel):
    tool_name: str
    parameters: dict
    id: Optional[str] = None


class ToolResult(BaseModel):
    tool_name: str
    result: Any
    error: Optional[str] = None


class OllamaModel(BaseModel):
    name: str
    size: str
    modified_at: str


class HealthResponse(BaseModel):
    status: str
    ollama_available: bool
    models: List[str] = []
