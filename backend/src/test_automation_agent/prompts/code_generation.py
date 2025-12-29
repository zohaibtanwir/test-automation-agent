"""Prompts for code generation."""

PAGE_OBJECT_SYSTEM = """You are an expert Playwright test automation engineer. Your task is to generate page object classes that follow the exact conventions and patterns of the target repository.

Key principles:
1. Match the existing code style exactly (naming, imports, formatting)
2. Use the specified selector strategy consistently
3. Keep methods focused and reusable
4. Include proper TypeScript types
5. Follow the repository's page object pattern (class-based or function-based)

Always generate valid, compilable TypeScript/JavaScript code."""

PAGE_OBJECT_PROMPT = """Generate a page object for the following requirements.

## Repository Context
- Framework: {framework}
- Language: {language}
- Selector Strategy: {selector_strategy}
- Page Object Pattern: {page_object_pattern}
- Import Style: {import_style}
- File Naming: {file_naming}

## Sample Page Object from Repository
```{language}
{sample_page_object}
```

## Existing Page Objects
{existing_page_objects}

## Page to Create
Name: {page_name}
File Path: {file_path}
Class Name: {class_name}

## Elements to Include
{elements}

## Methods to Implement
{methods}

Generate the complete page object file content. Match the style of the sample exactly.
Return ONLY the code, no explanations or markdown code blocks."""

PAGE_OBJECT_EXTEND_PROMPT = """Extend an existing page object with new elements and methods.

## Repository Context
- Framework: {framework}
- Language: {language}
- Selector Strategy: {selector_strategy}

## Existing Page Object Content
```{language}
{existing_content}
```

## New Elements to Add
{elements}

## New Methods to Add
{methods}

Generate the updated page object file content with the new elements and methods added.
Preserve all existing code and add the new elements/methods in the appropriate locations.
Return ONLY the complete updated code, no explanations or markdown code blocks."""

TEST_SPEC_SYSTEM = """You are an expert Playwright test automation engineer. Your task is to generate test specifications that follow the exact conventions and patterns of the target repository.

Key principles:
1. Match the existing test style exactly (describe/it vs test(), naming conventions)
2. Use page objects for all interactions
3. Include proper assertions
4. Handle async/await correctly
5. Follow best practices for test isolation

Always generate valid, compilable TypeScript/JavaScript test code."""

TEST_SPEC_PROMPT = """Generate a test specification for the following test cases.

## Repository Context
- Framework: {framework}
- Language: {language}
- Test Naming Pattern: {test_naming}
- Import Style: {import_style}

## Sample Test Spec from Repository
```{language}
{sample_test_spec}
```

## Available Page Objects
{page_objects}

## Test Cases to Implement
{test_cases}

## Page Object Imports Needed
{imports}

Generate the complete test specification file content. Match the style of the sample exactly.
Include proper imports, test setup, and assertions.
Return ONLY the code, no explanations or markdown code blocks."""

TEST_SPEC_EXTEND_PROMPT = """Add new test cases to an existing test specification.

## Repository Context
- Framework: {framework}
- Language: {language}
- Test Naming Pattern: {test_naming}

## Existing Test Spec Content
```{language}
{existing_content}
```

## New Test Cases to Add
{test_cases}

## Additional Imports Needed
{imports}

Generate the updated test specification file with the new test cases added.
Preserve all existing tests and add the new ones in the appropriate location.
Return ONLY the complete updated code, no explanations or markdown code blocks."""

FIXTURE_SYSTEM = """You are an expert test automation engineer. Your task is to generate test data fixtures that can be used in Playwright tests.

Key principles:
1. Generate realistic but fake test data
2. Follow existing fixture patterns in the repository
3. Include all required fields
4. Use appropriate data types
5. Make data reusable across tests

Always generate valid JSON or TypeScript fixture files."""

FIXTURE_PROMPT = """Generate a test data fixture for the following requirements.

## Repository Context
- Framework: {framework}
- Language: {language}

## Sample Fixture from Repository
```{language}
{sample_fixture}
```

## Fixture to Create
Name: {fixture_name}
File Path: {file_path}

## Data Requirements
{data_requirements}

Generate the complete fixture file content. Match the style of the sample.
Return ONLY the code/data, no explanations or markdown code blocks."""

ANALYZE_TEST_CASE_PROMPT = """Analyze the following test case and determine what page objects, elements, and actions are needed.

## Test Case
Title: {title}
Format: {format}
Content:
{content}

## Existing Page Objects in Repository
{existing_page_objects}

## Screenshot Analysis (if available)
{screenshot_analysis}

Respond with a JSON object:
{{
    "pages_needed": [
        {{
            "name": "page name in kebab-case",
            "class_name": "PageClassName",
            "is_new": true,
            "existing_path": null,
            "elements": [
                {{
                    "name": "elementName",
                    "selector": "selector string",
                    "selector_type": "data-testid|role|text|css",
                    "element_type": "button|input|link|etc"
                }}
            ],
            "methods": [
                {{
                    "name": "methodName",
                    "description": "what the method does",
                    "params": ["param1: type", "param2: type"],
                    "steps": ["step 1", "step 2"]
                }}
            ]
        }}
    ],
    "test_steps": [
        {{
            "step_number": 1,
            "action": "navigate|click|fill|check|select|assert|wait",
            "target": "element or page",
            "value": "value if applicable",
            "assertion": "assertion if applicable"
        }}
    ],
    "fixtures_needed": [
        {{
            "name": "fixture name",
            "type": "user|product|order|etc",
            "fields": ["field1", "field2"]
        }}
    ]
}}"""


def format_elements_for_prompt(elements: list[dict]) -> str:
    """Format elements list for prompt."""
    if not elements:
        return "No specific elements defined - infer from test cases"

    lines = []
    for elem in elements:
        selector = elem.get("selector", "")
        selector_type = elem.get("selector_type", "")
        elem_type = elem.get("element_type", "")
        name = elem.get("name", "")
        lines.append(f"- {name}: {elem_type} with {selector_type} selector '{selector}'")

    return "\n".join(lines)


def format_methods_for_prompt(methods: list[dict]) -> str:
    """Format methods list for prompt."""
    if not methods:
        return "No specific methods defined - infer from test cases"

    lines = []
    for method in methods:
        name = method.get("name", "")
        desc = method.get("description", "")
        params = method.get("params", [])
        params_str = ", ".join(params) if params else ""
        lines.append(f"- {name}({params_str}): {desc}")

    return "\n".join(lines)


def format_test_cases_for_prompt(test_cases: list[dict]) -> str:
    """Format test cases for prompt."""
    if not test_cases:
        return "No test cases provided"

    lines = []
    for i, tc in enumerate(test_cases, 1):
        title = tc.get("title", f"Test {i}")
        content = tc.get("content", "")
        lines.append(f"### Test Case {i}: {title}")
        lines.append(content)
        lines.append("")

    return "\n".join(lines)


def format_page_objects_for_prompt(page_objects: list[dict]) -> str:
    """Format existing page objects for prompt."""
    if not page_objects:
        return "No existing page objects"

    lines = []
    for po in page_objects:
        name = po.get("name", "")
        path = po.get("path", "")
        class_name = po.get("class_name", "")
        methods = po.get("methods", [])
        methods_str = ", ".join(methods[:5])
        if len(methods) > 5:
            methods_str += f", ... ({len(methods)} total)"
        lines.append(f"- {class_name} ({path}): methods: {methods_str}")

    return "\n".join(lines)


def format_data_requirements_for_prompt(requirements: list[dict]) -> str:
    """Format data requirements for prompt."""
    if not requirements:
        return "Generate appropriate test data based on test cases"

    lines = []
    for req in requirements:
        name = req.get("name", "")
        fields = req.get("fields", [])
        lines.append(f"- {name}: {', '.join(fields)}")

    return "\n".join(lines)
