"""
End-to-End 6-DoF Simulation -> Binary Blackbox -> Debrief Pipeline
Team: ARAT | Project: YILDIRIM (2027 TEKNOFEST Su Altı Roketi)

Connects:
1. `ClosedLoop6DoFMissionSimulator` (6-DoF SIL simulation)
2. `BlackboxParser` (`<IffffBB` ESP32-S3 PSRAM binary blackbox encoding & decoding)
3. `FlightDebriefAnalyzer` (Mission KPIs, anomaly detection & Markdown debrief)
"""

from __future__ import annotations

import argparse
import json
import os
import struct
import sys
from typing import Any, Dict, List, Optional

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from sim.closed_loop_6dof_sim import ClosedLoop6DoFMissionSimulator
from src.gcs.blackbox_parser import BlackboxParser, RECORD_FORMAT
from src.gcs.preflight_and_analyzer import FlightDebriefAnalyzer

STAGE_TO_STATE_ID: Dict[str, int] = {
    "IDLE": 0,
    "CRUISE_OUT": 1,
    "CRUISE_30M": 1,
    "TURN_180": 2,
    "RETURN_CRUISE": 3,
    "SURFACE_RECOVERY": 4,
    "YUNUSLAMA_PITCH_UP": 4,
    "SURFACE_HOLD_AND_FIRE": 5,
    "ROCKET_LAUNCHED": 5,
    "COMPLETE": 6,
}


def _map_thrust_to_pwm(thrust_n: float) -> float:
    if thrust_n <= 0.1:
        return 1500.0
    pwm = 1500.0 + (float(thrust_n) / 75.0) * 350.0
    return max(1500.0, min(2000.0, pwm))


def _map_fin_deg_to_u8_offset(fin_deg: float) -> int:
    # BlackboxParser reconstructs fin_top_pwm = 1500 + fin_offset (uint8 0..255)
    offset = int(round(max(0.0, float(fin_deg)) * 10.0))
    return max(0, min(255, offset))


def sim_log_to_blackbox_inputs(sim_log: List[Dict[str, Any]], rocket_fired: bool = False) -> List[Dict[str, Any]]:
    """Converts ClosedLoop6DoFMissionSimulator log entries into Blackbox-ready dicts."""
    records: List[Dict[str, Any]] = []
    for entry in sim_log:
        fin_angles = entry.get("fin_angles_deg") or [0.0]
        fin0_deg = float(fin_angles[0])
        stage_name = str(entry.get("stage", "IDLE"))
        state_id = STAGE_TO_STATE_ID.get(stage_name, 0)
        if entry.get("rocket_fired"):
            state_id = max(state_id, 5)
        records.append(
            {
                "timestamp_ms": max(0, int(round(float(entry.get("t", 0.0)) * 1000.0))),
                "depth_m": float(entry.get("depth_m", 0.0)),
                "pitch_deg": float(entry.get("pitch_deg", 0.0)),
                "heading_deg": float(entry.get("heading_deg", 0.0)),
                "motor_pwm": _map_thrust_to_pwm(float(entry.get("thrust_n", 0.0))),
                "fin_top_pwm_offset": _map_fin_deg_to_u8_offset(fin0_deg),
                "mission_state": state_id,
                "roll_deg": float(entry.get("roll_deg", 0.0)),
                "u_surge_m_s": float(entry.get("u_surge_m_s", 0.0)),
                "fin_angles_deg": [float(a) for a in fin_angles],
                "safe_to_arm": bool(entry.get("rocket_fired", False)) or state_id == 5,
            }
        )

    if rocket_fired and records and not records[-1]["safe_to_arm"]:
        last = dict(records[-1])
        last["timestamp_ms"] += 100
        last["mission_state"] = 5
        last["safe_to_arm"] = True
        records.append(last)

    return records


def encode_blackbox_records(records: List[Dict[str, Any]]) -> bytes:
    """Packs telemetry dicts into ESP32-S3 PSRAM binary format (`<IffffBB`)."""
    chunks: List[bytes] = []
    for rec in records:
        ts_ms = max(0, int(rec.get("timestamp_ms", 0)))
        depth_m = float(rec.get("depth_m", 0.0))
        pitch_deg = float(rec.get("pitch_deg", 0.0))
        heading_deg = float(rec.get("heading_deg", 0.0))
        motor_pwm = float(rec.get("motor_pwm", 1500.0))

        if "fin_top_pwm_offset" in rec:
            fin_offset = int(rec["fin_top_pwm_offset"])
        elif "fin_top_pwm" in rec:
            fin_offset = int(round(float(rec["fin_top_pwm"]) - 1500.0))
        else:
            fin_offset = 0
        fin_offset = max(0, min(255, fin_offset))

        mission_state = max(0, min(255, int(rec.get("mission_state", 0))))
        chunks.append(
            struct.pack(
                RECORD_FORMAT,
                ts_ms,
                depth_m,
                pitch_deg,
                heading_deg,
                motor_pwm,
                fin_offset,
                mission_state,
            )
        )
    return b"".join(chunks)


def run_6dof_blackbox_roundtrip(
    stage: int = 2,
    dt: float = 0.02,
    output_bin_path: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Runs 6-DoF closed-loop simulation -> packs binary blackbox -> parses via BlackboxParser
    -> runs FlightDebriefAnalyzer -> returns structured KPIs and Markdown debrief.
    """
    sim = ClosedLoop6DoFMissionSimulator(mode=stage)
    sim_result = sim.run(max_duration_s=95.0 if stage == 1 else 55.0, dt=dt)

    source_records = sim_log_to_blackbox_inputs(
        sim.log, rocket_fired=bool(sim_result.get("rocket_fired", False))
    )
    raw_bytes = encode_blackbox_records(source_records)

    if output_bin_path:
        os.makedirs(os.path.dirname(os.path.abspath(output_bin_path)), exist_ok=True)
        with open(output_bin_path, "wb") as f:
            f.write(raw_bytes)

    parser = BlackboxParser()
    parsed_records = parser.parse_binary(raw_bytes)
    parser_summary = parser.compute_summary()

    # Merge roll/surge/fin vectors onto parsed binary records for full KPI debrief
    debrief_records: List[Dict[str, Any]] = []
    for parsed, src in zip(parsed_records, source_records):
        merged = dict(parsed)
        merged["roll_deg"] = src["roll_deg"]
        merged["u_surge_m_s"] = src["u_surge_m_s"]
        merged["fin_angles_deg"] = src["fin_angles_deg"]
        merged["safe_to_arm"] = src["safe_to_arm"]
        debrief_records.append(merged)

    analyzer = FlightDebriefAnalyzer()
    debrief = analyzer.analyze(debrief_records)
    debrief_md = analyzer.format_debrief_markdown(debrief)

    return {
        "stage": stage,
        "sim_completed": bool(sim_result["completed"]),
        "sim_final_stage": sim_result["final_stage"],
        "raw_byte_count": len(raw_bytes),
        "parsed_count": len(parsed_records),
        "parser_summary": parser_summary,
        "debrief": debrief,
        "debrief_markdown": debrief_md,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="YILDIRIM 6-DoF -> Binary Blackbox -> Debrief Exporter")
    parser.add_argument("--stage", type=int, choices=[1, 2], default=2, help="Mission stage (1 or 2)")
    parser.add_argument("--dt", type=float, default=0.02, help="6-DoF simulation time step (s)")
    parser.add_argument("--output-bin", type=str, default=None, help="Optional path to save binary blackbox file")
    parser.add_argument("--json", action="store_true", help="Print JSON summary instead of Markdown")
    args = parser.parse_args()

    result = run_6dof_blackbox_roundtrip(stage=args.stage, dt=args.dt, output_bin_path=args.output_bin)
    if args.json:
        printable = {k: v for k, v in result.items() if k != "debrief_markdown"}
        print(json.dumps(printable, indent=2))
    else:
        print(f"=== YILDIRIM 6-DoF BLACKBOX PIPELINE (STAGE {args.stage}) ===")
        print(
            f"Sim Stage: {result['sim_final_stage']} | Binary Size: {result['raw_byte_count']} B | "
            f"Parsed Records: {result['parsed_count']}"
        )
        print()
        print(result["debrief_markdown"])
    return 0 if result["sim_completed"] and result["parsed_count"] > 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
