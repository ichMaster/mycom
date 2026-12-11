# File masks

MyCom has one mask language, taken from FAR Manager. Every feature that matches file names uses
it: select and deselect by mask (`Gray +` / `Gray -`) and highlighting groups today; associations,
find file and smart selection when they arrive. The same mask text therefore selects the same
files everywhere.

The engine lives in `mycom/utils/masks.py` (`compile_masks`).

## Grammar

```
masks    = include [ "|" exclude ]
include  = mask { ";" mask }      (a comma works as a separator too)
exclude  = mask { ";" mask }
```

A name matches when it matches **any** include mask and **no** exclude mask.

| Element | Meaning | Example |
|---|---|---|
| `*` | any run of characters, including none | `*.py` |
| `?` | exactly one character | `?.txt` |
| `[abc]`, `[a-z]` | one character from the class | `file[0-9].log` |
| `[!a-z]` | one character not in the class | `[!.]*` |
| `;` or `,` | separates masks | `*.py;*.md` |
| `|` | starts the exclude section | `*|*.bak;*~` |
| `**` | any number of directories (path masks only) | `src/**/*.py` |

- Spaces around each mask are ignored: ` *.py ; *.md ` is the same as `*.py;*.md`.
- A trailing separator is allowed (`*.py;`).
- An empty include section means everything: `|*.bak` is the same as `*|*.bak`.
- An empty mask text matches nothing.
- `*.*` matches every name, including names without a dot, as in FAR.
- Inside a class, `;`, `,` and `|` are literal characters: `[;,]*` matches names starting with
  `;` or `,`.
- Every other character is literal; there are no escapes.

## Case

Matching is case-insensitive: `*.PY` matches `app.py`, and unicode names fold too, so `ünï*`
matches `ÜNÏCØDÉ.txt`.

## Names and paths

A mask without `/` matches the file's **name** only, wherever the file is. A mask with `/`
matches the file's **path relative to the starting directory** (used by find file and other
recursive features). In a path mask `*` and `?` never cross a `/`, while `**` spans zero or more
directories:

| Mask | Matches | Does not match |
|---|---|---|
| `src/*.py` | `src/app.py` | `src/x/app.py` |
| `src/**/*.py` | `src/app.py`, `src/x/y/app.py` | `lib/app.py` |
| `*|tests/**` | `src/t.py` | `tests/unit/t.py` |

## Errors

A malformed mask is reported with the position of the bad token, and dialogs show a caret under
it:

```
*.[py
  ^
unterminated '['
```

| Message | Cause |
|---|---|
| `unterminated '['` | a class is opened but never closed |
| `empty character class` | `[]` or `[!]` |
| `bad character range` | a range whose ends are reversed, such as `[z-a]` |
| `second '|'` | more than one exclude separator |
| `empty mask` | two separators in a row, or a separator at the start |
