from fastapi import APIRouter, HTTPException, Depends
from typing import List
from app.models.schemas import (
    ChatRequest,
    ChatResponse,
    Message,
    MessageRole,
    HealthResponse,
)
from app.config import get_settings
from app.llm.ollama_client import ollama_client
from app.agents.base_agent import DefaultAgent
import uuid
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["chat"])

agent = DefaultAgent()


@router.get("/health", response_model=HealthResponse)
async def health_check():
    ollama_available = await ollama_client.health_check()
    models = []
    if ollama_available:
        models = await ollama_client.list_models()
    
    return HealthResponse(
        status="healthy" if ollama_available else "degraded",
        ollama_available=ollama_available,
        models=models,
    )


@router.post("/chat", response_model=ChatResponse)
async def chat_completion(request: ChatRequest):
    try:
        messages = request.messages
        response_message = await agent.chat(
            messages=messages,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
        )
        
        response_message.timestamp = datetime.utcnow().isoformat()
        
        return ChatResponse(
            id=str(uuid.uuid4()),
            message=response_message,
            model=request.model,
            stop_reason="stop",
        )
    
    except Exception as e:
        logger.exception("Chat endpoint failed")
        raise HTTPException(status_code=500, detail="Chat service unavailable")


@router.post("/chat/models")
async def get_available_models():
    try:
        models = await ollama_client.list_models()
        return {"models": models}
    except Exception as e:
        logger.exception("Failed to retrieve model list")
        raise HTTPException(status_code=503, detail="Model service temporarily unavailable")


@router.get("/chat/agents")
async def get_agents():
    try:
        return {
            "agents": [
                {
                    "name": agent.name,
                    "description": agent.description,
                    "model": agent.model,
                    "tools": agent.get_tools(),
                }
            ]
        }
    except Exception as e:
        logger.exception("Agent query failed")
        raise HTTPException(status_code=500, detail="Unable to retrieve agent information")


@router.post("/generate", response_model=ChatResponse)
async def generate_text(request: ChatRequest):
    try:
        if not request.messages or len(request.messages) == 0:
            raise HTTPException(status_code=400, detail="At least one message required")
        
        prompt = request.messages[-1].content
        
        response_text = await ollama_client.generate(
            model=request.model,
            prompt=prompt,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
            stream=False,
        )
        
        return ChatResponse(
            id=str(uuid.uuid4()),
            message=Message(
                role=MessageRole.ASSISTANT,
                content=response_text,
                timestamp=datetime.utcnow().isoformat(),
            ),
            model=request.model,
            stop_reason="stop",
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Generation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
