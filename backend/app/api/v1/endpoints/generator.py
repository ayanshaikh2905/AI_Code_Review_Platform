from fastapi import APIRouter

from app.ai_engine.json_utils import extract_json_object
from app.ai_engine.prompts.doc_generator import build_doc_generation_prompt
from app.ai_engine.prompts.test_generator import build_test_generation_prompt
from app.ai_engine.providers import get_llm_provider
from app.core.exceptions import LLMError
from app.deps import CurrentUser
from app.schemas.generator import DocGeneratorRequest, DocGeneratorResponse, TestGeneratorRequest, TestGeneratorResponse

router = APIRouter()


@router.post("/test", response_model=TestGeneratorResponse)
async def generate_unit_tests(payload: TestGeneratorRequest, _: CurrentUser):
    """Generate a unit-test file for a code snippet."""
    raw = await get_llm_provider().generate_completion(
        build_test_generation_prompt(payload.code_snippet, payload.framework, payload.language),
        temperature=0.2,
        json_mode=True,
    )
    parsed = extract_json_object(raw)
    test_code = parsed.get("test_code") if parsed else None
    if not isinstance(test_code, str) or not test_code.strip():
        raise LLMError("The AI model did not return usable test code. Please try again.")

    edge_cases = parsed.get("edge_cases_covered") if parsed else None
    return TestGeneratorResponse(
        test_code=test_code,
        framework=payload.framework,
        edge_cases_covered=[str(e) for e in edge_cases] if isinstance(edge_cases, list) else [],
    )


@router.post("/doc", response_model=DocGeneratorResponse)
async def generate_documentation(payload: DocGeneratorRequest, _: CurrentUser):
    """Generate docstrings, a README section, or API docs for a code snippet."""
    raw = await get_llm_provider().generate_completion(
        build_doc_generation_prompt(payload.code_snippet, payload.doc_type, payload.language),
        temperature=0.2,
        json_mode=True,
    )
    parsed = extract_json_object(raw)
    documentation = parsed.get("documentation") if parsed else None
    if not isinstance(documentation, str) or not documentation.strip():
        raise LLMError("The AI model did not return usable documentation. Please try again.")
    return DocGeneratorResponse(documentation=documentation, doc_type=payload.doc_type)
