from app.services.diff_parser import parse_unified_diff, render_diff_for_prompt

SAMPLE = """diff --git a/src/app.py b/src/app.py
index e69de29..4b825dc 100644
--- a/src/app.py
+++ b/src/app.py
@@ -10,4 +10,5 @@ def main():
     setup()
-    run()
+    run(debug=True)
+    -- not a header
     teardown()
@@ -40,2 +41,2 @@
-old_line
+new_line
 tail
diff --git a/img.png b/img.png
Binary files a/img.png and b/img.png differ
diff --git a/removed.py b/removed.py
deleted file mode 100644
--- a/removed.py
+++ /dev/null
@@ -1,2 +0,0 @@
-a
-b
diff --git a/new.py b/new.py
new file mode 100644
--- /dev/null
+++ b/new.py
@@ -0,0 +1,2 @@
+print("hi")
+\\
"""


def test_parses_files_and_line_numbers():
    files = parse_unified_diff(SAMPLE)
    assert [f.path for f in files] == ["src/app.py", "img.png", "removed.py", "new.py"]

    app = files[0]
    added = [(line.new_lineno, line.content) for line in app.added_lines()]
    assert added == [(11, "    run(debug=True)"), (12, "    -- not a header"), (41, "new_line")]
    assert (app.additions, app.deletions) == (3, 2)
    assert {10, 11, 12, 13, 41, 42} == app.commentable_new_lines()


def test_binary_deleted_and_new_files():
    files = {f.path: f for f in parse_unified_diff(SAMPLE)}
    assert files["img.png"].is_binary
    assert files["removed.py"].is_deleted and files["removed.py"].deletions == 2
    assert files["new.py"].old_path is None and files["new.py"].additions == 2


def test_render_for_prompt_skips_binary_and_deleted_and_truncates():
    files = parse_unified_diff(SAMPLE)
    text, truncated = render_diff_for_prompt(files, max_chars=10_000)
    assert "### File: src/app.py" in text and "### File: new.py" in text
    assert "img.png" not in text and "removed.py" not in text
    assert "+   11 |     run(debug=True)" in text
    assert not truncated

    _, truncated = render_diff_for_prompt(files, max_chars=50)
    assert truncated


def test_empty_diff():
    assert parse_unified_diff("") == []
