import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from sim.yildirim_mission_certifier import (
    CertificationScenario,
    YildirimMissionCertifier,
    format_certification_report,
    run_certification_suite,
)


class TestYildirimMissionCertifier(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.result = run_certification_suite(dt=0.02)
        cls.scenarios_by_id = {sc["id"]: sc for sc in cls.result["scenarios"]}

    def test_overall_certification_passes(self) -> None:
        self.assertEqual(self.result["vehicle"], "YILDIRIM")
        self.assertEqual(self.result["team"], "ARAT")
        self.assertTrue(self.result["certified"])
        self.assertEqual(self.result["overall_status"], "CERTIFIED")
        self.assertEqual(self.result["total_scenarios"], 4)
        self.assertEqual(self.result["passed_count"], 4)

    def test_nominal_stage_1_metrics(self) -> None:
        sc = self.scenarios_by_id["nominal_stage_1"]
        self.assertTrue(sc["passed"], f"Nominal Stage 1 failed: {sc['checks']}")
        self.assertEqual(sc["mode"], 1)
        self.assertEqual(sc["final_stage"], "COMPLETE")
        self.assertGreaterEqual(sc["max_x_m"], 50.0)
        self.assertLessEqual(sc["max_depth_error_m"], 0.85)
        self.assertGreater(sc["mission_time_s"], 0.0)

    def test_nominal_stage_2_metrics(self) -> None:
        sc = self.scenarios_by_id["nominal_stage_2"]
        self.assertTrue(sc["passed"], f"Nominal Stage 2 failed: {sc['checks']}")
        self.assertEqual(sc["mode"], 2)
        self.assertEqual(sc["final_stage"], "ROCKET_LAUNCHED")
        self.assertGreaterEqual(sc["max_x_m"], 30.0)
        self.assertGreaterEqual(sc["final_pitch_deg"], 30.0)
        self.assertTrue(sc["hatch_opened"])
        self.assertTrue(sc["rocket_fired"])
        self.assertLessEqual(sc["final_depth_m"], 0.05)

    def test_cross_current_stress_case(self) -> None:
        sc = self.scenarios_by_id["cross_current_stress"]
        self.assertTrue(sc["passed"], f"Cross-current stress failed: {sc['checks']}")
        self.assertTrue(sc["rocket_fired"])
        self.assertGreaterEqual(sc["final_pitch_deg"], 30.0)
        self.assertGreater(abs(sc["disturbances"]["current_ned_m_s"][1]), 0.0)

    def test_single_fin_jammed_fault_tolerance_case(self) -> None:
        sc = self.scenarios_by_id["single_fin_jammed_fault"]
        self.assertTrue(sc["passed"], f"Single-fin fault case failed: {sc['checks']}")
        self.assertTrue(sc["rocket_fired"])
        self.assertGreaterEqual(sc["final_pitch_deg"], 30.0)
        self.assertEqual(sc["disturbances"]["disabled_fin_index"], 0)

    def test_failed_scenario_marks_suite_failed_and_reports_checks(self) -> None:
        impossible = CertificationScenario(
            scenario_id="timeout_failure_probe",
            name="Impossible Timeout Probe",
            mode=2,
            max_duration_s=1.0,
            min_x_m=30.0,
            require_launch=True,
        )
        certifier = YildirimMissionCertifier(scenarios=[impossible], dt=0.02)
        fail_result = certifier.run_suite()

        self.assertFalse(fail_result["certified"])
        self.assertEqual(fail_result["overall_status"], "FAILED")
        self.assertEqual(fail_result["passed_count"], 0)
        self.assertEqual(fail_result["total_scenarios"], 1)
        self.assertFalse(fail_result["scenarios"][0]["passed"])

        report = format_certification_report(fail_result)
        self.assertIn("**FAILED**", report)
        self.assertIn("Failed checks:", report)
        self.assertIn("mission_completed", report)

    def test_markdown_report_formatting(self) -> None:
        report = format_certification_report(self.result)
        self.assertIn("# YILDIRIM 6-DoF Mission Certification Report", report)
        self.assertIn("**CERTIFIED** (4/4 scenarios passed)", report)
        self.assertIn("| Scenario | Mode | Status |", report)
        self.assertIn("Nominal Stage 1", report)
        self.assertIn("Nominal Stage 2", report)
        self.assertIn("Cross-Current Disturbance Stress Case", report)
        self.assertIn("Single-Fin Jammed Fault-Tolerance Case", report)
        self.assertIn("ROCKET_LAUNCHED", report)


if __name__ == "__main__":
    unittest.main()
