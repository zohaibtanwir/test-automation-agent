"""Anthropic/Claude LLM client with Vision support."""

import json
import re
from typing import Any

import anthropic
import structlog

from test_automation_agent.llm.base import BaseLLMClient, ImageInput, LLMResponse

logger = structlog.get_logger(__name__)


class AnthropicClient(BaseLLMClient):
    """Anthropic Claude client with Vision support."""

    def __init__(
        self,
        api_key: str,
        model: str = "claude-sonnet-4-20250514",
    ) -> None:
        """Initialize Anthropic client.

        Args:
            api_key: Anthropic API key
            model: Model to use (default: claude-sonnet-4-20250514)
        """
        self._client = anthropic.AsyncAnthropic(api_key=api_key)
        self._model = model
        self._log = logger.bind(component="anthropic_client", model=model)

    async def complete(
        self,
        prompt: str,
        system: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.0,
        **kwargs: Any,
    ) -> LLMResponse:
        """Generate a text completion."""
        self._log.debug("completing", prompt_length=len(prompt))

        messages = [{"role": "user", "content": prompt}]

        response = await self._client.messages.create(
            model=self._model,
            max_tokens=max_tokens,
            temperature=temperature,
            system=system or "",
            messages=messages,
            **kwargs,
        )

        content = ""
        for block in response.content:
            if block.type == "text":
                content += block.text

        result = LLMResponse(
            content=content,
            model=response.model,
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
            total_tokens=response.usage.input_tokens + response.usage.output_tokens,
            finish_reason=response.stop_reason or "",
        )

        self._log.info(
            "completion_done",
            tokens_used=result.total_tokens,
            finish_reason=result.finish_reason,
        )

        return result

    async def complete_with_images(
        self,
        prompt: str,
        images: list[ImageInput],
        system: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.0,
        **kwargs: Any,
    ) -> LLMResponse:
        """Generate a completion with image inputs (vision)."""
        self._log.debug(
            "completing_with_images",
            prompt_length=len(prompt),
            image_count=len(images),
        )

        # Build content with images
        content: list[dict[str, Any]] = []

        for image in images:
            content.append({
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": image.media_type,
                    "data": image.to_base64(),
                },
            })

        content.append({"type": "text", "text": prompt})

        messages = [{"role": "user", "content": content}]

        response = await self._client.messages.create(
            model=self._model,
            max_tokens=max_tokens,
            temperature=temperature,
            system=system or "",
            messages=messages,
            **kwargs,
        )

        response_content = ""
        for block in response.content:
            if block.type == "text":
                response_content += block.text

        result = LLMResponse(
            content=response_content,
            model=response.model,
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
            total_tokens=response.usage.input_tokens + response.usage.output_tokens,
            finish_reason=response.stop_reason or "",
        )

        self._log.info(
            "vision_completion_done",
            tokens_used=result.total_tokens,
            finish_reason=result.finish_reason,
        )

        return result

    async def complete_json(
        self,
        prompt: str,
        system: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.0,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Generate a JSON completion."""
        # Add JSON instruction to system prompt
        json_system = (system or "") + (
            "\n\nYou must respond with valid JSON only. "
            "Do not include any text before or after the JSON object."
        )

        response = await self.complete(
            prompt=prompt,
            system=json_system,
            max_tokens=max_tokens,
            temperature=temperature,
            **kwargs,
        )

        # Extract JSON from response
        content = response.content.strip()

        # Try to find JSON in the response if it's wrapped in markdown
        json_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", content)
        if json_match:
            content = json_match.group(1)

        return json.loads(content)

    async def complete_json_with_images(
        self,
        prompt: str,
        images: list[ImageInput],
        system: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.0,
        **kwargs: Any,
    ) -> tuple[dict[str, Any], int]:
        """Generate a JSON completion with image inputs.

        Returns:
            Tuple of (parsed JSON, tokens used)
        """
        # Add JSON instruction to system prompt
        json_system = (system or "") + (
            "\n\nYou must respond with valid JSON only. "
            "Do not include any text before or after the JSON object."
        )

        response = await self.complete_with_images(
            prompt=prompt,
            images=images,
            system=json_system,
            max_tokens=max_tokens,
            temperature=temperature,
            **kwargs,
        )

        # Extract JSON from response
        content = response.content.strip()

        # Try to find JSON in the response if it's wrapped in markdown
        json_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", content)
        if json_match:
            content = json_match.group(1)

        return json.loads(content), response.tokens_used

    async def close(self) -> None:
        """Close the client."""
        await self._client.close()
