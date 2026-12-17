# Phases 6–9 Reference: Fix Plan, RTL Patch, Module-Level Verification, and Closure

Read this file **only** after the user has explicitly confirmed the root-cause localization at **Gate A** and wants to proceed with an end-to-end fix. If the user asked only for localization, stop at Gate A and do not read or execute these phases.

## Hard-Gate Loop

```text
Gate A confirmed (localization approved)
  -> Phase 6: write doc/debug/<case>/fix_plan.md
  -> Gate B: STOP and wait for explicit human confirmation of fix_plan.md
  -> Phase 7: modify RTL / testbench strictly within approved scope
  -> Phase 8: create or update focused module-level simulation and run it
       PASS -> Phase 9: final closure report
       FAIL -> stop patching ad hoc, analyze failure, update fix_plan.md, return to Gate B
```

Never infer approval from silence, vague replies, or an earlier unrelated confirmation.

---

## Phase 6: Write Fix Plan (Gate B)

Write the fix plan to `doc/debug/<case>/fix_plan.md` (or present it inline if the user prefers not to create files). **Do not edit RTL or testbench code in this phase.**

The fix plan must cover:

1. **Root-cause link**: exact mechanism being fixed, tied back to Phase 5 waveform and RTL evidence.
2. **Exact edit scope**: files, modules, states, signals, registers, and logical conditions to be modified.
3. **Design alternatives**: alternatives considered and why the proposed fix is preferred.
4. **Risk assessment**: functional regressions, timing/pipeline-stage alignment, CDC/reset behavior, protocol/bitfield compliance, and backward compatibility.
5. **Module-level verification strategy**: target DUT module, minimal testbench/wrapper plan (reusing the repository's existing simulation flow, e.g., Verilator / Icarus / VCS / cocotb), reset & config sequence, stimulus that reproduces the original bug, assertions/scoreboard checks, waveform/log outputs, and explicit pass criteria.
6. **System/UVM regression plan**: which original UVM test(s)/seed(s) to re-run after module-level simulation passes.

**Gate B**: Stop after writing or revising `fix_plan.md`. Wait for explicit confirmation (e.g. `确认方案` / `方案确认，开始改代码`) before entering Phase 7.

---

## Phase 7: Modify RTL / Code After Plan Confirmation

Enter Phase 7 only after explicit Gate B approval.

- Keep code changes strictly scoped to the approved `fix_plan.md` plus minimal supporting testbench changes.
- If implementation reveals that the approved plan is wrong or materially incomplete, **stop editing**, document the discrepancy, revise `fix_plan.md`, and return to Gate B.
- Record changed files and implementation notes in `wave/<case>/tracker.md` and/or `doc/debug/<case>/fix_plan.md`.
- Do not consider the fix complete until Phase 8 passes.

---

## Phase 8: Create and Run Module-Level Simulation

After code modification, build or update a focused module-level simulation using the repository's preferred simulator and testbench conventions (e.g., lightweight SystemVerilog/Verilog TB, Verilator, Icarus Verilog, or cocotb):

- **Reproduce & prove the fix**: exercise the exact corner case that caused the failure plus nearby normal-path cases to verify no collateral breakage.
- **Self-checking TB**: include clock/reset, tie-offs, config setup, stimulus, assertions/scoreboard checks, watchdog timeout, and `.fst`/`.vcd` waveform dump.
- **Run and record**: run compilation, elaboration, and simulation; record the exact commands, pass/fail status, key log excerpts, and waveform verification in `doc/debug/<case>/verification/module_sim_report.md`.
- **If simulation fails**: do not keep applying ad hoc patches. Analyze the failure (using `wave-mcp` on the new module-sim waveform if needed), record findings in `module_sim_report.md`, revise `fix_plan.md`, and return to **Gate B** for confirmation before editing RTL again.

---

## Phase 9: Final Closure

Close the task only after module-level simulation passes (unless the user explicitly narrowed scope). Include in the final summary:

1. Confirmed root cause and localization report reference.
2. Confirmed fix plan summary and exact modified files.
3. Module-level simulation command, pass result, and verification report path.
4. Recommended UVM / full-chip regression tests to run next.
