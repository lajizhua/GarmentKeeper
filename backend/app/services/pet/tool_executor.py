"""
Tool Executor — Dispatches tool calls from LLM responses to registered handlers.
"""
import json
import logging
from typing import Any, Dict, Union

from app.services.pet.tool_registry import ToolRegistry

logger = logging.getLogger(__name__)

MAX_RESULT_LENGTH = 4096


class ToolExecutor:

    @classmethod
    def execute(cls, tool_name: str, arguments: Union[str, dict]) -> dict:
        """Execute a registered tool. Returns error dict on failure so the LLM can handle gracefully."""
        tool_def = ToolRegistry.get_tool(tool_name)
        if not tool_def:
            logger.warning(f"Tool not found: {tool_name}")
            return {"error": f"工具 '{tool_name}' 不存在"}

        parsed_args = cls._parse_arguments(arguments)
        if parsed_args is None:
            return {"error": f"工具参数解析失败: {arguments}"}

        try:
            logger.info(f"Executing tool: {tool_name}({parsed_args})")
            result = tool_def.handler(**parsed_args)

            if not isinstance(result, dict):
                result = {"result": str(result)}

            result_json = json.dumps(result, ensure_ascii=False)
            if len(result_json) > MAX_RESULT_LENGTH:
                logger.warning(
                    f"Tool {tool_name} result truncated: "
                    f"{len(result_json)} > {MAX_RESULT_LENGTH}"
                )
                result = {"result": result_json[:MAX_RESULT_LENGTH], "truncated": True}

            return result

        except TypeError as e:
            logger.error(f"Tool {tool_name} argument mismatch: {e}")
            return {"error": f"工具参数不匹配: {e}"}
        except Exception as e:
            logger.error(f"Tool {tool_name} execution failed: {e}", exc_info=True)
            return {"error": f"工具执行失败: {e}"}

    @classmethod
    def _parse_arguments(cls, arguments: Union[str, dict]) -> dict | None:
        if isinstance(arguments, dict):
            return arguments
        if isinstance(arguments, str):
            try:
                parsed = json.loads(arguments)
                if isinstance(parsed, dict):
                    return parsed
            except (json.JSONDecodeError, TypeError):
                pass
        return None
