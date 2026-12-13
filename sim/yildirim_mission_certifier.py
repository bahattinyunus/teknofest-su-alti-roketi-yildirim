"""
YILDIRIM Autonomous Underwater Rocket — Deterministic 6-DoF Mission Certifier
Team: ARAT | Competition: 2027 TEKNOFEST Su Altı Roket Yarışması (Temel Görev Kategorisi)

Runs a deterministic Software-in-the-Loop (SIL) verification suite against the
6-DoF closed-loop simulator (`ClosedLoop6DoFMissionSimulator`) covering:
1. Nominal Stage 1: 50m submerged cruise, 180-deg turn, return & surface recovery
2. Nominal Stage 2: 30m submerged cruise, >30 deg yunuslama pitch-up, surface hatch
   release, and Safe-to-Arm rocket launch
3. Cross-Current Disturbance Stress Case: Stage 2 under sustained lateral current
4. Single-Fin Jammed Fault-Tolerance Case: Stage 2 with one X-Rudder fin disabled
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from sim.closed_loop_6dof_sim import ClosedLoop6DoFMissionSimulator

_CRUISE_STAGES = ("CRUISE_OUT", "RETURN_CRUISE", "CRUISE_30M")


@dataclass(frozen=True)
class CertificationScenario:
    """Deterministic test scenario specification for YILDIRIM mission verification."""

    scenario_id: str
    name: str
    mode: int
    current_ned: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    disabled_fin_index: Optional[int] = None
    target_depth_m: float = 1.5
    cruise_thrust_n: float = 65.0
    max_duration_s: float = 95.0
    min_x_m: float = 50.0
    max_depth_error_limit_m: float = 1.0
    max_cross_track_limit_m: float = 2.5
    require_launch: bool = False
    min_breach_pitch_deg: float = 30.0
    max_breach_depth_m: float = 0.05
    max_breach_roll_deg: float = 25.0


def default_certification_scenarios() -> List[CertificationScenario]:
    """Returns the 4 canonical deterministic certification scenarios for YILDIRIM."""
    return [
        CertificationScenario(
            scenario_id="nominal_stage_1",
            name="Nominal Stage 1 (50m Cruise, 180-deg Turn, Return & Surface)",
            mode=1,
            current_ned=(0.0, 0.0, 0.0),
            disabled_fin_index=None,
            target_depth_m=1.5,
            cruise_thrust_n=65.0,
            max_duration_s=95.0,
            min_x_m=50.0,
            max_depth_error_limit_m=0.85,
            max_cross_track_limit_m=2.5,
            require_launch=False,
        ),
        CertificationScenario(
            scenario_id="nominal_stage_2",
            name="Nominal Stage 2 (30m Cruise, >30-deg Yunuslama & Safe-to-Arm Launch)",
            mode=2,
            current_ned=(0.0, 0.0, 0.0),
            disabled_fin_index=None,
            target_depth_m=1.5,
            cruise_thrust_n=65.0,
            max_duration_s=50.0,
            min_x_m=30.0,
            max_depth_error_limit_m=0.60,
            max_cross_track_limit_m=2.0,
            require_launch=True,
            min_breach_pitch_deg=30.0,
            max_breach_depth_m=0.05,
            max_breach_roll_deg=25.0,
        ),
        CertificationScenario(
            scenario_id="cross_current_stress",
            name="Cross-Current Disturbance Stress Case (0.22 m/s Lateral Current)",
            mode=2,
            current_ned=(0.0, 0.22, 0.0),
            disabled_fin_index=None,
            target_depth_m=1.5,
            cruise_thrust_n=65.0,
            max_duration_s=55.0,
            min_x_m=30.0,
            max_depth_error_limit_m=0.75,
            max_cross_track_limit_m=3.0,
            require_launch=True,
            min_breach_pitch_deg=30.0,
            max_breach_depth_m=0.05,
            max_breach_roll_deg=25.0,
        ),
        CertificationScenario(
            scenario_id="single_fin_jammed_fault",
            name="Single-Fin Jammed Fault-Tolerance Case (Fin 0 Disabled, X-Rudder)",
            mode=2,
            current_ned=(0.0, 0.0, 0.0),
            disabled_fin_index=0,
            target_depth_m=1.5,
            cruise_thrust_n=65.0,
            max_duration_s=55.0,
            min_x_m=30.0,
            max_depth_error_limit_m=0.75,
            max_cross_track_limit_m=2.5,
            require_launch=True,
            min_breach_pitch_deg=30.0,
            max_breach_depth_m=0.05,
            max_breach_roll_deg=25.0,
        ),
    ]


class YildirimMissionCertifier:
    """Deterministic 6-DoF certification runner for the ARAT YILDIRIM vehicle."""

    VEHICLE_NAME = "YILDIRIM"
    TEAM_NAME = "ARAT"
    COMPETITION_NAME = "2027 TEKNOFEST Su Altı Roket Yarışması - Temel Görev Kategorisi"

    def __init__(
        self,
        scenarios: Optional[List[CertificationScenario]] = None,
        dt: float = 0.02,
    ) -> None:
        self.scenarios = scenarios if scenarios is not None else default_certification_scenarios()
        self.dt = dt

    def evaluate_scenario(self, scenario: CertificationScenario) -> Dict[str, Any]:
        """Runs a single deterministic scenario and evaluates certification criteria."""
        has_current = any(abs(c) > 0.0 for c in scenario.current_ned)
        sim = ClosedLoop6DoFMissionSimulator(
            mode=scenario.mode,
            fin_config="X_RUDDER",
            current_ned=scenario.current_ned if has_current else None,
            disabled_fin_index=scenario.disabled_fin_index,
            target_depth_m=scenario.target_depth_m,
            cruise_thrust_n=scenario.cruise_thrust_n,
        )
        res = sim.run(max_duration_s=scenario.max_duration_s, dt=self.dt)

        cruise_depth_errors = [
            abs(float(entry["depth_m"]) - scenario.target_depth_m)
            for entry in sim.log
            if entry.get("stage") in _CRUISE_STAGES
        ]
        max_depth_error_m = round(max(cruise_depth_errors, default=0.0), 3)

        final_telem = res["final_telemetry"]
        final_pitch_deg = round(float(final_telem["pitch_deg"]), 2)
        final_roll_deg = round(float(final_telem["roll_deg"]), 2)
        final_depth_m = round(float(final_telem["depth_m"]), 3)
        mission_time_s = round(float(res["elapsed_s"]), 2)
        max_x_m = round(float(res["max_x_m"]), 2)
        max_cross_track_m = round(float(res["max_cross_track_m"]), 2)
        rocket_fired = bool(res["rocket_fired"])
        hatch_opened = any(bool(entry.get("hatch_open", False)) for entry in sim.log) or rocket_fired

        checks: Dict[str, bool] = {
            "mission_completed": bool(res["completed"]),
            "distance_reached": max_x_m >= scenario.min_x_m,
            "depth_tracking_ok": max_depth_error_m <= scenario.max_depth_error_limit_m,
            "cross_track_ok": max_cross_track_m <= scenario.max_cross_track_limit_m,
        }

        if scenario.require_launch:
            checks["yunuslama_pitch_ok"] = final_pitch_deg >= scenario.min_breach_pitch_deg
            checks["surface_breach_ok"] = final_depth_m <= scenario.max_breach_depth_m
            checks["roll_stability_ok"] = abs(final_roll_deg) <= scenario.max_breach_roll_deg
            checks["hatch_released"] = hatch_opened
            checks["safe_to_arm_launch"] = rocket_fired and res["final_stage"] == "ROCKET_LAUNCHED"
        else:
            checks["surface_recovery_ok"] = res["final_stage"] == "COMPLETE"

        passed = all(checks.values())

        return {
            "id": scenario.scenario_id,
            "name": scenario.name,
            "mode": scenario.mode,
            "passed": passed,
            "status": "PASS" if passed else "FAIL",
            "mission_time_s": mission_time_s,
            "max_x_m": max_x_m,
            "max_depth_error_m": max_depth_error_m,
            "max_cross_track_m": max_cross_track_m,
            "final_pitch_deg": final_pitch_deg,
            "final_roll_deg": final_roll_deg,
            "final_depth_m": final_depth_m,
            "hatch_opened": hatch_opened,
            "rocket_fired": rocket_fired,
            "final_stage": res["final_stage"],
            "disturbances": {
                "current_ned_m_s": list(scenario.current_ned),
                "disabled_fin_index": scenario.disabled_fin_index,
                "cruise_thrust_n": scenario.cruise_thrust_n,
            },
            "checks": checks,
        }

    def run_suite(self) -> Dict[str, Any]:
        """Executes all configured certification scenarios and aggregates the result."""
        scenario_results = [self.evaluate_scenario(sc) for sc in self.scenarios]
        passed_count = sum(1 for s in scenario_results if s["passed"])
        total_scenarios = len(scenario_results)
        certified = total_scenarios > 0 and passed_count == total_scenarios

        return {
            "vehicle": self.VEHICLE_NAME,
            "team": self.TEAM_NAME,
            "competition": self.COMPETITION_NAME,
            "dt_s": self.dt,
            "certified": certified,
            "overall_status": "CERTIFIED" if certified else "FAILED",
            "passed_count": passed_count,
            "total_scenarios": total_scenarios,
            "scenarios": scenario_results,
        }


def run_certification_suite(dt: float = 0.02) -> Dict[str, Any]:
    """Convenience entry point to execute the default YILDIRIM certification suite."""
    return YildirimMissionCertifier(dt=dt).run_suite()


def format_certification_report(result: Dict[str, Any]) -> str:
    """Formats a structured certification result dict into a clean Markdown summary."""
    overall = result.get("overall_status", "FAILED")
    passed = result.get("passed_count", 0)
    total = result.get("total_scenarios", 0)

    lines: List[str] = [
        f"# {result.get('vehicle', 'YILDIRIM')} 6-DoF Mission Certification Report",
        "",
        f"- **Team:** {result.get('team', 'ARAT')}",
        f"- **Competition:** {result.get('competition', '')}",
        f"- **Integration Step (`dt`):** {result.get('dt_s', 0.02)} s",
        f"- **Overall Certification Status:** **{overall}** ({passed}/{total} scenarios passed)",
        "",
        "## Scenario Summary",
        "",
        "| Scenario | Mode | Status | Time (s) | Max X (m) | Max Depth Err (m) | Max Cross-Track (m) | Final Pitch (deg) | Final Stage |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |",
    ]

    for sc in result.get("scenarios", []):
        lines.append(
            f"| {sc['name']} | Stage {sc['mode']} | **{sc['status']}** | "
            f"{sc['mission_time_s']:.2f} | {sc['max_x_m']:.2f} | "
            f"{sc['max_depth_error_m']:.3f} | {sc['max_cross_track_m']:.2f} | "
            f"{sc['final_pitch_deg']:.2f} | `{sc['final_stage']}` |"
        )

    lines.extend(["", "## Verification Checks", ""])
    for sc in result.get("scenarios", []):
        failed_checks = [k for k, v in sc.get("checks", {}).items() if not v]
        if failed_checks:
            detail = f"Failed checks: {', '.join(f'`{c}`' for c in failed_checks)}"
        else:
            detail = f"All {len(sc.get('checks', {}))} checks passed"
        lines.append(f"- **{sc['id']}** (`{sc['status']}`): {detail}")

    return "\n".join(lines) + "\n"


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run the deterministic 6-DoF mission certification suite for ARAT YILDIRIM."
    )
    parser.add_argument(
        "--dt",
        type=float,
        default=0.02,
        help="RK4 integration time step in seconds (default: 0.02).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output raw JSON certification result instead of Markdown.",
    )
    args = parser.parse_args(argv)

    result = run_certification_suite(dt=args.dt)
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(format_certification_report(result))

    return 0 if result["certified"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
