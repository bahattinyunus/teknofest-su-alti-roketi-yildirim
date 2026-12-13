"""
YILDIRIM Embedded Mission Finite State Machine (FSM) — Reference Python Implementation
Team: ARAT | Competition: 2027 TEKNOFEST Su Altı Roket Yarışması (Temel Görev Kategorisi)

Implements the non-blocking autonomous mission state machine matching the STM32F407VG
firmware safety rules:
- Mandatory 60s post-energization motor lockout
- Mandatory 10s pre-movement acoustic pinger/buzzer warning
- Hard E-Stop override from any mission state
- Stage 1 (50m cruise, 180-deg turn, 10m return, surface recovery)
- Stage 2 (30m cruise, yunuslama pitch-up, surface hatch release, Safe-to-Arm ignition, recovery)
"""

from __future__ import annotations

import argparse
import math
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class MissionCommandOutput:
    """Deterministic actuator and safety command output emitted on every FSM update."""

    state: str
    motor_enabled: bool = False
    motor_pwm: int = 1500
    pinger_active: bool = False
    hatch_command_open: bool = False
    igniter_armed: bool = False
    igniter_fire: bool = False
    safe_to_arm: bool = False
    fault_reasons: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "state": self.state,
            "motor_enabled": self.motor_enabled,
            "motor_pwm": self.motor_pwm,
            "pinger_active": self.pinger_active,
            "hatch_command_open": self.hatch_command_open,
            "igniter_armed": self.igniter_armed,
            "igniter_fire": self.igniter_fire,
            "safe_to_arm": self.safe_to_arm,
            "fault_reasons": list(self.fault_reasons),
        }


class YildirimMissionFSM:
    """Non-blocking mission Finite State Machine for ARAT's YILDIRIM underwater rocket."""

    STATES = [
        "IDLE",
        "POWERON_LOCKOUT_60S",
        "PINGER_WARNING_10S",
        "STAGE_1_START",
        "STAGE_1_10M",
        "STAGE_1_50M",
        "STAGE_1_RETURN",
        "STAGE_2_START",
        "STAGE_2_30M",
        "STAGE_2_SURFACE",
        "STAGE_2_HATCH_OPEN",
        "STAGE_2_LAUNCH",
        "RECOVERY",
        "EMERGENCY_STOP",
    ]

    POWERON_LOCKOUT_S = 60.0
    PINGER_WARNING_S = 10.0
    IGNITION_PULSE_DURATION_S = 0.5

    MAX_SURFACE_DEPTH_M = 0.15
    MIN_LAUNCH_PITCH_DEG = 30.0
    MAX_LAUNCH_ROLL_DEG = 20.0
    MIN_BATTERY_V = 13.2

    def __init__(self, mission_mode: int = 1):
        if mission_mode not in (1, 2):
            raise ValueError("mission_mode must be 1 (Stage-1) or 2 (Stage-2)")
        self.mission_mode: int = mission_mode
        self.state: str = "IDLE"
        self.mission_time_s: float = 0.0
        self.power_on_elapsed_s: float = 0.0
        self.ignition_elapsed_s: float = 0.0
        self.event_log: List[Dict[str, Any]] = []

    def reset(self) -> None:
        self.state = "IDLE"
        self.mission_time_s = 0.0
        self.power_on_elapsed_s = 0.0
        self.ignition_elapsed_s = 0.0
        self.event_log.clear()

    def transition_to(self, new_state: str, reason: str = "") -> None:
        if new_state not in self.STATES:
            raise ValueError(f"Invalid FSM state: {new_state}")
        if new_state != self.state:
            self.event_log.append(
                {
                    "t_s": round(self.mission_time_s, 3),
                    "from": self.state,
                    "to": new_state,
                    "reason": reason,
                }
            )
            self.state = new_state

    def evaluate_safe_to_arm(self, sensor_data: Dict[str, Any]) -> List[str]:
        """Returns list of blocking fault strings; empty list means Safe-to-Arm is satisfied."""
        faults: List[str] = []

        if bool(sensor_data.get("estop", False)):
            faults.append("ESTOP_ACTIVE")

        if self.power_on_elapsed_s < self.POWERON_LOCKOUT_S:
            faults.append("POWER_ON_LOCKOUT_60S")

        depth_m = float(sensor_data.get("depth_m", 99.0))
        pitch_deg = float(sensor_data.get("pitch_deg", sensor_data.get("pitch", 0.0)))
        roll_deg = float(sensor_data.get("roll_deg", sensor_data.get("roll", 0.0)))
        battery_v = float(sensor_data.get("battery_v", 15.2))
        hatch_open = bool(sensor_data.get("hatch_open", False))

        if not (
            math.isfinite(depth_m)
            and math.isfinite(pitch_deg)
            and math.isfinite(roll_deg)
            and math.isfinite(battery_v)
        ):
            faults.append("INVALID_SENSOR_DATA")
            return faults

        if depth_m > self.MAX_SURFACE_DEPTH_M:
            faults.append("DEPTH_TOO_DEEP")
        if pitch_deg < self.MIN_LAUNCH_PITCH_DEG:
            faults.append("PITCH_INSUFFICIENT")
        if abs(roll_deg) > self.MAX_LAUNCH_ROLL_DEG:
            faults.append("ROLL_EXCESSIVE")
        if not hatch_open:
            faults.append("HATCH_NOT_OPEN")
        if battery_v < self.MIN_BATTERY_V:
            faults.append("LOW_BATTERY")

        return faults

    def _enter_active_mission(self) -> None:
        if self.mission_mode == 1:
            self.transition_to("STAGE_1_START", "60s lockout and 10s pinger completed")
        else:
            self.transition_to("STAGE_2_START", "60s lockout and 10s pinger completed")

    def update(self, sensor_data: Dict[str, Any], dt: float = 0.1) -> MissionCommandOutput:
        """
        Advance the FSM by `dt` seconds using non-blocking checks.

        Accepted `sensor_data` keys:
            - `estop` (bool)
            - `is_armed` (bool)
            - `elapsed_since_power_on_s` (optional float; otherwise accumulated via dt)
            - `dist_x` (float, m)
            - `depth_m` (float, m)
            - `pitch_deg` / `pitch` (float, deg)
            - `roll_deg` / `roll` (float, deg)
            - `hatch_open` (bool)
            - `battery_v` (float, V)
        """
        dt = max(0.0, float(dt))
        self.mission_time_s += dt

        if "elapsed_since_power_on_s" in sensor_data and sensor_data["elapsed_since_power_on_s"] is not None:
            self.power_on_elapsed_s = float(sensor_data["elapsed_since_power_on_s"])
        else:
            self.power_on_elapsed_s += dt

        estop = bool(sensor_data.get("estop", False))
        if estop:
            self.transition_to("EMERGENCY_STOP", "Hardware E-Stop asserted")
            return MissionCommandOutput(
                state=self.state,
                motor_enabled=False,
                motor_pwm=1500,
                pinger_active=False,
                hatch_command_open=False,
                igniter_armed=False,
                igniter_fire=False,
                safe_to_arm=False,
                fault_reasons=["ESTOP_ACTIVE"],
            )

        dist_x = float(sensor_data.get("dist_x", 0.0))
        depth_m = float(sensor_data.get("depth_m", 1.5))
        pitch_deg = float(sensor_data.get("pitch_deg", sensor_data.get("pitch", 0.0)))
        is_armed = bool(sensor_data.get("is_armed", False))

        pinger_start_s = self.POWERON_LOCKOUT_S - self.PINGER_WARNING_S

        if self.state == "IDLE":
            if is_armed:
                if self.power_on_elapsed_s < pinger_start_s:
                    self.transition_to("POWERON_LOCKOUT_60S", "Arm requested; 60s lockout active")
                elif self.power_on_elapsed_s < self.POWERON_LOCKOUT_S:
                    self.transition_to("PINGER_WARNING_10S", "10s acoustic pinger pre-warning")
                else:
                    self._enter_active_mission()

        elif self.state == "POWERON_LOCKOUT_60S":
            if self.power_on_elapsed_s >= self.POWERON_LOCKOUT_S:
                self._enter_active_mission()
            elif self.power_on_elapsed_s >= pinger_start_s:
                self.transition_to("PINGER_WARNING_10S", "Final 10s pinger warning")

        elif self.state == "PINGER_WARNING_10S":
            if self.power_on_elapsed_s >= self.POWERON_LOCKOUT_S:
                self._enter_active_mission()

        # STAGE 1: 50m Autonomous Cruise & Return
        elif self.state == "STAGE_1_START":
            if dist_x >= 10.0:
                self.transition_to("STAGE_1_10M", "10m gate crossed; mission timer active")

        elif self.state == "STAGE_1_10M":
            if dist_x >= 50.0:
                self.transition_to("STAGE_1_50M", "50m outbound target reached")

        elif self.state == "STAGE_1_50M":
            self.transition_to("STAGE_1_RETURN", "180-deg turn initiated")

        elif self.state == "STAGE_1_RETURN":
            if dist_x <= 10.0:
                self.transition_to("RECOVERY", "10m finish line reached; positive buoyancy surfacing")

        # STAGE 2: 30m Cruise, Yunuslama Pitch-Up, Hatch & Rocket Launch
        elif self.state == "STAGE_2_START":
            if dist_x >= 30.0:
                self.transition_to("STAGE_2_30M", "30m firing zone reached; starting yunuslama")

        elif self.state == "STAGE_2_30M":
            if depth_m <= self.MAX_SURFACE_DEPTH_M and pitch_deg >= self.MIN_LAUNCH_PITCH_DEG:
                self.transition_to("STAGE_2_SURFACE", "Surface breached at launch pitch")

        elif self.state == "STAGE_2_SURFACE":
            self.transition_to("STAGE_2_HATCH_OPEN", "Commanding mechanical hatch open")

        elif self.state == "STAGE_2_HATCH_OPEN":
            faults = self.evaluate_safe_to_arm(sensor_data)
            if not faults:
                self.ignition_elapsed_s = 0.0
                self.transition_to("STAGE_2_LAUNCH", "Safe-to-Arm satisfied; firing model rocket")

        elif self.state == "STAGE_2_LAUNCH":
            self.ignition_elapsed_s += dt
            if self.ignition_elapsed_s >= self.IGNITION_PULSE_DURATION_S:
                self.transition_to("RECOVERY", "Rocket ignition pulse complete")

        # Build deterministic output for the resulting state
        faults = self.evaluate_safe_to_arm(sensor_data)
        safe_to_arm = len(faults) == 0

        if self.state in ("IDLE", "POWERON_LOCKOUT_60S", "RECOVERY", "EMERGENCY_STOP"):
            motor_enabled = False
            motor_pwm = 1500
        elif self.state == "PINGER_WARNING_10S":
            motor_enabled = False
            motor_pwm = 1500
        elif self.state in ("STAGE_2_SURFACE", "STAGE_2_HATCH_OPEN", "STAGE_2_LAUNCH"):
            motor_enabled = False
            motor_pwm = 1500
        else:
            motor_enabled = True
            motor_pwm = 1780 if self.state == "STAGE_2_30M" else 1740

        pinger_active = self.state == "PINGER_WARNING_10S"
        hatch_command_open = self.state in ("STAGE_2_SURFACE", "STAGE_2_HATCH_OPEN", "STAGE_2_LAUNCH")
        igniter_armed = self.state in ("STAGE_2_HATCH_OPEN", "STAGE_2_LAUNCH") and safe_to_arm
        igniter_fire = self.state == "STAGE_2_LAUNCH" and safe_to_arm

        return MissionCommandOutput(
            state=self.state,
            motor_enabled=motor_enabled,
            motor_pwm=motor_pwm,
            pinger_active=pinger_active,
            hatch_command_open=hatch_command_open,
            igniter_armed=igniter_armed,
            igniter_fire=igniter_fire,
            safe_to_arm=safe_to_arm,
            fault_reasons=faults,
        )


# Backwards-compatible alias
MissionFSM = YildirimMissionFSM


def run_demo_mission(stage: int = 2, fast: bool = True) -> YildirimMissionFSM:
    fsm = YildirimMissionFSM(mission_mode=stage)
    dt = 0.5 if fast else 0.1
    dist_x = 0.0
    depth_m = 2.0 if stage == 1 else 1.5
    pitch_deg = 0.0
    hatch_open = False
    direction = 1.0

    max_steps = 400
    for _ in range(max_steps):
        if fsm.state in ("STAGE_1_START", "STAGE_1_10M"):
            dist_x += 2.4 * dt * direction
        elif fsm.state in ("STAGE_1_50M", "STAGE_1_RETURN"):
            direction = -1.0
            dist_x += 2.4 * dt * direction
        elif fsm.state == "STAGE_2_START":
            dist_x += 2.4 * dt
        elif fsm.state == "STAGE_2_30M":
            dist_x += 2.2 * dt
            pitch_deg = min(42.0, pitch_deg + 16.0 * dt)
            depth_m = max(0.02, depth_m - 0.8 * dt)
        elif fsm.state in ("STAGE_2_SURFACE", "STAGE_2_HATCH_OPEN"):
            hatch_open = True

        out = fsm.update(
            {
                "is_armed": True,
                "estop": False,
                "dist_x": dist_x,
                "depth_m": depth_m,
                "pitch_deg": pitch_deg,
                "roll_deg": 0.5,
                "hatch_open": hatch_open,
                "battery_v": 15.1,
            },
            dt=dt,
        )

        if fsm.state == "RECOVERY":
            break
        if not fast:
            time.sleep(dt)

    return fsm


def main() -> int:
    parser = argparse.ArgumentParser(description="YILDIRIM Embedded Mission FSM Runner")
    parser.add_argument("--stage", type=int, choices=[1, 2], default=2, help="Mission stage (1 or 2)")
    parser.add_argument("--fast", action="store_true", help="Run without real-time sleep delays")
    args = parser.parse_args()

    print(f"=== YILDIRIM (ARAT) EMBEDDED MISSION FSM — STAGE {args.stage} ===")
    fsm = run_demo_mission(stage=args.stage, fast=args.fast)
    for ev in fsm.event_log:
        print(f"  [t={ev['t_s']:>6.2f}s] {ev['from']} -> {ev['to']} ({ev['reason']})")
    print(f"Final State: {fsm.state} | Total Transitions: {len(fsm.event_log)}")
    return 0 if fsm.state == "RECOVERY" else 1


if __name__ == "__main__":
    raise SystemExit(main())
