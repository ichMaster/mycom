"""The file-masks engine (F1.20): one FAR-style mask grammar for every feature
that matches names — selection dialogs and highlighting (v1.1), associations
(v1.7), find file (v1.11), smart selection (v2.5).

Grammar (documented for users in docs/masks.md):

    masks     := include [ "|" exclude ]
    include   := mask { (";" | ",") mask }
    exclude   := mask { (";" | ",") mask }
    mask      := glob characters: "*", "?", "[a-z]", "[!a-z]", literals

- A name matches when it matches any include mask and no exclude mask.
- An empty include section (``|*.bak``) means ``*``; an empty text matches nothing.
- Matching is case-insensitive by default (``str.casefold``), so unicode names
  match regardless of case.
- A mask without ``/`` matches the base name only. A mask with ``/`` matches
  the path relative to a root (``relpath``); there ``*`` and ``?`` never cross
  a ``/`` and ``**`` spans zero or more directories (``src/**/*.py``).
- ``*.*`` matches every name, including names without a dot, as in FAR.

`compile_masks` translates a text once into precompiled regexes (cached), and
reports a malformed text with `MaskError`, which carries the 0-based column of
the offending token.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache

_SEPARATORS = ";,"
_EXCLUDE = "|"


class MaskError(ValueError):
    """A malformed mask text. `column` is the 0-based index of the bad token."""

    def __init__(self, message: str, text: str, column: int) -> None:
        super().__init__(f"{message} (column {column + 1})")
        self.message = message
        self.text = text
        self.column = column

    def caret_line(self) -> str:
        """The mask text with a `^` under the bad column, for dialogs."""
        return f"{self.text}\n{' ' * self.column}^"


@dataclass(frozen=True)
class _Mask:
    source: str
    regex: re.Pattern[str]
    is_path: bool


@dataclass(frozen=True)
class MaskSet:
    """A compiled mask text: a reusable predicate over names (and relative paths).

    `includes`/`excludes` keep the individual masks; matching uses one combined
    regex per (section, name-or-path) built at compile time.
    """

    text: str
    includes: tuple[_Mask, ...]
    excludes: tuple[_Mask, ...]
    case_sensitive: bool = False
    _inc_name: re.Pattern[str] | None = field(default=None, repr=False, compare=False)
    _inc_path: re.Pattern[str] | None = field(default=None, repr=False, compare=False)
    _exc_name: re.Pattern[str] | None = field(default=None, repr=False, compare=False)
    _exc_path: re.Pattern[str] | None = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        for attr, masks, is_path in (
            ("_inc_name", self.includes, False),
            ("_inc_path", self.includes, True),
            ("_exc_name", self.excludes, False),
            ("_exc_path", self.excludes, True),
        ):
            object.__setattr__(self, attr, _combine(m for m in masks if m.is_path is is_path))

    @property
    def is_empty(self) -> bool:
        """True if the set has no include mask — it matches nothing."""
        return not self.includes

    def matches(self, name: str, relpath: str | None = None) -> bool:
        """True if `name` (or `relpath`, for masks containing `/`) is included
        and not excluded. `relpath` uses `/` separators; it defaults to `name`."""
        if not self.includes:
            return False
        if not self.case_sensitive:
            name = name.casefold()
            relpath = relpath.casefold() if relpath is not None else None
        path = relpath if relpath is not None else name
        if not (_full(self._inc_name, name) or _full(self._inc_path, path)):
            return False
        return not (_full(self._exc_name, name) or _full(self._exc_path, path))


def _combine(masks) -> re.Pattern[str] | None:
    patterns = [m.regex.pattern for m in masks]
    if not patterns:
        return None
    return re.compile("|".join(f"(?:{p})" for p in patterns), re.DOTALL)


def _full(regex: re.Pattern[str] | None, text: str) -> bool:
    return regex is not None and regex.fullmatch(text) is not None


@lru_cache(maxsize=256)
def compile_masks(text: str, *, case_sensitive: bool = False) -> MaskSet:
    """Compile a mask text into a `MaskSet`. Raises `MaskError` on a malformed text."""
    include_items, exclude_items = _split(text)
    includes = tuple(_compile_one(src, col, text, case_sensitive) for src, col in include_items)
    excludes = tuple(
        _compile_one(src, col, text, case_sensitive) for src, col in (exclude_items or ())
    )
    if not includes and exclude_items is not None:
        # "|*.bak": an empty include section means "everything".
        includes = (_compile_one("*", 0, "*", case_sensitive),)
    return MaskSet(text=text, includes=includes, excludes=excludes, case_sensitive=case_sensitive)


def mask_error_text(text: str) -> str | None:
    """For dialogs: `None` if `text` compiles, else the text, a caret line
    under the bad token and the message (three lines)."""
    try:
        compile_masks(text)
    except MaskError as exc:
        return f"{exc.caret_line()}\n{exc.message}"
    return None


def match_any(name: str, pattern_list: str) -> bool:
    """True if `name` matches the mask text; `False` for a malformed text.

    Kept from v0.3 as a thin wrapper over the engine.
    """
    try:
        return compile_masks(pattern_list).matches(name)
    except MaskError:
        return False


# --- parsing -----------------------------------------------------------------

_Items = list[tuple[str, int]]


def _split(text: str) -> tuple[_Items, _Items | None]:
    """Split `text` into (include, exclude) lists of (mask, start column).

    Separators inside `[...]` are literal. Exclude is `None` when there is no `|`.
    """
    sections: list[_Items] = [[]]
    start = 0
    i = 0
    in_class_at = -1

    def flush(end: int) -> None:
        raw = text[start:end]
        stripped = raw.strip()
        if stripped:
            sections[-1].append((stripped, start + (len(raw) - len(raw.lstrip()))))

    while i < len(text):
        ch = text[i]
        if in_class_at >= 0:
            if ch == "]" and i > in_class_at + 1 and not (
                i == in_class_at + 2 and text[in_class_at + 1] == "!"
            ):
                in_class_at = -1
            elif ch == "]":
                raise MaskError("empty character class", text, in_class_at)
            i += 1
            continue
        if ch == "[":
            in_class_at = i
        elif ch in _SEPARATORS:
            before = len(sections[-1])
            flush(i)
            if len(sections[-1]) == before:
                raise MaskError("empty mask", text, i)
            start = i + 1
        elif ch == _EXCLUDE:
            if len(sections) == 2:
                raise MaskError("second '|'", text, i)
            flush(i)
            sections.append([])
            start = i + 1
        i += 1
    if in_class_at >= 0:
        raise MaskError("unterminated '['", text, in_class_at)
    flush(len(text))  # a trailing separator is tolerated
    include = sections[0]
    exclude = sections[1] if len(sections) == 2 else None
    return include, exclude


def _compile_one(source: str, column: int, text: str, case_sensitive: bool) -> _Mask:
    if not case_sensitive:
        source = source.casefold()
    is_path = "/" in source
    if not is_path and source == "*.*":
        return _Mask(source, re.compile(r".*", re.DOTALL), False)
    pattern = _translate(source, is_path, column, text)
    return _Mask(source, re.compile(pattern, re.DOTALL), is_path)


def _translate(mask: str, is_path: bool, column: int, text: str) -> str:
    any_run = "[^/]*" if is_path else ".*"
    one = "[^/]" if is_path else "."
    out: list[str] = []
    i = 0
    n = len(mask)
    while i < n:
        ch = mask[i]
        if ch == "*":
            if is_path and mask.startswith("**", i):
                j = i + 2
                at_segment_start = i == 0 or mask[i - 1] == "/"
                if at_segment_start and j < n and mask[j] == "/":
                    out.append("(?:[^/]*/)*")  # "**/" — zero or more directories
                    i = j + 1
                    continue
                out.append(".*")  # "**" elsewhere crosses "/"
                i = j
                continue
            out.append(any_run)
            while i + 1 < n and mask[i + 1] == "*":
                i += 1
        elif ch == "?":
            out.append(one)
        elif ch == "[":
            end = mask.find("]", i + 2)
            if end < 0:  # already rejected by _split; defensive
                raise MaskError("unterminated '['", text, column + i)
            body = mask[i + 1 : end]
            negate = body.startswith("!")
            if negate:
                body = body[1:]
            escaped = "".join("-" if c == "-" else re.escape(c) for c in body)
            class_regex = f"[{'^' if negate else ''}{escaped}]"
            try:
                re.compile(class_regex)
            except re.error as exc:  # e.g. a reversed range, "[z-a]"
                raise MaskError("bad character range", text, column + i) from exc
            out.append(class_regex)
            i = end
        else:
            out.append(re.escape(ch))
        i += 1
    return "".join(out)
