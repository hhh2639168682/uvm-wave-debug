#!/usr/bin/env python3
"""Offline fallback VCD signal-transition extraction script for the uvm-wave-debug skill.

Use this script ONLY when the `wave-mcp` MCP server is unavailable and you have
explicitly documented the fallback reason.

Usage (from the case workspace):
    cp <skill_dir>/scripts/vcd_extract_template.py wave/<case>/scripts/extract_01_<topic>.py
    # edit CODES below with target VCD identifier codes, then:
    python3 wave/<case>/scripts/extract_01_<topic>.py <vcd_file> \
        > wave/<case>/outputs/extract_01_<topic>.txt 2>&1

Do not rewrite this parsing loop from scratch per case; only edit CODES and,
if needed, add extra derived/printed fields.
"""
import pathlib
import sys

case_dir = pathlib.Path(__file__).resolve().parents[1]
project_dir = case_dir.parents[1]
raw_vcd_path = (
    pathlib.Path(sys.argv[1])
    if len(sys.argv) > 1
    else pathlib.Path((case_dir / "waveform.path").read_text().strip())
)
vcd_path = raw_vcd_path if raw_vcd_path.is_absolute() else project_dir / raw_vcd_path
if not vcd_path.exists():
    vcd_path = raw_vcd_path

# Map VCD identifier codes (from `grep '$var' <vcd_file> | grep '<signal_name>'`) to
# human-readable names. Start with 5-10 signals; widen only if the root cause isn't clear.
CODES = {
    "<code>": "<human_name>",
    # ... add target codes
}

code_set = set(CODES.keys())
current_time = 0
prev = {name: None for name in CODES.values()}

with open(vcd_path, "r", errors="ignore") as f:
    for line in f:
        line = line.rstrip("\n\r")
        if line.startswith("#"):
            current_time = int(line[1:])
            continue
        if not line or line.startswith("$"):
            continue
        if line.startswith("b"):
            parts = line.split(" ", 1)
            if len(parts) < 2:
                continue
            val, code = parts[0][1:], parts[1]
        else:
            val, code = line[0], line[1:]
        if code in code_set:
            name = CODES[code]
            if val != prev[name]:
                print(f"{current_time:>16}  {name:>25}  {prev[name]} -> {val}")
                prev[name] = val
