"""
NPC LLM Router — Routes LLM calls to the correct provider based on persona config.
"""
import json
import logging
import os
import time

logger = logging.getLogger(__name__)

MAX_TOOL_ROUNDS = 3


class NPCLLMRouter:
    """Routes LLM chat completions to persona-specific or global model providers."""

    _clients = {}

    @classmethod
    def get_client_for_persona(cls, persona):
        """
        Get or create an OpenAI-compatible client for the given persona.

        Returns:
            tuple: (client, model_name, config_dict)
        """
        config = persona.get_llm_config()
        api_base = config['api_base']
        cache_key = api_base

        if cache_key not in cls._clients:
            from openai import OpenAI
            cls._clients[cache_key] = OpenAI(
                api_key=config['api_key'],
                base_url=api_base,
            )

        return cls._clients[cache_key], config['model'], config

    @classmethod
    def chat_completion(cls, persona, messages, tools=None, timeout=None, max_retries=2):
        """
        Send chat completion request to the persona's configured LLM.
        When tools are provided, enters a tool-calling loop (max MAX_TOOL_ROUNDS rounds).

        Args:
            persona: PetPersona instance
            messages: List of message dicts [{"role": "...", "content": "..."}]
            tools: Optional list of OpenAI tool definitions
            timeout: Request timeout in seconds
            max_retries: Number of retry attempts

        Returns:
            str: Raw LLM response text

        Raises:
            Exception: If all retries fail
        """
        client, model, config = cls.get_client_for_persona(persona)
        temperature = config.get('temperature', 0.8)
        max_tokens = config.get('max_tokens', 1024)

        if timeout is None:
            timeout = int(os.getenv('LLM_TIMEOUT', '60'))

        kwargs = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "timeout": timeout,
        }
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"

        last_error = None
        for attempt in range(max_retries + 1):
            try:
                return cls._execute_with_tool_loop(client, kwargs, messages)

            except Exception as e:
                last_error = e
                if attempt < max_retries:
                    wait = 2 ** attempt
                    logger.warning(
                        f"LLM call attempt {attempt + 1} failed for persona "
                        f"{persona.id} ({model}): {e}. Retrying in {wait}s..."
                    )
                    time.sleep(wait)
                else:
                    logger.error(
                        f"LLM call failed after {max_retries + 1} attempts for "
                        f"persona {persona.id} ({model}): {e}"
                    )

        if last_error:
            raise last_error
        raise RuntimeError("LLM call failed with no error captured")

    @classmethod
    def _execute_with_tool_loop(cls, client, kwargs, messages):
        from app.services.pet.tool_executor import ToolExecutor

        for round_idx in range(MAX_TOOL_ROUNDS + 1):
            response = client.chat.completions.create(**kwargs)
            message = response.choices[0].message

            if not getattr(message, 'tool_calls', None):
                return (message.content or "").strip()

            logger.info(
                f"Tool calling round {round_idx + 1}: "
                f"{[tc.function.name for tc in message.tool_calls]}"
            )

            messages.append({
                "role": "assistant",
                "content": message.content or "",
                "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        }
                    }
                    for tc in message.tool_calls
                ]
            })

            for tc in message.tool_calls:
                result = ToolExecutor.execute(tc.function.name, tc.function.arguments)
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": json.dumps(result, ensure_ascii=False),
                })

            kwargs["messages"] = messages

        logger.warning(f"Tool calling exceeded {MAX_TOOL_ROUNDS} rounds, forcing final response")
        kwargs.pop("tools", None)
        kwargs.pop("tool_choice", None)
        kwargs["messages"] = messages
        response = client.chat.completions.create(**kwargs)
        return (response.choices[0].message.content or "").strip()

    @classmethod
    def test_connection(cls, persona):
        """
        Test LLM connection for a persona.

        Returns:
            dict: {"success": bool, "latency_ms": int, "error": str or None, "model": str}
        """
        model_name = 'unknown'
        try:
            client, model, config = cls.get_client_for_persona(persona)
            model_name = model
            start = time.time()
            response = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": "说一个字"}],
                max_tokens=10,
                timeout=15,
            )
            latency = int((time.time() - start) * 1000)
            return {
                "success": True,
                "latency_ms": latency,
                "error": None,
                "model": model_name,
            }
        except Exception as e:
            return {
                "success": False,
                "latency_ms": 0,
                "error": str(e),
                "model": model_name,
            }
