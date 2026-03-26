"""
Tool Registry — Central registry for LLM-callable tools.

Tools are registered via the @ToolRegistry.register() decorator.
The registry provides tools in OpenAI function-calling format
and prompt-based fallback descriptions for models that don't
support native tool calling.
"""
import json
import logging
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class ToolDefinition:
    name: str
    description: str
    parameters: dict
    handler: Callable
    requires_app_context: bool = False


class ToolRegistry:
    """
    Central registry for LLM-callable tools.

    Usage:
        @ToolRegistry.register(
            name="query_weather",
            description="查询城市天气",
            parameters={...json schema...},
        )
        def query_weather(city: str) -> dict:
            ...
    """

    _tools: Dict[str, ToolDefinition] = {}

    @classmethod
    def register(cls, name: str, description: str, parameters: dict,
                 requires_app_context: bool = False):
        """Decorator to register a function as an LLM-callable tool."""
        def decorator(func: Callable):
            tool_def = ToolDefinition(
                name=name,
                description=description,
                parameters=parameters,
                handler=func,
                requires_app_context=requires_app_context,
            )
            cls._tools[name] = tool_def
            logger.info(f"Registered tool: {name}")
            return func
        return decorator

    @classmethod
    def get_tool(cls, name: str) -> Optional[ToolDefinition]:
        return cls._tools.get(name)

    @classmethod
    def get_all_tools(cls) -> Dict[str, ToolDefinition]:
        return dict(cls._tools)

    @classmethod
    def get_tool_names(cls) -> List[str]:
        return list(cls._tools.keys())

    @classmethod
    def get_openai_tools(cls) -> List[dict]:
        """Export tools in OpenAI function-calling format for chat.completions.create(tools=[...])."""
        tools = []
        for tool_def in cls._tools.values():
            tools.append({
                "type": "function",
                "function": {
                    "name": tool_def.name,
                    "description": tool_def.description,
                    "parameters": tool_def.parameters,
                }
            })
        return tools

    @classmethod
    def get_prompt_description(cls) -> str:
        """
        Generate tool descriptions for prompt-based fallback (models without native tool calling).

        The LLM "requests" tools by including a tool_request field in its JSON response.
        """
        if not cls._tools:
            return ""

        lines = []
        for tool_def in cls._tools.values():
            params = tool_def.parameters.get("properties", {})
            required = tool_def.parameters.get("required", [])

            param_parts = []
            for pname, pschema in params.items():
                req_mark = "（必填）" if pname in required else "（可选）"
                pdesc = pschema.get("description", "")
                param_parts.append(f"    - {pname}{req_mark}: {pdesc}")

            param_text = "\n".join(param_parts) if param_parts else "    （无参数）"
            lines.append(
                f"工具名: {tool_def.name}\n"
                f"  功能: {tool_def.description}\n"
                f"  参数:\n{param_text}"
            )

        tools_text = "\n\n".join(lines)
        return (
            f"你可以使用以下工具获取实时信息。如果需要使用工具，请在 JSON 响应中增加 "
            f"\"tool_request\" 字段：\n\n"
            f"{tools_text}\n\n"
            f"tool_request 格式: {{\"name\": \"工具名\", \"arguments\": {{参数}}}}\n"
            f"示例: \"tool_request\": {{\"name\": \"query_weather\", \"arguments\": {{\"city\": \"北京\"}}}}\n\n"
            f"使用工具时，message 中简短告诉主人你在查询（如\"我去看看天气~\"），"
            f"系统会执行工具并把结果发给你，你再基于结果给主人完整回复。\n"
            f"如果不需要使用工具，不要包含 tool_request 字段。"
        )

    @classmethod
    def has_tools(cls) -> bool:
        return len(cls._tools) > 0
