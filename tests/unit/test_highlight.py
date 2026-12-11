"""Unit tests for highlighting groups (MC-043, F1.2)."""

from __future__ import annotations

import os
import stat
from pathlib import Path

import pytest

from mycom.panels.highlight import (
    HighlightError,
    RuleSet,
    entry_attributes,
    load_rules,
    parse_rules,
    shipped_rules_text,
)
from mycom.theme import HIGHLIGHT_STYLES
from mycom.utils.fs import FileEntry, list_directory


def _entry(
    name: str,
    *,
    is_dir: bool = False,
    is_symlink: bool = False,
    mode: int = 0o644,
    broken: bool = False,
) -> FileEntry:
    kind = stat.S_IFDIR if is_dir else stat.S_IFREG
    return FileEntry(
        name=name,
        path=Path("/x") / name,
        is_dir=is_dir,
        is_symlink=is_symlink,
        size=0,
        modified=0,
        permissions=0 if broken else kind | mode,
        is_broken_link=broken,
    )


SHIPPED = RuleSet(parse_rules(shipped_rules_text()), source="shipped")


# --- the shipped set -----------------------------------------------------------


def test_shipped_rule_file_parses_and_names_known_theme_keys():
    assert [r.name for r in SHIPPED.rules] == [
        "Broken links",
        "Hidden files",
        "Directories",
        "Executables",
        "Archives",
        "Temporary files",
    ]
    for rule in SHIPPED.rules:
        assert rule.normal in HIGHLIGHT_STYLES
        assert rule.selected in HIGHLIGHT_STYLES


@pytest.mark.parametrize(
    ("entry", "expected"),
    [
        (_entry("src", is_dir=True), "hl-dir"),
        (_entry("run.sh", mode=0o755), "hl-exec"),
        (_entry("backup.tar.gz"), "hl-archive"),
        (_entry("photos.ZIP"), "hl-archive"),
        (_entry("notes.bak"), "hl-temp"),
        (_entry("draft~"), "hl-temp"),
        (_entry(".bashrc"), "hl-hidden"),
        (_entry(".git", is_dir=True), "hl-hidden"),
        (_entry("dangling", is_symlink=True, broken=True), "hl-broken"),
        (_entry("readme.md"), None),
    ],
)
def test_shipped_rules_resolve_far_groups(entry, expected):
    keys = SHIPPED.resolve(entry)
    assert (keys[0] if keys else None) == expected


def test_shipped_selected_variant_is_yellow_family():
    normal, selected = SHIPPED.resolve(_entry("run.sh", mode=0o755))
    assert (normal, selected) == ("hl-exec", "hl-exec-selected")
    assert HIGHLIGHT_STYLES[selected] == "#ffff00"


def test_executable_directory_is_a_directory_not_an_executable():
    assert SHIPPED.resolve(_entry("bin", is_dir=True, mode=0o755))[0] == "hl-dir"


def test_styles_maps_keys_to_rich_styles():
    assert SHIPPED.styles(_entry("src", is_dir=True)) == ("bold #ffffff", "bold #ffff00")
    assert SHIPPED.styles(_entry("plain.txt")) is None


# --- rule order and predicates -------------------------------------------------

TWO_RULES = """
[[rule]]
name = "Python"
masks = "*.py"
normal = "hl-exec"
selected = "hl-exec-selected"

[[rule]]
name = "Everything"
normal = "hl-temp"
selected = "hl-temp-selected"
"""


def test_first_matching_rule_wins():
    rules = RuleSet(parse_rules(TWO_RULES), source="test")
    assert rules.resolve(_entry("a.py"))[0] == "hl-exec"
    assert rules.resolve(_entry("a.md"))[0] == "hl-temp"


def test_reversed_order_changes_the_winner():
    first, second = TWO_RULES.split("[[rule]]")[1:]
    reversed_text = "[[rule]]" + second + "[[rule]]" + first
    rules = RuleSet(parse_rules(reversed_text), source="test")
    assert rules.resolve(_entry("a.py"))[0] == "hl-temp"


@pytest.mark.parametrize(
    ("predicate", "matching", "other"),
    [
        ("dir", _entry("d", is_dir=True), _entry("f")),
        ("symlink", _entry("l", is_symlink=True), _entry("f")),
        ("executable", _entry("x", mode=0o700), _entry("f")),
        ("hidden", _entry(".h"), _entry("h")),
        ("broken_link", _entry("b", is_symlink=True, broken=True), _entry("l", is_symlink=True)),
    ],
)
def test_each_predicate_true_and_false(predicate, matching, other):
    for wanted, hit, miss in ((True, matching, other), (False, other, matching)):
        text = (
            f'[[rule]]\nname = "p"\n{predicate} = {str(wanted).lower()}\n'
            'normal = "hl-dir"\nselected = "hl-dir-selected"\n'
        )
        rules = RuleSet(parse_rules(text), source="test")
        assert rules.resolve(hit) is not None
        assert rules.resolve(miss) is None


def test_predicates_combine_with_masks():
    text = (
        '[[rule]]\nname = "py scripts"\nmasks = "*.py"\nexecutable = true\n'
        'normal = "hl-exec"\nselected = "hl-exec-selected"\n'
    )
    rules = RuleSet(parse_rules(text), source="test")
    assert rules.resolve(_entry("tool.py", mode=0o755)) is not None
    assert rules.resolve(_entry("lib.py")) is None
    assert rules.resolve(_entry("tool.sh", mode=0o755)) is None


def test_mask_with_exclude_in_a_rule():
    text = (
        '[[rule]]\nname = "src"\nmasks = "*.py|test_*"\n'
        'normal = "hl-exec"\nselected = "hl-exec-selected"\n'
    )
    rules = RuleSet(parse_rules(text), source="test")
    assert rules.resolve(_entry("app.py")) is not None
    assert rules.resolve(_entry("test_app.py")) is None


def test_entry_attributes():
    attrs = entry_attributes(_entry(".run", mode=0o711))
    assert attrs == {
        "dir": False,
        "symlink": False,
        "executable": True,
        "hidden": True,
        "broken_link": False,
    }


# --- loading and fallback ------------------------------------------------------


def test_no_user_file_uses_the_shipped_set(tmp_path):
    rules = load_rules(tmp_path / "absent.toml")
    assert rules.source == "shipped"
    assert rules.notice is None
    assert len(rules.rules) == len(SHIPPED.rules)


def test_user_file_replaces_the_shipped_set(tmp_path):
    path = tmp_path / "highlight.toml"
    path.write_text(TWO_RULES)
    rules = load_rules(path)
    assert rules.source == str(path)
    assert [r.name for r in rules.rules] == ["Python", "Everything"]
    assert rules.notice is None


def test_empty_user_file_means_no_highlighting(tmp_path):
    path = tmp_path / "highlight.toml"
    path.write_text("")
    rules = load_rules(path)
    assert rules.rules == ()
    assert rules.resolve(_entry("x", is_dir=True)) is None


@pytest.mark.parametrize(
    ("text", "fragment"),
    [
        ("[[rule]\nname = ", "not valid TOML"),
        ('[colours]\nx = 1\n', "unknown section"),
        ('rule = "x"\n', "array of tables"),
        ('[[rule]]\nname = "a"\nnormal = "hl-dir"\n', "'selected' is required"),
        ('[[rule]]\nnormal = "hl-dir"\nselected = "hl-dir"\n', "'name' is required"),
        (
            '[[rule]]\nname = "a"\nnormal = "purple"\nselected = "hl-dir"\n',
            "unknown theme colour 'purple'",
        ),
        (
            '[[rule]]\nname = "a"\ncolour = "x"\nnormal = "hl-dir"\nselected = "hl-dir"\n',
            "unknown key 'colour'",
        ),
        (
            '[[rule]]\nname = "a"\nmasks = "*.[py"\nnormal = "hl-dir"\nselected = "hl-dir"\n',
            "bad mask",
        ),
        (
            '[[rule]]\nname = "a"\ndir = "yes"\nnormal = "hl-dir"\nselected = "hl-dir"\n',
            "must be true or false",
        ),
        (
            '[[rule]]\nname = "a"\nmasks = 5\nnormal = "hl-dir"\nselected = "hl-dir"\n',
            "'masks' must be a string",
        ),
    ],
)
def test_invalid_user_file_falls_back_with_a_notice(tmp_path, caplog, text, fragment):
    path = tmp_path / "highlight.toml"
    path.write_text(text)
    rules = load_rules(path)
    assert rules.source == "shipped"
    assert len(rules.rules) == len(SHIPPED.rules)
    assert rules.notice is not None
    assert fragment in rules.notice
    assert "\n" not in rules.notice.strip()
    assert "Ignoring highlight rules" in caplog.text


def test_parse_rules_raises_highlight_error():
    with pytest.raises(HighlightError):
        parse_rules("[[rule]]\n")


def test_unreadable_user_file_falls_back(tmp_path):
    path = tmp_path / "highlight.toml"
    path.write_bytes(b"\xff\xfe\x00bad")
    rules = load_rules(path)
    assert rules.source == "shipped"
    assert rules.notice


# --- FileEntry.is_broken_link (contract) ---------------------------------------


@pytest.mark.skipif(os.name == "nt", reason="symlinks need privileges on Windows")
def test_file_entry_is_broken_link_contract(tmp_path):
    (tmp_path / "target.txt").write_text("x")
    (tmp_path / "live").symlink_to(tmp_path / "target.txt")
    (tmp_path / "dangling").symlink_to(tmp_path / "missing.txt")
    by_name = {e.name: e for e in list_directory(tmp_path)}
    assert by_name["dangling"].is_broken_link is True
    assert by_name["dangling"].is_symlink is True
    assert by_name["live"].is_broken_link is False
    assert by_name["live"].is_symlink is True
    assert by_name["target.txt"].is_broken_link is False


def test_file_entry_is_broken_link_defaults_to_false():
    entry = FileEntry(
        name="a", path=Path("a"), is_dir=False, is_symlink=False, size=0, modified=0, permissions=0
    )
    assert entry.is_broken_link is False


def test_reversed_range_in_a_user_rule_falls_back_instead_of_crashing(tmp_path):
    """Code review v1.1, finding 1: re.error escaped load_rules at startup."""
    path = tmp_path / "highlight.toml"
    path.write_text(
        '[[rule]]\nname = "a"\nmasks = "[z-a]"\nnormal = "hl-dir"\nselected = "hl-dir"\n'
    )
    rules = load_rules(path)
    assert rules.source == "shipped"
    assert "bad character range" in rules.notice


def test_resolve_computes_entry_attributes_once_per_entry(monkeypatch):
    """Code review v1.1, finding 2: they were rebuilt for every rule."""
    import mycom.panels.highlight as highlight

    calls = 0
    real = highlight.entry_attributes

    def counting(entry):
        nonlocal calls
        calls += 1
        return real(entry)

    monkeypatch.setattr(highlight, "entry_attributes", counting)
    entries = [_entry(f"plain{i}.txt") for i in range(100)]  # no rule matches: all 6 tried
    for entry in entries:
        assert SHIPPED.resolve(entry) is None
    assert calls == len(entries)
