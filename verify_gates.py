# -*- coding: utf-8 -*-
"""verify_gates.py — per-AC verification gates (pytest-subset mode).

每条 AC 跑一个聚焦 pytest 子集，报告真实 pytest summary 行；exit 0 仅当全过。
GATES 表按本单验收标准填（AC 描述 -> 测试节点名列表）。
"""
from __future__ import annotations

import subprocess
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

PY = sys.executable
TEST_FILE = "tests/test_event_dictionary.py"
GATES = [
    ("AC1 字典包含 13 个事件，每个事件有 props Schema", [
        "test_ac1_thirteen_events_each_with_props_schema",
        "test_ac1_every_event_has_nine_required_fields",
    ]),
    ("AC2 生成脚本输出 Markdown 和 .d.ts，CI 生成结果与仓库一致", [
        "test_ac2_generator_outputs_markdown_and_dts",
        "test_ac2_ci_generated_results_match_repo_files",
        "test_ac2_generator_check_mode_exit_zero",
        "test_ac2_drift_detected_when_artifact_stale",
    ]),
    ("AC3 字段名命中个人信息黑名单时生成脚本报错（测试）", [
        "test_ac3_blacklist_rejects_injected_personal_field",
        "test_ac3_blacklist_normalization",
        "test_ac3_blacklist_variants_rejected",
        "test_ac3_blacklist_non_snake_variants_detected",
        "test_ac3_legitimate_core_fields_not_false_positive",
        "test_ac3_search_keyword_explicitly_allowed",
    ]),
    ("EXTRA golden/审核版本/JSON Schema/确定性/隐私", [
        "test_golden_13_events_and_exact_props",
        "test_review_and_version_monotonic_via_cli",
        "test_json_schema_artifact_valid",
        "test_generator_deterministic",
        "test_no_personal_info_in_dictionary_text",
        "test_dts_type_declaration_enables_negative_check",
        "test_tsc_positive_compile_ok",
        "test_tsc_negative_type_check",
        "test_tsc_rejects_extra_personal_prop",
    ]),
]


def main() -> None:
    ok_all = True
    for name, tests in GATES:
        nodeids = [f"{TEST_FILE}::{t}" for t in tests]
        r = subprocess.run([PY, "-m", "pytest", "-q", "--tb=short", *nodeids],
                           capture_output=True, text=True)
        lines = (r.stdout or "").strip().splitlines()
        summary = lines[-1] if lines else "(no output)"
        ok = r.returncode == 0
        ok_all = ok_all and ok
        print(f"[{'PASS' if ok else 'FAIL'}] {name}\n       {summary}")
    print("=" * 60)
    print("ALL GATES:", "PASS" if ok_all else "FAIL")
    sys.exit(0 if ok_all else 1)


if __name__ == "__main__":
    main()
