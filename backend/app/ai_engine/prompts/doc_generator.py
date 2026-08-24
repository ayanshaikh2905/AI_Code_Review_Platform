def build_doc_generation_prompt(code_snippet: str, doc_type: str, language: str) -> str:
    return f"""You are a Technical Writer and Lead Architect. Generate comprehensive technical documentation for the following {language} code snippet.

DOCUMENTATION TYPE: {doc_type} (func_doc = Function/Class docstrings, readme = System README, api_doc = API Specification)

CODE SNIPPET:
```{language}
{code_snippet}
```

REQUIREMENTS:
1. Provide clear explanation of purpose, parameters, return types, exceptions thrown, and usage example.
2. Format the response strictly as valid JSON matching this schema:

{{
  "documentation": "Formatted markdown documentation text",
  "doc_type": "{doc_type}"
}}

Output ONLY valid JSON.
"""
