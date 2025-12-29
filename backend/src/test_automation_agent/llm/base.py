"""Base LLM client interface."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass
class LLMResponse:
    """Response from an LLM call."""

    content: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    finish_reason: str = ""

    @property
    def tokens_used(self) -> int:
        """Get total tokens used."""
        return self.total_tokens or (self.input_tokens + self.output_tokens)


@dataclass
class ImageInput:
    """Image input for vision models."""

    data: bytes
    media_type: str = "image/png"  # image/png, image/jpeg, image/gif, image/webp

    @classmethod
    def from_base64(cls, base64_data: str, media_type: str = "image/png") -> "ImageInput":
        """Create from base64 encoded string."""
        import base64

        return cls(data=base64.b64decode(base64_data), media_type=media_type)

    def to_base64(self) -> str:
        """Convert to base64 encoded string."""
        import base64

        return base64.b64encode(self.data).decode("utf-8")


class BaseLLMClient(ABC):
    """Abstract base class for LLM clients."""

    @abstractmethod
    async def complete(
        self,
        prompt: str,
        system: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.0,
        **kwargs: Any,
    ) -> LLMResponse:
        """Generate a text completion.

        Args:
            prompt: The user prompt
            system: Optional system prompt
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            **kwargs: Additional provider-specific arguments

        Returns:
            LLM response with generated content
        """
        pass

    @abstractmethod
    async def complete_with_images(
        self,
        prompt: str,
        images: list[ImageInput],
        system: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.0,
        **kwargs: Any,
    ) -> LLMResponse:
        """Generate a completion with image inputs (vision).

        Args:
            prompt: The user prompt
            images: List of images to analyze
            system: Optional system prompt
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            **kwargs: Additional provider-specific arguments

        Returns:
            LLM response with generated content
        """
        pass

    @abstractmethod
    async def complete_json(
        self,
        prompt: str,
        system: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.0,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Generate a JSON completion.

        Args:
            prompt: The user prompt
            system: Optional system prompt
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            **kwargs: Additional provider-specific arguments

        Returns:
            Parsed JSON response
        """
        pass

    @abstractmethod
    async def close(self) -> None:
        """Close the client and release resources."""
        pass
