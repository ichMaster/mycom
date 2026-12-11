"""Quick search (F1.1): the pure matching and cycling logic of type-to-jump.

The pattern is a case-insensitive prefix; a `*` or `?` inside it is a wildcard
with the masks engine's meaning (F1.20). Characters that are mask syntax
elsewhere (`;`, `,`, `|`) are literal here, and a pattern the engine rejects
(a lone `[`) simply matches nothing — typing never raises.
"""

from __future__ import annotations

from collections.abc import Sequence

from mycom.utils.masks import MaskError, MaskSet, compile_masks

_LITERAL = {";": "[;]", ",": "[,]", "|": "[|]"}


def pattern_masks(pattern: str) -> MaskSet | None:
    """The compiled prefix mask for a typed pattern, or `None` if it can't compile."""
    text = "".join(_LITERAL.get(ch, ch) for ch in pattern) + "*"
    try:
        return compile_masks(text)
    except MaskError:
        return None


def find_matches(names: Sequence[str], pattern: str) -> list[int]:
    """Indexes of the names the pattern matches, in display order."""
    if not pattern:
        return []
    masks = pattern_masks(pattern)
    if masks is None:
        return []
    return [i for i, name in enumerate(names) if masks.matches(name)]


def next_match(matches: Sequence[int], current: int | None) -> int | None:
    """The first match after `current`, wrapping around; `None` without matches."""
    if not matches:
        return None
    if current is not None:
        for index in matches:
            if index > current:
                return index
    return matches[0]


def landing(matches: Sequence[int], current: int | None) -> int | None:
    """Where the cursor goes after the pattern changes: it stays on `current`
    if that still matches, else moves to the first match; `None` (stay put)
    when nothing matches."""
    if not matches:
        return None
    if current is not None and current in matches:
        return current
    return matches[0]
