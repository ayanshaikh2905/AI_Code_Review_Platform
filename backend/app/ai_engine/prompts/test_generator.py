def build_test_generation_prompt(code_snippet: str, framework: str, language: str) -> str:
    return f"""You are a Principal Software Engineer in Test. Generate comprehensive production-ready unit tests for the following {language} code snippet using the {framework} testing framework.

CODE SNIPPET:
```{language}
{code_snippet}
```

REQUIREMENTS:
1. Cover standard execution paths, edge cases, zero/null inputs, and exception handling.
2. Include mock data and fixtures where appropriate.
3. Write clean, readable code with descriptive test function names.
4. Output valid JSON in the following structure:

{{
  "test_code": "Full executable unit test file code",
  "framework": "{framework}",
  "edge_cases_covered": ["Description of edge case 1", "Description of edge case 2"]
}}

DO NOT wrap the output in markdown text outside the JSON object.
"""
