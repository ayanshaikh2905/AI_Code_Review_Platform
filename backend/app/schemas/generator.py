from typing import Literal

from pydantic import BaseModel, Field

from app.core.config import settings

TestFramework = Literal["pytest", "unittest", "jest", "vitest", "junit", "go-test"]
DocType = Literal["func_doc", "readme", "api_doc"]
Language = Literal["python", "typescript", "javascript", "java", "go", "rust", "csharp", "cpp"]


class TestGeneratorRequest(BaseModel):
    code_snippet: str = Field(..., min_length=1, max_length=settings.GENERATOR_MAX_INPUT_CHARS)
    framework: TestFramework = "pytest"
    language: Language = "python"


class TestGeneratorResponse(BaseModel):
    test_code: str
    framework: str
    edge_cases_covered: list[str]


class DocGeneratorRequest(BaseModel):
    code_snippet: str = Field(..., min_length=1, max_length=settings.GENERATOR_MAX_INPUT_CHARS)
    doc_type: DocType = "func_doc"
    language: Language = "python"


class DocGeneratorResponse(BaseModel):
    documentation: str
    doc_type: str
