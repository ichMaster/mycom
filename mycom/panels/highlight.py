"""Highlighting groups (F1.2): colour panel entries by rules stored as data.

A rule is a mask (the shared masks engine, F1.20) plus optional attribute
predicates, mapped to a pair of theme colour keys: one for the entry when it
is not selected, one when it is. Rules are tried in order and the first match
wins. The shipped set is `mycom/data/highlight.toml`; a user file at
`~/.config/mycom/highlight.toml` replaces it. A user file that cannot be used
falls back to the shipped set with a one-line notice — never a crash.

Pure logic: no Textual, no disk access beyond reading the rule files.
"""

from __future__ import annotations

import logging
import stat
import tomllib
from dataclasses import dataclass
from importlib import resources
from pathlib import Path

from mycom.config import CONFIG_DIR
from mycom.theme import HIGHLIGHT_STYLES
from mycom.utils.fs import FileEntry
from mycom.utils.masks import MaskError, MaskSet, compile_masks

logger = logging.getLogger(__name__)

USER_HIGHLIGHT_FILE = CONFIG_DIR / "highlight.toml"

_PREDICATES = ("dir", "symlink", "executable", "hidden", "broken_link")
_ALLOWED_KEYS = {"name", "masks", "normal", "selected", *_PREDICATES}
_EXEC_BITS = stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH


class HighlightError(ValueError):
    """A rule file that cannot be used."""


@dataclass(frozen=True)
class HighlightRule:
    name: str
    masks: MaskSet
    normal: str
    selected: str
    dir: bool | None = None
    symlink: bool | None = None
    executable: bool | None = None
    hidden: bool | None = None
    broken_link: bool | None = None

    def __post_init__(self) -> None:
        checks = tuple(
            (key, getattr(self, key)) for key in _PREDICATES if getattr(self, key) is not None
        )
        object.__setattr__(self, "_checks", checks)
        object.__setattr__(self, "_any_name", self.masks.text.strip() == "*")

    def matches(self, entry: FileEntry, attributes: dict[str, bool] | None = None) -> bool:
        """`attributes` (from `entry_attributes`) can be passed in so a rule set
        computes them once per entry, not once per rule."""
        actual = attributes if attributes is not None else entry_attributes(entry)
        for key, wanted in self._checks:
            if actual[key] is not wanted:
                return False
        return self._any_name or self.masks.matches(entry.name)


@dataclass(frozen=True)
class RuleSet:
    """An ordered, compiled rule set. `notice` is set when a user file was
    rejected and the shipped rules are in use instead."""

    rules: tuple[HighlightRule, ...]
    source: str
    notice: str | None = None

    def resolve(self, entry: FileEntry) -> tuple[str, str] | None:
        """The (normal, selected) theme keys of the first matching rule, or `None`."""
        if not self.rules:
            return None
        attributes = entry_attributes(entry)
        for rule in self.rules:
            if rule.matches(entry, attributes):
                return rule.normal, rule.selected
        return None

    def styles(self, entry: FileEntry) -> tuple[str, str] | None:
        """Like `resolve`, but the Rich styles the theme maps the keys to."""
        keys = self.resolve(entry)
        if keys is None:
            return None
        return HIGHLIGHT_STYLES[keys[0]], HIGHLIGHT_STYLES[keys[1]]


def entry_attributes(entry: FileEntry) -> dict[str, bool]:
    """The attribute predicates a rule can test, for one entry."""
    return {
        "dir": entry.is_dir,
        "symlink": entry.is_symlink,
        "executable": not entry.is_dir and bool(entry.permissions & _EXEC_BITS),
        "hidden": entry.name.startswith("."),
        "broken_link": entry.is_broken_link,
    }


def parse_rules(text: str) -> tuple[HighlightRule, ...]:
    """Parse and compile a rule file's text. Raises `HighlightError`."""
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise HighlightError(f"not valid TOML: {exc}") from exc
    unknown_top = set(data) - {"rule"}
    if unknown_top:
        raise HighlightError(f"unknown section {sorted(unknown_top)[0]!r}")
    raw_rules = data.get("rule", [])
    if not isinstance(raw_rules, list):
        raise HighlightError("'rule' must be an array of tables ([[rule]])")
    return tuple(_parse_rule(raw, index) for index, raw in enumerate(raw_rules, start=1))


def _parse_rule(raw: object, index: int) -> HighlightRule:
    if not isinstance(raw, dict):
        raise HighlightError(f"rule {index} is not a table")
    label = raw.get("name", f"rule {index}")
    where = f"rule {index} ({label!r})" if "name" in raw else f"rule {index}"
    unknown = set(raw) - _ALLOWED_KEYS
    if unknown:
        raise HighlightError(f"{where}: unknown key {sorted(unknown)[0]!r}")
    for key in ("name", "normal", "selected"):
        if not isinstance(raw.get(key), str):
            raise HighlightError(f"{where}: {key!r} is required and must be a string")
    for key in ("normal", "selected"):
        if raw[key] not in HIGHLIGHT_STYLES:
            raise HighlightError(f"{where}: unknown theme colour {raw[key]!r}")
    masks_text = raw.get("masks", "*")
    if not isinstance(masks_text, str):
        raise HighlightError(f"{where}: 'masks' must be a string")
    try:
        masks = compile_masks(masks_text)
    except MaskError as exc:
        raise HighlightError(f"{where}: bad mask {masks_text!r}: {exc}") from exc
    predicates: dict[str, bool] = {}
    for key in _PREDICATES:
        if key in raw:
            if not isinstance(raw[key], bool):
                raise HighlightError(f"{where}: {key!r} must be true or false")
            predicates[key] = raw[key]
    return HighlightRule(
        name=raw["name"], masks=masks, normal=raw["normal"], selected=raw["selected"], **predicates
    )


def shipped_rules_text() -> str:
    return resources.files("mycom.data").joinpath("highlight.toml").read_text(encoding="utf-8")


def load_rules(user_path: Path | None = None) -> RuleSet:
    """Load the user's rule file if there is one, else the shipped set.

    A user file that cannot be read or parsed logs a warning and falls back to
    the shipped set, with a one-line `notice` for the UI.
    """
    path = user_path if user_path is not None else USER_HIGHLIGHT_FILE
    shipped = RuleSet(parse_rules(shipped_rules_text()), source="shipped")
    if not path.exists():
        return shipped
    try:
        rules = parse_rules(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, HighlightError) as exc:
        logger.warning("Ignoring highlight rules in %s: %s", path, exc)
        notice = f"{path.name}: {exc} — using the default highlighting"
        return RuleSet(shipped.rules, source="shipped", notice=notice)
    return RuleSet(rules, source=str(path))
