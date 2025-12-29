"""Prompts for screenshot analysis."""

SCREENSHOT_ANALYSIS_SYSTEM = """You are an expert UI/UX analyst specializing in test automation. Your task is to analyze UI screenshots and identify all interactive elements that can be used for automated testing with Playwright.

For each element you identify, suggest appropriate selectors following this priority:
1. data-testid attributes (BEST - most reliable)
2. Accessible roles with names (GOOD - semantic)
3. Label text associations (OK - user-facing)
4. Placeholder text (OK - for inputs)
5. CSS selectors (AVOID - brittle)

When generating Playwright code snippets, use these patterns:
- page.getByTestId('element-id') for data-testid
- page.getByRole('button', { name: 'Submit' }) for roles
- page.getByLabel('Email') for labeled inputs
- page.getByPlaceholder('Enter email') for placeholders
- page.getByText('Click here') for text content

Be thorough but practical - focus on elements that would be useful for test automation."""

SCREENSHOT_ANALYSIS_PROMPT = """Analyze this UI screenshot and identify all interactive elements.

For each element, provide:
1. Element type (button, input, link, checkbox, radio, select, textarea, etc.)
2. Visible text content (if any)
3. Placeholder text (if applicable)
4. Suggested aria-label (what it should be for accessibility)
5. Suggested selectors in order of preference
6. Whether the element appears enabled/disabled
7. Brief description of the element's purpose

Also provide:
- Overall page title/heading
- Page description (what is this page for?)
- Detected page type (login, checkout, dashboard, form, list, etc.)

Respond with a JSON object in this exact format:
{
    "page_title": "Page title or main heading",
    "page_description": "Brief description of the page purpose",
    "detected_page_type": "login|checkout|dashboard|form|list|settings|profile|other",
    "elements": [
        {
            "element_type": "button|input|link|checkbox|radio|select|textarea|label|heading|image|icon|menu|modal|table|list|card|tab|navigation|form|container|other",
            "text": "Visible text or null",
            "placeholder": "Placeholder text or null",
            "aria_label": "Suggested aria-label",
            "description": "Brief description of element purpose",
            "is_interactive": true,
            "state": "enabled|disabled|checked|unchecked|selected|hidden",
            "suggested_selectors": [
                {
                    "selector_type": "data-testid|role|text|label|placeholder|css",
                    "value": "selector value",
                    "confidence": 0.95,
                    "playwright_code": "page.getByTestId('example')"
                }
            ]
        }
    ],
    "analysis_notes": "Any additional observations about the UI"
}"""

SCREENSHOT_WITH_STEPS_PROMPT = """Analyze this UI screenshot and identify how the following test steps could be performed on this page.

Test Steps:
{test_steps}

For each test step:
1. Identify which UI elements are needed
2. Suggest the action to perform (click, fill, check, select, etc.)
3. Provide Playwright code to execute the step

Respond with a JSON object in this exact format:
{{
    "page_title": "Page title or main heading",
    "page_description": "Brief description of the page purpose",
    "detected_page_type": "login|checkout|dashboard|form|list|settings|profile|other",
    "elements": [
        {{
            "element_type": "button|input|link|checkbox|etc.",
            "text": "Visible text or null",
            "placeholder": "Placeholder text or null",
            "aria_label": "Suggested aria-label",
            "description": "Brief description",
            "is_interactive": true,
            "state": "enabled|disabled|checked|etc.",
            "suggested_selectors": [
                {{
                    "selector_type": "data-testid|role|text|label|placeholder|css",
                    "value": "selector value",
                    "confidence": 0.95,
                    "playwright_code": "page.getByTestId('example')"
                }}
            ]
        }}
    ],
    "step_mappings": [
        {{
            "step_text": "Original step text",
            "step_number": 1,
            "matched_elements": [
                {{
                    "element_type": "input",
                    "text": null,
                    "placeholder": "Enter username",
                    "suggested_selectors": [...]
                }}
            ],
            "suggested_action": "fill|click|check|select|hover|etc.",
            "playwright_code": "await page.getByPlaceholder('Enter username').fill('testuser');",
            "confidence": 0.9
        }}
    ],
    "analysis_notes": "Any observations or warnings"
}}"""


def get_analysis_prompt(test_steps: list[str] | None = None) -> str:
    """Get the appropriate analysis prompt.

    Args:
        test_steps: Optional list of test step descriptions

    Returns:
        Formatted prompt string
    """
    if test_steps:
        steps_formatted = "\n".join(f"{i+1}. {step}" for i, step in enumerate(test_steps))
        return SCREENSHOT_WITH_STEPS_PROMPT.format(test_steps=steps_formatted)
    return SCREENSHOT_ANALYSIS_PROMPT
