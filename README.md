# Tracking Event Dictionary and Property Schema — 13 Core Events

One authoritative YAML dictionary drives three generated artifacts: Markdown
documentation, a TypeScript declaration file for SDK compile-time validation,
and a JSON Schema (draft-07) for server-side validation. Personal-information
field names are blocked before generation. All data is fictional; no real
person, enterprise, or client name appears anywhere.

## Note on commit provenance (post-delivery CI fix)

The delivery body anchors commit `b7f6885` (submission-time). After submission,
the platform CI (`tracking-dictionary-ci`) exposed a Python 3.11
incompatibility on that commit: an f-string expression in `generate.py`
contained a backslash, which is only legal from Python 3.12 (PEP 701). The
order's technical convention specifies Python 3.11+, so this was fixed in
commit `ff28ca8` (backslash moved out of the f-string expression; generator
behavior and generated artifacts are byte-identical), and the fix is recorded
in `verification_log.md` (HEAD `ada83b1`).

If you check out `b7f6885` exactly, you will see the failing CI run for that
SHA; checking out the branch head gives the fixed version with all CI runs
green. Verified after the fix: 60 pytest tests pass, `verify_gates.py` all
gates pass, `generate.py --check` confirms artifacts unchanged, and CI runs
on Python 3.11 pass (run 47575803391 and later).

## What is inside

| Path | Content |
|---|---|
| `track/event_dictionary.yaml` | Single source of truth: 13 events, each with name/description/trigger_timing/page_location/auto_collected/props schema/owner/reviewer/version/status |
| `generate.py` | Generator: validates the YAML then emits three artifacts; `--check` mode detects drift |
| `src/yaml_lite.py` | Strict, standard-library YAML subset parser. Deliberately chosen over PyYAML: zero runtime dependencies, no network egress, deterministic parse of the dictionary's block mapping/list/scalar subset. Unsupported YAML constructs raise `ValueError` rather than being silently misparsed; 60 tests cover the parsed result. |
| `src/validator.py` | Field completeness, golden 13-event diff, personal-info blacklist, review/version rules |
| `docs/event_dictionary.md` | Generated Markdown documentation |
| `types/event_dictionary.d.ts` | Generated TypeScript types (event-name union + per-event props interfaces + event map) |
| `schema/event_dictionary.schema.json` | Generated JSON Schema draft-07 for server validation |
| `tests/test_event_dictionary.py` | AC + commitment tests |
| `verify_gates.py` | Per-acceptance-criterion gates |
| `.github/workflows/ci.yml` | CI: run tests, regenerate, assert `git diff` empty |

## Traceability: acceptance criteria

| AC (verbatim) | Test nodes |
|---|---|
| 字典包含 13 个事件，每个事件有 props Schema | `test_ac1_thirteen_events_each_with_props_schema`, `test_ac1_every_event_has_nine_required_fields` |
| 生成脚本输出 Markdown 和 .d.ts 文件，CI 生成结果与仓库一致 | `test_ac2_generator_outputs_markdown_and_dts`, `test_ac2_ci_generated_results_match_repo_files`, `test_ac2_generator_check_mode_exit_zero`, `test_ac2_drift_detected_when_artifact_stale` |
| 字段名命中个人信息黑名单时生成脚本报错（测试） | `test_ac3_blacklist_rejects_injected_personal_field`, `test_ac3_blacklist_normalization`, `test_ac3_search_keyword_explicitly_allowed` |

## 集成点（stub 对接点）

| Dependency | Order ref | Stub shape | Swap point |
|---|---|---|---|
| S3-MINI member mini-program | S3-MINI (external order) | `page_location` values in `track/event_dictionary.yaml` are documented fictional stubs (e.g. `mini-program:resource-detail`) | Replace page_location strings with real mini-program route constants when S3-MINI lands; no code change needed — the dictionary is the only place to edit |
| SDK runtime (TRK-005/006/007) | Excluded from this order | `types/event_dictionary.d.ts` is consumed at compile time only | Downstream SDK imports `TrackingEvent`/`TrackingEventName` from this file |
| Server ingestion (TRK-003) | Excluded from this order | `schema/event_dictionary.schema.json` is a standalone draft-07 schema | server validation loads this file; no runtime code in this order |

S3-MINI page-location values are stubbed (explicitly allowed by the order).
No third-party SDK and no overseas egress is introduced.

## 口径说明

- Field-name blacklist normalizes names by lowercasing and removing all
  non-alphanumerics, then applies substring matching: `phone_number`,
  `customer_name`, `email_address` and `id-card-no` all collide with a blocked
  token. Search keyword fields (`search_keyword`, `keyword`) are explicitly
  allowlisted. Generated `.d.ts` has no index signature, so an undeclared
  `phone` prop is also rejected by the TypeScript compiler (TS2353).
- "Each event has a props schema" is satisfied even for events with no
  properties: `props: []` is a valid empty schema, and every prop entry carries
  field / type / required / description.
- The first batch is fixed at the 13 named core events; adding any other name
  is rejected by the golden-list check. Modifying an existing event requires a
  data-administrator `reviewer` value and a strictly increasing integer
  `version`; a status flip also bumps the version. The check is implemented in
  `validate_dictionary(..., previous=...)`, exposed via `generate.py --previous`.
- Generation is deterministic: event order follows the YAML, JSON keys are
  sorted, and all outputs end with a single newline. `--check` compares in
  memory against committed files rather than writing.
- TypeScript compile-time validation is exercised for real: TypeScript version
  5.6.3 is a devDependency in `package.json`. The suite compiles a correctly typed
  event (must succeed) and a wrong-typed one (`question_len` as string, must
  fail with TS2322). No skip / fallback path — CI installs the same devDependency
  and runs both checks. `node_modules/` is gitignored and never shipped.

## Running

Python 3.11+ (tested on 3.13.14) and Node 22 for the TypeScript compile tests.
No runtime dependencies; pytest and TypeScript are dev-only.

```bash
python generate.py              # regenerate docs/, types/, schema/
python generate.py --check      # verify committed artifacts are current
npm install                     # installs typescript@5.6.3 locally (dev-only; use --registry=https://registry.npmmirror.com if needed)
python -m pytest tests/ -q       # 50 passed, including real tsc compile checks
python verify_gates.py
```

CI runs the same commands on Python 3.11 and fails on any `git diff` in the
generated directories.
