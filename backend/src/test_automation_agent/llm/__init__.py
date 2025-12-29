"""LLM client abstractions."""

from test_automation_agent.llm.anthropic_client import AnthropicClient
from test_automation_agent.llm.base import BaseLLMClient, ImageInput, LLMResponse

__all__ = [
    "BaseLLMClient",
    "LLMResponse",
    "ImageInput",
    "AnthropicClient",
]
