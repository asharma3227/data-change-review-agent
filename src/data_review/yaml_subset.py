"""A small, dependency-free reader for the YAML subset used by dbt property files.

Supported: block mappings and sequences at any consistent indentation
(including sequences written at the same column as their parent key),
flow sequences and mappings (``[a, b]``, ``{enforced: true}``), single and
double quoted scalars, literal/folded block scalars (``|`` and ``>``),
multi-line plain scalars and comments. Anchors, aliases, tags and multiple
documents are not interpreted. Plain scalars stay strings except
``true``/``false`` (booleans) and ``null``/``~``/empty (None).

The reader is deliberately lenient: lines it cannot interpret are skipped
rather than aborting a review.
"""
from __future__ import annotations

import re
from typing import Any

_KEY = re.compile(r"""^(?:"(?P<dq>[^"]*)"|'(?P<sq>[^']*)'|(?P<plain>[^\s#'"\[\]{},][^#]*?))\s*:(?:\s+|$)""")


def load(text: str) -> Any:
    """Parse ``text`` and return nested dicts, lists and scalars (None when empty)."""
    return _Parser(text).parse_document()


class _Parser:
    def __init__(self, text: str) -> None:
        self.lines = text.expandtabs(8).splitlines()
        self.index = 0

    def parse_document(self) -> Any:
        peek = self._peek()
        if peek is None:
            return None
        return self._node(peek[0])

    # -- line handling -------------------------------------------------
    def _peek(self) -> tuple[int, str] | None:
        while self.index < len(self.lines):
            raw = self.lines[self.index]
            content = raw.strip()
            if not content or content.startswith("#") or content in {"---", "..."}:
                self.index += 1
                continue
            return len(raw) - len(raw.lstrip(" ")), content
        return None

    @staticmethod
    def _is_sequence_entry(content: str) -> bool:
        return content == "-" or content.startswith("- ")

    # -- block structures ----------------------------------------------
    def _node(self, indent: int) -> Any:
        peek = self._peek()
        if peek is None or peek[0] < indent:
            return None
        current, content = peek
        if self._is_sequence_entry(content):
            return self._sequence(current)
        if _KEY.match(content):
            return self._mapping(current)
        self.index += 1
        return self._scalar(content, current - 1)

    def _sequence(self, indent: int) -> list[Any]:
        items: list[Any] = []
        while True:
            peek = self._peek()
            if peek is None or peek[0] != indent or not self._is_sequence_entry(peek[1]):
                return items
            self.index += 1
            content = peek[1]
            rest = content[1:].lstrip(" ")
            if not rest or rest.startswith("#"):
                child = self._peek()
                items.append(self._node(child[0]) if child and child[0] > indent else None)
            elif self._is_sequence_entry(rest) or _KEY.match(rest):
                # Compact nested node such as "- name: x": its keys line up with the text after the dash.
                item_indent = indent + len(content) - len(rest)
                self.lines[self.index - 1] = " " * item_indent + rest
                self.index -= 1
                items.append(self._node(item_indent))
            else:
                items.append(self._scalar(rest, indent))

    def _mapping(self, indent: int) -> dict[str, Any]:
        result: dict[str, Any] = {}
        while True:
            peek = self._peek()
            if peek is None or peek[0] != indent or self._is_sequence_entry(peek[1]):
                return result
            content = peek[1]
            match = _KEY.match(content)
            self.index += 1
            if not match:
                continue
            key = next(group for group in match.group("dq", "sq", "plain") if group is not None).strip()
            value = content[match.end():].strip()
            if value and not value.startswith("#"):
                result[key] = self._scalar(value, indent)
                continue
            child = self._peek()
            if child and child[0] > indent:
                result[key] = self._node(child[0])
            elif child and child[0] == indent and self._is_sequence_entry(child[1]):
                result[key] = self._sequence(indent)
            else:
                result[key] = None

    # -- scalars --------------------------------------------------------
    def _scalar(self, value: str, parent_indent: int) -> Any:
        """Parse an inline value; continuation lines must be indented deeper than ``parent_indent``."""
        if value[0] in "|>":
            return self._block_scalar(value, parent_indent)
        if value[0] in "[{":
            text = value
            # A closing bracket commonly sits at the same column as its key.
            while not _balanced(text) and self._continuation(parent_indent - 1):
                text += " " + self.lines[self.index].strip()
                self.index += 1
            return _flow(text)
        if value[0] in "\"'":
            text = value
            while _closing_quote(text) is None and self._continuation(parent_indent):
                text += " " + self.lines[self.index].strip()
                self.index += 1
            return _quoted(text)
        parts = [_strip_comment(value)]
        while self._continuation(parent_indent) and not self.lines[self.index].strip().startswith("#"):
            parts.append(_strip_comment(self.lines[self.index].strip()))
            self.index += 1
        return _plain(" ".join(part for part in parts if part))

    def _continuation(self, parent_indent: int) -> bool:
        if self.index >= len(self.lines):
            return False
        line = self.lines[self.index]
        return bool(line.strip()) and len(line) - len(line.lstrip(" ")) > parent_indent

    def _block_scalar(self, header: str, parent_indent: int) -> str:
        style, chomping = header[0], "".join(char for char in header[1:] if char in "+-")
        collected: list[str] = []
        block_indent: int | None = None
        while self.index < len(self.lines):
            line = self.lines[self.index]
            if line.strip():
                indent = len(line) - len(line.lstrip(" "))
                if indent <= parent_indent:
                    break
                block_indent = indent if block_indent is None else block_indent
                if indent < block_indent:
                    break
                collected.append(line[block_indent:])
            else:
                collected.append("")
            self.index += 1
        while collected and not collected[-1]:
            collected.pop()
        if style == "|":
            text = "\n".join(collected)
        else:
            text, previous_blank = "", True
            for line in collected:
                if not line:
                    text, previous_blank = text + "\n", True
                else:
                    text, previous_blank = text + ("" if previous_blank else " ") + line, False
        if chomping == "-" or not text:
            return text
        return text + "\n"


def _strip_comment(text: str) -> str:
    match = re.search(r"\s#", text)
    return (text[:match.start()] if match else text).strip()


def _plain(text: str) -> Any:
    lowered = text.lower()
    if lowered in {"", "~", "null"}:
        return None
    if lowered in {"true", "false"}:
        return lowered == "true"
    return text


def _closing_quote(text: str) -> int | None:
    quote, index = text[0], 1
    while index < len(text):
        char = text[index]
        if quote == "'" and char == "'":
            if text[index + 1:index + 2] == "'":
                index += 2
                continue
            return index
        if quote == '"' and char == "\\":
            index += 2
            continue
        if quote == '"' and char == '"':
            return index
        index += 1
    return None


def _quoted(text: str) -> str:
    end = _closing_quote(text)
    body = text[1:end] if end is not None else text[1:]
    if text[0] == "'":
        return body.replace("''", "'")
    return re.sub(r'\\(["\\/nt])', lambda match: {"n": "\n", "t": "\t"}.get(match.group(1), match.group(1)), body)


def _balanced(text: str) -> bool:
    depth, quote = 0, None
    for char in text:
        if quote:
            quote = None if char == quote else quote
        elif char in "\"'":
            quote = char
        elif char in "[{":
            depth += 1
        elif char in "]}":
            depth -= 1
    return depth <= 0


def _flow(text: str) -> Any:
    try:
        value, _ = _FlowReader(text).value(0)
    except (IndexError, ValueError):
        return text
    return value


class _FlowReader:
    def __init__(self, text: str) -> None:
        self.text = text

    def _skip(self, index: int) -> int:
        while index < len(self.text) and self.text[index] in " \t":
            index += 1
        return index

    def value(self, index: int) -> tuple[Any, int]:
        index = self._skip(index)
        char = self.text[index]
        if char == "[":
            return self._collection(index + 1, "]", mapping=False)
        if char == "{":
            return self._collection(index + 1, "}", mapping=True)
        if char in "\"'":
            end = _closing_quote(self.text[index:])
            if end is None:
                raise ValueError("unterminated quote")
            return _quoted(self.text[index:index + end + 1]), index + end + 1
        end = index
        while end < len(self.text) and self.text[end] not in ",]}" and not (
            self.text[end] == ":" and (end + 1 == len(self.text) or self.text[end + 1] in " ,]}")
        ):
            end += 1
        return _plain(self.text[index:end].strip()), end

    def _collection(self, index: int, closing: str, *, mapping: bool) -> tuple[Any, int]:
        items: list[Any] = []
        pairs: dict[str, Any] = {}
        while True:
            index = self._skip(index)
            if self.text[index] == closing:
                return (pairs if mapping else items), index + 1
            key, index = self.value(index)
            index = self._skip(index)
            if index < len(self.text) and self.text[index] == ":":
                item, index = self.value(index + 1)
                if mapping:
                    pairs[str(key)] = item
                else:
                    items.append({str(key): item})
            elif mapping:
                pairs[str(key)] = None
            else:
                items.append(key)
            index = self._skip(index)
            if self.text[index] == ",":
                index += 1
            elif self.text[index] != closing:
                raise ValueError("unexpected character in flow collection")
