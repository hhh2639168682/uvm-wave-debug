# Changelog

All notable updates to the `uvm-wave-debug` skill are recorded here.

## 2026-12-17 — v2.0

- **Breaking / Renamed**: Standardized skill name to `uvm-wave-debug` across `SKILL.md`, `README.md`, `evals/evals.json`, and scripts.
- **Fixed (`Tencent/wave-mcp` alignment)**:
  - Replaced non-existent tool names (`list_child_instances`, `signal_values_in_range`, `signal_value_at`) with official `Tencent/wave-mcp` tools (`find_instances`, `signal_values`).
  - Integrated high-value `wave-mcp` tools into the workflow: `sample_at_clock`, `fsm_transitions`, `fold_transactions`, `driver_contributors`, `signal_downstream`, `find_time_windows`, `signal_activity`, and `open_static_session`.
  - Removed client-specific meta-tool names (`mcp_list_tools` / `mcp_call_tool`) so the skill works seamlessly across Claude Code, Codex, Cursor, Gemini CLI, and Antigravity.
- **Removed proprietary coupling**:
  - Removed project-specific paths, internal RTL code snippets, internal doc paths, and references to external private skills.
  - Replaced the proprietary example case with a clean, generic worked example (`references/example_case_retry_ackid.md`).
- **Improved usability**:
  - Deduplicated `references/core_workflow.md` against `references/phase0_input_package.md` and `references/fix_and_verify_loop.md` for true progressive disclosure.
  - Added **Light Mode** vs. **Full Archive / Fix Loop Mode** so quick investigations do not force workspace scaffolding.
  - Updated timescale handling to read the actual timescale from `session_info` instead of assuming `1fs` VCD dumps.
  - Added installation and `Tencent/wave-mcp` configuration instructions to `README.md`.

## 2026-09-09 — v1.9

- **Changed**: Bound waveform analysis to MCP server `wave-mcp` (`Tencent/wave-mcp`), centered on `prepare_session`, targeted signal/time-window queries, static/dynamic driver analysis, value/X tracing, waveform diff, and browser waveform viewer integration.
- **Changed**: Kept `scripts/vcd_extract_template.py` only as an explicitly documented offline fallback for VCD files when `wave-mcp` is unavailable.

## 2026-08-06 — v1.8

- **Changed**: Split `SKILL.md` into a lean entry point and modular reference documents (`core_workflow.md`, `phase0_input_package.md`, `fix_and_verify_loop.md`), plus `scripts/vcd_extract_template.py` and `README.md`.
- **Fixed**: Unified Phase 0–9 numbering across `SKILL.md` and `references/core_workflow.md` and expanded trigger coverage for timeout/hang failures.

## 2026-06-29 — v1.5

- **Added**: End-to-end debug/fix workflow with dual human confirmation gates (Gate A localization confirmation, Gate B fix-plan confirmation) and mandatory module-level simulation verification before closure.
