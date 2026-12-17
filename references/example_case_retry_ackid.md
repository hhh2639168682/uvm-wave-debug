# Worked Example (Sanitized): Packet Retry & Sequence-ID Misalignment

> This is a generic, sanitized example illustrating how `uvm-wave-debug` combines `wave-mcp` evidence with RTL inspection to separate a downstream symptom from its true upstream root cause, and then form a scoped fix plan.

## 1. Symptom & First Failure

- **Failure type**: Protocol error — RX peer raises an unexpected sequence-ID / NACK error after a retry event.
- **First error**: At `t = 126351.7 ns`, `tb_top.u_dut.u_rx_proto` reports `rx_seq_id_err`: incoming packet `seq_id = 0x1c`, while local `exp_seq_id = 0x1d`.
- **Initial trap to avoid**: Looking only at `126351.7 ns` makes the restart reload logic (`exp_seq_id <= committed_seq_id`) look suspicious. Following the causal chain backward shows that the reload itself was fine — `committed_seq_id` had already been corrupted ~435 ns earlier.

## 2. `wave-mcp` Investigation Sequence

1. **Session setup**:
   - `prepare_session(wave_path="sim/retry_case.fst", top="tb_top", filelist_path="rtl/dut.f")`
   - `session_info()` → confirms timescale (`1ps`) and healthy netlist coverage.
2. **Locate target signals**:
   - `find_instances(pattern="*rx_fsm*")` → `tb_top.u_dut.u_rx_fsm`, `tb_top.u_dut.u_rx_seq_trk`
   - `list_signals(scope="tb_top.u_dut.u_rx_fsm", pattern="*send*")` → `send_ack`, `send_retry`, `pkt_eop`, `retry_cond`
3. **Trace backward from `exp_seq_id = 0x1d`**:
   - `trace_value(signal="tb_top.u_dut.u_rx_seq_trk.exp_seq_id", time=126346700)` shows `exp_seq_id` reloaded from `committed_seq_id = 0x1d` during retry restart.
   - `signal_values` + `sample_at_clock` on `committed_seq_id`, `send_ack`, `send_retry`, `pkt_eop` in window `[125880 ns, 125940 ns]` reveals:

| Time (ns) | `committed_seq_id` | `exp_seq_id` | `send_retry` | `send_ack` | Observation |
|---:|---:|---:|---:|---:|---|
| 125900.0 | `0x1c` | `0x1c` | `0` | `0` | Normal baseline before retry packet |
| 125911.7 | `0x1c` | `0x1c` | `1` | `1` | **Anomaly**: `send_retry` and `send_ack` assert on the same cycle for the same packet |
| 125916.7 | `0x1d` | `0x1c` | `0` | `0` | `committed_seq_id` increments on `send_ack` even though packet was retried |
| 126341.7 | `0x1d` | `0x1d` | `0` | `0` | Peer retransmits `seq_id = 0x1c` after restart; `exp_seq_id` reloaded `0x1d` → mismatch |

4. **Confirm active RTL drivers**:
   - `active_drivers(signal="tb_top.u_dut.u_rx_fsm.send_ack", time=125911700)` and `signal_drivers` pinpoint two independent assignments in `rx_fsm.sv`:
     - `send_retry` triggers at SOP/mid-packet when buffer pressure (`retry_cond`) is asserted.
     - `send_ack` triggers at a deeper pipeline stage (`pkt_eop_d2`) checking only `link_ok && !err_occ`, **without masking packets previously flagged for retry**.

## 3. Root Cause Classification

- **Category**: RTL bug (pipeline-stage misalignment & missing mutual exclusion in `rx_fsm.sv`).
- **Why not patch `u_rx_seq_trk`**: Incrementing `committed_seq_id` on `send_ack` is architecturally valid; the invariant violated is that a single packet must never generate both `send_retry` and `send_ack`.

## 4. Scoped Fix Plan Summary (Gate B Pattern)

- **Proposed change**: Latch a per-packet `pkt_retry_pending` flag when `retry_cond` fires and pipeline/align it to the same stage as `pkt_eop_d2`, clearing it at packet completion or link reset; gate `send_ack` with `& ~pkt_retry_mask` so `send_retry` and `send_ack` are mutually exclusive per packet.
- **Module-level verification checkpoints**:
  1. Normal packet without `retry_cond` → `send_ack = 1`, `send_retry = 0`, `committed_seq_id` increments by 1.
  2. Multi-beat packet with `retry_cond` asserted at SOP and deasserted before EOP → `send_retry = 1`, `send_ack = 0`, `committed_seq_id` stays unchanged.
  3. Back-to-back retry packet followed by normal packet → mask clears cleanly at EOP so the next packet is accepted normally.
  4. SVA assertion: `assert property (@(posedge clk) disable iff (!rst_n) !(send_retry && send_ack));`.
