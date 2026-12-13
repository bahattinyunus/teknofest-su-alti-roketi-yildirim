import os
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.gcs.blackbox_parser import BlackboxParser, RECORD_FORMAT
from src.gcs.blackbox_sim_exporter import (
    encode_blackbox_records,
    run_6dof_blackbox_roundtrip,
)


class TestBlackboxSimPipeline(unittest.TestCase):
    def test_encode_and_parse_binary_roundtrip_fidelity(self):
        samples = [
            {
                "timestamp_ms": 100,
                "depth_m": 1.525,
                "pitch_deg": -2.35,
                "heading_deg": 45.12,
                "motor_pwm": 1750.0,
                "fin_top_pwm_offset": 80,
                "mission_state": 1,
            },
            {
                "timestamp_ms": 200,
                "depth_m": 0.04,
                "pitch_deg": 39.8,
                "heading_deg": 0.5,
                "motor_pwm": 1500.0,
                "fin_top_pwm_offset": 210,
                "mission_state": 5,
            },
        ]
        raw = encode_blackbox_records(samples)
        self.assertEqual(len(raw), 2 * struct.calcsize(RECORD_FORMAT))

        parser = BlackboxParser()
        parsed = parser.parse_binary(raw)
        self.assertEqual(len(parsed), 2)
        self.assertEqual(parsed[0]["timestamp_ms"], 100)
        self.assertAlmostEqual(parsed[0]["depth_m"], 1.525, places=3)
        self.assertAlmostEqual(parsed[0]["pitch_deg"], -2.35, places=2)
        self.assertEqual(parsed[0]["fin_top_pwm"], 1580)
        self.assertEqual(parsed[1]["mission_state"], 5)

    def test_stage1_and_stage2_full_pipeline_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            bin_path = os.path.join(tmpdir, "stage2_blackbox.bin")
            res2 = run_6dof_blackbox_roundtrip(stage=2, dt=0.02, output_bin_path=bin_path)
            self.assertTrue(os.path.exists(bin_path))
            self.assertTrue(res2["sim_completed"])
            self.assertEqual(res2["sim_final_stage"], "ROCKET_LAUNCHED")
            self.assertGreater(res2["parsed_count"], 50)
            self.assertEqual(res2["raw_byte_count"], res2["parsed_count"] * struct.calcsize(RECORD_FORMAT))
            self.assertTrue(res2["debrief"]["safe_to_arm_triggered"])
            self.assertGreaterEqual(res2["debrief"]["max_pitch_deg"], 30.0)
            self.assertIn("Flight Debrief", res2["debrief_markdown"])

        res1 = run_6dof_blackbox_roundtrip(stage=1, dt=0.02)
        self.assertTrue(res1["sim_completed"])
        self.assertEqual(res1["sim_final_stage"], "COMPLETE")
        self.assertGreater(res1["parsed_count"], 100)


if __name__ == "__main__":
    unittest.main()
