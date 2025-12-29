"""Data models for screenshot analysis."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class ElementType(str, Enum):
    """Types of UI elements that can be identified."""

    BUTTON = "button"
    INPUT = "input"
    LINK = "link"
    CHECKBOX = "checkbox"
    RADIO = "radio"
    SELECT = "select"
    TEXTAREA = "textarea"
    LABEL = "label"
    HEADING = "heading"
    IMAGE = "image"
    ICON = "icon"
    MENU = "menu"
    MODAL = "modal"
    TABLE = "table"
    LIST = "list"
    CARD = "card"
    TAB = "tab"
    NAVIGATION = "navigation"
    FORM = "form"
    CONTAINER = "container"
    OTHER = "other"


class SelectorType(str, Enum):
    """Types of selectors that can be suggested."""

    DATA_TESTID = "data-testid"
    ROLE = "role"
    TEXT = "text"
    LABEL = "label"
    PLACEHOLDER = "placeholder"
    CSS = "css"
    XPATH = "xpath"


@dataclass
class BoundingBox:
    """Bounding box coordinates for a UI element."""

    x: int
    y: int
    width: int
    height: int

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "x": self.x,
            "y": self.y,
            "width": self.width,
            "height": self.height,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "BoundingBox":
        """Create from dictionary."""
        return cls(
            x=data["x"],
            y=data["y"],
            width=data["width"],
            height=data["height"],
        )


@dataclass
class SuggestedSelector:
    """A suggested selector for a UI element."""

    selector_type: SelectorType
    value: str
    confidence: float = 1.0  # 0.0 to 1.0
    playwright_code: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "selector_type": self.selector_type.value,
            "value": self.value,
            "confidence": self.confidence,
            "playwright_code": self.playwright_code,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SuggestedSelector":
        """Create from dictionary."""
        return cls(
            selector_type=SelectorType(data["selector_type"]),
            value=data["value"],
            confidence=data.get("confidence", 1.0),
            playwright_code=data.get("playwright_code", ""),
        )


@dataclass
class UIElement:
    """A UI element identified in a screenshot."""

    element_type: ElementType
    text: str | None = None
    placeholder: str | None = None
    aria_label: str | None = None
    suggested_selectors: list[SuggestedSelector] = field(default_factory=list)
    bounding_box: BoundingBox | None = None
    description: str = ""
    is_interactive: bool = True
    is_visible: bool = True
    state: str = ""  # e.g., "enabled", "disabled", "checked", "selected"

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "element_type": self.element_type.value,
            "text": self.text,
            "placeholder": self.placeholder,
            "aria_label": self.aria_label,
            "suggested_selectors": [s.to_dict() for s in self.suggested_selectors],
            "bounding_box": self.bounding_box.to_dict() if self.bounding_box else None,
            "description": self.description,
            "is_interactive": self.is_interactive,
            "is_visible": self.is_visible,
            "state": self.state,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "UIElement":
        """Create from dictionary."""
        bounding_box = None
        if data.get("bounding_box"):
            bounding_box = BoundingBox.from_dict(data["bounding_box"])

        return cls(
            element_type=ElementType(data["element_type"]),
            text=data.get("text"),
            placeholder=data.get("placeholder"),
            aria_label=data.get("aria_label"),
            suggested_selectors=[
                SuggestedSelector.from_dict(s) for s in data.get("suggested_selectors", [])
            ],
            bounding_box=bounding_box,
            description=data.get("description", ""),
            is_interactive=data.get("is_interactive", True),
            is_visible=data.get("is_visible", True),
            state=data.get("state", ""),
        )

    @property
    def best_selector(self) -> SuggestedSelector | None:
        """Get the best (highest confidence) selector."""
        if not self.suggested_selectors:
            return None
        return max(self.suggested_selectors, key=lambda s: s.confidence)


@dataclass
class TestStepMapping:
    """Mapping between a test case step and identified UI elements."""

    step_text: str
    step_number: int
    matched_elements: list[UIElement] = field(default_factory=list)
    suggested_action: str = ""  # e.g., "click", "fill", "check", "select"
    playwright_code: str = ""
    confidence: float = 1.0

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "step_text": self.step_text,
            "step_number": self.step_number,
            "matched_elements": [e.to_dict() for e in self.matched_elements],
            "suggested_action": self.suggested_action,
            "playwright_code": self.playwright_code,
            "confidence": self.confidence,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TestStepMapping":
        """Create from dictionary."""
        return cls(
            step_text=data["step_text"],
            step_number=data["step_number"],
            matched_elements=[
                UIElement.from_dict(e) for e in data.get("matched_elements", [])
            ],
            suggested_action=data.get("suggested_action", ""),
            playwright_code=data.get("playwright_code", ""),
            confidence=data.get("confidence", 1.0),
        )


@dataclass
class ScreenshotAnalysisResult:
    """Complete result of screenshot analysis."""

    filename: str
    width: int
    height: int
    elements: list[UIElement] = field(default_factory=list)
    page_title: str = ""
    page_description: str = ""
    detected_page_type: str = ""  # e.g., "login", "checkout", "dashboard"
    step_mappings: list[TestStepMapping] = field(default_factory=list)
    analysis_notes: str = ""
    tokens_used: int = 0

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "filename": self.filename,
            "width": self.width,
            "height": self.height,
            "elements": [e.to_dict() for e in self.elements],
            "page_title": self.page_title,
            "page_description": self.page_description,
            "detected_page_type": self.detected_page_type,
            "step_mappings": [m.to_dict() for m in self.step_mappings],
            "analysis_notes": self.analysis_notes,
            "tokens_used": self.tokens_used,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ScreenshotAnalysisResult":
        """Create from dictionary."""
        return cls(
            filename=data["filename"],
            width=data["width"],
            height=data["height"],
            elements=[UIElement.from_dict(e) for e in data.get("elements", [])],
            page_title=data.get("page_title", ""),
            page_description=data.get("page_description", ""),
            detected_page_type=data.get("detected_page_type", ""),
            step_mappings=[
                TestStepMapping.from_dict(m) for m in data.get("step_mappings", [])
            ],
            analysis_notes=data.get("analysis_notes", ""),
            tokens_used=data.get("tokens_used", 0),
        )

    def get_interactive_elements(self) -> list[UIElement]:
        """Get only interactive elements."""
        return [e for e in self.elements if e.is_interactive]

    def get_elements_by_type(self, element_type: ElementType) -> list[UIElement]:
        """Get elements of a specific type."""
        return [e for e in self.elements if e.element_type == element_type]
