# -*- coding: utf-8 -*-
"""Validation for the tracking event dictionary.

Rules:
  - every event carries all 9 required dictionary fields
  - the first batch is exactly the 13 named core events with their props
  - field-name blacklist blocks personal-information fields (normalized)
  - search keyword fields are explicitly allowed
  - event add/modify requires data-administrator review + monotonic version
"""
from __future__ import annotations

import re
from typing import Any

REQUIRED_EVENT_FIELDS = (
    "name", "description", "trigger_timing", "page_location",
    "auto_collected", "props", "owner", "version", "status",
)
REQUIRED_PROP_FIELDS = ("field", "type", "required", "description")

# 13 core events and their required props (exact names from the order).
CORE_EVENTS: dict[str, tuple[str, ...]] = {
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

# Normalized field names that must never appear (personal information).
PERSONAL_INFO_BLACKLIST = frozenset({
    "phone", "mobile", "telephone", "tel", "idnumber", "idcard", "idno",
    "name", "realname", "fullname", "username", "email", "mail", "address",
    "birthday", "gender", "idcardnumber", "passport", "bankaccount",
})
# Explicitly allowed even though they look like free text.
EXPLICIT_ALLOWLIST = frozenset({
    "search_keyword", "searchkey", "keyword", "question_len", "question",
})

ALLOWED_TYPES = frozenset({"string", "integer", "number", "boolean"})
ALLOWED_STATUS = frozenset({"active", "deprecated"})


def normalize_field(name: str) -> str:
    """Lowercase and strip separators so phone_number / phone-number collide."""
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


# Modifiers that legitimately extend a blacklist token (phone_number,
# id_card_no, email_address). A token followed/preceded by any other text
# (e.g. "username") is NOT treated as a hit.
_TOKEN_MODIFIERS = frozenset({
    "no", "num", "number", "id", "card", "addr", "address", "mail",
    "value", "code", "text", "str", "string", "info", "data",
})


def _segment_hits_token(segment: str) -> str | None:
    """Match a single snake_case segment against blacklist tokens.

    True hits: segment == token, or token + modifier words
    (phone_number -> phone+number, idnumber -> id+number).
    False: token embedded as part of a larger unrelated word (username).
    """
    if segment in EXPLICIT_ALLOWLIST:
        return None
    if segment in PERSONAL_INFO_BLACKLIST:
        return segment
    for token in PERSONAL_INFO_BLACKLIST:
        if not segment.startswith(token):
            continue
        tail = segment[len(token):]
        # Split the tail into recognizable modifier words (idnumber -> id+number).
        rest = tail
        while rest:
            # Longest modifier first: "number" must win over "no".
            found = next((m for m in sorted(_TOKEN_MODIFIERS, key=len, reverse=True)
                          if rest.startswith(m)), None)
            if found is None:
                break
            rest = rest[len(found):]
        if not rest:
            return token
    return None


def blacklist_hit(field_name: str) -> str | None:
    """Return the matched personal-info token, or None.

    Token matching is done segment-by-segment (snake_case word boundaries),
    so variants like phone_number / customer_name / email_address / id-card-no
    are caught while legitimate ids (item_id, event_id) and unrelated words
    (username) are not falsely blocked.
    """
    if normalize_field(field_name) in EXPLICIT_ALLOWLIST:
        return None
    raw = str(field_name).lower()
    segments = [normalize_field(seg) for seg in re.split(r"[^a-z0-9]+", raw) if seg]
    for seg in segments:
        hit = _segment_hits_token(seg)
        if hit:
            return hit
    # Also catch concatenated variants such as id_card_no -> idcardno by
    # checking adjacent segment joins.
    for i in range(len(segments) - 1):
        hit = _segment_hits_token(segments[i] + segments[i + 1])
        if hit:
            return hit
    return None


def validate_dictionary(doc: dict[str, Any], previous: dict[str, Any] | None = None) -> list[str]:
    """Return a list of errors; empty list means valid."""
    errors: list[str] = []
    events = doc.get("events")
    if not isinstance(events, list):
        return ["top-level 'events' must be a list"]
    if len(events) != 13:
        errors.append(f"expected 13 events, got {len(events)}")
    seen: set[str] = set()
    for idx, ev in enumerate(events):
        label = ev.get("name", f"events[{idx}]") if isinstance(ev, dict) else f"events[{idx}]"
        if not isinstance(ev, dict):
            errors.append(f"{label}: event must be a mapping")
            continue
        for field in REQUIRED_EVENT_FIELDS:
            if field not in ev:
                errors.append(f"{label}: missing required field '{field}'")
        name = ev.get("name")
        if not isinstance(name, str) or not re.fullmatch(r"[a-z][a-z0-9_]*", name or ""):
            errors.append(f"{label}: name must be snake_case lowercase")
        else:
            if name in seen:
                errors.append(f"{label}: duplicate event name")
            seen.add(name)
            if name not in CORE_EVENTS:
                errors.append(f"{label}: not one of the 13 core events")
        if "auto_collected" in ev and not isinstance(ev["auto_collected"], bool):
            errors.append(f"{label}: auto_collected must be a bool")
        if "status" in ev and ev["status"] not in ALLOWED_STATUS:
            errors.append(f"{label}: status must be active or deprecated")
        if "version" in ev and (not isinstance(ev["version"], int) or ev["version"] < 1):
            errors.append(f"{label}: version must be a positive integer")
        if "reviewer" in ev and not str(ev["reviewer"]).strip():
            errors.append(f"{label}: reviewer must not be empty")
        props = ev.get("props")
        if not isinstance(props, list):
            errors.append(f"{label}: props must be a list")
            continue
        prop_names = set()
        expected = CORE_EVENTS.get(name, ())
        for pidx, prop in enumerate(props):
            plabel = f"{label}.props[{pidx}]"
            if not isinstance(prop, dict):
                errors.append(f"{plabel}: prop must be a mapping")
                continue
            for field in REQUIRED_PROP_FIELDS:
                if field not in prop:
                    errors.append(f"{plabel}: missing required field '{field}'")
            fname = prop.get("field")
            if not isinstance(fname, str) or not re.fullmatch(r"[a-z][a-z0-9_]*", fname or ""):
                errors.append(f"{plabel}: field name must be snake_case lowercase")
                continue
            if fname in prop_names:
                errors.append(f"{plabel}: duplicate prop name '{fname}'")
            prop_names.add(fname)
            hit = blacklist_hit(fname)
            if hit:
                errors.append(
                    f"{plabel}: PERSONAL_INFO_BLACKLIST hit: '{fname}' "
                    f"(normalized '{normalize_field(fname)}' contains '{hit}')")
            if "type" in prop and prop["type"] not in ALLOWED_TYPES:
                errors.append(f"{plabel}: unsupported type '{prop['type']}'")
            if "required" in prop and not isinstance(prop["required"], bool):
                errors.append(f"{plabel}: required must be a bool")
        for exp in expected:
            if exp not in prop_names:
                errors.append(f"{label}: missing required core prop '{exp}'")
    for missing in sorted(set(CORE_EVENTS) - seen):
        errors.append(f"missing core event: {missing}")
    if previous is not None:
        errors.extend(_validate_review_and_version(events, previous.get("events", [])))
    return errors


def _validate_review_and_version(current: list[dict], previous: list[dict]) -> list[str]:
    errors: list[str] = []
    before = {e.get("name"): e for e in previous if isinstance(e, dict)}
    for ev in current:
        name = ev.get("name")
        if name in before:
            old = before[name]
            if ev.get("version", 0) <= old.get("version", 0):
                errors.append(f"{name}: version must increase on modification "
                              f"({old.get('version')} -> {ev.get('version')})")
            if not ev.get("reviewer"):
                errors.append(f"{name}: modification requires data-administrator reviewer")
            if ev.get("owner") != old.get("owner") and not ev.get("reviewer"):
                errors.append(f"{name}: owner change requires reviewer sign-off")
    return errors
