# UVM Wave Debug — Core Workflow (Phases 1–5)

> This file is a **reference document** for `uvm-wave-debug`.
> - For Phase 0 input-package templates and follow-up checklists, see `references/phase0_input_package.md`.
> - For Phases 6–9 (Fix Plan Gate B, RTL Patch, Module-Level Verification, Closure), see `references/fix_and_verify_loop.md`.

## Operating Modes

Choose the lightest mode that satisfies the user's request:

- **Light Mode (default for quick localization)**:
  - Use `wave-mcp` and RTL source inspection to build a complete causal chain.
  - Return the structured localization report directly in chat without creating `wave/` or `doc/debug/` directories in the user's repository.
- **Full Archive / End-to-End Fix Mode**:
  - Use when the user asks to archive the investigation, collaborate across sessions, or continue into RTL patching and verification (Phases 6–9).
  - Create a per-issue evidence workspace (`wave/<case>/`) and write the stable localization report under `doc/debug/<case>/`.
  - Suggest adding `wave/` to `.gitignore` if it is not already ignored, so large derived files or session caches are never accidentally committed.

## Per-Issue Wave Debug Workspace (Full Mode)

When running in Full Mode, create or reuse a dedicated workspace before deep extraction:

```text
wave/<issue_slug>_<YYYYMMDD_HHMMSS>/
├── tracker.md       # Live log: problem statement, hypotheses, wave-mcp queries, timeline, conclusions
├── waveform.path    # Path to source .fst/.fsdb/.vcd (avoid duplicating multi-GB dumps)
├── session/         # Optional out_dir for wave-mcp session (or record MCP-returned session_path)
├── logs/            # Extracted log windows around first error, scoreboard diffs, run args
├── outputs/         # Saved wave-mcp JSON/tables, timelines, pass/fail diff summaries
├── scripts/         # Only used for post-processing or documented offline VCD fallback
└── rtl_refs.md      # Exact RTL file:line references for the logic cone under investigation
```

Reuse the existing `wave/<case>/` directory when continuing an investigation instead of creating near-duplicates.

---

## Phase 1: Fast DUT-Oriented Triage

Keep Phase 1 short. Narrow the failure to the smallest plausible DUT/protocol cone before querying broad waveform scopes.

1. **Check existing project notes (if any)** — check design docs, protocol specs, or prior debug notes in the repository for module architecture and known corner cases. Treat notes as hypotheses, never as final proof; always re-verify against the current log, waveform, and RTL.
2. **Extract the first failure signature** — focus on the first divergence, not cascaded fatal errors:
   - First `UVM_ERROR` / `UVM_FATAL` / SVA failure message and exact timestamp.
   - Scoreboard expected vs. actual fields (packet/transaction ID, address, burst/length, tag/ackID, status, payload diff).
   - In Full Mode, save the extracted log window (200–500 lines around the first error) to `wave/<case>/logs/`.
3. **Classify the failure symptom**:
   - **Scoreboard / data mismatch**: corrupted payload, wrong header/tag, dropped/duplicated/reordered beat, wrong routing.
   - **Protocol / handshake error**: valid/ready violation, unexpected control symbol, retry/NACK storm, credit/sequence mismatch, CRC/framing error.
   - **FSM anomaly**: stuck state, illegal transition, missed exit condition, broken error-recovery path.
   - **Assertion failure**: violated DUT or interface invariant.
   - **Timeout / hang**: missing ready/ack/done, link-up stall, credit deadlock.
4. **Inspect only the relevant test sequence & CSR setup** — read the failing UVM test/sequence only for stimulus milestones, fault injection, and register configuration affecting the failing path.
5. **Defer UVM environment audits** — treat the UVM testbench as symptom evidence first. Only audit driver/monitor/scoreboard code if DUT-pin waveform behavior contradicts what the scoreboard/monitor reported, or if the user explicitly asks for a TB review.

---

## Phase 2: Locate Relevant RTL Code

1. **Locate the failing logic cone** — search RTL (via codebase search or `wave-mcp`'s `open_static_session` + `files` / `find_instances` / `signal_drivers`) to find:
   - The module/FSM generating the bad state or error flag.
   - The data/control path carrying the mismatched signal.
2. **Build a compact candidate list (5–10 signals)** — trace one or two hops backward in RTL to list the registers, state variables, handshake controls, and enable/reset guards most likely to explain the symptom. Record `file:line` citations in `wave/<case>/rtl_refs.md` (Full Mode) or your working notes.
3. **Ignore commented-out RTL** — treat only active, uncommented `assign`, `always*`, and module instantiations as hardware behavior.

---

## Phase 3: Query Waveform Through `wave-mcp`

Use the configured **`wave-mcp`** MCP server ([Tencent/wave-mcp](https://github.com/Tencent/wave-mcp)). Rely on the live tool schemas exposed by the MCP client rather than guessing parameter names.

1. **Prepare or open the session**:
   - Call **`prepare_session`** with `wave_path` (`.fst` read directly; `.vcd` and `.fsdb` auto-converted to FST without consuming Verdi licenses), `top`, and `filelist_path` (plus required include dirs/defines) so `wave-mcp` builds the SystemVerilog netlist alongside the waveform. `prepare_session` only consumes an existing waveform and never runs simulation.
   - If a prepared session already exists, call **`open_session`**.
   - If no waveform is available yet and you need static connectivity/driver analysis before simulation, call **`open_static_session`**.
   - Immediately call **`session_info`** to confirm the **waveform timescale** and check **`netlist_health`** / `definition_coverage`. If netlist coverage is partial or degraded, treat static driver answers as partial leads and verify directly against RTL source lines.
   - Optionally use `query_defaults_set` to pin a recurring window or signal set within the session.

2. **Resolve exact hierarchy and signal paths**:
   - Use **`find_instances`**, **`list_modules`**, **`scope_info`**, **`list_signals`**, **`signal_info`**, and **`files`** to map candidate signals from Phase 2 to exact waveform paths.
   - Start with 5–10 targeted signals inside the narrowed cone; avoid dumping entire hierarchies.

3. **Extract the narrow failure window**:
   - Use **`signal_values`** (window or single-point, batching multiple signals) around `first_fail_time` plus a short pre-history.
   - For synchronous RTL, prefer **`sample_at_clock`** to inspect cycle-by-cycle aligned tables and filter out combinational glitches.
   - When the exact error window is uncertain, use **`signal_activity`** or **`find_time_windows`** to locate active intervals before zooming in.
   - For FSM or protocol-level issues, use **`fsm_transitions`** (observed state transitions) and **`fold_transactions`** (caller-defined transaction folding).

4. **Trace the causal chain across waveform and netlist**:
   - **`signal_drivers`** & **`signal_fanin`**: inspect the static logic cone and source locations driving the failing signal.
   - **`active_drivers`** & **`driver_contributors`**: evaluate branch/guard conditions at the exact failure timestamp using 4-state waveform values to identify which assignment actually won.
   - **`trace_value`**: walk an unexpected value backward across modules with real waveform values at each node.
   - **`trace_x`**: trace `X`/`Z` contamination back to its earliest uninitialized register, missing reset, or mux/select source.
   - **`signal_connectivity`**, **`signal_loads`**, **`signal_downstream`**: check integration boundaries and forward propagation to downstream symptoms.

5. **Compare pass/fail waveforms and visualize when helpful**:
   - When both passing and failing waveforms exist, run **`diff_waveforms`** first to locate the earliest divergence timestamp and ranked diverging signals, then hand the top signal straight to `active_drivers` / `trace_value`.
   - When visual inspection helps human review at Gate A, call **`open_wave_view`** (or `update_wave_view` / `get_view_state`) to pin suspect signals and place a cursor/note at the failure timestamp.

6. **Iterate narrowly and clean up**:
   - Expand signal sets only to test concrete hypotheses (upstream controls, state regs, CSR gates, immediate producers/consumers).
   - Call **`close_session`** when live waveform queries are no longer needed.

**Explicit offline fallback**: If `wave-mcp` is unavailable or fails to open a `.vcd` dump, report the exact blocker first. Only after documenting the fallback reason may you use `scripts/vcd_extract_template.py` for offline VCD extraction.

---

## Phase 4: Cross-Reference and Analyze

1. **Normalize timestamps from `session_info`** — use the exact timescale reported by `session_info` (do not assume `1fs`). Present human-readable units (ns / μs) consistently across the timeline and evidence table.
2. **Correlate waveform transitions with test events** — align key transitions with reset release, CSR/config writes, traffic start/stop, fault injection, or force/release events.
3. **Compare both sides in multi-DUT / link setups** — when two DUTs or TX/RX peers talk back-to-back, compare corresponding signals on both sides to prove which side diverged first.
4. **Verify every waveform claim against RTL** — read the exact RTL lines driving each suspicious transition to distinguish an actual hardware bug from expected spec behavior or a monitor/scoreboard sampling mismatch.
5. **Classify the root cause**:
   - **RTL bug**: missing reset, wrong priority/mutual-exclusion, pipeline alignment bug, corner-case FSM flaw.
   - **Testbench / stimulus bug**: illegal sequence, wrong CSR configuration, scoreboard/monitor sampling mismatch.
   - **Spec / protocol ambiguity**: corner case handled inconsistently between peers.
   - **Integration / CDC issue**: miswired port, width truncation, clock-domain crossing hazard.

---

## Phase 5: Report Localization and Gate A

Deliver a structured, evidence-backed localization report.

- **In Light Mode**: present the report directly in the reply.
- **In Full Mode**: write the report to `doc/debug/<case>/<report_name>.md` (one report per independent root cause unless combined is requested), linking back to `wave/<case>/tracker.md`, `outputs/`, and `rtl_refs.md`.

### Report Template

```markdown
## 结论 (Executive Summary)
One-paragraph summary of root cause, triggering condition, and failure mechanism.

## 时间线 (Timeline)
| Time | Instance / Signal | Event / Transition | Meaning |
|---|---|---|---|

## 证据表 (Evidence Table)
| Conclusion | Signal Path | Time | Observed Value | RTL Reference (`file:line`) |
|---|---|---|---|---|

## 两端状态对比 (Side-by-Side Comparison, optional for multi-DUT)
Compare key signals across peers to show which side diverged first.

## 故障机理 (Failure Mechanism)
Step-by-step causal walk-through citing exact RTL conditions and waveform values.

## 根因分类与置信度 (Root Cause Classification & Confidence)
Category (RTL / TB / Protocol / Integration), confidence level, and any remaining uncertainties.

## 修复与验证建议 (Recommendations)
- Scoped RTL or TB fix direction (do not edit code yet)
- Assertions / checks for regression prevention
- Module-level verification checkpoints
```

### Gate A (Localization Confirmation Gate)

- If the user asked **only for localization**, finish here.
- If the user requested an **end-to-end fix**, **STOP after Phase 5**. Summarize root cause, key evidence, affected modules/signals, confidence, and open uncertainties, and wait for explicit confirmation (e.g. `确认定位` / `继续写修复方案`) before reading `references/fix_and_verify_loop.md` and entering Phase 6.

---

## Common Signal Categories to Consider

Adapt these generic categories to the target protocol/design instead of scanning everything:

| Category | Illustrative Signal Types | When to Inspect |
|---|---|---|
| Clock / Reset / Link | `clk`, `rst_n`, `link_up`, `port_ready` | Always — sanity check timing and connectivity |
| Handshake / Flow Control | `valid`, `ready`, `credit_cnt`, `full`, `empty` | Stalls, timeouts, dropped/duplicated beats |
| FSM State | `fsm_state`, `fsm_next`, `recovery_active` | Stuck states, illegal transitions, recovery bugs |
| Sequence / ID Tracking | `tx_seq_id`, `rx_exp_id`, `outstanding_cnt`, `tag` | Ordering, retry, ack/nack mismatches |
| Error / Interrupt Flags | `err_flag`, `crc_err`, `protocol_err`, `intr_status` | Pinpointing exact cycle an error latches |
| CSR / Configuration | `cfg_enable`, `cfg_mode`, `err_mask` | Mode- or register-dependent behavior |
| Control / Framing | `sop`, `eop`, `send_ack`, `send_retry`, `send_nack` | Packet boundary and protocol control analysis |
