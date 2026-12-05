# -*- coding: utf-8 -*-
"""Tests mapped to acceptance criteria and proposal commitments.

AC1: dictionary contains 13 events, each with a props schema.
AC2: generator outputs Markdown + .d.ts; CI generated results == repo files.
AC3: generator throws on personal-info blacklist field name.
Extra: 9 required fields, golden 13 names+props, review/version monotonic,
JSON Schema artifact, deterministic generation, tsc optional negative test.
"""
from __future__ import annotations

import copy
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from generate import (  # noqa: E402
    OUT_DOC, OUT_JSON, OUT_TS, generate, load_dictionary,
)
from src.validator import (  # noqa: E402
    PERSONAL_INFO_BLACKLIST, REQUIRED_EVENT_FIELDS,
    REQUIRED_PROP_FIELDS, blacklist_hit, normalize_field, validate_dictionary,
)
from src.yaml_lite import load  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DICT_PATH = ROOT / "track" / "event_dictionary.yaml"
DOC = load_dictionary(DICT_PATH)

# Independent golden list written from the ORDER TEXT, not imported from the
# implementation. Props are exactly those named in the order; empty for the
# four leading events that have no listed props.
GOLDEN_EVENTS: dict[str, tuple[str, ...]] = {
    "app_launch": (),
    "page_view": (),
    "auth_success": (),
    "auth_apply": (),
    "resource_view": ("item_id", "from"),
    "resource_publish": ("item_id", "kind"),
    "connect_request": ("item_id",),
    "event_view": ("event_id",),
    "event_register": ("event_id", "signup_state"),
    "event_checkin": ("event_id", "method"),
    "faq_ask": ("question_len", "hit_faq"),
    "faq_feedback": ("answer_id", "useful"),
    "share": ("page", "target_type", "target_id"),
}


# --- AC1 -------------------------------------------------------------------
def test_ac1_thirteen_events_each_with_props_schema():
    assert len(DOC["events"]) == 13
    for ev in DOC["events"]:
        assert "props" in ev, ev["name"]
        assert isinstance(ev["props"], list), ev["name"]
        for p in ev["props"]:
            assert all(k in p for k in REQUIRED_PROP_FIELDS), (ev["name"], p)
    assert validate_dictionary(DOC) == []


def test_ac1_every_event_has_nine_required_fields():
    for ev in DOC["events"]:
        missing = [f for f in REQUIRED_EVENT_FIELDS if f not in ev]
        assert missing == [], (ev["name"], missing)


# --- AC2 -------------------------------------------------------------------
def test_ac2_generator_outputs_markdown_and_dts():
    out = generate(DOC)
    assert set(out) == {OUT_DOC, OUT_TS, OUT_JSON}
    md = out[OUT_DOC]
    assert md.startswith("# Tracking Event Dictionary")
    assert "| Field | Type | Required | Description |" in md
    dts = out[OUT_TS]
    assert "export type TrackingEventName" in dts
    assert "export interface TrackingEventMap" in dts
    for name in GOLDEN_EVENTS:
        assert f"'{name}'" in dts


def test_ac2_ci_generated_results_match_repo_files():
    out = generate(DOC)
    for path, expected in out.items():
        assert path.exists(), f"missing committed artifact: {path.name}"
        assert path.read_text(encoding="utf-8") == expected, f"drift in {path.name}"


def test_ac2_generator_check_mode_exit_zero():
    r = subprocess.run([sys.executable, "generate.py", "--check"],
                       cwd=str(ROOT), capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_ac2_drift_detected_when_artifact_stale(tmp_path):
    """Reverse check: corrupting a committed artifact must fail --check."""
    # Work on a temp copy of the whole repo tree so the real artifacts stay clean.
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        troot = Path(td)
        shutil.copytree(ROOT / "track", troot / "track")
        shutil.copytree(ROOT / "src", troot / "src")
        shutil.copy2(ROOT / "generate.py", troot / "generate.py")
        for sub in ("docs", "types", "schema"):
            shutil.copytree(ROOT / sub, troot / sub)
        stale = troot / "docs" / "event_dictionary.md"
        stale.write_text(stale.read_text(encoding="utf-8") + "\nSTALE MARKER\n", encoding="utf-8")
        r = subprocess.run([sys.executable, "generate.py", "--check"],
                           cwd=str(troot), capture_output=True, text=True)
        assert r.returncode == 1
        assert "drift" in r.stdout.lower()


# --- AC3 -------------------------------------------------------------------
def test_ac3_blacklist_rejects_injected_personal_field(tmp_path):
    raw = DICT_PATH.read_text(encoding="utf-8")
    # Inject a personal-info prop at the head of resource_view.props.
    anchor = '  - name: resource_view\n'
    idx = raw.index(anchor)
    props_idx = raw.index('    props:\n', idx)
    injected = (raw[:props_idx + len('    props:\n')] +
                '      - field: phone\n        type: string\n        required: false\n        description: "bad"\n' +
                raw[props_idx + len('    props:\n'):])
    assert injected != raw
    bad = tmp_path / "bad_dictionary.yaml"
    bad.write_text(injected, encoding="utf-8")
    r = subprocess.run([sys.executable, "generate.py", "--dict", str(bad)],
                       cwd=str(ROOT), capture_output=True, text=True)
    assert r.returncode != 0
    assert "PERSONAL_INFO_BLACKLIST" in r.stdout + r.stderr
    assert "resource_view.props[0]" in r.stdout + r.stderr


@pytest.mark.parametrize("field", sorted(PERSONAL_INFO_BLACKLIST))
def test_ac3_blacklist_normalization(field):
    # Each canonical token must be rejected after normalization.
    assert blacklist_hit(field) is not None


@pytest.mark.parametrize("field", [
    "phone_number", "mobile_no", "customer_name", "user_full_name",
    "email_address", "id_card_no", "contact_telephone",
    "bank_account_number", "home_address",
])
def test_ac3_blacklist_variants_rejected(field):
    """snake_case variants with prefixes/suffixes must be blocked (BLOCKER fix)."""
    assert blacklist_hit(field) is not None, f"{field} not blocked"
    doc = copy.deepcopy(DOC)
    doc["events"][4]["props"].append({  # resource_view has a props list
        "field": field, "type": "string", "required": False,
        "description": "should be blocked",
    })
    errors = validate_dictionary(doc)
    assert any("PERSONAL_INFO_BLACKLIST" in e and field in e for e in errors), errors


@pytest.mark.parametrize("field", [
    "phone-number", "PhoneNumber", "realName", "emailAddr", "idNumber",
])
def test_ac3_blacklist_non_snake_variants_detected(field):
    """Non-snake_case personal fields are caught by normalization even if the
    generator's snake_case check would reject them first."""
    assert blacklist_hit(field) is not None, f"{field} not blocked"


@pytest.mark.parametrize("field", [
    "item_id", "event_id", "answer_id", "target_id", "page", "from",
    "question_len", "hit_faq", "signup_state", "target_type",
])
def test_ac3_legitimate_core_fields_not_false_positive(field):
    """No false positives on the exact fields the order requires."""
    assert blacklist_hit(field) is None, f"false positive on {field}"


def test_ac3_search_keyword_explicitly_allowed():
    doc = copy.deepcopy(DOC)
    ev = doc["events"][0]
    ev["props"].append({
        "field": "search_keyword", "type": "string", "required": False,
        "description": "搜索关键词（允许）",
    })
    assert validate_dictionary(doc) == []


# --- extra guards ----------------------------------------------------------
def test_golden_13_events_and_exact_props():
    got = {ev["name"]: {p["field"] for p in ev["props"]} for ev in DOC["events"]}
    assert set(got) == set(GOLDEN_EVENTS)
    for name, props in GOLDEN_EVENTS.items():
        assert set(props) == got[name], (name, props, got[name])


def test_review_and_version_monotonic_via_cli(tmp_path):
    """Exercise the REAL generator CLI path with --previous (not a direct
    validator call), proving review+version rules are enforced in production."""
    prev = copy.deepcopy(DOC)
    for ev in prev["events"]:
        ev["version"] = 1
    prev_path = tmp_path / "previous.yaml"
    prev_path.write_text(_dump_yaml_lite(prev), encoding="utf-8")

    bad = copy.deepcopy(DOC)
    bad["events"][0]["version"] = 1  # unchanged -> must fail
    bad_path = tmp_path / "bad.yaml"
    bad_path.write_text(_dump_yaml_lite(bad), encoding="utf-8")
    r = subprocess.run([sys.executable, "generate.py", "--dict", str(bad_path),
                        "--previous", str(prev_path)],
                       cwd=str(ROOT), capture_output=True, text=True)
    assert r.returncode != 0
    assert "version must increase" in r.stdout + r.stderr

    good = copy.deepcopy(DOC)
    for ev in good["events"]:  # all events bumped -> must pass
        ev["version"] = 2
    good_path = tmp_path / "good.yaml"
    good_path.write_text(_dump_yaml_lite(good), encoding="utf-8")
    out_dir = tmp_path / "generated"
    r2 = subprocess.run([sys.executable, "generate.py", "--dict", str(good_path),
                         "--previous", str(prev_path), "--out-dir", str(out_dir)],
                        cwd=str(ROOT), capture_output=True, text=True)
    assert r2.returncode == 0, r2.stdout + r2.stderr


def _dump_yaml_lite(doc: dict) -> str:
    """Serialize a dictionary dict back to the YAML subset the parser reads."""
    lines = [f"schema_version: \"{doc['schema_version']}\"",
             f"dictionary_owner: \"{doc['dictionary_owner']}\"", "events:"]
    for ev in doc["events"]:
        lines.append(f"  - name: {ev['name']}")
        for key in ("description", "trigger_timing", "page_location", "owner", "reviewer"):
            lines.append(f"    {key}: \"{ev[key]}\"")
        lines.append(f"    auto_collected: {'true' if ev['auto_collected'] else 'false'}")
        if not ev["props"]:
            lines.append("    props: []")
        else:
            lines.append("    props:")
            for p in ev["props"]:
                lines.append(f"      - field: {p['field']}")
                lines.append(f"        type: {p['type']}")
                lines.append(f"        required: {'true' if p['required'] else 'false'}")
                lines.append(f"        description: \"{p['description']}\"")
        lines.append(f"    version: {ev['version']}")
        lines.append(f"    status: {ev['status']}")
    return "\n".join(lines) + "\n"


def test_json_schema_artifact_valid():
    schema = json.loads(OUT_JSON.read_text(encoding="utf-8"))
    assert schema["$schema"] == "http://json-schema.org/draft-07/schema#"
    assert len(schema["oneOf"]) == 13
    assert len(schema["definitions"]) == 13
    for name in GOLDEN_EVENTS:
        assert name in schema["definitions"]


def test_generator_deterministic():
    a = generate(DOC)
    b = generate(load_dictionary(DICT_PATH))
    assert a == b


def test_no_personal_info_in_dictionary_text():
    raw = DICT_PATH.read_text(encoding="utf-8").lower()
    for token in ("phone", "mobile", "id_card", "id card", "real_name", "email", "passport"):
        assert token not in raw, token


def _tsc_cmd() -> list[str]:
    """Use the project-local tsc installed from package.json (devDependency)."""
    local = ROOT / "node_modules" / "typescript" / "bin" / "tsc"
    if local.exists():
        return _node_cmd(str(local))
    raise AssertionError("tsc not installed: run npm install --registry=https://registry.npmmirror.com")


def _node_cmd(script: str) -> list[str]:
    node = shutil.which("node")
    assert node, "node runtime required for tsc"
    return [node, script]


def test_dts_type_declaration_enables_negative_check():
    """The generated .d.ts assigns number/boolean types so a wrong-typed
    prop (e.g. question_len as string) is rejected at compile time."""
    dts = OUT_TS.read_text(encoding="utf-8")
    assert "  question_len: number;" in dts
    assert "  hit_faq: boolean;" in dts
    assert "  useful: boolean;" in dts
    assert "export interface TrackingFaqAskProps" in dts
    assert "props: TrackingEventMap[K];" in dts


def test_tsc_positive_compile_ok(tmp_path):
    """A correctly typed event must compile with the generated .d.ts."""
    (tmp_path / "types.d.ts").write_text(OUT_TS.read_text(encoding="utf-8"), encoding="utf-8")
    good = tmp_path / "good.ts"
    good.write_text(
        'import type { TrackingEvent } from "./types";\n'
        'const e: TrackingEvent<"faq_ask"> = { name: "faq_ask", props: { question_len: 8, hit_faq: true } };\n'
        'void e;\n',
        encoding="utf-8",
    )
    r = subprocess.run(_tsc_cmd() + ["--noEmit", "--strict", str(good)],
                       cwd=str(tmp_path), capture_output=True, text=True)
    assert r.returncode == 0, f"valid sample must compile: {r.stdout} {r.stderr}"


def test_tsc_negative_type_check(tmp_path):
    """A wrong-typed prop must be REJECTED specifically for a type mismatch,
    not for an unrelated reason (e.g. missing module)."""
    (tmp_path / "types.d.ts").write_text(OUT_TS.read_text(encoding="utf-8"), encoding="utf-8")
    bad = tmp_path / "bad.ts"
    bad.write_text(
        'import type { TrackingEvent } from "./types";\n'
        'const e: TrackingEvent<"faq_ask"> = { name: "faq_ask", props: { question_len: "wrong", hit_faq: true } };\n'
        'void e;\n',
        encoding="utf-8",
    )
    r = subprocess.run(_tsc_cmd() + ["--noEmit", "--strict", str(bad)],
                       cwd=str(tmp_path), capture_output=True, text=True)
    combined = r.stdout + r.stderr
    assert r.returncode != 0, "wrong-typed prop must be rejected"
    assert "TS2322" in combined, combined
    assert "string" in combined and "number" in combined, combined


def test_tsc_rejects_extra_personal_prop(tmp_path):
    """No index signature: an undeclared `phone` prop fails compilation,
    giving a second layer of defence beyond the generator blacklist."""
    (tmp_path / "types.d.ts").write_text(OUT_TS.read_text(encoding="utf-8"), encoding="utf-8")
    bad = tmp_path / "bad.ts"
    bad.write_text(
        'import type { TrackingEvent } from "./types";\n'
        'const e: TrackingEvent<"faq_ask"> = { name: "faq_ask", props: { question_len: 8, hit_faq: true, phone: "x" } };\n'
        'void e;\n',
        encoding="utf-8",
    )
    r = subprocess.run(_tsc_cmd() + ["--noEmit", "--strict", str(bad)],
                       cwd=str(tmp_path), capture_output=True, text=True)
    combined = r.stdout + r.stderr
    assert r.returncode != 0
    assert "TS2353" in combined or "TS2322" in combined, combined
    assert "phone" in combined, combined
