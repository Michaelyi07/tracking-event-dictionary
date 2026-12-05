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
