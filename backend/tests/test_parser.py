from app.services.parser_service import ASTParserService


def test_calculate_code_metrics():
    sample_code = """# Sample Python Script
def add_numbers(a: int, b: int) -> int:
    if a < 0:
        return 0
    elif b < 0:
        return 0
    return a + b
"""
    metrics = ASTParserService.calculate_code_metrics(sample_code, "math_utils.py")

    assert metrics["file_path"] == "math_utils.py"
    assert metrics["lines_of_code"] == 7  # splitlines() does not count the trailing newline
    assert metrics["comment_lines"] == 1
    assert metrics["cyclomatic_complexity"] >= 2.0
    assert metrics["maintainability_index"] > 50.0


def test_chunk_code_semantically():
    sample_code = """def first_function():
    print("Function 1")

class SecondClass:
    def method_one(self):
        pass
"""
    chunks = ASTParserService.chunk_code_semantically(sample_code, "test_file.py", max_chunk_lines=20)

    assert len(chunks) >= 1
    assert chunks[0]["file_path"] == "test_file.py"
    assert "chunk_content" in chunks[0]
    assert chunks[0]["start_line"] == 1
