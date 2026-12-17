# Phase 0 Reference: Failure Localization Input Package

Read this file when the user's initial bug description is vague or missing critical inputs (for example: "仿真挂了，帮我看看"). Do not block when non-critical fields are absent; proceed with what is available and ask only for the highest-value missing items.

## Missing-Field Priority Order

When an input package is partial, ask for missing items in this priority order:

1. **First failure timestamp & error text** (exact first `UVM_ERROR` / `UVM_FATAL` / SVA failure, not a later cascaded fatal)
2. **Expected vs. actual mismatch details** (scoreboard diff fields, transaction/packet ID, status)
3. **Waveform path & DUT hierarchy** (`.fst` / `.fsdb` / `.vcd` path and top instance path)
4. **RTL `filelist` / source directory** (needed by `wave-mcp` for netlist driver/fanin/trace analysis)
5. **Suspected module / signal or relevant CSR config** (even low-confidence hints narrow the search cone)

## Highest-Value Inputs for Speed

- **Scoreboard expected/actual fields**: packet/transaction type, address, length/size, tag/ID, sequence/ack ID, status, payload diff.
- **First-failure log window**: 200–500 lines around the first error rather than the tail of a huge log.
- **Waveform time window**: e.g., `first_fail_time ± 5us` (or `± 500 cycles`).
- **Pass reference waveform (if available)**: enables `wave-mcp`'s `diff_waveforms` to pinpoint the earliest divergence automatically.
- **Relevant CSR/config writes**: mode, reset, error-handling, retry, lane/speed, or feature-enable settings.
- **Already-screened items**: environment or stimulus hypotheses already ruled out by the engineer.

## Copyable Request Template

Give this compact template to the user when their request is too broad:

```text
【失败类型】scoreboard mismatch / assertion / protocol error / FSM anomaly / timeout
【test / seed】<test_name>, <seed>, <plusargs 或仿真命令>
【首个报错】<第一条 UVM_ERROR / UVM_FATAL / SVA 报错文本>
【失败时间】<timestamp + 单位>
【expected / actual】<期望值与实际值差异>
【波形路径】<fst / fsdb / vcd 路径；如有 pass 对比波形可一并提供>
【DUT 层级】<顶层实例路径或目标子模块层级>
【RTL / filelist】<rtl.f 或源码目录>
【相关配置 / 候选线索】<相关 CSR 配置、疑似模块/信号、已排除项（可选）>
【运行模式】轻量定位（默认）/ 完整归档 / 端到端修复闭环
```

## Five-Dimension Prompt Checklist

If helping the user refine a complex debug request, verify coverage across five dimensions:

1. **Test scenario**: what the test intends to do, key phases (reset, config, link-up, traffic, fault injection, recovery), expected vs. observed outcome.
2. **Artifact paths**: failing test `.sv` file, waveform file(s), simulation log, and RTL `filelist`/directory.
3. **Observed symptom**: exact mismatch, assertion, stuck state, or protocol error, and whether it is deterministic with the given seed.
4. **Candidate signal categories**: clock/reset/link status, handshake/backpressure, FSM state, sequence/ID tracking, error flags, and mode CSRs.
5. **Desired deliverable**: quick inline localization vs. archived report (`doc/debug/<case>/`) vs. full RTL fix and module-level verification loop.
