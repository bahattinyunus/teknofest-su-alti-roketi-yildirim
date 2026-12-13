import unittest
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from analysis.power.power_and_thermal_budget import (
    BatteryPackSpec,
    MissionPhaseSpec,
    PowerThermalBudgetAnalyzer,
    SubsystemLoad,
    ThermalHullSpec,
)


class TestPowerAndThermalBudget(unittest.TestCase):
    def test_energy_and_duration_accounting(self):
        analyzer = PowerThermalBudgetAnalyzer()
        power = analyzer.analyze_power_and_battery()

        # 60s standby + 10s pinger + 180s Stage 1 + 60s Stage 2 = 310s
        self.assertEqual(len(power["phases"]), 4)
        self.assertAlmostEqual(power["total_duration_s"], 310.0, places=1)

        phase_energy_sum = sum(p["energy_wh"] for p in power["phases"])
        self.assertAlmostEqual(power["total_energy_wh"], phase_energy_sum, places=2)

        phase_mah_sum = sum(p["capacity_mah"] for p in power["phases"])
        self.assertAlmostEqual(power["total_capacity_mah"], phase_mah_sum, places=0)

        # Energy used % + reserve margin % == 100%
        self.assertAlmostEqual(power["energy_used_pct"] + power["reserve_margin_pct"], 100.0, places=1)
        self.assertTrue(power["power_system_compliant"])

    def test_voltage_sag_under_peak_load_and_failure_detection(self):
        # Nominal 4S 5000mAh pack should pass voltage sag check during Stage 2 peak (motor + servos + igniter)
        analyzer = PowerThermalBudgetAnalyzer()
        power = analyzer.analyze_power_and_battery()

        self.assertIn("Stage 2", power["worst_peak_phase"])
        self.assertGreater(power["peak_voltage_sag_v"], 0.0)
        self.assertTrue(power["voltage_sag_ok"])
        self.assertGreater(power["min_loaded_voltage_v"], power["safe_cutoff_voltage_v"])
        self.assertAlmostEqual(
            power["end_of_mission_ocv_v"] - power["peak_voltage_sag_v"],
            power["min_loaded_voltage_v"],
            places=2,
        )

        # Degraded high-ESR battery must trip voltage_sag_ok = False
        degraded_pack = BatteryPackSpec(cell_esr_mohm=30.0, harness_resistance_mohm=50.0)
        degraded_power = PowerThermalBudgetAnalyzer(battery=degraded_pack).analyze_power_and_battery()
        self.assertFalse(degraded_power["voltage_sag_ok"])
        self.assertFalse(degraded_power["power_system_compliant"])

    def test_reserve_margin_and_c_rate_checks(self):
        # Default 5000mAh 30C pack has ample reserve (>50%) and C-rate headroom
        default_power = PowerThermalBudgetAnalyzer().analyze_power_and_battery()
        self.assertTrue(default_power["reserve_margin_ok"])
        self.assertTrue(default_power["c_rate_continuous_ok"])
        self.assertGreater(default_power["reserve_margin_pct"], 50.0)

        # Undersized 1000mAh battery should fail reserve margin check (<20% left)
        tiny_pack = BatteryPackSpec(capacity_mah=1000.0, continuous_c_rating=50.0)
        tiny_power = PowerThermalBudgetAnalyzer(battery=tiny_pack).analyze_power_and_battery()
        self.assertFalse(tiny_power["reserve_margin_ok"])
        self.assertFalse(tiny_power["power_system_compliant"])

        # Low C-rate 5C pack should fail continuous C-rate check under Stage 2 peak
        low_c_pack = BatteryPackSpec(capacity_mah=5000.0, continuous_c_rating=5.0, burst_c_rating=10.0)
        low_c_power = PowerThermalBudgetAnalyzer(battery=low_c_pack).analyze_power_and_battery()
        self.assertFalse(low_c_power["c_rate_continuous_ok"])
        self.assertFalse(low_c_power["power_system_compliant"])

    def test_thermal_rise_bounds_aluminum_vs_acrylic(self):
        analyzer = PowerThermalBudgetAnalyzer()
        al = analyzer.analyze_thermal(ThermalHullSpec.aluminum_6061(ambient_water_temp_c=25.0))
        pmma = analyzer.analyze_thermal(ThermalHullSpec.cast_acrylic_pmma(ambient_water_temp_c=25.0))

        # Both hull materials must stay well below 65 C electronics thermal limit
        self.assertTrue(al["thermal_compliant"])
        self.assertTrue(pmma["thermal_compliant"])
        self.assertGreater(al["thermal_margin_c"], 20.0)
        self.assertGreater(pmma["thermal_margin_c"], 20.0)

        # Transient peak must be strictly above ambient water temp and below steady-state peak
        self.assertGreater(al["peak_transient_temp_c"], al["ambient_water_temp_c"])
        self.assertLessEqual(al["peak_transient_temp_c"], al["peak_steady_state_temp_c"])

        # Aluminum conducts heat better than PMMA -> lower R_th and lower steady-state temperature
        self.assertLess(al["r_th_cruise_k_w"], pmma["r_th_cruise_k_w"])
        self.assertLess(al["peak_steady_state_temp_c"], pmma["peak_steady_state_temp_c"])

    def test_thermal_overheat_detection(self):
        # Extreme sustained internal heat load in sealed tube must trip thermal_compliant = False
        hot_phase = MissionPhaseSpec(
            name="Sustained Overheat Fault",
            duration_s=1800.0,
            loads=[SubsystemLoad("Faulted ESC Short", 14.8, avg_current_a=8.0, peak_current_a=10.0,
                                 regulator_efficiency=1.0, internal_heat_fraction=1.0)],
            is_moving=False,
        )
        analyzer = PowerThermalBudgetAnalyzer(
            hull=ThermalHullSpec.cast_acrylic_pmma(ambient_water_temp_c=25.0),
            phases=[hot_phase],
        )
        res = analyzer.run_full_analysis()
        self.assertFalse(res["thermal"]["thermal_compliant"])
        self.assertFalse(res["overall_compliant"])


if __name__ == "__main__":
    unittest.main()
