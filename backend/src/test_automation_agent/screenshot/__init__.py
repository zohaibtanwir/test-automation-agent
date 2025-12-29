"""Screenshot analysis module using vision models."""

from test_automation_agent.screenshot.analyzer import (
    AnalysisError,
    InvalidImageError,
    ScreenshotAnalyzer,
    ScreenshotAnalyzerError,
)
from test_automation_agent.screenshot.models import (
    BoundingBox,
    ElementType,
    ScreenshotAnalysisResult,
    SelectorType,
    SuggestedSelector,
    TestStepMapping,
    UIElement,
)

__all__ = [
    # Analyzer
    "ScreenshotAnalyzer",
    "ScreenshotAnalyzerError",
    "InvalidImageError",
    "AnalysisError",
    # Models
    "ElementType",
    "SelectorType",
    "BoundingBox",
    "SuggestedSelector",
    "UIElement",
    "TestStepMapping",
    "ScreenshotAnalysisResult",
]
