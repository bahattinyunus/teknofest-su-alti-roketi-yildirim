"""
Unit tests for YILDIRIM GNC & Sensor Fusion module (src/navigation/yildirim_gnc.py).
"""

import math
import os
import sys
import unittest

# Ensure repository root is on sys.path for direct unittest execution
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from src.navigation.yildirim_gnc import (
    DepthReading,
    GainScheduledFinController,
    GuidanceCommand,
    IMUReading,
    PIDGains,
    SensorHealthMonitor,
    YildirimGuidanceStack,
    wrap_angle_deg,
)


class TestGainScheduledFinController(unittest.TestCase):
    def test_gain_schedule_inverse_square_and_clamping(self):
        ctrl = GainScheduledFinController(
            v_ref_m_s=2.0,
            v_min_m_s=0.5,
            min_gain_scale=0.15,
            max_gain_scale=4.0,
        )
        # Nominal speed -> scale = 1.0
        self.assertAlmostEqual(ctrl.compute_gain_scale(2.0), 1.0, places=6)
        # Low speed (1.0 m/s) -> (2/1)^2 = 4.0
        self.assertAlmostEqual(ctrl.compute_gain_scale(1.0), 4.0, places=6)
        # Very low / zero / negative speed -> clamped to max_gain_scale (4.0), no div-by-zero
        self.assertAlmostEqual(ctrl.compute_gain_scale(0.2), 4.0, places=6)
        self.assertAlmostEqual(ctrl.compute_gain_scale(0.0), 4.0, places=6)
        self.assertAlmostEqual(ctrl.compute_gain_scale(-1.5), 4.0, places=6)
        # High speed (4.0 m/s) -> (2/4)^2 = 0.25
        self.assertAlmostEqual(ctrl.compute_gain_scale(4.0), 0.25, places=6)
        # Very high speed (10.0 m/s) -> (2/10)^2 = 0.04 -> clamped to min_gain_scale (0.15)
        self.assertAlmostEqual(ctrl.compute_gain_scale(10.0), 0.15, places=6)

    def test_fin_authority_scales_across_low_and_high_surge_speeds(self):
        gains = PIDGains(kp=0.05, ki=0.0, kd=0.0, rate_damping=0.0)
        ctrl_low = GainScheduledFinController(
            pitch_gains=gains, v_ref_m_s=2.0, v_min_m_s=0.5, min_gain_scale=0.1, max_gain_scale=4.0
        )
        ctrl_high = GainScheduledFinController(
            pitch_gains=gains, v_ref_m_s=2.0, v_min_m_s=0.5, min_gain_scale=0.1, max_gain_scale=4.0
        )

        # Same 2 deg pitch error: low speed (1.0 m/s) should command 16x vs 4.0 m/s
        out_low = ctrl_low.update(
            target_pitch_deg=2.0,
            target_yaw_deg=0.0,
            target_roll_deg=0.0,
            current_pitch_deg=0.0,
            current_yaw_deg=0.0,
            current_roll_deg=0.0,
            surge_speed_m_s=1.0,
            dt=0.02,
        )
        out_high = ctrl_high.update(
            target_pitch_deg=2.0,
            target_yaw_deg=0.0,
            target_roll_deg=0.0,
            current_pitch_deg=0.0,
            current_yaw_deg=0.0,
            current_roll_deg=0.0,
            surge_speed_m_s=4.0,
            dt=0.02,
        )
        self.assertGreater(out_low.pitch_cmd, out_high.pitch_cmd)
        self.assertAlmostEqual(out_low.pitch_cmd / out_high.pitch_cmd, 16.0, places=5)

    def test_anti_windup_clamping_under_saturation(self):
        gains = PIDGains(kp=0.1, ki=0.5, kd=0.0, rate_damping=0.0, integral_limit=5.0)
        ctrl = GainScheduledFinController(
            pitch_gains=gains, v_ref_m_s=2.0, output_limit=1.0
        )

        # Sustain huge error for 200 steps (4 seconds) to provoke saturation
        for _ in range(200):
            out = ctrl.update(
                target_pitch_deg=45.0,
                target_yaw_deg=0.0,
                target_roll_deg=0.0,
                current_pitch_deg=0.0,
                current_yaw_deg=0.0,
                current_roll_deg=0.0,
                surge_speed_m_s=2.0,
                dt=0.02,
            )
            self.assertLessEqual(abs(out.pitch_cmd), 1.0)
            self.assertTrue(out.saturated)

        # Integrator must not wind up beyond dynamic bound (output_limit / (ki * scale) = 2.0)
        self.assertLessEqual(abs(ctrl._pitch_state.integral), 2.0 + 1e-6)

        # When error reverses strongly, output should immediately reverse without windup lag
        out_rev = ctrl.update(
            target_pitch_deg=-20.0,
            target_yaw_deg=0.0,
            target_roll_deg=0.0,
            current_pitch_deg=0.0,
            current_yaw_deg=0.0,
            current_roll_deg=0.0,
            surge_speed_m_s=2.0,
            dt=0.02,
        )
        self.assertLess(out_rev.pitch_cmd, 0.0)

    def test_pitch_yaw_roll_rate_damping(self):
        ctrl = GainScheduledFinController(
            pitch_gains=PIDGains(kp=0.0, ki=0.0, kd=0.0, rate_damping=0.02),
            yaw_gains=PIDGains(kp=0.0, ki=0.0, kd=0.0, rate_damping=0.02),
            roll_gains=PIDGains(kp=0.0, ki=0.0, kd=0.0, rate_damping=0.02),
            v_ref_m_s=2.0,
        )
        out = ctrl.update(
            target_pitch_deg=0.0,
            target_yaw_deg=0.0,
            target_roll_deg=0.0,
            current_pitch_deg=0.0,
            current_yaw_deg=0.0,
            current_roll_deg=0.0,
            pitch_rate_deg_s=10.0,
            yaw_rate_deg_s=-15.0,
            roll_rate_deg_s=20.0,
            surge_speed_m_s=2.0,
            dt=0.02,
        )
        self.assertAlmostEqual(out.pitch_cmd, -0.20, places=6)
        self.assertAlmostEqual(out.yaw_cmd, 0.30, places=6)
        self.assertAlmostEqual(out.roll_cmd, -0.40, places=6)

    def test_yaw_wraparound_shortest_path(self):
        ctrl = GainScheduledFinController(
            yaw_gains=PIDGains(kp=0.02, ki=0.0, kd=0.0, rate_damping=0.0),
            v_ref_m_s=2.0,
        )
        # Current yaw +175 deg, target -175 deg -> shortest error is +10 deg
        out = ctrl.update(
            target_pitch_deg=0.0,
            target_yaw_deg=-175.0,
            target_roll_deg=0.0,
            current_pitch_deg=0.0,
            current_yaw_deg=175.0,
            current_roll_deg=0.0,
            surge_speed_m_s=2.0,
            dt=0.02,
        )
        self.assertAlmostEqual(out.yaw_cmd, 0.20, places=6)

    def test_invalid_constructor_parameters(self):
        with self.assertRaises(ValueError):
            GainScheduledFinController(v_min_m_s=0.0)
        with self.assertRaises(ValueError):
            GainScheduledFinController(v_ref_m_s=-1.0)
        with self.assertRaises(ValueError):
            GainScheduledFinController(min_gain_scale=2.0, max_gain_scale=1.0)
        with self.assertRaises(ValueError):
            GainScheduledFinController(output_limit=0.0)


class TestSensorHealthMonitor(unittest.TestCase):
    def test_nominal_readings_pass_through(self):
        mon = SensorHealthMonitor()
        imu = IMUReading(roll_deg=1.0, pitch_deg=-3.0, yaw_deg=45.0, pitch_rate_deg_s=-1.5)
        depth = DepthReading(depth_m=2.10)
        status = mon.update(imu, depth, dt=0.02)

        self.assertTrue(status.imu_healthy)
        self.assertTrue(status.depth_healthy)
        self.assertFalse(status.imu_stuck)
        self.assertFalse(status.depth_stuck)
        self.assertFalse(status.imu_outlier_rejected)
        self.assertFalse(status.depth_outlier_rejected)
        self.assertFalse(status.i2c_bus_lock_suspected)
        self.assertFalse(status.fallback_active)
        self.assertEqual(status.fault_flags, [])
        self.assertAlmostEqual(status.filtered_depth_m, 2.10, places=6)
        self.assertAlmostEqual(status.filtered_imu.yaw_deg, 45.0, places=6)

    def test_outlier_rejection_imu_and_depth(self):
        mon = SensorHealthMonitor(
            max_angle_rate_deg_s=360.0,
            angle_gate_margin_deg=15.0,
            max_vertical_speed_m_s=8.0,
            depth_gate_margin_m=0.35,
            max_consecutive_outliers=4,
        )
        # Seed with valid reading
        s0 = mon.update(
            IMUReading(0.0, 2.0, 178.0, 0.0, 0.5, 1.0),
            DepthReading(3.00),
            dt=0.02,
        )
        self.assertTrue(s0.imu_healthy and s0.depth_healthy)

        # Yaw crossing +178 -> -179 deg is only +3 deg change, must NOT be rejected
        s1 = mon.update(
            IMUReading(0.2, 2.1, -179.0, 0.1, 0.5, 1.2),
            DepthReading(3.04),
            dt=0.02,
        )
        self.assertFalse(s1.imu_outlier_rejected)
        self.assertFalse(s1.depth_outlier_rejected)
        self.assertAlmostEqual(s1.filtered_imu.yaw_deg, -179.0, places=6)

        # Inject sudden spike in pitch (+60 deg) and depth (+5.0 m)
        s2 = mon.update(
            IMUReading(0.2, 62.1, -179.0, 0.1, 0.5, 1.2),
            DepthReading(8.04),
            dt=0.02,
        )
        self.assertTrue(s2.imu_outlier_rejected)
        self.assertTrue(s2.depth_outlier_rejected)
        self.assertIn("imu_outlier", s2.fault_flags)
        self.assertIn("depth_outlier", s2.fault_flags)
        # Last valid values must be held
        self.assertAlmostEqual(s2.filtered_imu.pitch_deg, 2.1, places=6)
        self.assertAlmostEqual(s2.filtered_depth_m, 3.04, places=6)
        # Transient single spike should not immediately declare persistent failure
        self.assertTrue(s2.imu_healthy)
        self.assertTrue(s2.depth_healthy)

        # Next valid sample resumes normally
        s3 = mon.update(
            IMUReading(0.3, 2.2, -178.5, 0.1, 0.4, 1.0),
            DepthReading(3.06),
            dt=0.02,
        )
        self.assertFalse(s3.imu_outlier_rejected)
        self.assertFalse(s3.depth_outlier_rejected)
        self.assertAlmostEqual(s3.filtered_depth_m, 3.06, places=6)

    def test_nan_and_out_of_range_persistent_fault(self):
        mon = SensorHealthMonitor(max_consecutive_outliers=3)
        mon.update(IMUReading(0.0, 0.0, 0.0), DepthReading(1.5), dt=0.02)

        for _ in range(3):
            status = mon.update(
                IMUReading(float("nan"), 0.0, 0.0),
                DepthReading(-5.0),  # below min_valid_depth_m
                dt=0.02,
            )

        self.assertFalse(status.imu_healthy)
        self.assertFalse(status.depth_healthy)
        self.assertTrue(status.i2c_bus_lock_suspected)
        self.assertTrue(status.fallback_active)
        self.assertIn("imu_persistent_fault", status.fault_flags)
        self.assertIn("depth_persistent_fault", status.fault_flags)

    def test_stuck_sensor_and_i2c_bus_lock_detection(self):
        mon = SensorHealthMonitor(stuck_sample_threshold=5)
        frozen_imu = IMUReading(1.2, -2.5, 30.0, 0.4, -0.3, 0.2)
        frozen_depth = DepthReading(2.50)

        # First 4 identical samples: still below threshold
        for _ in range(4):
            status = mon.update(frozen_imu, frozen_depth, dt=0.02)
            self.assertFalse(status.imu_stuck)
            self.assertFalse(status.depth_stuck)
            self.assertFalse(status.i2c_bus_lock_suspected)

        # 5th identical sample triggers stuck on both -> I2C bus lock suspected
        status = mon.update(frozen_imu, frozen_depth, dt=0.02)
        self.assertTrue(status.imu_stuck)
        self.assertTrue(status.depth_stuck)
        self.assertFalse(status.imu_healthy)
        self.assertFalse(status.depth_healthy)
        self.assertTrue(status.i2c_bus_lock_suspected)
        self.assertTrue(status.fallback_active)
        self.assertIn("i2c_bus_lock_suspected", status.fault_flags)
        # Fallback IMU zeroes angular rates for safety
        self.assertEqual(status.filtered_imu.roll_rate_deg_s, 0.0)
        self.assertEqual(status.filtered_imu.pitch_rate_deg_s, 0.0)
        self.assertEqual(status.filtered_imu.yaw_rate_deg_s, 0.0)


class TestYildirimGuidanceStack(unittest.TestCase):
    def test_nominal_dive_and_heading_guidance_step(self):
        stack = YildirimGuidanceStack(depth_kp_deg_per_m=10.0, max_pitch_cmd_deg=20.0)
        cmd = GuidanceCommand(target_depth_m=4.0, target_yaw_deg=25.0, target_roll_deg=0.0)
        imu = IMUReading(roll_deg=2.0, pitch_deg=0.0, yaw_deg=10.0)
        depth = DepthReading(depth_m=2.0)

        res = stack.step(cmd, imu, depth, surge_speed_m_s=2.0, dt=0.02)

        self.assertFalse(res.safe_mode_active)
        self.assertTrue(res.sensor_health.imu_healthy)
        self.assertTrue(res.sensor_health.depth_healthy)
        # Need to dive 2m -> negative desired pitch (-20 deg) -> negative pitch_cmd
        self.assertAlmostEqual(res.depth_error_m, 2.0, places=6)
        self.assertAlmostEqual(res.desired_pitch_deg, -20.0, places=6)
        self.assertLess(res.fin_output.pitch_cmd, 0.0)
        # Yaw error is +15 deg -> positive yaw_cmd
        self.assertAlmostEqual(res.yaw_error_deg, 15.0, places=6)
        self.assertGreater(res.fin_output.yaw_cmd, 0.0)
        # Roll is +2 deg vs target 0 -> negative roll_cmd
        self.assertLess(res.fin_output.roll_cmd, 0.0)

    def test_depth_sensor_stuck_uses_safe_pitch_fallback(self):
        monitor = SensorHealthMonitor(stuck_sample_threshold=3)
        stack = YildirimGuidanceStack(
            sensor_monitor=monitor,
            safe_depth_fault_pitch_deg=3.0,
        )
        cmd = GuidanceCommand(target_depth_m=5.0, target_yaw_deg=10.0)
        frozen_depth = DepthReading(depth_m=1.0)

        for i in range(3):
            # Vary IMU slightly so only MS5837 depth sensor is stuck
            imu = IMUReading(roll_deg=0.0, pitch_deg=0.0, yaw_deg=0.0 + 0.1 * i)
            res = stack.step(cmd, imu, frozen_depth, surge_speed_m_s=2.0, dt=0.02)

        self.assertFalse(res.sensor_health.depth_healthy)
        self.assertTrue(res.sensor_health.imu_healthy)
        self.assertFalse(res.safe_mode_active)
        # Instead of diving blindly toward 5m, uses safe_depth_fault_pitch_deg (+3 deg)
        self.assertAlmostEqual(res.desired_pitch_deg, 3.0, places=6)
        self.assertGreater(res.fin_output.pitch_cmd, 0.0)

    def test_i2c_lock_enters_safe_mode_and_neutralizes_fins(self):
        monitor = SensorHealthMonitor(stuck_sample_threshold=3)
        stack = YildirimGuidanceStack(sensor_monitor=monitor)
        cmd = GuidanceCommand(target_depth_m=4.0, target_yaw_deg=30.0)
        frozen_imu = IMUReading(roll_deg=5.0, pitch_deg=-4.0, yaw_deg=0.0)
        frozen_depth = DepthReading(depth_m=2.0)

        for _ in range(3):
            res = stack.step(cmd, frozen_imu, frozen_depth, surge_speed_m_s=2.5, dt=0.02)

        self.assertTrue(res.sensor_health.i2c_bus_lock_suspected)
        self.assertTrue(res.safe_mode_active)
        self.assertEqual(res.fin_output.pitch_cmd, 0.0)
        self.assertEqual(res.fin_output.yaw_cmd, 0.0)
        self.assertEqual(res.fin_output.roll_cmd, 0.0)

    def test_explicit_pitch_override_and_reset(self):
        stack = YildirimGuidanceStack()
        cmd = GuidanceCommand(
            target_depth_m=1.0,
            target_yaw_deg=0.0,
            target_roll_deg=0.0,
            target_pitch_deg=15.0,
        )
        res = stack.step(
            cmd,
            IMUReading(0.0, 0.0, 0.0),
            DepthReading(3.0),
            surge_speed_m_s=2.0,
            dt=0.02,
        )
        self.assertAlmostEqual(res.desired_pitch_deg, 15.0, places=6)
        self.assertGreater(res.fin_output.pitch_cmd, 0.0)

        stack.reset()
        self.assertEqual(stack.controller._pitch_state.integral, 0.0)
        self.assertIsNone(stack.sensor_monitor._last_valid_imu)


if __name__ == "__main__":
    unittest.main()
