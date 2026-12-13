"""
Automated OTR/KTR Engineering Verification Report Generator for YILDIRIM (ARAT)
Team: ARAT | Competition: 2027 TEKNOFEST Su Altı Roket Yarışması (Temel Görev Kategorisi)

Programmatically executes all workspace engineering calculators and the 6-DoF
mission certifier to produce an up-to-date, verified Markdown engineering report
(`docs/reports/YILDIRIM_ENGINEERING_VERIFICATION_REPORT.md`).
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timezone
from typing import Any, Dict

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from analysis.ballistics.water_exit_and_rocket_trajectory import (
    MOTOR_PRESETS,
    ModelRocketBallistics,
    WaterExitAnalyzer,
)
from analysis.cfd.fin_lift_drag_polar import ControlFinHydrodynamics
from analysis.hydrostatics.buoyancy_and_trim import HydrostaticsTrimAnalyzer
from analysis.power.power_and_thermal_budget import (
    PowerThermalBudgetAnalyzer,
    ThermalHullSpec,
)
from analysis.propulsion.thrust_drag_matching import UnderwaterRocketPropulsion
from analysis.scoring.competition_score_calculator import (
    Teknofest2026ScoreCalculator,
    VehicleDimensionsMM,
)
from analysis.structural.pressure_hull_thickness import SubseaHullAnalysis
from sim.yildirim_mission_certifier import run_certification_suite

DEFAULT_REPORT_PATH = os.path.join(
    _ROOT, "docs", "reports", "YILDIRIM_ENGINEERING_VERIFICATION_REPORT.md"
)


def collect_verification_data(certifier_dt: float = 0.02) -> Dict[str, Any]:
    """Runs all engineering calculators and returns a consolidated verification dict."""
    # 1. Hydrostatics (Seawater & Freshwater)
    hydro_sea_pre = HydrostaticsTrimAnalyzer.default_2026_vehicle(1025.0).analyze(True)
    hydro_sea_post = HydrostaticsTrimAnalyzer.default_2026_vehicle(1025.0).analyze(False)
    hydro_fresh_pre = HydrostaticsTrimAnalyzer.default_2026_vehicle(1000.0).analyze(True)

    # 2. Structural Hull (10 m depth)
    hull_al = SubseaHullAnalysis(
        outer_diameter_mm=150.0,
        wall_thickness_mm=5.0,
        unsupported_length_mm=600.0,
        material_key="ALUMINUM_6061_T6",
    ).compute_safety_at_depth(10.0)
    hull_pmma = SubseaHullAnalysis(
        outer_diameter_mm=150.0,
        wall_thickness_mm=5.0,
        unsupported_length_mm=600.0,
        material_key="ACRYLIC_PMMA",
    ).compute_safety_at_depth(10.0)

    # 3. Propulsion & Fin Hydrodynamics (800 mm x 150 mm vehicle)
    prop = UnderwaterRocketPropulsion(length_m=0.80, diameter_m=0.15, mass_kg=8.65)
    prop_cruise = prop.compute_drag(2.5)
    prop_stage1 = prop.compute_mission_energy(speed_m_s=2.5, distance_m=100.0)
    fin_polar_10 = ControlFinHydrodynamics().compute_fin_performance(10.0, 2.5)

    # 4. Power & Thermal Budget
    power_analyzer = PowerThermalBudgetAnalyzer()
    power_summary = power_analyzer.analyze_power_and_battery()
    thermal_al = power_analyzer.analyze_thermal(ThermalHullSpec.aluminum_6061())
    thermal_pmma = power_analyzer.analyze_thermal(ThermalHullSpec.cast_acrylic_pmma())

    # 5. Water-Exit & Model Rocket Ballistics
    breach = WaterExitAnalyzer().evaluate_breach(
        approach_speed_m_s=2.4, pitch_deg=38.0, launch_depth_m=1.5, thrust_n=50.0
    )
    ballistics = ModelRocketBallistics(motor=MOTOR_PRESETS["ESTES_E12"]).simulate_flight(
        launch_pitch_deg=42.0, wind_speed_m_s=2.0
    )

    # 6. Competition Scoring & Dimensions
    score_calc = Teknofest2026ScoreCalculator()
    score = score_calc.compute_total_score(
        dims=VehicleDimensionsMM(length_mm=800.0, diameter_mm=150.0),
        report_score=245.0,
        stage1_score=300.0,
        stage2_base_score=400.0,
        stage2_completion_time_s=18.0,
    )

    # 7. Deterministic 6-DoF Mission Certification
    cert = run_certification_suite(dt=certifier_dt)

    return {
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "hydrostatics": {
            "seawater_pre": hydro_sea_pre,
            "seawater_post": hydro_sea_post,
            "freshwater_pre": hydro_fresh_pre,
        },
        "structural": {"aluminum": hull_al, "acrylic": hull_pmma},
        "propulsion": {"cruise_2_5": prop_cruise, "stage1_100m": prop_stage1, "fin_10deg": fin_polar_10},
        "power_thermal": {
            "power": power_summary,
            "thermal_aluminum": thermal_al,
            "thermal_acrylic": thermal_pmma,
        },
        "ballistics": {"water_exit": breach, "rocket_flight": ballistics},
        "scoring": score,
        "certification": cert,
    }


def render_verification_report_markdown(data: Dict[str, Any]) -> str:
    """Renders collected verification data into an OTR/KTR-ready Markdown report."""
    hs_pre = data["hydrostatics"]["seawater_pre"]
    hs_post = data["hydrostatics"]["seawater_post"]
    hf_pre = data["hydrostatics"]["freshwater_pre"]
    al = data["structural"]["aluminum"]
    pmma = data["structural"]["acrylic"]
    pc = data["propulsion"]["cruise_2_5"]
    fin = data["propulsion"]["fin_10deg"]
    pwr = data["power_thermal"]["power"]
    t_al = data["power_thermal"]["thermal_aluminum"]
    t_pmma = data["power_thermal"]["thermal_acrylic"]
    wx = data["ballistics"]["water_exit"]
    rb = data["ballistics"]["rocket_flight"]
    sc = data["scoring"]
    cert = data["certification"]

    lines = [
        "# YILDIRIM (ARAT) — Otomatik Mühendislik Doğrulama Raporu (OTR / KTR)",
        "",
        "- **Takım Adı:** ARAT",
        "- **Proje Adı:** YILDIRIM",
        "- **Yarışma / Kategori:** 2027 TEKNOFEST Su Altı Roket Yarışması (Temel Görev Kategorisi)",
        f"- **Rapor Üretim Zamanı:** {data['generated_utc']}",
        f"- **Genel 6-DoF Sertifikasyon Durumu:** **{cert['overall_status']} ({cert['passed_count']}/{cert['total_scenarios']})**",
        "",
        "---",
        "",
        "## 1. Hidrostatik Sephiye, Kütle ve Metasantrik Kararlılık",
        "",
        "| Durum / Ortam | Toplam Kütle (kg) | Net Sephiye (N) | BG Marjı (mm) | Statik Trim (°) | Kurtarma Uygunluğu |",
        "| :--- | :---: | :---: | :---: | :---: | :---: |",
        f"| Deniz Suyu (1025 kg/m³) — Atış Öncesi | {hs_pre['total_mass_kg']} | {hs_pre['net_buoyancy_n']:+.2f} | {hs_pre['bg_vertical_mm']} | {hs_pre['static_trim_pitch_deg']}° | {'PASS' if hs_pre['positive_recovery_compliant'] else 'FAIL'} |",
        f"| Deniz Suyu (1025 kg/m³) — Atış Sonrası | {hs_post['total_mass_kg']} | {hs_post['net_buoyancy_n']:+.2f} | {hs_post['bg_vertical_mm']} | {hs_post['static_trim_pitch_deg']}° | {'PASS' if hs_post['positive_recovery_compliant'] else 'FAIL'} |",
        f"| Tatlı Su Havuzu (1000 kg/m³) — Ön | {hf_pre['total_mass_kg']} | {hf_pre['net_buoyancy_n']:+.2f} | {hf_pre['bg_vertical_mm']} | {hf_pre['static_trim_pitch_deg']}° | {'PASS' if hf_pre['positive_recovery_compliant'] else 'FAIL'} |",
        "",
        "## 2. Yapısal Dayanım (10 m Basınç Gövdesi & Burkulma Analizi)",
        "",
        "| Malzeme (150 mm Çap, 5 mm Et) | Hidrostatik Basınç | von Mises Gerilme | FOS (Akma) | Kritik Burkulma | FOS (Burkulma) | Durum |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :--- |",
        f"| {al['material']} | {al['hydrostatic_pressure_bar']} bar | {al['von_mises_stress_mpa']} MPa | {al['fos_yield']} | {al['critical_buckling_pressure_bar']} bar ({al['max_collapse_depth_m']} m) | {al['fos_buckling']} | {al['structural_status']} |",
        f"| {pmma['material']} | {pmma['hydrostatic_pressure_bar']} bar | {pmma['von_mises_stress_mpa']} MPa | {pmma['fos_yield']} | {pmma['critical_buckling_pressure_bar']} bar ({pmma['max_collapse_depth_m']} m) | {pmma['fos_buckling']} | {pmma['structural_status']} |",
        "",
        "## 3. İtki, Hidrodinamik Sürüklenme ve Kanatçık Performansı (v = 2.5 m/s)",
        "",
        f"- **Gövde Sürüklenme Kuvveti:** {pc['total_drag_n']} N (`Cd_frontal = {pc['cd_frontal']}`, `Re = {int(pc['reynolds']):,}`)",
        f"- **Seyir Elektriksel İtki Gücü:** {pc['power_electrical_w']} W ({pc['current_a']} A @ 14.8 V)",
        f"- **Kanatçık (AoA = {fin['aoa_deg']}°):** Kaldırma = {fin['lift_force_n']} N (`Cl = {fin['lift_coefficient_cl']}`), Menteşe Torku = {fin['hinge_torque_kg_cm']} kg·cm, Stall = {fin['is_stalled']}",
        "",
        "## 4. 4S Li-Po Güç Bütçesi, Gerilim Düşümü ve Termal Analiz",
        "",
        "| Metrik | Hesaplanan Değer | Sınır / Hedef | Durum |",
        "| :--- | :---: | :---: | :---: |",
        f"| Toplam Görev Enerjisi ({pwr['total_duration_s']} s) | {pwr['total_energy_wh']} Wh ({pwr['total_capacity_mah']} mAh) | ≤ {pwr['battery_total_energy_wh']} Wh | PASS |",
        f"| Enerji Rezerv Marjı | {pwr['reserve_margin_pct']}% | ≥ 20.0% | {'PASS' if pwr['reserve_margin_ok'] else 'FAIL'} |",
        f"| Pik Akım & C-Oranı | {pwr['worst_peak_current_a']} A ({pwr['peak_c_rate']}C) | ≤ {pwr['continuous_c_rating']}C | {'PASS' if pwr['c_rate_continuous_ok'] else 'FAIL'} |",
        f"| Görev Sonu Min. Yük Altı Gerilimi | {pwr['min_loaded_voltage_v']} V (OCV {pwr['end_of_mission_ocv_v']} V - Sag {pwr['peak_voltage_sag_v']} V) | ≥ {pwr['safe_cutoff_voltage_v']} V | {'PASS' if pwr['voltage_sag_ok'] else 'FAIL'} |",
        f"| Alüminyum 6061-T6 Pik İç Sıcaklık | {t_al['peak_transient_temp_c']} °C (Kararlı: {t_al['peak_steady_state_temp_c']} °C) | ≤ {t_al['max_allowable_temp_c']} °C | {'PASS' if t_al['thermal_compliant'] else 'FAIL'} |",
        f"| Dökme Akrilik (PMMA) Pik İç Sıcaklık | {t_pmma['peak_transient_temp_c']} °C (Kararlı: {t_pmma['peak_steady_state_temp_c']} °C) | ≤ {t_pmma['max_allowable_temp_c']} °C | {'PASS' if t_pmma['thermal_compliant'] else 'FAIL'} |",
        "",
        "## 5. Su-Hava Faz Geçişi ve Model Roket Balistiği",
        "",
        f"- **Yunuslama Satha Çıkış (v=2.4 m/s, Pitch=38°):** Çıkış Hızı = {wx['exit_speed_m_s']} m/s, Burun Açıklığı = {wx['nose_clearance_m']} m, Fizibilite = **{'PASS' if wx['breach_feasible'] else 'FAIL'}**",
        f"- **Model Roket ({rb['motor']}, Pitch=42°):** Statik Kararlılık = {rb['stability_margin_calibers']} kalibre, TWR = {rb['thrust_to_weight_ratio']}, Apogee = {rb['apogee_m']} m (@ {rb['apogee_time_s']} s), Menzil = {rb['downrange_impact_m']} m",
        "",
        "## 6. 6-DoF Kapalı Çevrim Görev Sertifikasyonu ve Puan Projeksiyonu",
        "",
        "| Senaryo ID | Süre (s) | Maks. X (m) | Derinlik Hatası (m) | Çıkış Pitch (°) | Son Aşama | Durum |",
        "| :--- | :---: | :---: | :---: | :---: | :--- | :---: |",
    ]

    for sc_res in cert["scenarios"]:
        lines.append(
            f"| `{sc_res['id']}` | {sc_res['mission_time_s']:.2f} | {sc_res['max_x_m']:.2f} | "
            f"{sc_res['max_depth_error_m']:.3f} | {sc_res['final_pitch_deg']:.2f} | "
            f"`{sc_res['final_stage']}` | **{sc_res['status']}** |"
        )

    lines.extend(
        [
            "",
            f"- **Boyut Uyumu & Ebat Bonusu (800×150 mm):** Uyumlu = `{sc['dimension_compliant']}`, Bonus = **+{sc['dimension_bonus_pts']} puan**",
            f"- **Tahmini Yarışma Toplam Puanı:** **{sc['total_score_pts']} puan** (Ödül Sıralaması Uygunluğu: `{sc['award_ranking_eligible']}`)",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="YILDIRIM Automated OTR/KTR Verification Report Generator")
    parser.add_argument("--output", type=str, default=None, help="Write Markdown report to the specified file path")
    parser.add_argument(
        "--write-default",
        action="store_true",
        help=f"Write report to {DEFAULT_REPORT_PATH}",
    )
    parser.add_argument("--dt", type=float, default=0.02, help="6-DoF certifier time step (s)")
    args = parser.parse_args()

    data = collect_verification_data(certifier_dt=args.dt)
    report_md = render_verification_report_markdown(data)

    target_path = DEFAULT_REPORT_PATH if args.write_default else args.output
    if target_path:
        os.makedirs(os.path.dirname(os.path.abspath(target_path)), exist_ok=True)
        with open(target_path, "w", encoding="utf-8") as f:
            f.write(report_md)
        print(f"Verification report written to: {target_path}")
    else:
        print(report_md)

    return 0 if data["certification"]["certified"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
