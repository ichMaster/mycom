#!/usr/bin/env python3
"""Answer questions about the cells of a `tmux capture-pane -p -e` dump.

The dump is the screen as text with SGR escape codes. This script replays the codes and reports,
for a piece of text, where it is on the screen and which colours and attributes it is drawn with.
Standard library only; run it with any Python 3.

Usage (FILE defaults to stdin; rows and columns are 1-based):

    cells.py find TEXT [FILE]     every occurrence of TEXT: row, column, colours, attributes
    cells.py row N [FILE]         row N as runs of cells that share one style
    cells.py at ROW COL [FILE]    one cell

Colours are printed as #rrggbb, or `default` when the app left the terminal default. They are the
colours the user sees: when reverse video is on, fg and bg are already swapped and `reverse` is
listed among the attributes.
"""

from __future__ import annotations

import re
import sys
import unicodedata
from dataclasses import dataclass, field

ESC_RE = re.compile(
    r"\x1b\[([0-9;:?]*)([A-Za-z])"  # CSI, e.g. SGR "\x1b[38;2;0;255;0m"
    r"|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)"  # OSC, e.g. hyperlinks
    r"|\x1b[()][0-9A-Za-z]"  # charset selection
)

BASE16 = [
    (0, 0, 0), (128, 0, 0), (0, 128, 0), (128, 128, 0),
    (0, 0, 128), (128, 0, 128), (0, 128, 128), (192, 192, 192),
    (128, 128, 128), (255, 0, 0), (0, 255, 0), (255, 255, 0),
    (0, 0, 255), (255, 0, 255), (0, 255, 255), (255, 255, 255),
]


def _index_colour(n: int) -> str:
    if n < 16:
        r, g, b = BASE16[n]
    elif n < 232:
        n -= 16
        steps = [0, 95, 135, 175, 215, 255]
        r, g, b = steps[n // 36], steps[(n // 6) % 6], steps[n % 6]
    else:
        v = 8 + (n - 232) * 10
        r = g = b = v
    return f"#{r:02x}{g:02x}{b:02x}"


@dataclass
class Style:
    fg: str = "default"
    bg: str = "default"
    attrs: set[str] = field(default_factory=set)

    def copy(self) -> Style:
        return Style(self.fg, self.bg, set(self.attrs))

    def shown(self) -> tuple[str, str, tuple[str, ...]]:
        fg, bg = (self.bg, self.fg) if "reverse" in self.attrs else (self.fg, self.bg)
        return fg, bg, tuple(sorted(self.attrs))

    def describe(self) -> str:
        fg, bg, attrs = self.shown()
        text = f"fg={fg} bg={bg}"
        return text + (" " + ",".join(attrs) if attrs else "")


ATTR_ON = {
    1: "bold", 2: "dim", 3: "italic", 4: "underline",
    5: "blink", 7: "reverse", 8: "hidden", 9: "strike",
}
ATTR_OFF = {
    22: ("bold", "dim"), 23: ("italic",), 24: ("underline",), 25: ("blink",),
    27: ("reverse",), 28: ("hidden",), 29: ("strike",),
}


def _apply_sgr(style: Style, params: str) -> None:
    if params == "":
        params = "0"
    groups = params.split(";")
    i = 0
    while i < len(groups):
        g = groups[i]
        if ":" in g:  # colon form, e.g. 38:2::r:g:b or 38:5:n
            parts = [p for p in g.split(":")]
            head = int(parts[0] or 0)
            if head in (38, 48) and len(parts) >= 3:
                nums = [int(p) for p in parts[1:] if p != ""]
                colour = None
                if nums and nums[0] == 2 and len(nums) >= 4:
                    colour = "#{:02x}{:02x}{:02x}".format(*nums[-3:])
                elif nums and nums[0] == 5 and len(nums) >= 2:
                    colour = _index_colour(nums[1])
                if colour:
                    if head == 38:
                        style.fg = colour
                    else:
                        style.bg = colour
            elif head == 4:
                style.attrs.add("underline")
            i += 1
            continue
        n = int(g or 0)
        if n == 0:
            style.fg, style.bg, style.attrs = "default", "default", set()
        elif n in ATTR_ON:
            style.attrs.add(ATTR_ON[n])
        elif n in ATTR_OFF:
            for a in ATTR_OFF[n]:
                style.attrs.discard(a)
        elif 30 <= n <= 37:
            style.fg = _index_colour(n - 30)
        elif 90 <= n <= 97:
            style.fg = _index_colour(n - 90 + 8)
        elif 40 <= n <= 47:
            style.bg = _index_colour(n - 40)
        elif 100 <= n <= 107:
            style.bg = _index_colour(n - 100 + 8)
        elif n == 39:
            style.fg = "default"
        elif n == 49:
            style.bg = "default"
        elif n in (38, 48) and i + 1 < len(groups):
            kind = int(groups[i + 1] or 0)
            colour = None
            if kind == 2 and i + 4 < len(groups):
                r, g_, b = (int(x or 0) for x in groups[i + 2:i + 5])
                colour = f"#{r:02x}{g_:02x}{b:02x}"
                i += 4
            elif kind == 5 and i + 2 < len(groups):
                colour = _index_colour(int(groups[i + 2] or 0))
                i += 2
            if colour:
                if n == 38:
                    style.fg = colour
                else:
                    style.bg = colour
        i += 1


def _width(ch: str) -> int:
    if unicodedata.combining(ch):
        return 0
    return 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1


def parse(dump: str) -> list[list[tuple[int, str, Style]]]:
    """Return rows; each row is a list of (column, character, style). The style state carries
    from one line to the next, as tmux only writes a code when the style changes."""
    rows: list[list[tuple[int, str, Style]]] = []
    style = Style()
    for line in dump.split("\n"):
        cells: list[tuple[int, str, Style]] = []
        col = 1
        pos = 0
        while pos < len(line):
            m = ESC_RE.match(line, pos)
            if m:
                if m.group(2) == "m":
                    _apply_sgr(style, m.group(1))
                pos = m.end()
                continue
            ch = line[pos]
            pos += 1
            w = _width(ch)
            if w == 0 and cells:
                c, prev, st = cells[-1]
                cells[-1] = (c, prev + ch, st)
                continue
            cells.append((col, ch, style.copy()))
            col += w
        rows.append(cells)
    if rows and not rows[-1]:
        rows.pop()
    return rows


def _runs(cells: list[tuple[int, str, Style]]) -> list[tuple[int, int, str, Style]]:
    runs: list[tuple[int, int, str, Style]] = []
    for col, ch, st in cells:
        if runs and runs[-1][3].shown() == st.shown():
            start, _end, text, s = runs[-1]
            runs[-1] = (start, col, text + ch, s)
        else:
            runs.append((col, col, ch, st))
    return runs


def cmd_find(rows, text: str) -> int:
    found = 0
    for r, cells in enumerate(rows, start=1):
        line = "".join(ch for _c, ch, _s in cells)
        start = line.find(text)
        while start != -1:
            seg = cells[start:start + len(text)]
            styles = {s.shown() for _c, _ch, s in seg}
            head = f"row {r} col {seg[0][0]} {text!r} "
            if len(styles) == 1:
                print(head + seg[0][2].describe())
            else:
                print(head + "MIXED:")
                for a, b, t, s in _runs(seg):
                    print(f"    col {a}-{b} {t!r} {s.describe()}")
            found += 1
            start = line.find(text, start + 1)
    if not found:
        print(f"not found: {text!r}")
        return 1
    return 0


def cmd_row(rows, n: int) -> int:
    if not 1 <= n <= len(rows):
        print(f"no row {n} (screen has {len(rows)} rows)")
        return 1
    for a, b, t, s in _runs(rows[n - 1]):
        print(f"col {a}-{b} {t!r} {s.describe()}")
    return 0


def cmd_at(rows, r: int, c: int) -> int:
    if not 1 <= r <= len(rows):
        print(f"no row {r}")
        return 1
    for col, ch, st in rows[r - 1]:
        if col == c:
            print(f"row {r} col {c} {ch!r} {st.describe()}")
            return 0
    print(f"no cell at row {r} col {c}")
    return 1


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] not in ("find", "row", "at"):
        print(__doc__)
        return 2
    cmd = argv[0]
    nargs = {"find": 1, "row": 1, "at": 2}[cmd]
    args, rest = argv[1:1 + nargs], argv[1 + nargs:]
    if rest:
        with open(rest[0], encoding="utf-8", errors="replace") as fh:
            dump = fh.read()
    else:
        dump = sys.stdin.read()
    rows = parse(dump)
    if cmd == "find":
        return cmd_find(rows, args[0])
    if cmd == "row":
        return cmd_row(rows, int(args[0]))
    return cmd_at(rows, int(args[0]), int(args[1]))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
