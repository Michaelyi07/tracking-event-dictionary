# -*- coding: utf-8 -*-
"""Minimal, strict YAML subset parser (standard library only).

Supports exactly what event_dictionary.yaml uses:
  - mapping: `key: value`
  - sequence of mappings: `- key: value` with continued indented keys
  - scalars: double-quoted strings, booleans, integers, plain strings
  - comments and blank lines are ignored

Anything else (anchors, flow mappings, multiline blocks, tabs) raises
ValueError instead of being silently misparsed.
"""
from __future__ import annotations

import re
from typing import Any


def _scalar(text: str) -> Any:
    text = text.strip()
    if not text:
        return ""
    if text == "[]":
        return []
    if text == "{}":
        return {}
    if text[0] == '"' and text[-1] == '"' and len(text) >= 2:
        body = text[1:-1]
        return body.replace('\\"', '"').replace("\\\\", "\\")
    if text[0] == "'" and text[-1] == "'" and len(text) >= 2:
        return text[1:-1].replace("''", "'")
    low = text.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if re.fullmatch(r"-?\d+", text):
        return int(text)
    if re.fullmatch(r"[A-Za-z0-9_.:/-]+", text):
        return text
    raise ValueError(f"unsupported scalar: {text!r}")


def _strip_comment(line: str) -> str:
    out = []
    in_quote = None
    for ch in line:
        if in_quote:
            out.append(ch)
            if ch == in_quote:
                in_quote = None
        elif ch in ('"', "'"):
            in_quote = ch
            out.append(ch)
        elif ch == "#":
            break
        else:
            out.append(ch)
    return "".join(out).rstrip()


def parse(text: str) -> Any:
    lines = []
    for no, raw in enumerate(text.splitlines(), start=1):
        if "\t" in raw[:len(raw) - len(raw.lstrip())]:
            raise ValueError(f"line {no}: tab indentation is not allowed")
        cleaned = _strip_comment(raw)
        if not cleaned.strip():
            continue
        indent = len(cleaned) - len(cleaned.lstrip(" "))
        lines.append((no, indent, cleaned.strip()))

    pos = 0

    def parse_block(indent: int) -> Any:
        nonlocal pos
        if pos >= len(lines):
            return None
        if lines[pos][2].startswith("- "):
            items = []
            while pos < len(lines) and lines[pos][1] == indent and lines[pos][2].startswith("- "):
                _, _, content = lines[pos]
                pos += 1
                body = content[2:].strip()
                if ":" in body:
                    k, v = body.split(":", 1)
                    item: dict[str, Any] = {k.strip(): _scalar(v) if v.strip() else _nested(indent + 2)}
                    while pos < len(lines) and lines[pos][1] > indent:
                        sub_indent = lines[pos][1]
                        if lines[pos][2].startswith("- "):
                            key = k.strip()
                            if not isinstance(item.get(key), list):
                                item[key] = []
                            item[key].extend(parse_block(sub_indent))
                        else:
                            _, _, sub = lines[pos]
                            if ":" not in sub:
                                raise ValueError(f"unexpected line: {sub}")
                            sk, sv = sub.split(":", 1)
                            pos += 1
                            item[sk.strip()] = (_scalar(sv) if sv.strip() else _nested(sub_indent + 2))
                    items.append(item)
                else:
                    items.append(_scalar(body))
            return items
        result: dict[str, Any] = {}
        while pos < len(lines) and lines[pos][1] == indent and not lines[pos][2].startswith("- "):
            _, _, content = lines[pos]
            if ":" not in content:
                raise ValueError(f"line {pos}: expected key: value -> {content}")
            k, v = content.split(":", 1)
            pos += 1
            key = k.strip()
            if v.strip():
                result[key] = _scalar(v)
            else:
                result[key] = _nested(indent + 2)
        return result

    def _nested(child_indent: int) -> Any:
        nonlocal pos
        if pos >= len(lines) or lines[pos][1] < child_indent:
            return []
        return parse_block(lines[pos][1])

    result = parse_block(lines[0][1] if lines else 0)
    if pos != len(lines):
        raise ValueError(f"unparsed line: {lines[pos]}")
    return result


def load(path: str) -> Any:
    with open(path, "r", encoding="utf-8") as fh:
        return parse(fh.read())
