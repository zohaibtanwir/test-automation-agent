"""Code generation endpoints."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, status

from test_automation_agent.api.deps import DbSession, TokenSvc
from test_automation_agent.api.models import (
    ErrorResponse,
    GeneratedFile,
    GenerationRequest,
    GenerationResponse,
)
from test_automation_agent.github import GitHubClientError, TokenNotFoundError

router = APIRouter()


@router.post(
    "",
    response_model=GenerationResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid request"},
        404: {"model": ErrorResponse, "description": "Token or repository not found"},
        500: {"model": ErrorResponse, "description": "Generation failed"},
    },
)
async def generate_code(
    request: GenerationRequest,
    x_token_id: Annotated[int, Header(description="GitHub token ID")],
    db: DbSession,
    token_service: TokenSvc,
) -> GenerationResponse:
    """Generate test automation code from test cases.

    Args:
        request: Generation request with test cases
        x_token_id: Token ID from header
        db: Database session
        token_service: Token service

    Returns:
        Generated files and metadata
    """
    from test_automation_agent.analyzer import RepoAnalyzer
    from test_automation_agent.config import settings
    from test_automation_agent.generator import (
        GenerationEngine,
        GenerationRequest as GenRequest,
        TestCaseFormat,
        TestCaseInput as GenTestCase,
    )
    from test_automation_agent.llm import AnthropicClient

    request_id = str(uuid.uuid4())

    # Validate API key
    if not settings.anthropic_api_key:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Anthropic API key not configured",
        )

    try:
        client = await token_service.get_client(x_token_id)

        # Analyze repository
        analyzer = RepoAnalyzer(client)
        repo_analysis = await analyzer.analyze(
            request.repository_url,
            request.branch,
        )

        # Create LLM client
        llm_client = AnthropicClient(
            api_key=settings.anthropic_api_key,
            model=settings.default_llm_model,
        )

        # Convert test cases
        test_cases = []
        for tc in request.test_cases:
            try:
                tc_format = TestCaseFormat(tc.format)
            except ValueError:
                tc_format = TestCaseFormat.TRADITIONAL

            test_cases.append(GenTestCase(
                id=tc.id or str(uuid.uuid4()),
                title=tc.title,
                content=tc.content,
                format=tc_format,
                tags=tc.tags,
            ))

        # Create generation context
        generation_context = GenerationEngine.create_context_from_analysis(
            repo_analysis.to_dict()
        )

        # Create generation request
        gen_request = GenRequest(
            request_id=request_id,
            test_cases=test_cases,
            context=generation_context,
        )

        # Generate code
        engine = GenerationEngine(llm_client)
        result = await engine.generate(gen_request)

        await llm_client.close()
        client.close()

        if not result.success:
            return GenerationResponse(
                request_id=request_id,
                success=False,
                error=result.error,
            )

        return GenerationResponse(
            request_id=request_id,
            success=True,
            files=[
                GeneratedFile(
                    path=f.path,
                    content=f.content,
                    file_type=f.file_type.value,
                    change_type=f.change_type.value,
                    description=f.description,
                )
                for f in result.files
            ],
            page_objects_created=result.page_objects_created,
            page_objects_modified=result.page_objects_modified,
            test_specs_created=result.test_specs_created,
            test_specs_modified=result.test_specs_modified,
            fixtures_created=result.fixtures_created,
            tokens_used=result.tokens_used,
            generation_time_ms=result.generation_time_ms,
        )

    except TokenNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Token with ID {x_token_id} not found",
        )
    except GitHubClientError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"GitHub error: {e}",
        )
    except Exception as e:
        return GenerationResponse(
            request_id=request_id,
            success=False,
            error=f"Generation failed: {e}",
        )
