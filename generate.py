#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate Markdown docs, TypeScript .d.ts and JSON Schema from event_dictionary.yaml.

Usage:
  python generate.py [--dict track/event_dictionary.yaml] [--out-dir .]
  python generate.py --check   # regenerate in memory and compare to committed files

Exit codes: 0 = ok, 1 = validation failure / drift.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

if sys.stdout is not None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, str(Path(__file__).resolve().parent))
from src.validator import validate_dictionary  # noqa: E402
from src.yaml_lite import load  # noqa: E402

ROOT = Path(__file__).resolve().parent
DEFAULT_DICT = ROOT / "track" / "event_dictionary.yaml"
OUT_DOC = ROOT / "docs" / "event_dictionary.md"
OUT_TS = ROOT / "types" / "event_dictionary.d.ts"
OUT_JSON = ROOT / "schema" / "event_dictionary.schema.json"

TS_TYPES = {"string": "string", "integer": "number", "number": "number", "boolean": "boolean"}


def load_dictionary(path: Path, previous_path: Path | None = None) -> dict[str, Any]:
    doc = load(str(path))
    previous = load(str(previous_path)) if previous_path else None
    errors = validate_dictionary(doc, previous=previous)
    if errors:
        msg = "\n".join(f"  - {e}" for e in errors)
        raise SystemExit(f"dictionary validation FAILED ({len(errors)} error(s)):\n{msg}")
    return doc


def render_markdown(doc: dict[str, Any]) -> str:
    lines = [
        "# Tracking Event Dictionary — 13 Core Events",
        "",
        f"schema_version: {doc['schema_version']} | owner: {doc['dictionary_owner']}",
        "",
        "All data fictional. Personal-information fields are forbidden; "
        "search keywords are allowed.",
        "",
        "| Event | Description | Trigger | Page | Auto | Owner | Reviewer | Version | Status |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for ev in doc["events"]:
        lines.append("| {name} | {description} | {trigger} | {page} | {auto} | {owner} | {reviewer} | {version} | {status} |".format(
            name=ev["name"], description=ev["description"].replace("|", "\\|"),
            trigger=ev["trigger_timing"].replace("|", "\\|"),
            page=ev["page_location"], auto="yes" if ev["auto_collected"] else "no",
            owner=ev["owner"], reviewer=ev["reviewer"], version=ev["version"],
            status=ev["status"]))
    lines += ["", "## Property schemas", ""]
    for ev in doc["events"]:
        lines += [f"### {ev['name']}", "", f"status: {ev['status']} | version: {ev['version']}", ""]
        if not ev["props"]:
            lines += ["_No properties._", ""]
            continue
        lines += ["| Field | Type | Required | Description |", "|---|---|---|---|"]
        for p in ev["props"]:
            req = "yes" if p["required"] else "no"
            desc = p["description"].replace("|", "\\|")
            lines.append(f"| {p['field']} | {p['type']} | {req} | {desc} |")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _to_camel(name: str) -> str:
    """snake_case -> PascalCase for TypeScript interface names."""
    return "".join(part[:1].upper() + part[1:] for part in name.split("_") if part)


def render_types(doc: dict[str, Any]) -> str:
    lines = [
        "// Generated from track/event_dictionary.yaml — do not edit by hand.",
        "// SDK compile-time validation of event names and property shapes.",
        "",
        "export type TrackingEventName =",
    ]
    names = [ev["name"] for ev in doc["events"]]
    for i, name in enumerate(names):
        suffix = ";" if i == len(names) - 1 else ""
        lines.append(f"  | '{name}'{suffix}")
    lines += ["", "// No index signature: unknown props (incl. personal-info fields) are rejected.",
              "export interface TrackingEventPropsBase {}", ""]
    for ev in doc["events"]:
        iface = f"Tracking{_to_camel(ev['name'])}Props"
        lines.append(f"export interface {iface} extends TrackingEventPropsBase {{")
        for p in ev["props"]:
            optional = "" if p["required"] else "?"
            lines.append(f"  {p['field']}{optional}: {TS_TYPES[p['type']]};")
        lines += ["}", ""]
    lines += [
        "export interface TrackingEventMap {",
    ]
    for ev in doc["events"]:
        lines.append(f"  '{ev['name']}': Tracking{_to_camel(ev['name'])}Props;")
    lines += ["}", ""]
    lines += [
        "export type TrackingEvent<K extends TrackingEventName = TrackingEventName> = {",
        "  name: K;",
        "  props: TrackingEventMap[K];",
        "};",
        "",
    ]
    return "\n".join(lines)


def render_json_schema(doc: dict[str, Any]) -> str:
    definitions: dict[str, Any] = {}
    for ev in doc["events"]:
        properties = {}
        required = []
        for p in ev["props"]:
            properties[p["field"]] = {
                "type": p["type"] if p["type"] != "integer" else "integer",
                "description": p["description"],
            }
            if p["required"]:
                required.append(p["field"])
        definitions[ev["name"]] = {
            "type": "object",
            "properties": properties,
            "required": required,
            "additionalProperties": False,
        }
    schema = {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "title": "Tracking Event Payloads",
        "description": "Server-side validation of the first 13 core tracking events. Generated from event_dictionary.yaml.",
        "oneOf": [
            {
                "type": "object",
                "properties": {
                    "name": {"const": name},
                    "props": {"$ref": f"#/definitions/{name}"},
                },
                "required": ["name", "props"],
                "additionalProperties": False,
            }
            for name in sorted(definitions)
        ],
        "definitions": definitions,
    }
    return json.dumps(schema, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def generate(doc: dict[str, Any]) -> dict[Path, str]:
    return {
        OUT_DOC: render_markdown(doc),
        OUT_TS: render_types(doc),
        OUT_JSON: render_json_schema(doc),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dict", default=str(DEFAULT_DICT))
    ap.add_argument("--previous", default=None,
                    help="previous dictionary YAML; enables review+version-monotonic checks")
    ap.add_argument("--check", action="store_true", help="compare generated content with committed files")
    ap.add_argument("--out-dir", default=None,
                    help="write artifacts under this directory (default: repo root; tests use tmp to avoid mutating committed files)")
    args = ap.parse_args()

    doc = load_dictionary(Path(args.dict), Path(args.previous) if args.previous else None)
    outputs = generate(doc)
    out_root = Path(args.out_dir).resolve() if args.out_dir else ROOT
    problems = []
    for path, content in outputs.items():
        target = out_root / path.relative_to(ROOT)
        if args.check:
            if not target.exists():
                problems.append(f"missing generated file: {path.relative_to(ROOT)}")
            elif target.read_text(encoding="utf-8") != content:
                problems.append(f"drift in {path.relative_to(ROOT)}: regenerate and commit")
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8", newline="\n")
            print(f"wrote {target.relative_to(out_root)}")
    if problems:
        for p in problems:
            print("ERROR:", p)
        return 1
    print(f"OK: {len(outputs)} artifacts validated" + (" (check mode)" if args.check else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
