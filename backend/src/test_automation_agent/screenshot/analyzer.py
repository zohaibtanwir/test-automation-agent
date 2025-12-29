"""Screenshot analyzer service using Claude Vision."""

from io import BytesIO
from typing import Any

import structlog

from test_automation_agent.llm.anthropic_client import AnthropicClient
from test_automation_agent.llm.base import ImageInput
from test_automation_agent.prompts.screenshot_analysis import (
    SCREENSHOT_ANALYSIS_SYSTEM,
    get_analysis_prompt,
)
from test_automation_agent.screenshot.models import (
    ElementType,
    ScreenshotAnalysisResult,
    SelectorType,
    SuggestedSelector,
    TestStepMapping,
    UIElement,
)

logger = structlog.get_logger(__name__)


class ScreenshotAnalyzerError(Exception):
    """Base exception for screenshot analyzer errors."""

    pass


class InvalidImageError(ScreenshotAnalyzerError):
    """Raised when image data is invalid."""

    pass


class AnalysisError(ScreenshotAnalyzerError):
    """Raised when analysis fails."""

    pass


class ScreenshotAnalyzer:
    """Analyzes UI screenshots using Claude Vision to extract elements and selectors."""

    SUPPORTED_FORMATS = {"png", "jpeg", "gif", "webp"}
    MAX_IMAGE_SIZE = 20 * 1024 * 1024  # 20MB

    def __init__(self, llm_client: AnthropicClient) -> None:
        """Initialize the screenshot analyzer.

        Args:
            llm_client: Anthropic client for Vision API calls
        """
        self._llm = llm_client
        self._log = logger.bind(component="screenshot_analyzer")

    # Magic bytes for image format detection
    IMAGE_SIGNATURES = {
        b"\x89PNG\r\n\x1a\n": "png",
        b"\xff\xd8\xff": "jpeg",
        b"GIF87a": "gif",
        b"GIF89a": "gif",
        b"RIFF": "webp",  # WebP starts with RIFF, need to check further
    }

    def _detect_image_format(self, data: bytes) -> str | None:
        """Detect image format from magic bytes.

        Args:
            data: Raw image bytes

        Returns:
            Format string or None if not detected
        """
        for signature, fmt in self.IMAGE_SIGNATURES.items():
            if data.startswith(signature):
                # For WebP, need additional check
                if fmt == "webp" and len(data) >= 12:
                    if data[8:12] == b"WEBP":
                        return "webp"
                    continue
                return fmt
        return None

    def _validate_image(self, image_data: bytes, filename: str) -> str:
        """Validate image data and return media type.

        Args:
            image_data: Raw image bytes
            filename: Original filename

        Returns:
            Media type string (e.g., "image/png")

        Raises:
            InvalidImageError: If image is invalid
        """
        if not image_data:
            raise InvalidImageError("Empty image data")

        if len(image_data) > self.MAX_IMAGE_SIZE:
            raise InvalidImageError(
                f"Image too large: {len(image_data)} bytes (max {self.MAX_IMAGE_SIZE})"
            )

        # Detect image format from magic bytes
        image_format = self._detect_image_format(image_data)

        if not image_format:
            # Try to infer from filename
            ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
            if ext in self.SUPPORTED_FORMATS:
                image_format = ext
            else:
                raise InvalidImageError(f"Cannot determine image format for: {filename}")

        if image_format == "jpg":
            image_format = "jpeg"

        if image_format not in self.SUPPORTED_FORMATS:
            raise InvalidImageError(
                f"Unsupported image format: {image_format}. "
                f"Supported: {', '.join(self.SUPPORTED_FORMATS)}"
            )

        return f"image/{image_format}"

    def _get_image_dimensions(self, image_data: bytes) -> tuple[int, int]:
        """Get image dimensions without loading full image.

        Args:
            image_data: Raw image bytes

        Returns:
            Tuple of (width, height)
        """
        # Try using PIL if available, otherwise return defaults
        try:
            from PIL import Image

            img = Image.open(BytesIO(image_data))
            return img.size
        except ImportError:
            self._log.debug("PIL not available, using default dimensions")
            return (0, 0)
        except Exception as e:
            self._log.warning("Could not read image dimensions", error=str(e))
            return (0, 0)

    def _parse_element(self, data: dict[str, Any]) -> UIElement:
        """Parse element data from LLM response.

        Args:
            data: Raw element data from LLM

        Returns:
            Parsed UIElement
        """
        # Parse element type
        element_type_str = data.get("element_type", "other").lower()
        try:
            element_type = ElementType(element_type_str)
        except ValueError:
            element_type = ElementType.OTHER

        # Parse selectors
        selectors = []
        for sel_data in data.get("suggested_selectors", []):
            try:
                selector_type_str = sel_data.get("selector_type", "css").lower()
                selector_type_str = selector_type_str.replace("-", "_").replace("testid", "testid")

                # Map common variations
                type_map = {
                    "data_testid": "data-testid",
                    "testid": "data-testid",
                    "data-testid": "data-testid",
                }
                selector_type_str = type_map.get(selector_type_str, selector_type_str)

                selector_type = SelectorType(selector_type_str)

                selectors.append(
                    SuggestedSelector(
                        selector_type=selector_type,
                        value=sel_data.get("value", ""),
                        confidence=float(sel_data.get("confidence", 0.8)),
                        playwright_code=sel_data.get("playwright_code", ""),
                    )
                )
            except (ValueError, KeyError) as e:
                self._log.debug("Could not parse selector", error=str(e), data=sel_data)

        return UIElement(
            element_type=element_type,
            text=data.get("text"),
            placeholder=data.get("placeholder"),
            aria_label=data.get("aria_label"),
            suggested_selectors=selectors,
            description=data.get("description", ""),
            is_interactive=data.get("is_interactive", True),
            is_visible=data.get("is_visible", True),
            state=data.get("state", "enabled"),
        )

    def _parse_step_mapping(self, data: dict[str, Any]) -> TestStepMapping:
        """Parse step mapping data from LLM response.

        Args:
            data: Raw step mapping data from LLM

        Returns:
            Parsed TestStepMapping
        """
        matched_elements = [
            self._parse_element(e) for e in data.get("matched_elements", [])
        ]

        return TestStepMapping(
            step_text=data.get("step_text", ""),
            step_number=int(data.get("step_number", 0)),
            matched_elements=matched_elements,
            suggested_action=data.get("suggested_action", ""),
            playwright_code=data.get("playwright_code", ""),
            confidence=float(data.get("confidence", 0.8)),
        )

    async def analyze(
        self,
        image_data: bytes,
        filename: str,
        test_steps: list[str] | None = None,
    ) -> ScreenshotAnalysisResult:
        """Analyze a screenshot and extract UI elements.

        Args:
            image_data: Raw image bytes
            filename: Original filename
            test_steps: Optional list of test step descriptions to map

        Returns:
            Analysis result with identified elements

        Raises:
            InvalidImageError: If image is invalid
            AnalysisError: If analysis fails
        """
        self._log.info("analyzing_screenshot", filename=filename, has_steps=bool(test_steps))

        # Validate image
        media_type = self._validate_image(image_data, filename)
        width, height = self._get_image_dimensions(image_data)

        # Create image input
        image_input = ImageInput(data=image_data, media_type=media_type)

        # Get appropriate prompt
        prompt = get_analysis_prompt(test_steps)

        try:
            # Call Vision API
            result, tokens_used = await self._llm.complete_json_with_images(
                prompt=prompt,
                images=[image_input],
                system=SCREENSHOT_ANALYSIS_SYSTEM,
                max_tokens=8192,
                temperature=0.0,
            )

            # Parse elements
            elements = [self._parse_element(e) for e in result.get("elements", [])]

            # Parse step mappings if present
            step_mappings = [
                self._parse_step_mapping(m) for m in result.get("step_mappings", [])
            ]

            analysis_result = ScreenshotAnalysisResult(
                filename=filename,
                width=width,
                height=height,
                elements=elements,
                page_title=result.get("page_title", ""),
                page_description=result.get("page_description", ""),
                detected_page_type=result.get("detected_page_type", ""),
                step_mappings=step_mappings,
                analysis_notes=result.get("analysis_notes", ""),
                tokens_used=tokens_used,
            )

            self._log.info(
                "analysis_complete",
                filename=filename,
                elements_found=len(elements),
                steps_mapped=len(step_mappings),
                tokens_used=tokens_used,
            )

            return analysis_result

        except Exception as e:
            self._log.error("analysis_failed", filename=filename, error=str(e))
            raise AnalysisError(f"Failed to analyze screenshot: {e}") from e

    async def analyze_multiple(
        self,
        screenshots: list[tuple[bytes, str]],
        test_steps: list[str] | None = None,
    ) -> list[ScreenshotAnalysisResult]:
        """Analyze multiple screenshots.

        Args:
            screenshots: List of (image_data, filename) tuples
            test_steps: Optional test steps to map across all screenshots

        Returns:
            List of analysis results
        """
        results = []
        for image_data, filename in screenshots:
            try:
                result = await self.analyze(image_data, filename, test_steps)
                results.append(result)
            except ScreenshotAnalyzerError as e:
                self._log.warning("screenshot_analysis_failed", filename=filename, error=str(e))
                # Return partial result for failed screenshots
                results.append(
                    ScreenshotAnalysisResult(
                        filename=filename,
                        width=0,
                        height=0,
                        analysis_notes=f"Analysis failed: {e}",
                    )
                )
        return results
