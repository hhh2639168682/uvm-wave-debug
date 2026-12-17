# UVM Wave Debug Skill (`uvm-wave-debug`)

`uvm-wave-debug` 是一个面向芯片验证与数字前端工程师的 AI Agent Skill，用于 **UVM 仿真失败的波形驱动根因定位与修复闭环**。它结合腾讯蓬莱实验室开源的 **[Tencent/wave-mcp](https://github.com/Tencent/wave-mcp)**，以 FST/VCD/FSDB 波形和 RTL 网表作为主证据，联动仿真 log 与源码，输出可追溯的根因分析报告，并在端到端修复场景下强制执行双人工确认门与模块级仿真验证。

## 核心能力

- **适用场景**：scoreboard mismatch、SVA assertion failure、协议错误、DUT FSM 异常、timeout/hang、X 态追源、pass/fail 双波形首分歧对比，以及从根因定位推进到 RTL 修复和模块级验证的闭环任务。
- **双模式运行**：
  - **轻量定位模式**：快速定位单个问题，直接在对话中给出证据链与结论，不污染业务仓库目录。
  - **完整归档 / 修复闭环模式**：建立 `wave/<case>/` 证据工作区与 `doc/debug/<case>/` 报告，严格遵守定位确认门（Gate A）→ 修复方案确认门（Gate B）→ 改代码 → 模块级仿真验证通过。
- **深度对齐 `wave-mcp`**：围绕 `prepare_session`、`find_instances`、`signal_values`、`sample_at_clock`、`fsm_transitions`、`active_drivers`、`trace_value`、`trace_x`、`diff_waveforms`、`open_wave_view` 等官方工具设计排查工作流。

## 前置依赖：`Tencent/wave-mcp`

本 Skill 依赖腾讯蓬莱实验室验证团队开源的 **[Tencent/wave-mcp](https://github.com/Tencent/wave-mcp)**（Apache-2.0 开源、免商用 License 的 RTL 波形调试 MCP Server）：

- 支持 **FST 直读** 及 **VCD / FSDB 自动转 FST**（FSDB 转换需配置 `VERDI_HOME`，不占 Verdi license），并结合 `pyslang` 构建 SystemVerilog 网表以支持静态/动态驱动分析与值追踪。

### 1. 安装 `wave-mcp`

```bash
# Python 3.10 - 3.13（离线/隔离网部署请参考上游仓库 docs/DEPLOY_AIRGAP.md）
pip install wave-mcp
```

### 2. 在 AI Agent 中配置 MCP Server

将 MCP Server 名称配置为 **`wave-mcp`**。

- **Claude Code / Cursor / Gemini CLI / Antigravity 等（`mcpServers` JSON）**：

```json
{
  "mcpServers": {
    "wave-mcp": {
      "command": "python",
      "args": ["-m", "wave_mcp.server"]
    }
  }
}
```

- **Codex（`~/.codex/config.toml` 或项目级 `.codex/config.toml`）**：

```toml
[mcp_servers.wave-mcp]
command = "python"
args = ["-m", "wave_mcp.server"]
```

> 说明：
> - 如果希望 Agent 通过 `prepare_session` 动态打开任意波形并建网表，可按上述方式启动（或参考上游使用 HTTP 模式 `python -m wave_mcp.server --transport http --port 8000`）；如果已有固定 session 目录，也可在 `args` 中追加 `"--session", "/abs/path/to/sessions/my_module"`。
> - 读取 `.fsdb` 波形时，请按上游文档配置 `VERDI_HOME` 环境变量（指向 Verdi 安装根目录）。
> - 更多参数与离线部署方式详见 [Tencent/wave-mcp](https://github.com/Tencent/wave-mcp)。

## 安装本 Skill

将本仓库克隆到你所用 Agent 的 skills 目录中即可：

```bash
# 通用路径（支持 Codex / Antigravity / 多工具共享的 ~/.agents/skills）
git clone https://github.com/hhh2639168682/uvm-wave-debug.git ~/.agents/skills/uvm-wave-debug

# 或安装到 Claude Code 用户级 skills 目录
git clone https://github.com/hhh2639168682/uvm-wave-debug.git ~/.claude/skills/uvm-wave-debug
```

## 文件结构

```text
uvm-wave-debug/
├── README.md
├── SKILL.md                                  # Skill 入口（触发说明、工具映射、Phase 0-9 总览）
├── CHANGELOG.md
├── evals/
│   └── evals.json                            # 触发与输出质量评估用例
├── scripts/
│   └── vcd_extract_template.py               # wave-mcp 不可用时的离线 VCD 降级抽取模板
└── references/
    ├── phase0_input_package.md               # Phase 0 输入包与追问模板
    ├── core_workflow.md                      # Phase 1-5 完整定位流程、工作区与报告规范
    ├── fix_and_verify_loop.md                # Phase 6-9 修复方案、改码与模块级仿真闭环
    └── example_case_retry_ackid.md           # 脱敏范例：协议重传/序列号错位定位与修复推理
```

## 快速使用

提供失败 log、波形路径、失败时间、expected/actual 差异或 DUT 层级后，直接向 Agent 发起定位请求：

```text
请用 uvm-wave-debug 帮我定位这个 UVM 失败：
test: <test_name>
seed: <seed>
first error: <first UVM_ERROR / assertion>
fail time: <timestamp + unit>
expected/actual: <mismatch detail>
waveform: <fst/fsdb/vcd path>
dut top: <top hierarchy>
filelist: <rtl.f path>
```

## 核心原则

- **波形优先**：波形展示硬件真实行为，log 展示 testbench 观测结果；两者冲突时以波形和 RTL 交叉验证为准。
- **首因优先**：先定位首个分歧/失败时刻，不追逐后续级联错误。
- **窄窗口推进**：先查询 5–10 个候选信号和窄时间窗，利用 `sample_at_clock` / `active_drivers` / `trace_value` / `trace_x` 顺藤摸瓜。
- **双确认门**：端到端修复必须通过定位确认门（Gate A）和方案确认门（Gate B），RTL 修改后必须跑通模块级仿真。
