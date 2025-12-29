"""Prompt templates for LLM interactions."""

from test_automation_agent.prompts.screenshot_analysis import (
    SCREENSHOT_ANALYSIS_PROMPT,
    SCREENSHOT_ANALYSIS_SYSTEM,
    SCREENSHOT_WITH_STEPS_PROMPT,
    get_analysis_prompt,
)

__all__ = [
    "SCREENSHOT_ANALYSIS_SYSTEM",
    "SCREENSHOT_ANALYSIS_PROMPT",
    "SCREENSHOT_WITH_STEPS_PROMPT",
    "get_analysis_prompt",
]
