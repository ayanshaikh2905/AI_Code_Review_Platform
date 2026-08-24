import json
from fastapi import APIRouter, Depends, HTTPException, status
from app.deps import get_current_user_id
from app.core.config import settings
from app.schemas.generator import TestGeneratorRequest, TestGeneratorResponse, DocGeneratorRequest, DocGeneratorResponse
from app.ai_engine.providers.ollama_provider import OllamaProvider
from app.ai_engine.providers.openai_provider import OpenAIProvider
from app.ai_engine.prompts.test_generator import build_test_generation_prompt
from app.ai_engine.prompts.doc_generator import build_doc_generation_prompt

router = APIRouter()


def get_llm_provider():
    if settings.DEFAULT_LLM_PROVIDER == "openai" and settings.OPENAI_API_KEY:
        return OpenAIProvider()
    return OllamaProvider()


@router.post("/test", response_model=TestGeneratorResponse)
async def generate_unit_tests(
    payload: TestGeneratorRequest,
    current_user_id: str = Depends(get_current_user_id),
):
    """Generate Pytest/Jest/JUnit unit tests using AI."""
    llm = get_llm_provider()
    prompt = build_test_generation_prompt(payload.code_snippet, payload.framework, payload.language)
    
    raw_response = await llm.generate_completion(prompt, temperature=0.2)
    try:
        clean_str = raw_response.strip()
        if clean_str.startswith("```json"):
            clean_str = clean_str[7:]
        if clean_str.endswith("```"):
            clean_str = clean_str[:-3]
        parsed = json.loads(clean_str.strip())
        return TestGeneratorResponse(
            test_code=parsed.get("test_code", raw_response),
            framework=payload.framework,
            edge_cases_covered=parsed.get("edge_cases_covered", []),
        )
    except Exception:
        return TestGeneratorResponse(
            test_code=raw_response,
            framework=payload.framework,
            edge_cases_covered=["Standard execution path"],
        )


@router.post("/doc", response_model=DocGeneratorResponse)
async def generate_documentation(
    payload: DocGeneratorRequest,
    current_user_id: str = Depends(get_current_user_id),
):
    """Generate technical documentation or docstrings using AI."""
    llm = get_llm_provider()
    prompt = build_doc_generation_prompt(payload.code_snippet, payload.doc_type, payload.language)
    
    raw_response = await llm.generate_completion(prompt, temperature=0.2)
    try:
        clean_str = raw_response.strip()
        if clean_str.startswith("```json"):
            clean_str = clean_str[7:]
        if clean_str.endswith("```"):
            clean_str = clean_str[:-3]
        parsed = json.loads(clean_str.strip())
        return DocGeneratorResponse(
            documentation=parsed.get("documentation", raw_response),
            doc_type=payload.doc_type,
        )
    except Exception:
        return DocGeneratorResponse(
            documentation=raw_response,
            doc_type=payload.doc_type,
        )
