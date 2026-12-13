"""
YILDIRIM Pre-Flight Readiness Checker & Post-Flight Blackbox Debrief Analyzer
ARAT Team — 2027 TEKNOFEST Su Altı Roket Yarışması (Temel Görev Kategorisi)

Provides:
- PreflightChecker: Evaluates live/snapshot telemetry against YILDIRIM pre-flight
  readiness criteria and produces structured PASS / WARN / FAIL diagnostics.
- FlightDebriefAnalyzer: Computes mission KPIs and anomaly flags from parsed
  blackbox or telemetry records and renders a Markdown post-flight debrief.
- CLI entrypoint: `python src/gcs/preflight_and_analyzer.py --demo`
"""

import argparse
import json
import math
import os
import sys
from typing import Any, Dict, List, Optional

try:
    from src.gcs.blackbox_parser import BlackboxParser
except ImportError:
    try:
        from gcs.blackbox_parser import BlackboxParser
    except ImportError:
        from blackbox_parser import BlackboxParser


def _is_finite_number(val: Any) -> bool:
    if isinstance(val, bool) or val is None:
        return False
    try:
        return math.isfinite(float(val))
    except (TypeError, ValueError):
        return False


class PreflightChecker:
    """
    Evaluates a live or snapshot telemetry dictionary against YILDIRIM pre-flight
    readiness criteria (4S LiPo voltage, FreeRTOS CPU load, hydrostatic depth
    sensor near surface, level attitude, E-Stop clear, and 60s lockout timer).
    """

    def __init__(
        self,
        min_battery_pass_v: float = 14.8,
        min_battery_warn_v: float = 14.2,
        max_cpu_pass_pct: float = 65.0,
        max_cpu_fail_pct: float = 80.0,
        min_surface_depth_m: float = -0.10,
        max_surface_depth_pass_m: float = 0.30,
        max_surface_depth_warn_m: float = 0.60,
        max_level_pass_deg: float = 10.0,
        max_level_warn_deg: float = 15.0,
    ):
        self.min_battery_pass_v = min_battery_pass_v
        self.min_battery_warn_v = min_battery_warn_v
        self.max_cpu_pass_pct = max_cpu_pass_pct
        self.max_cpu_fail_pct = max_cpu_fail_pct
        self.min_surface_depth_m = min_surface_depth_m
        self.max_surface_depth_pass_m = max_surface_depth_pass_m
        self.max_surface_depth_warn_m = max_surface_depth_warn_m
        self.max_level_pass_deg = max_level_pass_deg
        self.max_level_warn_deg = max_level_warn_deg

    def evaluate(self, telemetry: Dict[str, Any]) -> Dict[str, Any]:
        """
        Evaluate telemetry snapshot and return structured pre-flight report.

        Returns a dict with:
        - vehicle: "YILDIRIM"
        - overall_status: "PASS" | "WARN" | "FAIL"
        - ready_for_launch: True if no FAIL checks exist
        - summary: counts of pass/warn/fail/total
        - checks: list of structured check dicts
        """
        checks: List[Dict[str, Any]] = [
            self._check_battery(telemetry),
            self._check_cpu_load(telemetry),
            self._check_depth_sensor(telemetry),
            self._check_attitude_level(telemetry),
            self._check_estop(telemetry),
            self._check_lockout_timer(telemetry),
        ]

        pass_cnt = sum(1 for c in checks if c["status"] == "PASS")
        warn_cnt = sum(1 for c in checks if c["status"] == "WARN")
        fail_cnt = sum(1 for c in checks if c["status"] == "FAIL")

        if fail_cnt > 0:
            overall = "FAIL"
        elif warn_cnt > 0:
            overall = "WARN"
        else:
            overall = "PASS"

        return {
            "vehicle": "YILDIRIM",
            "overall_status": overall,
            "ready_for_launch": fail_cnt == 0,
            "summary": {
                "pass": pass_cnt,
                "warn": warn_cnt,
                "fail": fail_cnt,
                "total": len(checks),
            },
            "checks": checks,
        }

    def _check_battery(self, t: Dict[str, Any]) -> Dict[str, Any]:
        raw = t.get("battery_v", t.get("battery"))
        if not _is_finite_number(raw):
            return {
                "name": "battery_voltage",
                "status": "FAIL",
                "value": raw,
                "threshold": f">= {self.min_battery_pass_v:.1f} V",
                "message": "Battery voltage telemetry missing or invalid",
            }
        v = float(raw)
        if v >= self.min_battery_pass_v:
            status = "PASS"
            msg = f"4S LiPo pack nominal ({v:.2f} V)"
        elif v >= self.min_battery_warn_v:
            status = "WARN"
            msg = f"4S LiPo below full-pack threshold ({v:.2f} V < {self.min_battery_pass_v:.1f} V)"
        else:
            status = "FAIL"
            msg = f"4S LiPo critically low ({v:.2f} V < {self.min_battery_warn_v:.1f} V)"
        return {
            "name": "battery_voltage",
            "status": status,
            "value": round(v, 2),
            "threshold": f">= {self.min_battery_pass_v:.1f} V",
            "message": msg,
        }

    def _check_cpu_load(self, t: Dict[str, Any]) -> Dict[str, Any]:
        raw = t.get("cpu_load_pct")
        if not _is_finite_number(raw):
            return {
                "name": "cpu_load",
                "status": "WARN",
                "value": raw,
                "threshold": f"< {self.max_cpu_fail_pct:.0f}%",
                "message": "CPU load telemetry unavailable",
            }
        cpu = float(raw)
        if cpu < 0.0 or cpu > 100.0:
            status = "FAIL"
            msg = f"CPU load out of range ({cpu:.1f}%)"
        elif cpu < self.max_cpu_pass_pct:
            status = "PASS"
            msg = f"FreeRTOS load nominal ({cpu:.1f}%)"
        elif cpu < self.max_cpu_fail_pct:
            status = "WARN"
            msg = f"FreeRTOS load elevated ({cpu:.1f}%)"
        else:
            status = "FAIL"
            msg = f"FreeRTOS load excessive ({cpu:.1f}% >= {self.max_cpu_fail_pct:.0f}%)"
        return {
            "name": "cpu_load",
            "status": status,
            "value": round(cpu, 1),
            "threshold": f"< {self.max_cpu_fail_pct:.0f}%",
            "message": msg,
        }

    def _check_depth_sensor(self, t: Dict[str, Any]) -> Dict[str, Any]:
        raw = t.get("depth_m")
        if not _is_finite_number(raw):
            return {
                "name": "depth_sensor",
                "status": "FAIL",
                "value": raw,
                "threshold": f"{self.min_surface_depth_m:.2f}..{self.max_surface_depth_pass_m:.2f} m",
                "message": "Depth sensor reading missing or invalid",
            }
        d = float(raw)
        if self.min_surface_depth_m <= d <= self.max_surface_depth_pass_m:
            status = "PASS"
            msg = f"Depth sensor valid & near surface ({d:.2f} m)"
        elif self.max_surface_depth_pass_m < d <= self.max_surface_depth_warn_m:
            status = "WARN"
            msg = f"Vehicle slightly submerged ({d:.2f} m)"
        else:
            status = "FAIL"
            msg = f"Depth sensor fault or vehicle submerged ({d:.2f} m)"
        return {
            "name": "depth_sensor",
            "status": status,
            "value": round(d, 3),
            "threshold": f"{self.min_surface_depth_m:.2f}..{self.max_surface_depth_pass_m:.2f} m",
            "message": msg,
        }

    def _check_attitude_level(self, t: Dict[str, Any]) -> Dict[str, Any]:
        raw_roll = t.get("roll_deg")
        raw_pitch = t.get("pitch_deg")
        if not (_is_finite_number(raw_roll) and _is_finite_number(raw_pitch)):
            return {
                "name": "attitude_level",
                "status": "FAIL",
                "value": {"roll_deg": raw_roll, "pitch_deg": raw_pitch},
                "threshold": f"|roll|, |pitch| <= {self.max_level_pass_deg:.1f} deg",
                "message": "IMU roll/pitch telemetry missing or invalid",
            }
        roll = float(raw_roll)
        pitch = float(raw_pitch)
        max_tilt = max(abs(roll), abs(pitch))
        if max_tilt <= self.max_level_pass_deg:
            status = "PASS"
            msg = f"Attitude level (roll={roll:.1f} deg, pitch={pitch:.1f} deg)"
        elif max_tilt <= self.max_level_warn_deg:
            status = "WARN"
            msg = f"Attitude tilt marginal (roll={roll:.1f} deg, pitch={pitch:.1f} deg)"
        else:
            status = "FAIL"
            msg = f"Attitude out of level tolerance (roll={roll:.1f} deg, pitch={pitch:.1f} deg)"
        return {
            "name": "attitude_level",
            "status": status,
            "value": {"roll_deg": round(roll, 2), "pitch_deg": round(pitch, 2)},
            "threshold": f"|roll|, |pitch| <= {self.max_level_pass_deg:.1f} deg",
            "message": msg,
        }

    def _check_estop(self, t: Dict[str, Any]) -> Dict[str, Any]:
        estop = bool(t.get("estop_active", t.get("estop", False)))
        if not estop:
            return {
                "name": "estop_clear",
                "status": "PASS",
                "value": False,
                "threshold": "estop_active == False",
                "message": "Hardware/software E-Stop is clear",
            }
        return {
            "name": "estop_clear",
            "status": "FAIL",
            "value": True,
            "threshold": "estop_active == False",
            "message": "E-Stop is ACTIVE — launch inhibited",
        }

    def _check_lockout_timer(self, t: Dict[str, Any]) -> Dict[str, Any]:
        lockout = t.get("lockout_60s_ok")
        if lockout is None and isinstance(t.get("interlock"), dict):
            lockout = t["interlock"].get("lockout_60s_ok")
        if lockout is None:
            return {
                "name": "lockout_60s_timer",
                "status": "WARN",
                "value": None,
                "threshold": "lockout_60s_ok == True",
                "message": "60s safety lockout timer status unavailable",
            }
        if bool(lockout):
            return {
                "name": "lockout_60s_timer",
                "status": "PASS",
                "value": True,
                "threshold": "lockout_60s_ok == True",
                "message": "60s safety lockout timer verified ready",
            }
        return {
            "name": "lockout_60s_timer",
            "status": "FAIL",
            "value": False,
            "threshold": "lockout_60s_ok == True",
            "message": "60s safety lockout timer still active — wait before launch",
        }


class FlightDebriefAnalyzer:
    """
    Analyzes a sequence of parsed blackbox or telemetry records to compute
    YILDIRIM mission KPIs, detect anomalies, and format a Markdown debrief.
    """

    def __init__(
        self,
        fin_saturation_deg: float = 20.0,
        fin_saturation_pwm_offset: float = 200.0,
        max_safe_depth_m: float = 3.0,
        low_battery_warn_v: float = 14.4,
        low_battery_crit_v: float = 14.0,
        max_safe_roll_deg: float = 25.0,
        max_fin_sat_warn_pct: float = 25.0,
        dropout_gap_s: float = 2.0,
    ):
        self.fin_saturation_deg = fin_saturation_deg
        self.fin_saturation_pwm_offset = fin_saturation_pwm_offset
        self.max_safe_depth_m = max_safe_depth_m
        self.low_battery_warn_v = low_battery_warn_v
        self.low_battery_crit_v = low_battery_crit_v
        self.max_safe_roll_deg = max_safe_roll_deg
        self.max_fin_sat_warn_pct = max_fin_sat_warn_pct
        self.dropout_gap_s = dropout_gap_s

    def _extract_time_s(self, record: Dict[str, Any]) -> Optional[float]:
        if _is_finite_number(record.get("timestamp_ms")):
            return float(record["timestamp_ms"]) / 1000.0
        if _is_finite_number(record.get("timestamp")):
            return float(record["timestamp"])
        if _is_finite_number(record.get("t_s")):
            return float(record["t_s"])
        return None

    def _is_fin_saturated(self, record: Dict[str, Any]) -> bool:
        fin_angles = record.get("fin_angles_deg")
        if isinstance(fin_angles, (list, tuple)) and fin_angles:
            return any(
                _is_finite_number(a) and abs(float(a)) >= self.fin_saturation_deg
                for a in fin_angles
            )

        deg_keys = ("fin1_deg", "fin2_deg", "fin3_deg", "fin4_deg")
        if any(k in record for k in deg_keys):
            return any(
                _is_finite_number(record.get(k))
                and abs(float(record[k])) >= self.fin_saturation_deg
                for k in deg_keys
            )

        if _is_finite_number(record.get("fin_top_pwm")):
            return abs(float(record["fin_top_pwm"]) - 1500.0) >= self.fin_saturation_pwm_offset

        return False

    def _is_safe_to_arm(self, record: Dict[str, Any]) -> bool:
        if record.get("safe_to_arm") is True:
            return True
        state = record.get("mission_state", record.get("stage"))
        if isinstance(state, str) and state.upper() in {
            "ROCKET_ARMED_FIRE",
            "SAFE_TO_ARM",
            "ARMED",
            "LAUNCH",
        }:
            return True
        if isinstance(state, int) and state >= 5:
            return True
        return False

    def analyze(self, records: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Compute mission KPIs and anomaly flags from telemetry/blackbox records."""
        if not records:
            return {
                "record_count": 0,
                "duration_s": 0.0,
                "max_depth_m": 0.0,
                "avg_depth_m": 0.0,
                "min_battery_v": None,
                "max_pitch_deg": 0.0,
                "min_pitch_deg": 0.0,
                "max_abs_pitch_deg": 0.0,
                "max_abs_roll_deg": 0.0,
                "fin_saturation_pct": 0.0,
                "peak_surge_m_s": 0.0,
                "safe_to_arm_triggered": False,
                "safe_to_arm_count": 0,
                "anomalies": [
                    {
                        "code": "EMPTY_LOG",
                        "severity": "CRITICAL",
                        "message": "No telemetry or blackbox records available for analysis.",
                    }
                ],
            }

        times = [t for r in records if (t := self._extract_time_s(r)) is not None]
        duration_s = round(max(0.0, times[-1] - times[0]), 3) if len(times) >= 2 else 0.0

        depths = [float(r["depth_m"]) for r in records if _is_finite_number(r.get("depth_m"))]
        pitches = [float(r["pitch_deg"]) for r in records if _is_finite_number(r.get("pitch_deg"))]
        rolls = [abs(float(r["roll_deg"])) for r in records if _is_finite_number(r.get("roll_deg"))]
        batteries = [
            float(r.get("battery_v", r.get("battery")))
            for r in records
            if _is_finite_number(r.get("battery_v", r.get("battery")))
        ]
        surges = [
            float(r.get("surge_m_s", r.get("u_surge_m_s")))
            for r in records
            if _is_finite_number(r.get("surge_m_s", r.get("u_surge_m_s")))
        ]

        max_depth_m = round(max(depths), 3) if depths else 0.0
        avg_depth_m = round(sum(depths) / len(depths), 3) if depths else 0.0
        min_battery_v = round(min(batteries), 2) if batteries else None
        max_pitch_deg = round(max(pitches), 2) if pitches else 0.0
        min_pitch_deg = round(min(pitches), 2) if pitches else 0.0
        max_abs_pitch_deg = round(max(abs(p) for p in pitches), 2) if pitches else 0.0
        max_abs_roll_deg = round(max(rolls), 2) if rolls else 0.0
        peak_surge_m_s = round(max(surges), 2) if surges else 0.0

        sat_count = sum(1 for r in records if self._is_fin_saturated(r))
        fin_saturation_pct = round((sat_count / len(records)) * 100.0, 2)

        safe_arm_count = sum(1 for r in records if self._is_safe_to_arm(r))
        safe_to_arm_triggered = safe_arm_count > 0

        anomalies: List[Dict[str, str]] = []
        if min_battery_v is not None:
            if min_battery_v < self.low_battery_crit_v:
                anomalies.append({
                    "code": "LOW_BATTERY_CRITICAL",
                    "severity": "CRITICAL",
                    "message": f"Minimum battery voltage dropped to {min_battery_v:.2f} V (< {self.low_battery_crit_v:.1f} V).",
                })
            elif min_battery_v < self.low_battery_warn_v:
                anomalies.append({
                    "code": "LOW_BATTERY_WARN",
                    "severity": "WARN",
                    "message": f"Minimum battery voltage dipped to {min_battery_v:.2f} V (< {self.low_battery_warn_v:.1f} V).",
                })

        if max_depth_m > self.max_safe_depth_m:
            anomalies.append({
                "code": "EXCESSIVE_DEPTH",
                "severity": "CRITICAL",
                "message": f"Maximum depth {max_depth_m:.2f} m exceeded safe operational limit ({self.max_safe_depth_m:.1f} m).",
            })

        if fin_saturation_pct > self.max_fin_sat_warn_pct:
            anomalies.append({
                "code": "FIN_SATURATION_HIGH",
                "severity": "WARN",
                "message": f"X-rudder fin saturation reached {fin_saturation_pct:.1f}% (> {self.max_fin_sat_warn_pct:.0f}%).",
            })

        if max_abs_roll_deg > self.max_safe_roll_deg:
            anomalies.append({
                "code": "EXCESSIVE_ROLL",
                "severity": "CRITICAL",
                "message": f"Peak roll magnitude {max_abs_roll_deg:.1f} deg exceeded interlock limit ({self.max_safe_roll_deg:.0f} deg).",
            })

        if not safe_to_arm_triggered:
            anomalies.append({
                "code": "SAFE_TO_ARM_NOT_TRIGGERED",
                "severity": "WARN",
                "message": "Safe-to-Arm interlock was never triggered during the logged mission.",
            })

        max_gap_s = 0.0
        for i in range(1, len(times)):
            gap = times[i] - times[i - 1]
            if gap > max_gap_s:
                max_gap_s = gap
        if max_gap_s > self.dropout_gap_s:
            anomalies.append({
                "code": "TELEMETRY_DROPOUT",
                "severity": "WARN",
                "message": f"Detected telemetry/blackbox gap of {max_gap_s:.2f} s (> {self.dropout_gap_s:.1f} s).",
            })

        return {
            "record_count": len(records),
            "duration_s": duration_s,
            "max_depth_m": max_depth_m,
            "avg_depth_m": avg_depth_m,
            "min_battery_v": min_battery_v,
            "max_pitch_deg": max_pitch_deg,
            "min_pitch_deg": min_pitch_deg,
            "max_abs_pitch_deg": max_abs_pitch_deg,
            "max_abs_roll_deg": max_abs_roll_deg,
            "fin_saturation_pct": fin_saturation_pct,
            "peak_surge_m_s": peak_surge_m_s,
            "safe_to_arm_triggered": safe_to_arm_triggered,
            "safe_to_arm_count": safe_arm_count,
            "anomalies": anomalies,
        }

    def format_debrief_markdown(self, analysis: Dict[str, Any]) -> str:
        """Render a clean Markdown post-flight debrief report from analysis results."""
        batt_str = (
            f"{analysis['min_battery_v']:.2f} V"
            if analysis.get("min_battery_v") is not None
            else "N/A"
        )
        arm_str = (
            f"TRIGGERED ({analysis.get('safe_to_arm_count', 0)} frames)"
            if analysis.get("safe_to_arm_triggered")
            else "NOT TRIGGERED"
        )

        lines = [
            "# YILDIRIM Post-Flight Debrief Report",
            "",
            "## Mission KPI Summary",
            "",
            "| Metric | Value |",
            "| :--- | :--- |",
            f"| Total Records | {analysis.get('record_count', 0)} |",
            f"| Mission Duration | {analysis.get('duration_s', 0.0):.2f} s |",
            f"| Max Depth | {analysis.get('max_depth_m', 0.0):.3f} m |",
            f"| Avg Depth | {analysis.get('avg_depth_m', 0.0):.3f} m |",
            f"| Min Battery Voltage | {batt_str} |",
            f"| Max Pitch Angle | {analysis.get('max_pitch_deg', 0.0):.2f}° (min: {analysis.get('min_pitch_deg', 0.0):.2f}°) |",
            f"| Max |Roll| Angle | {analysis.get('max_abs_roll_deg', 0.0):.2f}° |",
            f"| Fin Saturation | {analysis.get('fin_saturation_pct', 0.0):.2f}% |",
            f"| Peak Surge Speed | {analysis.get('peak_surge_m_s', 0.0):.2f} m/s |",
            f"| Safe-to-Arm Status | {arm_str} |",
            "",
            "## Anomaly Flags",
            "",
        ]

        anomalies = analysis.get("anomalies", [])
        if not anomalies:
            lines.append("- None detected — nominal mission profile.")
        else:
            for item in anomalies:
                lines.append(
                    f"- **[{item['severity']}] `{item['code']}`**: {item['message']}"
                )

        return "\n".join(lines) + "\n"


def _build_demo_data():
    preflight_snapshot = {
        "battery_v": 15.6,
        "cpu_load_pct": 22.0,
        "depth_m": 0.04,
        "roll_deg": 1.2,
        "pitch_deg": -0.8,
        "estop_active": False,
        "interlock": {"lockout_60s_ok": True},
    }
    mission_records = [
        {"timestamp_ms": 0, "depth_m": 0.05, "pitch_deg": -10.0, "roll_deg": 1.0, "surge_m_s": 1.2, "battery_v": 15.6, "fin_angles_deg": [5.0, 5.0, -5.0, -5.0], "mission_state": "DIVING_1.5M", "safe_to_arm": False},
        {"timestamp_ms": 5000, "depth_m": 1.52, "pitch_deg": 0.4, "roll_deg": -1.5, "surge_m_s": 2.35, "battery_v": 15.3, "fin_angles_deg": [2.0, -2.0, 2.0, -2.0], "mission_state": "CRUISE_50M", "safe_to_arm": False},
        {"timestamp_ms": 15000, "depth_m": 1.48, "pitch_deg": 1.1, "roll_deg": 2.1, "surge_m_s": 2.48, "battery_v": 15.0, "fin_angles_deg": [3.0, -3.0, 3.0, -3.0], "mission_state": "CRUISE_50M", "safe_to_arm": False},
        {"timestamp_ms": 22000, "depth_m": 0.45, "pitch_deg": 35.5, "roll_deg": 3.0, "surge_m_s": 1.90, "battery_v": 14.8, "fin_angles_deg": [21.0, 21.0, -21.0, -21.0], "mission_state": "YUNUSLAMA_SURFACE", "safe_to_arm": False},
        {"timestamp_ms": 25000, "depth_m": 0.02, "pitch_deg": 38.2, "roll_deg": 2.4, "surge_m_s": 0.85, "battery_v": 14.7, "fin_angles_deg": [12.0, 12.0, -12.0, -12.0], "mission_state": "ROCKET_ARMED_FIRE", "safe_to_arm": True},
    ]
    return preflight_snapshot, mission_records


def _load_blackbox_records(path: str) -> List[Dict[str, Any]]:
    parser = BlackboxParser()
    if path.lower().endswith(".csv"):
        records: List[Dict[str, Any]] = []
        with open(path, "r", encoding="utf-8") as f:
            for idx, line in enumerate(f):
                stripped = line.strip()
                if not stripped:
                    continue
                if idx == 0 and not stripped[0].isdigit():
                    continue
                records.append(parser.parse_csv_line(stripped))
        return records
    with open(path, "rb") as f:
        return parser.parse_binary(f.read())


def main(argv: Optional[List[str]] = None) -> int:
    argp = argparse.ArgumentParser(
        description="YILDIRIM Pre-Flight Readiness Checker & Post-Flight Debrief CLI"
    )
    argp.add_argument(
        "--demo",
        action="store_true",
        help="Run built-in YILDIRIM pre-flight check and sample mission debrief.",
    )
    argp.add_argument(
        "--blackbox",
        type=str,
        default=None,
        help="Path to a binary (.bin) or CSV (.csv) blackbox file to analyze.",
    )
    argp.add_argument(
        "--json",
        action="store_true",
        help="Output structured JSON instead of Markdown/text.",
    )
    args = argp.parse_args(argv)

    if not args.demo and not args.blackbox:
        argp.print_help()
        return 0

    checker = PreflightChecker()
    analyzer = FlightDebriefAnalyzer()

    if args.demo:
        snapshot, records = _build_demo_data()
        preflight = checker.evaluate(snapshot)
        debrief = analyzer.analyze(records)
        if args.json:
            print(json.dumps({"preflight": preflight, "debrief": debrief}, indent=2))
        else:
            print("=== YILDIRIM PRE-FLIGHT READINESS CHECK ===")
            print(
                f"Overall: {preflight['overall_status']} | "
                f"Ready: {preflight['ready_for_launch']} "
                f"(PASS={preflight['summary']['pass']}, "
                f"WARN={preflight['summary']['warn']}, "
                f"FAIL={preflight['summary']['fail']})"
            )
            for chk in preflight["checks"]:
                print(f"  [{chk['status']:4s}] {chk['name']}: {chk['message']}")
            print()
            print(analyzer.format_debrief_markdown(debrief))
        return 0

    if not os.path.isfile(args.blackbox):
        print(f"Error: Blackbox file not found: {args.blackbox}", file=sys.stderr)
        return 1

    records = _load_blackbox_records(args.blackbox)
    debrief = analyzer.analyze(records)
    if args.json:
        print(json.dumps(debrief, indent=2))
    else:
        print(analyzer.format_debrief_markdown(debrief))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
