---
name: uvm-wave-debug
description: >-
  定位已知 UVM 仿真的 scoreboard mismatch、assertion failure、timeout/hang、FSM 异常或协议失败，基于 UVM log、test/seed、RTL 和 FST/VCD/FSDB 波形追查根因。结合 Tencent/wave-mcp 进行波形与网表联合分析，并在端到端修复任务中执行双人工确认门与模块级仿真闭环。
metadata:
  version: "2.0"
---

# UVM Wave Debug — 波形驱动的 UVM 失败定位与修复闭环

本 Skill 用于系统化定位 UVM 仿真失败：以 **FST/VCD/FSDB 波形** 作为主证据，结合仿真 log、RTL 源码和项目设计文档完成可追溯的根因定位。若用户要求推进到代码修复，必须经过**定位确认门（Gate A）**与**方案确认门（Gate B）**，再修改 RTL 并完成模块级仿真验证闭环。

## 适用范围

- UVM test failure 根因定位
- scoreboard expected/actual mismatch
- assertion failure（SVA / protocol checker）
- protocol error（握手违例、乱序、重传/ackID 异常、CRC/帧边界错误等）
- DUT FSM anomaly（卡死、非法跳转、恢复路径异常）
- timeout / hang（`DRV_TIMEOUT`、链路未起、credit/ready 死锁）的波形定位
- X/Z 态传播追源与 pass/fail 双波形首分歧对比
- RTL 根因报告、修复方案与模块级验证闭环

## 运行模式

按任务复杂度选择合适模式，避免小问题过度建目录：

- **轻量定位模式（默认，仅定位且未要求落盘时）**：通过 `wave-mcp` 与 RTL 交叉分析，直接在对话中输出结构化根因、时间线、信号证据表与 RTL 行号引用，不在业务仓库中创建多余目录。
- **完整归档 / 修复闭环模式（复杂排查、要求归档报告或端到端修复时）**：建立独立证据工作区 `wave/<case>/` 与结论报告 `doc/debug/<case>/`，并严格执行 Gate A / Gate B 与模块级验证闭环。

> 若在轻量模式下排查变复杂，或用户要求继续改代码，随时升级到完整模式并提醒将 `wave/` 加入 `.gitignore`（避免把临时波形缓存提交到业务仓库）。

## 输入规范

缺失部分字段时先用已有证据推进，只在确实阻塞定位时追问最高价值缺项（详细追问清单与模板见 `references/phase0_input_package.md`）：

| 输入项 | 说明 |
|---|---|
| 失败类型 | scoreboard mismatch / assertion / protocol error / FSM anomaly / timeout |
| test / seed | test name、seed、plusargs 或仿真命令 |
| 首个报错 | 第一条 `UVM_ERROR` / `UVM_FATAL` / assertion 文本 |
| 失败时间 | timestamp 及时间单位 |
| expected / actual | scoreboard 差异字段、transaction/packet ID、addr、payload、status 等 |
| 波形路径 | `.fst`（推荐直读）、`.fsdb` 或 `.vcd` 路径 |
| DUT 层级 | 顶层实例路径或目标模块层级 |
| RTL / filelist | DUT 源码目录或仿真用 `filelist`（网表驱动分析需要） |
| 参考文档 | 既有设计文档、协议规范或历史 debug 记录（可选） |

## 波形 MCP 绑定（`wave-mcp`）

波形与网表分析基于腾讯蓬莱实验室开源项目 **[Tencent/wave-mcp](https://github.com/Tencent/wave-mcp)**（MCP server 名称固定为 `wave-mcp`）。调用参数以当前客户端加载的实际工具 schema 为准：

- **会话准备**：优先用 `prepare_session` 打开 `.fst` / `.fsdb` / `.vcd` 并构建 RTL 网表（不跑仿真器）；已有 session 时用 `open_session`；无波形仅做静态结构分析时可用 `open_static_session`。打开后先调用 `session_info` 检查 timescale 与 `netlist_health`。
- **层次与信号**：`find_instances`、`list_modules`、`scope_info`、`list_signals`、`signal_info`、`files`。
- **值查询与采样**：`signal_values`（支持单点、窄窗口、多信号批量）、`sample_at_clock`（按时钟沿对齐逐拍表，最适合时序/协议排查）、`signal_activity`、`find_time_windows`。
- **时序与状态机**：`fsm_transitions`（提取实际发生的 FSM 跳转）、`fold_transactions`（按自定义条件折叠事务）。
- **驱动与追踪**：`signal_drivers`、`signal_fanin`、`signal_downstream`、`signal_connectivity`、`signal_loads`、`active_drivers`、`driver_contributors`、`trace_value`、`trace_x`。
- **对比与可视化**：有 pass/fail 双波形时优先用 `diff_waveforms` 定位首个分歧点；需要人工直观复核时用 `open_wave_view` / `update_wave_view` 弹出浏览器波形并钉住出错时刻；排查结束调用 `close_session` 释放会话。
- **显式降级**：如果 `wave-mcp` 不可用或无法处理当前波形，先明确报告阻塞原因；仅对 `.vcd` 文件且在说明降级原因后，才可使用 `scripts/vcd_extract_template.py` 做临时离线抽取。

## 执行流程（Phase 0–9）

详细步骤见 `references/core_workflow.md`（Phases 1–5）、`references/phase0_input_package.md`（Phase 0）和 `references/fix_and_verify_loop.md`（Phases 6–9）：

- **Phase 0 — Frame the problem**：整理输入包；描述模糊时按 `references/phase0_input_package.md` 追问最高价值缺项。
- **Phase 1 — Fast DUT-oriented triage**：提取首个失败签名、分类失败类型、缩小候选 DUT/protocol cone，优先避免被级联错误带偏。
- **Phase 2 — Locate RTL code**：定位候选模块与关键信号，建立静态依赖线索（可结合 `open_static_session` 或源码检索）。
- **Phase 3 — Query waveform through `wave-mcp`**：用 `prepare_session` + `session_info` 打开会话，先查 5–10 个候选信号与窄时间窗，再用 `sample_at_clock` / `active_drivers` / `trace_value` / `trace_x` / `diff_waveforms` 追查因果链。
- **Phase 4 — Cross-reference and analyze**：以 `session_info` 的真实 timescale 对齐波形时间线、log 事件与 RTL 分支（只看未注释的有效代码），多 DUT 场景对比两端先分歧侧，完成根因分类。
- **Phase 5 — Report localization（Gate A）**：输出结构化根因定位报告（完整模式下写入 `doc/debug/<case>/<report>.md`）。若仅定位则到此结束；若需修复则在此停下等待人工确认。
- **Phase 6 — Fix plan（Gate B）**：用户明确确认定位后，按 `references/fix_and_verify_loop.md` 编写 `fix_plan.md` 并停下等待方案确认。
- **Phase 7 — Patch**：用户明确确认方案后，按方案范围修改 RTL/TB 代码。
- **Phase 8 — Verify**：构建或更新最小模块级仿真并运行至通过；若失败则分析原因、修订方案并退回 Gate B，禁止盲目连续 patch。
- **Phase 9 — Final closure**：汇总已确认定位、修复方案、改动文件、模块仿真结果及后续 UVM 回归建议。

## 人工确认门（端到端修复必须遵守）

1. **Gate A（定位确认门）**：输出根因定位报告后停止，必须收到用户明确确认（如「确认定位」「继续出方案」）才进入 Phase 6。
2. **Gate B（方案确认门）**：输出修复方案后停止，必须收到用户明确确认（如「确认方案」「开始改代码」）才允许修改任何 RTL/TB 代码。

不得从沉默、模糊回复或历史无关确认中推断授权。

## 异常处理原则

- **缺少波形**：先基于 log + RTL（或 `open_static_session` 静态网表）给出 `likely / speculative` 级分析，并明确标出缺失证据。
- **波形过大**：通过 `wave-mcp` 使用窄时间窗、定向信号或范围过滤，不做全量解析。
- **网表覆盖不全**：若 `session_info` 显示 `netlist_health` 有告警或覆盖率不完整，降低静态驱动结论置信度并回源 RTL 人工核对。
- **波形与 log 矛盾**：以波形 + RTL 交叉验证为准，同时检查 UVM monitor / scoreboard 是否存在采样时序或模型误报。
- **模块仿真失败**：立即停止继续修改代码，分析失败原因、更新 `fix_plan.md` 并重新过 Gate B。

## 参考资料

按需加载，不要一次性全量读取：

| 文件 | 何时读取 |
|---|---|
| `references/phase0_input_package.md` | 用户输入不完整或描述模糊，需要追问清单和模板时 |
| `references/core_workflow.md` | 执行 Phase 1–5 完整排查、工作区规范与定位报告模板时 |
| `references/fix_and_verify_loop.md` | 通过 Gate A、进入 Phase 6–9 修复与验证闭环时 |
| `references/example_case_retry_ackid.md` | 遇到协议重传/序列号错位类问题，需要参考完整推理范式时 |
| `scripts/vcd_extract_template.py` | 仅在 `wave-mcp` 不可用且需要离线抽取 `.vcd` 时使用 |
| `evals/evals.json` | 评估本 Skill 触发与输出质量的测试用例 |
