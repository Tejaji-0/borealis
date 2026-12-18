from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from app.models.schemas import ToolDefinition
import re
import operator
from functools import reduce


class BaseTool(ABC):
    def __init__(
        self,
        name: str,
        description: str,
        parameters: Dict[str, Any],
        required_params: Optional[List[str]] = None,
    ):
        self.name = name
        self.description = description
        self.parameters = parameters
        self.required_params = required_params or []
    
    @abstractmethod
    async def execute(self, **kwargs) -> Any:
        pass
    
    def to_definition(self) -> ToolDefinition:
        return ToolDefinition(
            name=self.name,
            description=self.description,
            parameters=self.parameters,
            required_params=self.required_params,
        )
    
    async def validate_params(self, params: Dict[str, Any]) -> bool:
        for required in self.required_params:
            if required not in params:
                return False
        return True


class CalculatorTool(BaseTool):
    ALLOWED_NAMES = {
        'abs': abs, 'round': round, 'min': min, 'max': max,
        'pow': pow, 'sum': sum, 'len': len,
        'e': 2.718281828459045,
        'pi': 3.141592653589793,
    }
    
    def __init__(self):
        super().__init__(
            name="calculator",
            description="Evaluate mathematical expressions safely",
            parameters={
                "expression": {
                    "type": "string",
                    "description": "Mathematical expression (e.g., '2 + 2', 'sqrt(16)')",
                }
            },
            required_params=["expression"],
        )
    
    async def execute(self, expression: str, **kwargs) -> Any:
        try:
            if not self._is_valid_expression(expression):
                return {"result": None, "error": "Invalid expression"}
            
            result = eval(expression, {"__builtins__": {}}, self.ALLOWED_NAMES)
            return {"result": result, "error": None}
        except (ValueError, TypeError) as e:
            return {"result": None, "error": f"Invalid input: {str(e)}"}
        except Exception as e:
            return {"result": None, "error": f"Calculation failed: {str(e)}"}
    
    def _is_valid_expression(self, expr: str) -> bool:
        if len(expr) > 100:
            return False
        if any(c in expr for c in ['_', ';', '{', '}']):
            return False
        return bool(re.match(r'^[\d\s\+\-\*\/%\(\)\.pi, e]+$', expr))

