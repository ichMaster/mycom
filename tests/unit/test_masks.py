"""Unit tests for the masks engine: match_any (MC-020) and compile_masks (MC-041)."""

from mycom.utils.masks import match_any


def test_single_pattern():
    assert match_any("readme.py", "*.py")
    assert not match_any("readme.md", "*.py")


def test_multi_pattern_semicolon():
    assert match_any("a.py", "*.py;*.md")
    assert match_any("a.md", "*.py;*.md")
    assert not match_any("a.txt", "*.py;*.md")


def test_multi_pattern_comma():
    assert match_any("a.py", "*.py,*.md")
    assert match_any("a.md", "*.py,*.md")


def test_case_insensitive():
    assert match_any("README.PY", "*.py")
    assert match_any("readme.py", "*.PY")


def test_empty_pattern_list_matches_nothing():
    assert not match_any("a.py", "")
    assert not match_any("a.py", "   ")


def test_star_matches_everything():
    assert match_any("anything.at.all", "*")


def test_whitespace_around_patterns_ignored():
    assert match_any("a.py", " *.py ; *.md ")


# --- v1.1 masks engine (MC-041) ------------------------------------------------

import time  # noqa: E402

import pytest  # noqa: E402

from mycom.utils.masks import MaskError, MaskSet, compile_masks  # noqa: E402

# (mask text, name, relpath or None, expected)
GRAMMAR_CASES = [
    # plain globs
    ("*.py", "a.py", None, True),
    ("*.py", "a.pyc", None, False),
    ("*.py", ".py", None, True),
    ("a*", "abc", None, True),
    ("a*", "bac", None, False),
    ("*", "", None, True),
    ("*", "x", None, True),
    ("?.txt", "a.txt", None, True),
    ("?.txt", "ab.txt", None, False),
    ("??", "ab", None, True),
    ("??", "a", None, False),
    ("a?c", "abc", None, True),
    ("exact", "exact", None, True),
    ("exact", "exactly", None, False),
    # FAR's *.* matches everything
    ("*.*", "Makefile", None, True),
    ("*.*", "a.b", None, True),
    # lists
    ("*.py;*.md", "x.md", None, True),
    ("*.py,*.md", "x.md", None, True),
    ("*.py;*.md,*.rst", "x.rst", None, True),
    ("*.py;*.md", "x.rst", None, False),
    (" *.py ; *.md ", "x.py", None, True),
    ("*.py;", "x.py", None, True),
    # excludes
    ("*|*.bak", "a.txt", None, True),
    ("*|*.bak", "a.bak", None, False),
    ("*|*.bak;*~", "a~", None, False),
    ("*.py|test_*", "app.py", None, True),
    ("*.py|test_*", "test_app.py", None, False),
    ("|*.bak", "a.txt", None, True),
    ("|*.bak", "a.bak", None, False),
    ("*.py|", "a.py", None, True),
    ("*.py|*", "a.py", None, False),
    # classes
    ("[abc]*", "banana", None, True),
    ("[abc]*", "date", None, False),
    ("[a-c]x", "bx", None, True),
    ("[a-c]x", "dx", None, False),
    ("[!a-c]x", "dx", None, True),
    ("[!a-c]x", "ax", None, False),
    ("file[0-9].log", "file7.log", None, True),
    ("file[0-9].log", "filex.log", None, False),
    ("[;,]*", ";x", None, True),
    ("[|]*", "|x", None, True),
    ("[.]txt", ".txt", None, True),
    ("[^]x", "^x", None, True),
    # regex metacharacters are literal
    ("a+b.txt", "a+b.txt", None, True),
    ("a+b.txt", "aab.txt", None, False),
    ("(x)", "(x)", None, True),
    ("a.c", "abc", None, False),
    # case rules
    ("*.PY", "a.py", None, True),
    ("*.py", "A.PY", None, True),
    ("[A-C]*", "beta", None, True),
    # unicode names
    ("*.txt", "Ünïcødé.TXT", None, True),
    ("ünï*", "ÜNÏCØDÉ.txt", None, True),
    ("файл*", "ФАЙЛ.md", None, True),
    ("?.md", "ж.md", None, True),
    ("straße*", "STRASSE.md", None, True),
    # path-relative masks and **
    ("src/**/*.py", "a.py", "src/a.py", True),
    ("src/**/*.py", "a.py", "src/x/y/a.py", True),
    ("src/**/*.py", "a.py", "lib/a.py", False),
    ("src/*.py", "a.py", "src/x/a.py", False),
    ("src/*.py", "a.py", "src/a.py", True),
    ("**/*.py", "a.py", "a.py", True),
    ("**/*.py", "a.py", "deep/er/a.py", True),
    ("docs/**", "x", "docs/a/b/x", True),
    ("src/?.py", "a.py", "src/a.py", True),
    ("src/?.py", "a.py", "src/ab.py", False),
    ("SRC/**/*.PY", "a.py", "src/x/a.py", True),
    # base-name masks ignore the directory part
    ("*.py", "a.py", "src/x/a.py", True),
    ("a.py", "a.py", "src/a.py", True),
    # mixing base-name and path masks
    ("*.md;src/**/*.py", "a.py", "src/a.py", True),
    ("*.md;src/**/*.py", "a.py", "lib/a.py", False),
    ("*|tests/**", "t.py", "tests/unit/t.py", False),
    ("*|tests/**", "t.py", "src/t.py", True),
]


@pytest.mark.parametrize(("text", "name", "relpath", "expected"), GRAMMAR_CASES)
def test_grammar(text, name, relpath, expected):
    assert compile_masks(text).matches(name, relpath) is expected


def test_grammar_suite_has_at_least_50_cases():
    assert len(GRAMMAR_CASES) + len(ERROR_CASES) >= 50


# (mask text, error column, message)
ERROR_CASES = [
    ("*.[py", 2, "unterminated '['"),
    ("[abc", 0, "unterminated '['"),
    ("*.py;[a", 5, "unterminated '['"),
    ("[]x", 0, "empty character class"),
    ("a[!]", 1, "empty character class"),
    ("a|b|c", 3, "second '|'"),
    ("*.py;;*.md", 5, "empty mask"),
    (";*.py", 0, "empty mask"),
    ("*.py, ,*.md", 6, "empty mask"),
    ("*|*.bak;;x", 8, "empty mask"),
    # code review v1.1, finding 1: a reversed range used to escape as re.error
    ("[z-a]", 0, "bad character range"),
    ("*.py;x[Z-a]", 6, "bad character range"),
    ("|a[!9-0]", 2, "bad character range"),
]


@pytest.mark.parametrize(("text", "column", "message"), ERROR_CASES)
def test_error_column(text, column, message):
    with pytest.raises(MaskError) as info:
        compile_masks(text)
    assert info.value.column == column
    assert info.value.message == message
    assert info.value.text == text


def test_mask_error_is_a_value_error_with_caret_line():
    with pytest.raises(ValueError) as info:
        compile_masks("*.[py")
    assert info.value.caret_line() == "*.[py\n  ^"


def test_empty_text_matches_nothing():
    masks = compile_masks("")
    assert masks.is_empty
    assert not masks.matches("a")
    assert compile_masks("   ").is_empty


def test_case_sensitive_option():
    masks = compile_masks("*.PY", case_sensitive=True)
    assert masks.matches("a.PY")
    assert not masks.matches("a.py")


def test_compiled_sets_are_cached():
    assert compile_masks("*.py;*.md") is compile_masks("*.py;*.md")
    assert isinstance(compile_masks("*.py"), MaskSet)


def test_match_any_returns_false_on_malformed_text():
    assert not match_any("a.py", "*.[py")


def test_ten_thousand_names_timing_is_reported(capsys):
    """Measured, not asserted (F1.20 targets < 10 ms per mask set)."""
    exts = ["py", "md", "txt", "bak"]
    names = [f"file_{i:05d}.{exts[i % 4]}" for i in range(10_000)]
    masks = compile_masks("*.py;*.md;*.rst;src/**/*.toml|test_*")
    start = time.perf_counter()
    hits = sum(1 for name in names if masks.matches(name))
    elapsed_ms = (time.perf_counter() - start) * 1000
    with capsys.disabled():
        print(f"\n[masks] 10,000 names x 5 masks: {elapsed_ms:.1f} ms ({hits} hits)")
    assert hits == 5000


def test_mask_error_text_for_dialogs():
    from mycom.utils.masks import mask_error_text

    assert mask_error_text("*.py|test_*") is None
    assert mask_error_text("*.[py") == "*.[py\n  ^\nunterminated '['"
