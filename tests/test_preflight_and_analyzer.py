import io
import os
import struct
import sys
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from gcs.blackbox_parser import BlackboxParser, RECORD_FORMAT
from gcs.preflight_and_analyzer import FlightDebriefAnalyzer, PreflightChecker, main
from gcs import dashboard


class TestPreflightChecker(unittest.TestCase):
    def setUp(self):
        self.checker = PreflightChecker()
        self.nominal = {
            "battery_v": 15.6,
            "cpu_load_pct": 22.0,
            "depth_m": 0.03,
            "roll_deg": 1.5,
            "pitch_deg": -2.0,
            "estop_active": False,
            "interlock": {"lockout_60s_ok": True},
        }

    def _check_map(self, report):
        return {c["name"]: c for c in report["checks"]}

    def test_nominal_all_pass(self):
        report = self.checker.evaluate(self.nominal)
        self.assertEqual(report["vehicle"], "YILDIRIM")
        self.assertEqual(report["overall_status"], "PASS")
        self.assertTrue(report["ready_for_launch"])
        self.assertEqual(report["summary"]["pass"], 6)
        self.assertEqual(report["summary"]["warn"], 0)
        self.assertEqual(report["summary"]["fail"], 0)

    def test_battery_thresholds(self):
        # Exact 14.8V passes
        t_pass = dict(self.nominal, battery_v=14.8)
        self.assertEqual(self._check_map(self.checker.evaluate(t_pass))["battery_voltage"]["status"], "PASS")

        # 14.5V warns (still ready_for_launch=True, overall=WARN)
        t_warn = dict(self.nominal, battery_v=14.5)
        rep_warn = self.checker.evaluate(t_warn)
        self.assertEqual(self._check_map(rep_warn)["battery_voltage"]["status"], "WARN")
        self.assertEqual(rep_warn["overall_status"], "WARN")
        self.assertTrue(rep_warn["ready_for_launch"])

        # 13.9V fails
        t_fail = dict(self.nominal, battery_v=13.9)
        rep_fail = self.checker.evaluate(t_fail)
        self.assertEqual(self._check_map(rep_fail)["battery_voltage"]["status"], "FAIL")
        self.assertEqual(rep_fail["overall_status"], "FAIL")
        self.assertFalse(rep_fail["ready_for_launch"])

    def test_cpu_load_thresholds(self):
        t_warn = dict(self.nominal, cpu_load_pct=72.0)
        self.assertEqual(self._check_map(self.checker.evaluate(t_warn))["cpu_load"]["status"], "WARN")

        t_fail = dict(self.nominal, cpu_load_pct=80.0)
        rep_fail = self.checker.evaluate(t_fail)
        self.assertEqual(self._check_map(rep_fail)["cpu_load"]["status"], "FAIL")
        self.assertFalse(rep_fail["ready_for_launch"])

    def test_depth_sensor_edge_cases(self):
        t_warn = dict(self.nominal, depth_m=0.45)
        self.assertEqual(self._check_map(self.checker.evaluate(t_warn))["depth_sensor"]["status"], "WARN")

        t_submerged = dict(self.nominal, depth_m=1.50)
        self.assertEqual(self._check_map(self.checker.evaluate(t_submerged))["depth_sensor"]["status"], "FAIL")

        t_negative = dict(self.nominal, depth_m=-0.50)
        self.assertEqual(self._check_map(self.checker.evaluate(t_negative))["depth_sensor"]["status"], "FAIL")

    def test_attitude_level_edge_cases(self):
        t_warn = dict(self.nominal, roll_deg=12.5, pitch_deg=2.0)
        self.assertEqual(self._check_map(self.checker.evaluate(t_warn))["attitude_level"]["status"], "WARN")

        t_fail = dict(self.nominal, roll_deg=0.0, pitch_deg=18.0)
        self.assertEqual(self._check_map(self.checker.evaluate(t_fail))["attitude_level"]["status"], "FAIL")

    def test_estop_and_lockout_timer(self):
        t_estop = dict(self.nominal, estop_active=True)
        rep_estop = self.checker.evaluate(t_estop)
        self.assertEqual(self._check_map(rep_estop)["estop_clear"]["status"], "FAIL")
        self.assertFalse(rep_estop["ready_for_launch"])

        t_lockout_fail = dict(self.nominal, interlock={"lockout_60s_ok": False})
        rep_lock = self.checker.evaluate(t_lockout_fail)
        self.assertEqual(self._check_map(rep_lock)["lockout_60s_timer"]["status"], "FAIL")
        self.assertFalse(rep_lock["ready_for_launch"])

        t_lockout_missing = {k: v for k, v in self.nominal.items() if k != "interlock"}
        rep_missing = self.checker.evaluate(t_lockout_missing)
        self.assertEqual(self._check_map(rep_missing)["lockout_60s_timer"]["status"], "WARN")


class TestFlightDebriefAnalyzer(unittest.TestCase):
    def setUp(self):
        self.analyzer = FlightDebriefAnalyzer()

    def test_empty_records_anomaly(self):
        res = self.analyzer.analyze([])
        self.assertEqual(res["record_count"], 0)
        codes = [a["code"] for a in res["anomalies"]]
        self.assertIn("EMPTY_LOG", codes)

    def test_nominal_mission_kpis_and_markdown(self):
        records = [
            {"timestamp_ms": 0, "depth_m": 0.1, "pitch_deg": -8.0, "roll_deg": 1.0, "surge_m_s": 1.5, "battery_v": 15.8, "fin_angles_deg": [4, 4, -4, -4], "safe_to_arm": False},
            {"timestamp_ms": 1000, "depth_m": 1.5, "pitch_deg": 0.5, "roll_deg": -2.0, "surge_m_s": 2.4, "battery_v": 15.4, "fin_angles_deg": [2, -2, 2, -2], "safe_to_arm": False},
            {"timestamp_ms": 2000, "depth_m": 0.02, "pitch_deg": 36.0, "roll_deg": 3.0, "surge_m_s": 1.0, "battery_v": 15.1, "fin_angles_deg": [15, 15, -15, -15], "safe_to_arm": True},
        ]
        res = self.analyzer.analyze(records)
        self.assertEqual(res["record_count"], 3)
        self.assertAlmostEqual(res["duration_s"], 2.0, places=2)
        self.assertAlmostEqual(res["max_depth_m"], 1.5, places=3)
        self.assertAlmostEqual(res["min_battery_v"], 15.1, places=2)
        self.assertAlmostEqual(res["max_pitch_deg"], 36.0, places=2)
        self.assertAlmostEqual(res["fin_saturation_pct"], 0.0, places=2)
        self.assertAlmostEqual(res["peak_surge_m_s"], 2.4, places=2)
        self.assertTrue(res["safe_to_arm_triggered"])
        self.assertEqual(res["anomalies"], [])

        md = self.analyzer.format_debrief_markdown(res)
        self.assertIn("# YILDIRIM Post-Flight Debrief Report", md)
        self.assertIn("1.500 m", md)
        self.assertIn("15.10 V", md)
        self.assertIn("TRIGGERED", md)
        self.assertIn("None detected", md)

    def test_anomaly_detection(self):
        records = [
            {"timestamp_ms": 0, "depth_m": 1.5, "pitch_deg": 5.0, "roll_deg": 5.0, "surge_m_s": 2.0, "battery_v": 14.5, "fin_angles_deg": [22.0, 0, 0, 0], "safe_to_arm": False},
            {"timestamp_ms": 5000, "depth_m": 3.4, "pitch_deg": 12.0, "roll_deg": 30.0, "surge_m_s": 2.1, "battery_v": 13.7, "fin_angles_deg": [25.0, 25.0, -25.0, -25.0], "safe_to_arm": False},
        ]
        res = self.analyzer.analyze(records)
        codes = {a["code"] for a in res["anomalies"]}
        self.assertIn("LOW_BATTERY_CRITICAL", codes)
        self.assertIn("EXCESSIVE_DEPTH", codes)
        self.assertIn("FIN_SATURATION_HIGH", codes)
        self.assertIn("EXCESSIVE_ROLL", codes)
        self.assertIn("SAFE_TO_ARM_NOT_TRIGGERED", codes)
        self.assertIn("TELEMETRY_DROPOUT", codes)

    def test_blackbox_parser_integration(self):
        raw = bytearray()
        raw.extend(struct.pack(RECORD_FORMAT, 0, 0.2, -5.0, 90.0, 1650.0, 50, 1))
        raw.extend(struct.pack(RECORD_FORMAT, 1000, 1.6, 10.0, 92.0, 1800.0, 220, 2))
        raw.extend(struct.pack(RECORD_FORMAT, 2000, 0.02, 35.0, 91.0, 1500.0, 100, 5))

        parser = BlackboxParser()
        records = parser.parse_binary(bytes(raw))
        res = self.analyzer.analyze(records)
        self.assertEqual(res["record_count"], 3)
        self.assertAlmostEqual(res["max_depth_m"], 1.6, places=2)
        self.assertAlmostEqual(res["fin_saturation_pct"], 33.33, places=1)
        self.assertTrue(res["safe_to_arm_triggered"])


class TestDashboardAndCLI(unittest.TestCase):
    def test_dashboard_preflight_indicator_and_update(self):
        self.assertIn("YILDIRIM Pre-Flight Readiness", dashboard.HTML_TEMPLATE)
        self.assertIn("preflightBadge", dashboard.HTML_TEMPLATE)
        dashboard._update_interlock_fields()
        self.assertIn("preflight", dashboard.s_currentTelemetry)
        self.assertIn("overall_status", dashboard.s_currentTelemetry["preflight"])

    def test_cli_demo_runs_cleanly(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = main(["--demo"])
        self.assertEqual(rc, 0)
        out = buf.getvalue()
        self.assertIn("YILDIRIM PRE-FLIGHT READINESS CHECK", out)
        self.assertIn("# YILDIRIM Post-Flight Debrief Report", out)


if __name__ == "__main__":
    unittest.main()
