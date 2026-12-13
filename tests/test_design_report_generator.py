import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "scripts")))

from generate_design_report import (
    collect_verification_data,
    render_verification_report_markdown,
)


class TestDesignReportGenerator(unittest.TestCase):
    def test_collect_and_render_verification_report(self):
        data = collect_verification_data(certifier_dt=0.02)
        self.assertTrue(data["certification"]["certified"])
        self.assertEqual(data["certification"]["overall_status"], "CERTIFIED")
        self.assertTrue(data["power_thermal"]["power"]["power_system_compliant"])
        self.assertEqual(data["scoring"]["dimension_bonus_pts"], 30.0)

        md = render_verification_report_markdown(data)
        self.assertIn("# YILDIRIM (ARAT) — Otomatik Mühendislik Doğrulama Raporu", md)
        self.assertIn("CERTIFIED (4/4)", md)
        self.assertIn("nominal_stage_1", md)
        self.assertIn("single_fin_jammed_fault", md)
        self.assertIn("Aluminum 6061-T6", md)

    def test_write_report_to_temp_file(self):
        data = collect_verification_data(certifier_dt=0.02)
        md = render_verification_report_markdown(data)
        with tempfile.TemporaryDirectory() as tmpdir:
            out_path = os.path.join(tmpdir, "report.md")
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(md)
            self.assertTrue(os.path.exists(out_path))
            self.assertGreater(os.path.getsize(out_path), 1000)


if __name__ == "__main__":
    unittest.main()
