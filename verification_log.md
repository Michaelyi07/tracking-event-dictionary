# Verification Log

Environment: Windows; Python 3.13.14; pytest 9.2.0; Node 22.23.4;
TypeScript (tsc) 5.6.3. Runtime deps: none; dev-only pytest + typescript.
Raw outputs of the authoritative runs are embedded in the delivery body.

| Gate | Command |
|---|---|
| Full suite | `python -m pytest tests/ -q` |
| Per-AC gates | `python verify_gates.py` |
| Generator drift | `python generate.py --check` |
| TypeScript positive | `test_tsc_positive_compile_ok` (tsc --noEmit --strict) |
| TypeScript negative | `test_tsc_negative_type_check` (expects TS2322) |

## 2026-12-06 CI 修复记录（Python 3.11 兼容）

- 平台 CI（tracking-dictionary-ci）在 Python 3.11 上报 SyntaxError：
  generate.py 原 L72 f-string 表达式内含反斜杠（`.replace('|', '\|')`），
  PEP 701 仅 3.12+ 允许；本地 3.13 全绿属版本差异假阴性。
  订单统一技术约定明文「Python 3.11+」，属交付缺陷，非 CI 环境问题。
- 修复 commit ff28ca8：反斜杠移出 f-string 表达式（行为不变，60 tests + gates 全过，--check 产物字节一致）。
- 仓库 main = ff28ca8；正文提交时点 commit = b7f6885（正文不可改，按不可逆铁律记「正文 commit=提交时点，仓库 HEAD=修复版」）。
- CI 实证：run 47575803391 @ ff28ca8 → success（main 分支）。
