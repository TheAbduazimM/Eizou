"""Dynamic JavaScript-based localization loader for the langs/ folder.

Any `.js` (or `.json`) file placed in `langs/` (e.g., `langs/fr.js`) is
automatically discovered and loaded. Supported JS formats include:
  - export default { ... };
  - module.exports = { ... };
  - const lang = { ... };
  - plain JSON { ... }
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class LanguageInfo:
    code: str
    name: str
    path: Path


def _strip_js_comments_and_normalize(source: str) -> str:
    """Convert a JS object literal into valid JSON while preserving string contents."""
    # Remove UTF-8 BOM if present
    source = source.lstrip("\ufeff")

    # Pass 1: Tokenize strings, comments, and raw code so URLs like https:// stay intact
    out: list[str] = []
    i = 0
    n = len(source)

    while i < n:
        ch = source[i]

        # Line comment //
        if ch == "/" and i + 1 < n and source[i + 1] == "/":
            i += 2
            while i < n and source[i] not in ("\n", "\r"):
                i += 1
            continue

        # Block comment /* ... */
        if ch == "/" and i + 1 < n and source[i + 1] == "*":
            i += 2
            while i + 1 < n and not (source[i] == "*" and source[i + 1] == "/"):
                i += 1
            i += 2
            continue

        # String literal ("...", '...', or `...`)
        if ch in ('"', "'", "`"):
            quote = ch
            i += 1
            buf: list[str] = []
            while i < n:
                c = source[i]
                if c == "\\" and i + 1 < n:
                    nxt = source[i + 1]
                    if quote == "'" and nxt == "'":
                        buf.append("'")
                    elif quote == "`" and nxt == "`":
                        buf.append("`")
                    elif nxt == "\n":
                        pass
                    else:
                        buf.append("\\" + nxt)
                    i += 2
                    continue
                if c == quote:
                    i += 1
                    break
                if c == '"' and quote != '"':
                    buf.append('\\"')
                elif c == "\n" and quote == "`":
                    buf.append("\\n")
                elif c == "\r" and quote == "`":
                    pass
                else:
                    buf.append(c)
                i += 1
            out.append('"' + "".join(buf) + '"')
            continue

        out.append(ch)
        i += 1

    cleaned = "".join(out)

    # Extract outermost { ... } block (strips export default / module.exports / etc.)
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1 or end < start:
        raise ValueError("No JavaScript object literal `{ ... }` found.")
    body = cleaned[start : end + 1]

    # Quote unquoted JS identifier keys (only outside strings)
    # Match keys after `{` or `,` followed by optional whitespace and identifier + `:`
    tokens: list[str] = []
    idx = 0
    m_len = len(body)
    while idx < m_len:
        c = body[idx]
        if c == '"':
            j = idx + 1
            while j < m_len:
                if body[j] == "\\":
                    j += 2
                    continue
                if body[j] == '"':
                    j += 1
                    break
                j += 1
            tokens.append(body[idx:j])
            idx = j
            continue
        # Check for unquoted key after { or ,
        if c in ("{", ","):
            tokens.append(c)
            idx += 1
            m = re.match(r"(\s*)([A-Za-z_$][A-Za-z0-9_$-]*)(\s*:)", body[idx:])
            if m:
                tokens.append(f'{m.group(1)}"{m.group(2)}"{m.group(3)}')
                idx += m.end()
            continue
        tokens.append(c)
        idx += 1

    normalized = "".join(tokens)

    # Remove trailing commas before `}` or `]` outside strings
    result: list[str] = []
    idx = 0
    m_len = len(normalized)
    while idx < m_len:
        c = normalized[idx]
        if c == '"':
            j = idx + 1
            while j < m_len:
                if normalized[j] == "\\":
                    j += 2
                    continue
                if normalized[j] == '"':
                    j += 1
                    break
                j += 1
            result.append(normalized[idx:j])
            idx = j
            continue
        if c == ",":
            k = idx + 1
            while k < m_len and normalized[k] in " \t\r\n":
                k += 1
            if k < m_len and normalized[k] in ("}", "]"):
                idx += 1
                continue
        result.append(c)
        idx += 1

    return "".join(result)


def parse_js_lang_file(path: Path) -> dict[str, Any]:
    """Read and parse a `.js` or `.json` localization file."""
    raw = path.read_text(encoding="utf-8")
    json_str = _strip_js_comments_and_normalize(raw)
    data = json.loads(json_str)
    if not isinstance(data, dict):
        raise ValueError(f"Expected object at root of {path.name}")
    return data


class LocalizationManager:
    """Discovers and manages language packs from the `langs/` directory."""

    DEFAULT_ORDER = ("ru", "en", "uz")

    def __init__(self, langs_dir: Path, initial_lang: str = "ru") -> None:
        self.langs_dir = langs_dir
        self._packs: dict[str, dict[str, Any]] = {}
        self._infos: dict[str, LanguageInfo] = {}
        self._current_code: str = initial_lang
        self.reload()
        if initial_lang in self._packs:
            self._current_code = initial_lang
        elif "ru" in self._packs:
            self._current_code = "ru"
        elif "en" in self._packs:
            self._current_code = "en"
        elif self._packs:
            self._current_code = next(iter(self._packs))

    def reload(self) -> list[LanguageInfo]:
        """Rescan `langs/` for all `.js` and `.json` files."""
        self._packs.clear()
        self._infos.clear()

        if not self.langs_dir.exists():
            return []

        files = sorted(
            [
                p
                for p in self.langs_dir.iterdir()
                if p.is_file() and p.suffix.lower() in (".js", ".json")
            ],
            key=lambda p: p.stem.lower(),
        )

        for path in files:
            try:
                data = parse_js_lang_file(path)
            except Exception as exc:
                print(f"[i18n] Skipping invalid language file {path.name}: {exc}")
                continue

            meta = data.get("_meta") if isinstance(data.get("_meta"), dict) else {}
            code = str(meta.get("code") or path.stem).strip().lower()
            default_label = f"{path.stem.upper()} [{code.upper()}]"
            name = str(
                meta.get("name")
                or data.get("language_name")
                or default_label
            ).strip()

            self._packs[code] = data
            self._infos[code] = LanguageInfo(code=code, name=name, path=path)

        if self._current_code not in self._packs and self._packs:
            self._current_code = (
                "ru"
                if "ru" in self._packs
                else ("en" if "en" in self._packs else next(iter(self._packs)))
            )

        return self.available_languages()

    def available_languages(self) -> list[LanguageInfo]:
        """Return languages with built-ins first, followed by user-added files."""
        def sort_key(info: LanguageInfo) -> tuple[int, str]:
            if info.code in self.DEFAULT_ORDER:
                return (0, str(self.DEFAULT_ORDER.index(info.code)))
            return (1, info.name.lower())

        return sorted(self._infos.values(), key=sort_key)

    @property
    def current_code(self) -> str:
        return self._current_code

    def set_language(self, code: str) -> bool:
        code = code.strip().lower()
        if code in self._packs:
            self._current_code = code
            return True
        return False

    def t(self, key: str, **kwargs: Any) -> str:
        """Translate a key using active pack -> en -> ru -> raw key fallback."""
        value = None
        for code in (self._current_code, "en", "ru"):
            pack = self._packs.get(code)
            if pack and key in pack and isinstance(pack[key], str):
                value = pack[key]
                break

        if value is None:
            value = key

        if kwargs:
            try:
                return value.format(**kwargs)
            except Exception:
                return value
        return value
