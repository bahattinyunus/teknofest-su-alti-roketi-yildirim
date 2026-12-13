"""
YILDIRIM Autonomous Underwater Rocket — GNC & Sensor Fusion Module
2027 TEKNOFEST Su Alti Roket Yarismasi (Temel Gorev Kategorisi) — ARAT Team.

Dependency-free (standard library + math only) guidance, navigation, and control
stack providing:
- GainScheduledFinController: Speed-dependent hydrodynamic gain scheduling
  (authority ~ 1 / max(v_x, v_min)^2, clamped safely), anti-windup PID, and
  pitch/yaw/roll rate damping.
- SensorHealthMonitor: Innovation-gated outlier rejection and stuck-sensor /
  shared I2C bus lock detection with safe fallback for BNO055 IMU and MS5837
  depth sensor.
- YildirimGuidanceStack: Integrated mission-loop GNC stack combining depth/attitude
  control and sensor health monitoring.

Conventions (aligned with src/navigation/los_guidance.py & pid_controller.py):
- Angles: degrees (yaw wrapped to [-180, 180], +pitch = nose up, +roll = right wing down).
- Angular rates: deg/s (body rates p=roll_rate, q=pitch_rate, r=yaw_rate).
- Depth: meters, NED positive downward (depth_error = target_depth - current_depth > 0 -> dive -> negative pitch).
- Surge speed v_x: m/s.
- Time step dt: seconds.
"""

from dataclasses import dataclass, field
import math
from typing import List, Optional


def wrap_angle_deg(angle_deg: float) -> float:
    """Wrap an angle in degrees to [-180.0, 180.0]."""
    return (angle_deg + 180.0) % 360.0 - 180.0


def clamp(value: float, low: float, high: float) -> float:
    """Clamp value to the closed interval [low, high]."""
    if value < low:
        return low
    if value > high:
        return high
    return value


def _is_finite(*values: float) -> bool:
    """Return True if all provided numeric values are finite (not NaN or Inf)."""
    return all(math.isfinite(v) for v in values)


@dataclass
class PIDGains:
    """PID and gyro rate-damping gains for a single rotational axis."""

    kp: float
    ki: float
    kd: float
    rate_damping: float = 0.0
    integral_limit: float = 20.0


@dataclass
class FinControlOutput:
    """Normalized virtual torque / fin command output from GainScheduledFinController."""

    pitch_cmd: float
    yaw_cmd: float
    roll_cmd: float
    gain_scale: float
    effective_speed_m_s: float
    saturated: bool = False


@dataclass
class IMUReading:
    """BNO055 9-DOF IMU attitude and body angular-rate sample."""

    roll_deg: float
    pitch_deg: float
    yaw_deg: float
    roll_rate_deg_s: float = 0.0
    pitch_rate_deg_s: float = 0.0
    yaw_rate_deg_s: float = 0.0
    valid: bool = True


@dataclass
class DepthReading:
    """MS5837 pressure/depth sensor sample."""

    depth_m: float
    pressure_mbar: Optional[float] = None
    temperature_c: Optional[float] = None
    valid: bool = True


@dataclass
class SensorHealthStatus:
    """Aggregated sensor health, fault flags, and safe-fallback measurements."""

    imu_healthy: bool
    depth_healthy: bool
    imu_stuck: bool
    depth_stuck: bool
    imu_outlier_rejected: bool
    depth_outlier_rejected: bool
    i2c_bus_lock_suspected: bool
    fallback_active: bool
    filtered_imu: IMUReading
    filtered_depth_m: float
    fault_flags: List[str] = field(default_factory=list)


@dataclass
class GuidanceCommand:
    """High-level mission setpoint for YildirimGuidanceStack."""

    target_depth_m: float
    target_yaw_deg: float
    target_roll_deg: float = 0.0
    target_pitch_deg: Optional[float] = None


@dataclass
class GuidanceStepResult:
    """Complete output of a single YildirimGuidanceStack mission-loop step."""

    fin_output: FinControlOutput
    desired_pitch_deg: float
    desired_yaw_deg: float
    desired_roll_deg: float
    depth_error_m: float
    yaw_error_deg: float
    sensor_health: SensorHealthStatus
    safe_mode_active: bool


class _AxisPIDState:
    """Internal per-axis state for anti-windup PID with rate damping."""

    def __init__(self) -> None:
        self.integral: float = 0.0
        self.prev_error: Optional[float] = None

    def reset(self) -> None:
        self.integral = 0.0
        self.prev_error = None


class GainScheduledFinController:
    """
    Speed-dependent hydrodynamic gain-scheduled attitude controller for torpedo fins.

    Hydrodynamic fin control moment scales with dynamic pressure (~ v_x^2), so
    control authority is scheduled inversely with speed squared:
        gain_scale = clamp((v_ref / max(v_x, v_min))^2, min_gain_scale, max_gain_scale)

    Each rotational axis (pitch, yaw, roll) runs a discrete PID with:
    - Conditional integration + integral clamping anti-windup.
    - Explicit body angular-rate damping (-rate_damping * rate_deg_s).
    - Output saturation to [-output_limit, output_limit].
    """

    def __init__(
        self,
        pitch_gains: Optional[PIDGains] = None,
        yaw_gains: Optional[PIDGains] = None,
        roll_gains: Optional[PIDGains] = None,
        v_ref_m_s: float = 2.0,
        v_min_m_s: float = 0.5,
        min_gain_scale: float = 0.15,
        max_gain_scale: float = 4.0,
        output_limit: float = 1.0,
    ) -> None:
        if v_min_m_s <= 0.0:
            raise ValueError("v_min_m_s must be strictly positive")
        if v_ref_m_s <= 0.0:
            raise ValueError("v_ref_m_s must be strictly positive")
        if min_gain_scale <= 0.0 or max_gain_scale < min_gain_scale:
            raise ValueError("Invalid gain scale bounds")
        if output_limit <= 0.0:
            raise ValueError("output_limit must be strictly positive")

        self.pitch_gains = pitch_gains or PIDGains(
            kp=0.045, ki=0.008, kd=0.005, rate_damping=0.015, integral_limit=15.0
        )
        self.yaw_gains = yaw_gains or PIDGains(
            kp=0.040, ki=0.006, kd=0.004, rate_damping=0.014, integral_limit=15.0
        )
        self.roll_gains = roll_gains or PIDGains(
            kp=0.035, ki=0.004, kd=0.003, rate_damping=0.012, integral_limit=10.0
        )

        self.v_ref_m_s = v_ref_m_s
        self.v_min_m_s = v_min_m_s
        self.min_gain_scale = min_gain_scale
        self.max_gain_scale = max_gain_scale
        self.output_limit = output_limit

        self._pitch_state = _AxisPIDState()
        self._yaw_state = _AxisPIDState()
        self._roll_state = _AxisPIDState()

    def reset(self) -> None:
        """Reset all axis integrators and derivative histories."""
        self._pitch_state.reset()
        self._yaw_state.reset()
        self._roll_state.reset()

    def compute_gain_scale(self, surge_speed_m_s: float) -> float:
        """
        Compute clamped hydrodynamic gain scale factor proportional to 1 / max(v_x, v_min)^2.
        """
        effective_v = max(surge_speed_m_s, self.v_min_m_s)
        raw_scale = (self.v_ref_m_s * self.v_ref_m_s) / (effective_v * effective_v)
        return clamp(raw_scale, self.min_gain_scale, self.max_gain_scale)

    def _update_axis(
        self,
        error: float,
        rate_deg_s: float,
        gains: PIDGains,
        state: _AxisPIDState,
        gain_scale: float,
        dt: float,
    ) -> tuple:
        if state.prev_error is None:
            d_error = 0.0
        else:
            d_error = (error - state.prev_error) / dt

        p_term = gains.kp * error
        d_term = gains.kd * d_error
        damp_term = -gains.rate_damping * rate_deg_s

        # Candidate integral update with hard clamp
        candidate_integral = state.integral + error * dt
        max_i = gains.integral_limit
        if gains.ki > 0.0 and gain_scale > 0.0:
            dynamic_max_i = self.output_limit / (gains.ki * gain_scale)
            max_i = min(max_i, dynamic_max_i)
        candidate_integral = clamp(candidate_integral, -max_i, max_i)

        raw_with_candidate = gain_scale * (
            p_term + gains.ki * candidate_integral + d_term + damp_term
        )

        # Conditional integration anti-windup: freeze integrator when saturated and
        # error pushes further into saturation.
        saturated = abs(raw_with_candidate) > self.output_limit
        pushing_saturation = saturated and (raw_with_candidate * error > 0.0)
        if pushing_saturation:
            # Keep existing integral (still bounded by current dynamic limit)
            state.integral = clamp(state.integral, -max_i, max_i)
            raw_cmd = gain_scale * (
                p_term + gains.ki * state.integral + d_term + damp_term
            )
            saturated = abs(raw_cmd) > self.output_limit
        else:
            state.integral = candidate_integral
            raw_cmd = raw_with_candidate

        state.prev_error = error
        cmd = clamp(raw_cmd, -self.output_limit, self.output_limit)
        return cmd, saturated

    def update(
        self,
        target_pitch_deg: float,
        target_yaw_deg: float,
        target_roll_deg: float,
        current_pitch_deg: float,
        current_yaw_deg: float,
        current_roll_deg: float,
        pitch_rate_deg_s: float = 0.0,
        yaw_rate_deg_s: float = 0.0,
        roll_rate_deg_s: float = 0.0,
        surge_speed_m_s: float = 2.0,
        dt: float = 0.02,
    ) -> FinControlOutput:
        """Compute gain-scheduled pitch, yaw, and roll fin commands."""
        if dt <= 0.0:
            dt = 0.001

        effective_v = max(surge_speed_m_s, self.v_min_m_s)
        gain_scale = self.compute_gain_scale(surge_speed_m_s)

        pitch_err = target_pitch_deg - current_pitch_deg
        yaw_err = wrap_angle_deg(target_yaw_deg - current_yaw_deg)
        roll_err = wrap_angle_deg(target_roll_deg - current_roll_deg)

        pitch_cmd, pitch_sat = self._update_axis(
            pitch_err, pitch_rate_deg_s, self.pitch_gains, self._pitch_state, gain_scale, dt
        )
        yaw_cmd, yaw_sat = self._update_axis(
            yaw_err, yaw_rate_deg_s, self.yaw_gains, self._yaw_state, gain_scale, dt
        )
        roll_cmd, roll_sat = self._update_axis(
            roll_err, roll_rate_deg_s, self.roll_gains, self._roll_state, gain_scale, dt
        )

        return FinControlOutput(
            pitch_cmd=pitch_cmd,
            yaw_cmd=yaw_cmd,
            roll_cmd=roll_cmd,
            gain_scale=gain_scale,
            effective_speed_m_s=effective_v,
            saturated=(pitch_sat or yaw_sat or roll_sat),
        )


class SensorHealthMonitor:
    """
    Fault-detection and isolation monitor for BNO055 IMU and MS5837 depth sensor.

    Provides:
    - Innovation gating (outlier rejection) against physically plausible step bounds.
    - Stuck-sensor detection for frozen readings (common on I2C bus lockups).
    - Shared I2C bus lock suspicion when both BNO055 and MS5837 stall simultaneously.
    - Safe fallback to last valid measurements (with zeroed rates on IMU fault).
    """

    def __init__(
        self,
        max_angle_rate_deg_s: float = 360.0,
        angle_gate_margin_deg: float = 15.0,
        max_gyro_rate_deg_s: float = 500.0,
        max_vertical_speed_m_s: float = 8.0,
        depth_gate_margin_m: float = 0.35,
        min_valid_depth_m: float = -0.5,
        max_valid_depth_m: float = 50.0,
        stuck_sample_threshold: int = 10,
        stuck_epsilon: float = 1e-6,
        max_consecutive_outliers: int = 5,
    ) -> None:
        self.max_angle_rate_deg_s = max_angle_rate_deg_s
        self.angle_gate_margin_deg = angle_gate_margin_deg
        self.max_gyro_rate_deg_s = max_gyro_rate_deg_s
        self.max_vertical_speed_m_s = max_vertical_speed_m_s
        self.depth_gate_margin_m = depth_gate_margin_m
        self.min_valid_depth_m = min_valid_depth_m
        self.max_valid_depth_m = max_valid_depth_m
        self.stuck_sample_threshold = max(2, stuck_sample_threshold)
        self.stuck_epsilon = stuck_epsilon
        self.max_consecutive_outliers = max(1, max_consecutive_outliers)

        self._last_valid_imu: Optional[IMUReading] = None
        self._last_raw_imu: Optional[IMUReading] = None
        self._imu_stuck_count: int = 0
        self._imu_outlier_streak: int = 0

        self._last_valid_depth_m: Optional[float] = None
        self._last_raw_depth_m: Optional[float] = None
        self._depth_stuck_count: int = 0
        self._depth_outlier_streak: int = 0

    def reset(self) -> None:
        """Reset all filter histories and fault counters."""
        self._last_valid_imu = None
        self._last_raw_imu = None
        self._imu_stuck_count = 0
        self._imu_outlier_streak = 0

        self._last_valid_depth_m = None
        self._last_raw_depth_m = None
        self._depth_stuck_count = 0
        self._depth_outlier_streak = 0

    def _imu_unchanged(self, a: IMUReading, b: IMUReading) -> bool:
        eps = self.stuck_epsilon
        return (
            abs(a.roll_deg - b.roll_deg) <= eps
            and abs(a.pitch_deg - b.pitch_deg) <= eps
            and abs(a.yaw_deg - b.yaw_deg) <= eps
            and abs(a.roll_rate_deg_s - b.roll_rate_deg_s) <= eps
            and abs(a.pitch_rate_deg_s - b.pitch_rate_deg_s) <= eps
            and abs(a.yaw_rate_deg_s - b.yaw_rate_deg_s) <= eps
        )

    def _check_imu(self, imu: IMUReading, dt: float) -> tuple:
        faults: List[str] = []
        outlier_rejected = False
        stuck = False

        finite_ok = _is_finite(
            imu.roll_deg,
            imu.pitch_deg,
            imu.yaw_deg,
            imu.roll_rate_deg_s,
            imu.pitch_rate_deg_s,
            imu.yaw_rate_deg_s,
        )
        rate_range_ok = finite_ok and (
            abs(imu.roll_rate_deg_s) <= self.max_gyro_rate_deg_s
            and abs(imu.pitch_rate_deg_s) <= self.max_gyro_rate_deg_s
            and abs(imu.yaw_rate_deg_s) <= self.max_gyro_rate_deg_s
        )

        if not imu.valid or not finite_ok or not rate_range_ok:
            outlier_rejected = True
            self._imu_outlier_streak += 1
            faults.append("imu_invalid_sample")
        else:
            # Stuck detection on raw finite samples
            if self._last_raw_imu is not None and self._imu_unchanged(imu, self._last_raw_imu):
                self._imu_stuck_count += 1
            else:
                self._imu_stuck_count = 1
            self._last_raw_imu = imu

            if self._imu_stuck_count >= self.stuck_sample_threshold:
                stuck = True
                faults.append("imu_stuck")

            # Innovation gating against last accepted IMU sample
            if self._last_valid_imu is not None:
                gate_deg = self.max_angle_rate_deg_s * dt + self.angle_gate_margin_deg
                d_roll = abs(wrap_angle_deg(imu.roll_deg - self._last_valid_imu.roll_deg))
                d_pitch = abs(imu.pitch_deg - self._last_valid_imu.pitch_deg)
                d_yaw = abs(wrap_angle_deg(imu.yaw_deg - self._last_valid_imu.yaw_deg))
                if d_roll > gate_deg or d_pitch > gate_deg or d_yaw > gate_deg:
                    outlier_rejected = True
                    self._imu_outlier_streak += 1
                    faults.append("imu_outlier")
                else:
                    self._imu_outlier_streak = 0
                    if not stuck:
                        self._last_valid_imu = imu
            else:
                self._imu_outlier_streak = 0
                self._last_valid_imu = imu

        imu_healthy = (not stuck) and (self._imu_outlier_streak < self.max_consecutive_outliers)
        if self._imu_outlier_streak >= self.max_consecutive_outliers:
            faults.append("imu_persistent_fault")

        # Safe fallback output
        if self._last_valid_imu is not None:
            if imu_healthy and not outlier_rejected:
                filtered = self._last_valid_imu
            else:
                # Hold last valid attitude, zero angular rates to prevent runaway damping
                filtered = IMUReading(
                    roll_deg=self._last_valid_imu.roll_deg,
                    pitch_deg=self._last_valid_imu.pitch_deg,
                    yaw_deg=self._last_valid_imu.yaw_deg,
                    roll_rate_deg_s=0.0,
                    pitch_rate_deg_s=0.0,
                    yaw_rate_deg_s=0.0,
                    valid=imu_healthy,
                )
        else:
            filtered = IMUReading(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, valid=False)
            imu_healthy = False

        return imu_healthy, stuck, outlier_rejected, filtered, faults

    def _check_depth(self, depth: DepthReading, dt: float) -> tuple:
        faults: List[str] = []
        outlier_rejected = False
        stuck = False

        finite_ok = _is_finite(depth.depth_m)
        range_ok = finite_ok and (self.min_valid_depth_m <= depth.depth_m <= self.max_valid_depth_m)

        if not depth.valid or not finite_ok or not range_ok:
            outlier_rejected = True
            self._depth_outlier_streak += 1
            faults.append("depth_invalid_sample")
        else:
            if (
                self._last_raw_depth_m is not None
                and abs(depth.depth_m - self._last_raw_depth_m) <= self.stuck_epsilon
            ):
                self._depth_stuck_count += 1
            else:
                self._depth_stuck_count = 1
            self._last_raw_depth_m = depth.depth_m

            if self._depth_stuck_count >= self.stuck_sample_threshold:
                stuck = True
                faults.append("depth_stuck")

            if self._last_valid_depth_m is not None:
                gate_m = self.max_vertical_speed_m_s * dt + self.depth_gate_margin_m
                if abs(depth.depth_m - self._last_valid_depth_m) > gate_m:
                    outlier_rejected = True
                    self._depth_outlier_streak += 1
                    faults.append("depth_outlier")
                else:
                    self._depth_outlier_streak = 0
                    if not stuck:
                        self._last_valid_depth_m = depth.depth_m
            else:
                self._depth_outlier_streak = 0
                self._last_valid_depth_m = depth.depth_m

        depth_healthy = (not stuck) and (
            self._depth_outlier_streak < self.max_consecutive_outliers
        )
        if self._depth_outlier_streak >= self.max_consecutive_outliers:
            faults.append("depth_persistent_fault")

        if self._last_valid_depth_m is not None:
            filtered_depth = self._last_valid_depth_m
        else:
            filtered_depth = 0.0
            depth_healthy = False

        return depth_healthy, stuck, outlier_rejected, filtered_depth, faults

    def update(self, imu: IMUReading, depth: DepthReading, dt: float = 0.02) -> SensorHealthStatus:
        """Evaluate BNO055 IMU and MS5837 depth samples and return health + safe readings."""
        if dt <= 0.0:
            dt = 0.001

        imu_healthy, imu_stuck, imu_outlier, filtered_imu, imu_faults = self._check_imu(imu, dt)
        (
            depth_healthy,
            depth_stuck,
            depth_outlier,
            filtered_depth,
            depth_faults,
        ) = self._check_depth(depth, dt)

        faults = imu_faults + depth_faults
        i2c_lock = (imu_stuck and depth_stuck) or (not imu_healthy and not depth_healthy)
        if i2c_lock:
            faults.append("i2c_bus_lock_suspected")

        fallback_active = (not imu_healthy) or (not depth_healthy)

        return SensorHealthStatus(
            imu_healthy=imu_healthy,
            depth_healthy=depth_healthy,
            imu_stuck=imu_stuck,
            depth_stuck=depth_stuck,
            imu_outlier_rejected=imu_outlier,
            depth_outlier_rejected=depth_outlier,
            i2c_bus_lock_suspected=i2c_lock,
            fallback_active=fallback_active,
            filtered_imu=filtered_imu,
            filtered_depth_m=filtered_depth,
            fault_flags=faults,
        )


class YildirimGuidanceStack:
    """
    Integrated mission-loop GNC stack for the YILDIRIM underwater rocket.

    Combines SensorHealthMonitor (BNO055 + MS5837) with GainScheduledFinController
    and an outer depth-to-pitch loop. Automatically transitions to safe fallback
    control on sensor faults or suspected I2C bus lockup.
    """

    def __init__(
        self,
        controller: Optional[GainScheduledFinController] = None,
        sensor_monitor: Optional[SensorHealthMonitor] = None,
        depth_kp_deg_per_m: float = 12.0,
        max_pitch_cmd_deg: float = 22.0,
        safe_depth_fault_pitch_deg: float = 0.0,
    ) -> None:
        self.controller = controller or GainScheduledFinController()
        self.sensor_monitor = sensor_monitor or SensorHealthMonitor()
        self.depth_kp_deg_per_m = depth_kp_deg_per_m
        self.max_pitch_cmd_deg = max_pitch_cmd_deg
        self.safe_depth_fault_pitch_deg = safe_depth_fault_pitch_deg

    def reset(self) -> None:
        """Reset both controller states and sensor health monitor."""
        self.controller.reset()
        self.sensor_monitor.reset()

    def step(
        self,
        command: GuidanceCommand,
        imu: IMUReading,
        depth: DepthReading,
        surge_speed_m_s: float,
        dt: float = 0.02,
    ) -> GuidanceStepResult:
        """Execute one deterministic GNC mission-loop step."""
        if dt <= 0.0:
            dt = 0.001

        health = self.sensor_monitor.update(imu=imu, depth=depth, dt=dt)
        filt_imu = health.filtered_imu
        filt_depth = health.filtered_depth_m

        depth_error_m = command.target_depth_m - filt_depth
        yaw_error_deg = wrap_angle_deg(command.target_yaw_deg - filt_imu.yaw_deg)

        # Outer depth -> pitch guidance loop (NED: +depth_error means dive -> -pitch)
        if command.target_pitch_deg is not None:
            desired_pitch_deg = clamp(
                command.target_pitch_deg, -self.max_pitch_cmd_deg, self.max_pitch_cmd_deg
            )
        elif not health.depth_healthy:
            desired_pitch_deg = clamp(
                self.safe_depth_fault_pitch_deg, -self.max_pitch_cmd_deg, self.max_pitch_cmd_deg
            )
        else:
            desired_pitch_deg = clamp(
                -self.depth_kp_deg_per_m * depth_error_m,
                -self.max_pitch_cmd_deg,
                self.max_pitch_cmd_deg,
            )

        desired_yaw_deg = wrap_angle_deg(command.target_yaw_deg)
        desired_roll_deg = wrap_angle_deg(command.target_roll_deg)

        # If IMU is unhealthy or I2C bus lock is suspected, neutralize fins safely
        safe_mode_active = (not health.imu_healthy) or health.i2c_bus_lock_suspected
        if safe_mode_active:
            self.controller.reset()
            fin_output = FinControlOutput(
                pitch_cmd=0.0,
                yaw_cmd=0.0,
                roll_cmd=0.0,
                gain_scale=self.controller.compute_gain_scale(surge_speed_m_s),
                effective_speed_m_s=max(surge_speed_m_s, self.controller.v_min_m_s),
                saturated=False,
            )
        else:
            fin_output = self.controller.update(
                target_pitch_deg=desired_pitch_deg,
                target_yaw_deg=desired_yaw_deg,
                target_roll_deg=desired_roll_deg,
                current_pitch_deg=filt_imu.pitch_deg,
                current_yaw_deg=filt_imu.yaw_deg,
                current_roll_deg=filt_imu.roll_deg,
                pitch_rate_deg_s=filt_imu.pitch_rate_deg_s,
                yaw_rate_deg_s=filt_imu.yaw_rate_deg_s,
                roll_rate_deg_s=filt_imu.roll_rate_deg_s,
                surge_speed_m_s=surge_speed_m_s,
                dt=dt,
            )

        return GuidanceStepResult(
            fin_output=fin_output,
            desired_pitch_deg=desired_pitch_deg,
            desired_yaw_deg=desired_yaw_deg,
            desired_roll_deg=desired_roll_deg,
            depth_error_m=depth_error_m,
            yaw_error_deg=yaw_error_deg,
            sensor_health=health,
            safe_mode_active=safe_mode_active,
        )
