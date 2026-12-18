from abc import ABC
from typing import List, Dict, Any, Optional
from app.models.schemas import Message, MessageRole, ToolCall, ToolResult
from app.llm.ollama_client import ollama_client
from app.tools.base_tool import BaseTool
import json
import logging

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    def __init__(
        self,
        name: str,
        description: str,
        model: str = "mistral",
        system_prompt: Optional[str] = None,
        tools: Optional[List[BaseTool]] = None,
    ):
        self.name = name
        self.description = description
        self.model = model
        self.system_prompt = system_prompt or self._get_default_prompt()
        self.tools = {tool.name: tool for tool in (tools or [])}
    
    def _get_default_prompt(self) -> str:
        base = f"You are {self.name}. Respond concisely and directly."
        if self.tools:
            base += f"\n\n{self._format_tools_prompt()}"
        return base
    
    def _format_tools_prompt(self) -> str:
        if not self.tools:
            return ""
        
        tool_descriptions = "\n".join(
            f"- {name}: {tool.description}"
            for name, tool in self.tools.items()
        )
        return f"Available tools:\n{tool_descriptions}"
    
    async def chat(
        self,
        messages: List[Message],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> Message:
        formatted_messages = self._format_messages(messages)
        
        try:
            response_text = await ollama_client.chat(
                model=self.model,
                messages=formatted_messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=False,
            )
            
            return Message(
                role=MessageRole.ASSISTANT,
                content=response_text,
            )
        except Exception as e:
            logger.error(f"Failed to get chat response with model {self.model}", exc_info=True)
            return Message(
                role=MessageRole.ASSISTANT,
                content="Unable to generate a response. Please try again.",
            )
    
    async def stream_chat(
        self,
        messages: List[Message],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ):
        formatted_messages = self._format_messages(messages)
        
        try:
            async for chunk in await ollama_client.chat(
                model=self.model,
                messages=formatted_messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
            ):
                yield chunk
        except Exception as e:
            logger.error(f"Stream failed for model {self.model}", exc_info=True)
            yield "Connection interrupted. Please try again."
    
    def _format_messages(self, messages: List[Message]) -> List[Dict[str, str]]:
        formatted = [
            {"role": "system", "content": self.system_prompt}
        ]
        
        for msg in messages:
            formatted.append({
                "role": msg.role.value,
                "content": msg.content,
            })
        
        return formatted
    
    async def execute_tool(self, tool_call: ToolCall) -> ToolResult:
        tool = self.tools.get(tool_call.tool_name)
        if not tool:
            return ToolResult(
                tool_name=tool_call.tool_name,
                result=None,
                error=f"Unknown tool: {tool_call.tool_name}",
            )
        
        try:
            result = await tool.execute(**tool_call.parameters)
            return ToolResult(
                tool_name=tool_call.tool_name,
                result=result,
            )
        except Exception as e:
            return ToolResult(
                tool_name=tool_call.tool_name,
                result=None,
                error=str(e),
            )
    
    def add_tool(self, tool: BaseTool) -> None:
        self.tools[tool.name] = tool
    
    def remove_tool(self, tool_name: str) -> None:
        if tool_name in self.tools:
            del self.tools[tool_name]
    
    def get_tools(self) -> List[str]:
        return list(self.tools.keys())


class DefaultAgent(BaseAgent):
    def __init__(self, model: str = "mistral", tools: Optional[List[BaseTool]] = None):
        super().__init__(
            name="Assistant",
            description="Local AI assistant for chat and information retrieval",
            model=model,
            tools=tools,
        )
