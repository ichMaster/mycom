"""Unit tests for quick search's pure logic (MC-044, F1.1)."""

from __future__ import annotations

import time

from mycom.keymap import DEFAULT_COMMANDS, QUICK_SEARCH_KEYS, Keymap
from mycom.panels.quick_search import find_matches, landing, next_match, pattern_masks

NAMES = ["docs", "src", "README.md", "release.txt", "Report.pdf", "setup.py", "x;y", "re-run.sh"]


def test_prefix_match_is_case_insensitive():
    assert find_matches(NAMES, "re") == [2, 3, 4, 7]
    assert find_matches(NAMES, "RE") == [2, 3, 4, 7]


def test_prefix_not_substring():
    assert find_matches(NAMES, "port") == []
    assert find_matches(NAMES, "s") == [1, 5]


def test_star_and_question_mark_are_wildcards():
    assert find_matches(NAMES, "r*.t") == [3]
    assert find_matches(NAMES, "*.py") == [5]
    assert find_matches(NAMES, "re?e") == [3]


def test_mask_separators_are_literal():
    assert find_matches(NAMES, "x;") == [6]
    assert pattern_masks("a|b") is not None


def test_malformed_pattern_matches_nothing():
    assert pattern_masks("[") is None
    assert find_matches(NAMES, "[") == []


def test_empty_pattern_and_empty_listing():
    assert find_matches(NAMES, "") == []
    assert find_matches([], "re") == []


def test_next_match_cycles_with_wrap_around():
    matches = [2, 3, 4, 7]
    assert next_match(matches, 2) == 3
    assert next_match(matches, 4) == 7
    assert next_match(matches, 7) == 2  # wraps
    assert next_match(matches, None) == 2
    assert next_match(matches, 5) == 7
    assert next_match([], 3) is None


def test_landing_keeps_a_still_matching_cursor():
    assert landing([2, 3], 3) == 3
    assert landing([2, 3], 0) == 2
    assert landing([2, 3], None) == 2
    assert landing([], 3) is None  # no match: the cursor stays put


def test_keymap_registers_quick_search():
    km = Keymap()
    assert km.actions_for_key("alt+r", context="panel") == ["quick_search"]
    assert km.actions_for_key("alt+0", context="panel") == ["quick_search"]
    assert km.actions_for_key("ctrl+enter", context="quick_search") == ["quick_search_next"]
    assert km.actions_for_key("backspace", context="quick_search") == ["quick_search_back"]
    assert km.actions_for_key("escape", context="quick_search") == ["quick_search_end"]


def test_quick_search_keys_collide_with_no_other_panel_binding():
    other = {
        key
        for cmd in DEFAULT_COMMANDS
        if cmd.context == "panel" and cmd.action != "quick_search"
        for key in cmd.keys
    }
    assert not set(QUICK_SEARCH_KEYS) & other
    assert "alt+8" not in QUICK_SEARCH_KEYS  # stays select_invert


def test_ten_thousand_names_keystroke_timing_is_reported(capsys):
    """Measured, not asserted (F1.1: no perceptible lag on a 10k panel)."""
    names = [f"{prefix}{i:05d}.txt" for i in range(5_000) for prefix in ("re", "ab")]
    start = time.perf_counter()
    matches = find_matches(names, "re")
    elapsed_ms = (time.perf_counter() - start) * 1000
    with capsys.disabled():
        print(f"\n[quick search] 10,000 names, one keystroke: {elapsed_ms:.1f} ms")
    assert len(matches) == 5_000


def test_reversed_range_pattern_matches_nothing():
    """Code review v1.1, finding 1: typing "[z-a]" raised re.error from on_key."""
    assert pattern_masks("[z-a]") is None
    assert find_matches(NAMES, "[z-a]") == []
