"""Tests for screenshot analyzer."""

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from test_automation_agent.llm.base import ImageInput, LLMResponse
from test_automation_agent.screenshot.analyzer import (
    AnalysisError,
    InvalidImageError,
    ScreenshotAnalyzer,
)
from test_automation_agent.screenshot.models import (
    ElementType,
    ScreenshotAnalysisResult,
    SelectorType,
    SuggestedSelector,
    TestStepMapping,
    UIElement,
)


class TestScreenshotModels:
    """Tests for screenshot analysis models."""

    def test_element_type_enum(self):
        """Test ElementType enum values."""
        assert ElementType.BUTTON.value == "button"
        assert ElementType.INPUT.value == "input"
        assert ElementType.LINK.value == "link"
        assert ElementType.CHECKBOX.value == "checkbox"

    def test_selector_type_enum(self):
        """Test SelectorType enum values."""
        assert SelectorType.DATA_TESTID.value == "data-testid"
        assert SelectorType.ROLE.value == "role"
        assert SelectorType.TEXT.value == "text"
        assert SelectorType.LABEL.value == "label"

    def test_suggested_selector_to_dict(self):
        """Test SuggestedSelector serialization."""
        selector = SuggestedSelector(
            selector_type=SelectorType.DATA_TESTID,
            value="submit-btn",
            confidence=0.95,
            playwright_code="page.getByTestId('submit-btn')",
        )

        result = selector.to_dict()

        assert result["selector_type"] == "data-testid"
        assert result["value"] == "submit-btn"
        assert result["confidence"] == 0.95
        assert result["playwright_code"] == "page.getByTestId('submit-btn')"

    def test_suggested_selector_from_dict(self):
        """Test SuggestedSelector deserialization."""
        data = {
            "selector_type": "role",
            "value": "button",
            "confidence": 0.9,
            "playwright_code": "page.getByRole('button')",
        }

        selector = SuggestedSelector.from_dict(data)

        assert selector.selector_type == SelectorType.ROLE
        assert selector.value == "button"
        assert selector.confidence == 0.9

    def test_ui_element_to_dict(self):
        """Test UIElement serialization."""
        element = UIElement(
            element_type=ElementType.BUTTON,
            text="Submit",
            aria_label="Submit form",
            suggested_selectors=[
                SuggestedSelector(
                    selector_type=SelectorType.TEXT,
                    value="Submit",
                    confidence=0.85,
                    playwright_code="page.getByText('Submit')",
                )
            ],
            description="Submit button for the form",
            is_interactive=True,
            state="enabled",
        )

        result = element.to_dict()

        assert result["element_type"] == "button"
        assert result["text"] == "Submit"
        assert result["aria_label"] == "Submit form"
        assert len(result["suggested_selectors"]) == 1
        assert result["is_interactive"] is True

    def test_ui_element_from_dict(self):
        """Test UIElement deserialization."""
        data = {
            "element_type": "input",
            "text": None,
            "placeholder": "Enter email",
            "aria_label": "Email input",
            "suggested_selectors": [
                {
                    "selector_type": "placeholder",
                    "value": "Enter email",
                    "confidence": 0.9,
                    "playwright_code": "page.getByPlaceholder('Enter email')",
                }
            ],
            "description": "Email input field",
            "is_interactive": True,
            "is_visible": True,
            "state": "enabled",
        }

        element = UIElement.from_dict(data)

        assert element.element_type == ElementType.INPUT
        assert element.placeholder == "Enter email"
        assert len(element.suggested_selectors) == 1

    def test_ui_element_best_selector(self):
        """Test getting best selector from UIElement."""
        element = UIElement(
            element_type=ElementType.BUTTON,
            suggested_selectors=[
                SuggestedSelector(
                    selector_type=SelectorType.CSS,
                    value=".btn-submit",
                    confidence=0.5,
                ),
                SuggestedSelector(
                    selector_type=SelectorType.DATA_TESTID,
                    value="submit",
                    confidence=0.95,
                ),
                SuggestedSelector(
                    selector_type=SelectorType.ROLE,
                    value="button",
                    confidence=0.8,
                ),
            ],
        )

        best = element.best_selector

        assert best is not None
        assert best.selector_type == SelectorType.DATA_TESTID
        assert best.confidence == 0.95

    def test_ui_element_best_selector_empty(self):
        """Test best selector when no selectors available."""
        element = UIElement(element_type=ElementType.BUTTON)
        assert element.best_selector is None

    def test_test_step_mapping_to_dict(self):
        """Test TestStepMapping serialization."""
        mapping = TestStepMapping(
            step_text="Click the login button",
            step_number=1,
            matched_elements=[
                UIElement(
                    element_type=ElementType.BUTTON,
                    text="Login",
                )
            ],
            suggested_action="click",
            playwright_code="await page.getByRole('button', { name: 'Login' }).click();",
            confidence=0.9,
        )

        result = mapping.to_dict()

        assert result["step_text"] == "Click the login button"
        assert result["step_number"] == 1
        assert len(result["matched_elements"]) == 1
        assert result["suggested_action"] == "click"

    def test_screenshot_analysis_result_to_dict(self):
        """Test ScreenshotAnalysisResult serialization."""
        result = ScreenshotAnalysisResult(
            filename="login.png",
            width=1920,
            height=1080,
            elements=[
                UIElement(element_type=ElementType.BUTTON, text="Submit")
            ],
            page_title="Login Page",
            page_description="User login form",
            detected_page_type="login",
            tokens_used=500,
        )

        data = result.to_dict()

        assert data["filename"] == "login.png"
        assert data["width"] == 1920
        assert data["height"] == 1080
        assert len(data["elements"]) == 1
        assert data["page_title"] == "Login Page"
        assert data["tokens_used"] == 500

    def test_screenshot_analysis_result_get_interactive_elements(self):
        """Test filtering interactive elements."""
        result = ScreenshotAnalysisResult(
            filename="test.png",
            width=800,
            height=600,
            elements=[
                UIElement(element_type=ElementType.BUTTON, is_interactive=True),
                UIElement(element_type=ElementType.LABEL, is_interactive=False),
                UIElement(element_type=ElementType.INPUT, is_interactive=True),
            ],
        )

        interactive = result.get_interactive_elements()

        assert len(interactive) == 2
        assert all(e.is_interactive for e in interactive)

    def test_screenshot_analysis_result_get_elements_by_type(self):
        """Test filtering elements by type."""
        result = ScreenshotAnalysisResult(
            filename="test.png",
            width=800,
            height=600,
            elements=[
                UIElement(element_type=ElementType.BUTTON),
                UIElement(element_type=ElementType.BUTTON),
                UIElement(element_type=ElementType.INPUT),
            ],
        )

        buttons = result.get_elements_by_type(ElementType.BUTTON)

        assert len(buttons) == 2


class TestImageInput:
    """Tests for ImageInput class."""

    def test_to_base64(self):
        """Test converting to base64."""
        data = b"test image data"
        image = ImageInput(data=data, media_type="image/png")

        b64 = image.to_base64()

        assert b64 == "dGVzdCBpbWFnZSBkYXRh"

    def test_from_base64(self):
        """Test creating from base64."""
        b64 = "dGVzdCBpbWFnZSBkYXRh"

        image = ImageInput.from_base64(b64, "image/jpeg")

        assert image.data == b"test image data"
        assert image.media_type == "image/jpeg"


class TestScreenshotAnalyzer:
    """Tests for ScreenshotAnalyzer."""

    @pytest.fixture
    def mock_llm_client(self):
        """Create mock LLM client."""
        client = AsyncMock()
        client.complete_json_with_images = AsyncMock()
        client.close = AsyncMock()
        return client

    @pytest.fixture
    def analyzer(self, mock_llm_client):
        """Create analyzer with mock client."""
        return ScreenshotAnalyzer(mock_llm_client)

    # Create a minimal valid PNG (1x1 transparent pixel)
    VALID_PNG = (
        b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01'
        b'\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01'
        b'\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82'
    )

    def test_validate_image_empty(self, analyzer):
        """Test validation with empty image data."""
        with pytest.raises(InvalidImageError, match="Empty image data"):
            analyzer._validate_image(b"", "test.png")

    def test_validate_image_too_large(self, analyzer):
        """Test validation with oversized image."""
        large_data = b"x" * (21 * 1024 * 1024)  # 21MB

        with pytest.raises(InvalidImageError, match="Image too large"):
            analyzer._validate_image(large_data, "test.png")

    def test_validate_image_unsupported_format(self, analyzer):
        """Test validation with unsupported format."""
        # Random bytes that don't match any image format
        data = b"not an image"

        with pytest.raises(InvalidImageError, match="Cannot determine image format"):
            analyzer._validate_image(data, "test.txt")

    def test_validate_image_valid_png(self, analyzer):
        """Test validation with valid PNG."""
        media_type = analyzer._validate_image(self.VALID_PNG, "test.png")
        assert media_type == "image/png"

    def test_validate_image_infer_from_filename(self, analyzer):
        """Test inferring format from filename when detection fails."""
        # Use bytes that don't have a recognizable header but valid extension
        data = b"\x00" * 100

        # Should fall back to extension
        media_type = analyzer._validate_image(data, "test.jpeg")
        assert media_type == "image/jpeg"

    async def test_analyze_success(self, analyzer, mock_llm_client):
        """Test successful screenshot analysis."""
        mock_llm_client.complete_json_with_images.return_value = (
            {
                "page_title": "Login Page",
                "page_description": "User authentication form",
                "detected_page_type": "login",
                "elements": [
                    {
                        "element_type": "input",
                        "text": None,
                        "placeholder": "Enter username",
                        "aria_label": "Username",
                        "description": "Username input field",
                        "is_interactive": True,
                        "state": "enabled",
                        "suggested_selectors": [
                            {
                                "selector_type": "placeholder",
                                "value": "Enter username",
                                "confidence": 0.9,
                                "playwright_code": "page.getByPlaceholder('Enter username')",
                            }
                        ],
                    },
                    {
                        "element_type": "button",
                        "text": "Login",
                        "aria_label": "Login button",
                        "description": "Submit login form",
                        "is_interactive": True,
                        "state": "enabled",
                        "suggested_selectors": [
                            {
                                "selector_type": "role",
                                "value": "button",
                                "confidence": 0.85,
                                "playwright_code": "page.getByRole('button', { name: 'Login' })",
                            }
                        ],
                    },
                ],
                "analysis_notes": "Standard login form with username/password fields",
            },
            500,  # tokens used
        )

        result = await analyzer.analyze(self.VALID_PNG, "login.png")

        assert result.filename == "login.png"
        assert result.page_title == "Login Page"
        assert result.detected_page_type == "login"
        assert len(result.elements) == 2
        assert result.tokens_used == 500

    async def test_analyze_with_test_steps(self, analyzer, mock_llm_client):
        """Test analysis with test step mapping."""
        mock_llm_client.complete_json_with_images.return_value = (
            {
                "page_title": "Login Page",
                "page_description": "Authentication form",
                "detected_page_type": "login",
                "elements": [
                    {
                        "element_type": "input",
                        "placeholder": "Username",
                        "is_interactive": True,
                        "suggested_selectors": [],
                    }
                ],
                "step_mappings": [
                    {
                        "step_text": "Enter username",
                        "step_number": 1,
                        "matched_elements": [
                            {
                                "element_type": "input",
                                "placeholder": "Username",
                                "is_interactive": True,
                                "suggested_selectors": [],
                            }
                        ],
                        "suggested_action": "fill",
                        "playwright_code": "await page.getByPlaceholder('Username').fill('testuser');",
                        "confidence": 0.9,
                    }
                ],
                "analysis_notes": "",
            },
            600,
        )

        result = await analyzer.analyze(
            self.VALID_PNG,
            "login.png",
            test_steps=["Enter username", "Click login button"],
        )

        assert len(result.step_mappings) == 1
        assert result.step_mappings[0].step_text == "Enter username"
        assert result.step_mappings[0].suggested_action == "fill"

    async def test_analyze_invalid_image(self, analyzer):
        """Test analysis with invalid image."""
        with pytest.raises(InvalidImageError):
            await analyzer.analyze(b"", "empty.png")

    async def test_analyze_llm_error(self, analyzer, mock_llm_client):
        """Test handling LLM errors."""
        mock_llm_client.complete_json_with_images.side_effect = Exception("API error")

        with pytest.raises(AnalysisError, match="Failed to analyze screenshot"):
            await analyzer.analyze(self.VALID_PNG, "test.png")

    async def test_analyze_multiple(self, analyzer, mock_llm_client):
        """Test analyzing multiple screenshots."""
        mock_llm_client.complete_json_with_images.return_value = (
            {
                "page_title": "Test Page",
                "page_description": "",
                "detected_page_type": "other",
                "elements": [],
                "analysis_notes": "",
            },
            100,
        )

        screenshots = [
            (self.VALID_PNG, "page1.png"),
            (self.VALID_PNG, "page2.png"),
        ]

        results = await analyzer.analyze_multiple(screenshots)

        assert len(results) == 2
        assert all(r.filename.startswith("page") for r in results)

    async def test_analyze_multiple_partial_failure(self, analyzer, mock_llm_client):
        """Test that multiple analysis continues on partial failure."""
        call_count = 0

        async def mock_analyze(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise Exception("First image failed")
            return (
                {
                    "page_title": "Success",
                    "page_description": "",
                    "detected_page_type": "other",
                    "elements": [],
                    "analysis_notes": "",
                },
                100,
            )

        mock_llm_client.complete_json_with_images.side_effect = mock_analyze

        screenshots = [
            (self.VALID_PNG, "fail.png"),
            (self.VALID_PNG, "success.png"),
        ]

        results = await analyzer.analyze_multiple(screenshots)

        assert len(results) == 2
        assert "failed" in results[0].analysis_notes.lower()
        assert results[1].page_title == "Success"

    def test_parse_element_unknown_type(self, analyzer):
        """Test parsing element with unknown type."""
        data = {
            "element_type": "unknown_widget",
            "text": "Test",
            "suggested_selectors": [],
        }

        element = analyzer._parse_element(data)

        assert element.element_type == ElementType.OTHER

    def test_parse_element_selector_type_mapping(self, analyzer):
        """Test selector type normalization."""
        data = {
            "element_type": "button",
            "suggested_selectors": [
                {"selector_type": "testid", "value": "btn", "confidence": 0.9},
                {"selector_type": "data_testid", "value": "btn2", "confidence": 0.8},
            ],
        }

        element = analyzer._parse_element(data)

        # Both should be normalized to data-testid
        assert all(
            s.selector_type == SelectorType.DATA_TESTID
            for s in element.suggested_selectors
        )


class TestLLMResponse:
    """Tests for LLMResponse class."""

    def test_tokens_used(self):
        """Test tokens_used property."""
        response = LLMResponse(
            content="test",
            model="claude-3",
            input_tokens=100,
            output_tokens=50,
            total_tokens=150,
        )

        assert response.tokens_used == 150

    def test_tokens_used_calculated(self):
        """Test tokens_used when total not provided."""
        response = LLMResponse(
            content="test",
            model="claude-3",
            input_tokens=100,
            output_tokens=50,
            total_tokens=0,
        )

        assert response.tokens_used == 150
