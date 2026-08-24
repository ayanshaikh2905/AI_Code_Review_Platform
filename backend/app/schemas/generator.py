from typing import Optional
from pydantic import BaseModel, Field


class TestGeneratorRequest(BaseModel):
    code_snippet: str = Field(..., description="Code content to generate unit tests for")
    framework: str = Field("pytest", description="Testing framework (pytest, jest, junit)")
    language: str = Field("python", description="Programming language")


class TestGeneratorResponse(BaseModel):
    test_code: str
    framework: str
    edge_cases_covered: list[str]


class DocGeneratorRequest(BaseModel):
    code_snippet: str = Field(..., description="Code or file content to document")
    doc_type: str = Field("func_doc", description="Documentation type (func_doc, readme, api_doc)")
    language: str = Field("python", description="Programming language")


class DocGeneratorResponse(BaseModel):
    documentation: str
    doc_type: str
