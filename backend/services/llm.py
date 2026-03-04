"""
LLM client with cascading fallback: Local LM Studio → Chutes API.
"""

import asyncio
import httpx
from typing import List, Dict, Literal, Optional
from openai import AsyncOpenAI
from backend.config import settings


class LLMUnavailableError(Exception):
    """Raised when all LLM providers fail."""
    pass


async def check_local_llm_health() -> bool:
    """
    Check if local LM Studio server is reachable and has a model loaded.

    Returns:
        True if local LLM is available, False otherwise
    """
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{settings.local_llm_base_url}/models")

            if response.status_code == 200:
                data = response.json()
                # Check if at least one model is available
                return len(data.get("data", [])) > 0

        return False

    except Exception:
        return False


async def call_local_llm(
    messages: List[Dict],
    timeout: int = 45
) -> Optional[str]:
    """
    Call local LM Studio LLM.

    Args:
        messages: Chat messages for the LLM
        timeout: Request timeout in seconds

    Returns:
        LLM response content, or None if failed
    """
    try:
        client = AsyncOpenAI(
            base_url=settings.local_llm_base_url,
            api_key="dummy-key"  # LM Studio doesn't require a key
        )

        response = await asyncio.wait_for(
            client.chat.completions.create(
                model=settings.local_llm_model,
                messages=messages,
                temperature=0.7,
                max_tokens=4096
            ),
            timeout=timeout
        )

        return response.choices[0].message.content

    except asyncio.TimeoutError:
        print(f"Local LLM timed out after {timeout}s")
        return None
    except Exception as e:
        print(f"Local LLM error: {e}")
        return None


async def call_chutes_llm(
    messages: List[Dict],
    timeout: int = 60
) -> Optional[str]:
    """
    Call Chutes API fallback LLM.

    Args:
        messages: Chat messages for the LLM
        timeout: Request timeout in seconds

    Returns:
        LLM response content, or None if failed
    """
    if not settings.chutes_api_key:
        print("Chutes API key not configured")
        return None

    try:
        client = AsyncOpenAI(
            base_url=settings.chutes_base_url,
            api_key=settings.chutes_api_key
        )

        response = await asyncio.wait_for(
            client.chat.completions.create(
                model=settings.chutes_model,
                messages=messages,
                temperature=0.7,
                max_tokens=4096
            ),
            timeout=timeout
        )

        return response.choices[0].message.content

    except asyncio.TimeoutError:
        print(f"Chutes LLM timed out after {timeout}s")
        return None
    except Exception as e:
        print(f"Chutes LLM error: {e}")
        return None


async def call_llm(
    messages: List[Dict],
    task_complexity: Literal["simple", "complex"] = "simple",
    timeout: int = 45
) -> str:
    """
    Route LLM call based on task complexity and availability.

    Args:
        messages: Chat messages for the LLM
        task_complexity: "simple" → try local first, "complex" → go directly to Chutes
        timeout: Request timeout in seconds

    Returns:
        LLM response content

    Raises:
        LLMUnavailableError: If all LLM providers fail
    """
    # For complex tasks, go directly to Chutes
    if task_complexity == "complex":
        print("Using Chutes API for complex task")
        result = await call_chutes_llm(messages, timeout)
        if result:
            return result
        raise LLMUnavailableError("Chutes API failed for complex task")

    # For simple tasks, try local first
    print(f"Attempting local LLM for simple task (timeout: {timeout}s)")

    # Check health first for simple tasks
    is_healthy = await check_local_llm_health()
    if is_healthy:
        result = await call_local_llm(messages, timeout)
        if result:
            print("[OK] Local LLM succeeded")
            return result
        print("[WARN] Local LLM failed, falling back to Chutes")
    else:
        print("Local LLM not healthy, using Chutes")

    # Fallback to Chutes
    result = await call_chutes_llm(messages, timeout)
    if result:
        print("[OK] Chutes API succeeded (fallback)")
        return result

    raise LLMUnavailableError("All LLM providers failed")


async def call_llm_with_json(
    messages: List[Dict],
    task_complexity: Literal["simple", "complex"] = "simple",
    timeout: int = 45,
    max_retries: int = 1
) -> Dict:
    """
    Call LLM and parse JSON response with retry logic.

    Args:
        messages: Chat messages (should ask for JSON output)
        task_complexity: "simple" or "complex"
        timeout: Request timeout in seconds
        max_retries: Number of retries for JSON parsing failures

    Returns:
        Parsed JSON as dict

    Raises:
        LLMUnavailableError: If all attempts fail
    """
    import json

    # Ensure system prompt asks for JSON only
    system_msg = next((m for m in messages if m.get("role") == "system"), None)
    if system_msg:
        system_msg["content"] += "\n\nReturn valid JSON only, no markdown, no explanation."

    for attempt in range(max_retries + 1):
        try:
            response = await call_llm(messages, task_complexity, timeout)

            # Try to parse JSON
            # Handle both plain JSON and markdown code blocks
            response = response.strip()
            if response.startswith("```json"):
                response = response[7:]
            if response.startswith("```"):
                response = response[3:]
            if response.endswith("```"):
                response = response[:-3]
            response = response.strip()

            return json.loads(response)

        except json.JSONDecodeError as e:
            if attempt < max_retries:
                print(f"JSON parsing failed, retrying... (attempt {attempt + 1}/{max_retries})")
                # Make prompt stricter
                messages = messages.copy()
                messages.append({
                    "role": "user",
                    "content": "Your response was not valid JSON. Please return ONLY a valid JSON object, with no explanation or markdown formatting."
                })
            else:
                raise LLMUnavailableError(f"Failed to parse JSON after {max_retries} retries: {e}")

    raise LLMUnavailableError("Unexpected error in JSON parsing")
