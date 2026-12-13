import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src", "embedded")))

from main import MissionFSM, YildirimMissionFSM


class TestYildirimEmbeddedFSM(unittest.TestCase):
    def test_backwards_compatible_alias(self):
        self.assertIs(MissionFSM, YildirimMissionFSM)

    def test_60s_lockout_and_10s_pinger_sequence(self):
        fsm = YildirimMissionFSM(mission_mode=1)
        out = fsm.update({"is_armed": True, "dist_x": 0.0, "depth_m": 2.0}, dt=1.0)
        self.assertEqual(out.state, "POWERON_LOCKOUT_60S")
        self.assertFalse(out.motor_enabled)
        self.assertFalse(out.pinger_active)

        # Advance to t = 52s -> inside final 10s pinger window
        for _ in range(51):
            out = fsm.update({"is_armed": True, "dist_x": 0.0, "depth_m": 2.0}, dt=1.0)
        self.assertEqual(out.state, "PINGER_WARNING_10S")
        self.assertFalse(out.motor_enabled)
        self.assertTrue(out.pinger_active)

        # Advance past 60s -> STAGE_1_START active with motor enabled
        for _ in range(9):
            out = fsm.update({"is_armed": True, "dist_x": 0.0, "depth_m": 2.0}, dt=1.0)
        self.assertEqual(out.state, "STAGE_1_START")
        self.assertTrue(out.motor_enabled)
        self.assertFalse(out.pinger_active)

    def test_estop_hard_override_from_any_state(self):
        fsm = YildirimMissionFSM(mission_mode=2)
        fsm.update({"is_armed": True, "elapsed_since_power_on_s": 65.0, "dist_x": 5.0}, dt=0.1)
        self.assertEqual(fsm.state, "STAGE_2_START")

        out = fsm.update(
            {"is_armed": True, "estop": True, "elapsed_since_power_on_s": 65.1, "dist_x": 6.0},
            dt=0.1,
        )
        self.assertEqual(out.state, "EMERGENCY_STOP")
        self.assertFalse(out.motor_enabled)
        self.assertFalse(out.igniter_fire)
        self.assertFalse(out.safe_to_arm)
        self.assertIn("ESTOP_ACTIVE", out.fault_reasons)

    def test_stage1_full_mission_to_recovery(self):
        fsm = YildirimMissionFSM(mission_mode=1)
        t_power = 65.0
        for dist_x in (0.0, 10.5, 50.5, 45.0, 9.5):
            out = fsm.update(
                {"is_armed": True, "elapsed_since_power_on_s": t_power, "dist_x": dist_x, "depth_m": 2.0},
                dt=0.5,
            )
            t_power += 0.5
        self.assertEqual(out.state, "RECOVERY")
        self.assertFalse(out.motor_enabled)
        states_visited = [e["to"] for e in fsm.event_log]
        self.assertEqual(
            states_visited,
            ["STAGE_1_START", "STAGE_1_10M", "STAGE_1_50M", "STAGE_1_RETURN", "RECOVERY"],
        )

    def test_stage2_safe_to_arm_blocks_invalid_envelope_and_launches_when_valid(self):
        fsm = YildirimMissionFSM(mission_mode=2)
        fsm.update({"is_armed": True, "elapsed_since_power_on_s": 65.0, "dist_x": 5.0}, dt=0.1)
        fsm.update({"is_armed": True, "elapsed_since_power_on_s": 66.0, "dist_x": 31.0, "depth_m": 1.2, "pitch_deg": 5.0}, dt=0.1)
        self.assertEqual(fsm.state, "STAGE_2_30M")

        # Breach surface at 40 deg pitch -> STAGE_2_SURFACE -> STAGE_2_HATCH_OPEN
        fsm.update({"is_armed": True, "elapsed_since_power_on_s": 67.0, "dist_x": 34.0, "depth_m": 0.05, "pitch_deg": 40.0}, dt=0.1)
        self.assertEqual(fsm.state, "STAGE_2_SURFACE")
        out = fsm.update(
            {
                "is_armed": True,
                "elapsed_since_power_on_s": 67.2,
                "dist_x": 34.0,
                "depth_m": 0.05,
                "pitch_deg": 40.0,
                "roll_deg": 25.0,  # excessive roll blocks ignition
                "hatch_open": False,
                "battery_v": 12.8,
            },
            dt=0.1,
        )
        self.assertEqual(out.state, "STAGE_2_HATCH_OPEN")
        self.assertFalse(out.igniter_fire)
        self.assertFalse(out.safe_to_arm)
        self.assertIn("ROLL_EXCESSIVE", out.fault_reasons)
        self.assertIn("HATCH_NOT_OPEN", out.fault_reasons)
        self.assertIn("LOW_BATTERY", out.fault_reasons)

        # Satisfy envelope -> STAGE_2_LAUNCH fires non-blocking pulse, then transitions to RECOVERY
        out_fire = fsm.update(
            {
                "is_armed": True,
                "elapsed_since_power_on_s": 67.4,
                "dist_x": 34.0,
                "depth_m": 0.04,
                "pitch_deg": 41.0,
                "roll_deg": 1.5,
                "hatch_open": True,
                "battery_v": 15.0,
            },
            dt=0.1,
        )
        self.assertEqual(out_fire.state, "STAGE_2_LAUNCH")
        self.assertTrue(out_fire.igniter_fire)
        self.assertTrue(out_fire.safe_to_arm)

        # Advance 0.6s to complete pulse
        out_done = fsm.update(
            {
                "is_armed": True,
                "elapsed_since_power_on_s": 68.0,
                "dist_x": 34.0,
                "depth_m": 0.04,
                "pitch_deg": 41.0,
                "roll_deg": 1.5,
                "hatch_open": True,
                "battery_v": 15.0,
            },
            dt=0.6,
        )
        self.assertEqual(out_done.state, "RECOVERY")
        self.assertFalse(out_done.igniter_fire)


if __name__ == "__main__":
    unittest.main()
