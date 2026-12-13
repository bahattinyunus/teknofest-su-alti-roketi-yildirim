"""
Electrical Power Budget, 4S Li-Po Voltage Sag, and Sealed-Tube Thermal Analysis
for the ARAT Team's YILDIRIM Autonomous Underwater Rocket
(2027 TEKNOFEST Su Alti Roket Yarismasi - Temel Gorev Kategorisi).

Computes:
- Phase-by-phase electrical power and energy budget across mandatory TEKNOFEST phases:
  1. 60s mandatory pre-movement arming standby (STM32F407VG, ESP32-S3, BNO055, MS5837, Maestro, idle ESC)
  2. 10s pre-movement acoustic pinger/buzzer warning
  3. Stage 1: 3-minute autonomous cruise + 180-deg turn maneuver (active X-Rudder servos + main BLDC motor)
  4. Stage 2: 1-minute cruise + yunuslama pitch-up + mechanical hatch servo + igniter MOSFET pulse
- 4S Li-Po battery capacity accounting, reserve energy margin %, peak C-rate check,
  and internal-resistance voltage sag under worst-case simultaneous peak load.
- Lumped-capacitance transient and steady-state internal thermal rise inside the
  sealed pressure tube (convective & conductive heat transfer to surrounding water)
  for 6061-T6 Aluminum and Cast Acrylic (PMMA) hulls.
"""

import math
from dataclasses import dataclass, field
from typing import Dict, Any, List, Tuple


@dataclass
class SubsystemLoad:
    """Represents a single electrical subsystem load during a mission phase."""
    name: str
    rail_voltage_v: float
    avg_current_a: float
    peak_current_a: float
    regulator_efficiency: float = 1.0
    internal_heat_fraction: float = 1.0  # Fraction of battery power dissipated as heat inside sealed tube

    @property
    def avg_battery_power_w(self) -> float:
        return (self.rail_voltage_v * self.avg_current_a) / self.regulator_efficiency

    @property
    def peak_battery_power_w(self) -> float:
        return (self.rail_voltage_v * self.peak_current_a) / self.regulator_efficiency

    @property
    def internal_heat_w(self) -> float:
        return self.avg_battery_power_w * self.internal_heat_fraction


@dataclass
class MissionPhaseSpec:
    """Electrical load profile for a single TEKNOFEST mission phase."""
    name: str
    duration_s: float
    loads: List[SubsystemLoad]
    is_moving: bool = False  # Affects external water convective heat transfer coefficient
    description: str = ""

    @property
    def avg_power_w(self) -> float:
        return sum(load.avg_battery_power_w for load in self.loads)

    @property
    def peak_power_w(self) -> float:
        return sum(load.peak_battery_power_w for load in self.loads)

    @property
    def internal_heat_w(self) -> float:
        return sum(load.internal_heat_w for load in self.loads)


@dataclass
class BatteryPackSpec:
    """4S Li-Po battery electrical and internal resistance parameters."""
    cells: int = 4
    nominal_cell_v: float = 3.7
    full_cell_v: float = 4.2
    depleted_ocv_cell_v: float = 3.55  # Resting OCV near end of safe discharge (~20% SOC)
    safe_cutoff_cell_v: float = 3.30   # Minimum allowable loaded voltage per cell
    capacity_mah: float = 5000.0
    continuous_c_rating: float = 30.0
    burst_c_rating: float = 60.0
    cell_esr_mohm: float = 8.0         # Internal resistance per cell (mOhm)
    harness_resistance_mohm: float = 15.0  # XT60, main kill-switch, and power distribution bus
    min_reserve_margin_pct: float = 20.0

    @property
    def nominal_voltage_v(self) -> float:
        return self.cells * self.nominal_cell_v

    @property
    def full_voltage_v(self) -> float:
        return self.cells * self.full_cell_v

    @property
    def safe_cutoff_voltage_v(self) -> float:
        return self.cells * self.safe_cutoff_cell_v

    @property
    def capacity_ah(self) -> float:
        return self.capacity_mah / 1000.0

    @property
    def total_energy_wh(self) -> float:
        return self.capacity_ah * self.nominal_voltage_v

    @property
    def total_esr_ohm(self) -> float:
        return (self.cells * self.cell_esr_mohm + self.harness_resistance_mohm) / 1000.0

    @property
    def max_continuous_current_a(self) -> float:
        return self.capacity_ah * self.continuous_c_rating

    @property
    def max_burst_current_a(self) -> float:
        return self.capacity_ah * self.burst_c_rating

    def estimate_ocv_at_soc(self, soc_fraction: float) -> float:
        """Linearized Li-Po OCV estimate between 100% SOC (4.2V/cell) and 20% SOC (3.55V/cell)."""
        clamped_soc = max(0.0, min(1.0, soc_fraction))
        if clamped_soc >= 0.20:
            frac = (clamped_soc - 0.20) / 0.80
            cell_v = self.depleted_ocv_cell_v + frac * (self.full_cell_v - self.depleted_ocv_cell_v)
        else:
            frac = clamped_soc / 0.20
            cell_v = 3.20 + frac * (self.depleted_ocv_cell_v - 3.20)
        return self.cells * cell_v


@dataclass
class ThermalHullSpec:
    """Sealed pressure tube geometry and heat transfer properties."""
    material_name: str = "6061-T6 Aluminum"
    outer_diameter_m: float = 0.150
    wall_thickness_m: float = 0.005
    electronics_bay_length_m: float = 0.450
    wall_thermal_conductivity_w_mk: float = 167.0  # 6061-T6 Al (~167), Cast Acrylic PMMA (~0.19)
    h_internal_air_w_m2k: float = 8.0              # Natural convection inside sealed dry tube
    h_water_still_w_m2k: float = 350.0             # Natural convection in still water (standby)
    h_water_cruise_w_m2k: float = 1800.0           # Forced convection in water at ~2.0-2.5 m/s
    internal_thermal_mass_j_k: float = 1150.0      # Effective C_th of battery, PCBs, frame, and air
    ambient_water_temp_c: float = 25.0             # Worst-case summer pool/sea temperature
    max_allowable_temp_c: float = 65.0             # Safe internal ambient limit for Li-Po & avionics

    @classmethod
    def aluminum_6061(cls, ambient_water_temp_c: float = 25.0) -> "ThermalHullSpec":
        return cls(
            material_name="6061-T6 Aluminum",
            wall_thermal_conductivity_w_mk=167.0,
            ambient_water_temp_c=ambient_water_temp_c,
        )

    @classmethod
    def cast_acrylic_pmma(cls, ambient_water_temp_c: float = 25.0) -> "ThermalHullSpec":
        return cls(
            material_name="Cast Acrylic (PMMA)",
            wall_thermal_conductivity_w_mk=0.19,
            ambient_water_temp_c=ambient_water_temp_c,
        )

    def thermal_resistance_k_w(self, is_moving: bool) -> float:
        """Total cylindrical radial thermal resistance R_th (K/W) from internal air to water."""
        r_out = self.outer_diameter_m / 2.0
        r_in = r_out - self.wall_thickness_m
        if r_in <= 0.0:
            raise ValueError("Wall thickness must be smaller than hull outer radius.")

        area_in = 2.0 * math.pi * r_in * self.electronics_bay_length_m
        area_out = 2.0 * math.pi * r_out * self.electronics_bay_length_m

        h_out = self.h_water_cruise_w_m2k if is_moving else self.h_water_still_w_m2k

        r_conv_in = 1.0 / (self.h_internal_air_w_m2k * area_in)
        r_cond_wall = math.log(r_out / r_in) / (
            2.0 * math.pi * self.wall_thermal_conductivity_w_mk * self.electronics_bay_length_m
        )
        r_conv_out = 1.0 / (h_out * area_out)
        return r_conv_in + r_cond_wall + r_conv_out


class PowerThermalBudgetAnalyzer:
    """Comprehensive electrical power, battery sag, and sealed-tube thermal analyzer for YILDIRIM."""

    def __init__(
        self,
        battery: BatteryPackSpec = None,
        hull: ThermalHullSpec = None,
        phases: List[MissionPhaseSpec] = None,
    ):
        self.battery = battery or BatteryPackSpec()
        self.hull = hull or ThermalHullSpec.aluminum_6061()
        self.phases = phases if phases is not None else self.default_yildirim_mission_phases()

    @staticmethod
    def _standby_avionics_loads() -> List[SubsystemLoad]:
        """Core always-on avionics loads during all mission phases."""
        return [
            SubsystemLoad("STM32F407VG Flight Controller", 3.3, avg_current_a=0.12, peak_current_a=0.18,
                          regulator_efficiency=0.85, internal_heat_fraction=1.0),
            SubsystemLoad("ESP32-S3 Telemetry / Wi-Fi", 3.3, avg_current_a=0.18, peak_current_a=0.35,
                          regulator_efficiency=0.85, internal_heat_fraction=1.0),
            SubsystemLoad("BNO055 IMU + MS5837 Depth Sensor", 3.3, avg_current_a=0.03, peak_current_a=0.05,
                          regulator_efficiency=0.85, internal_heat_fraction=1.0),
            SubsystemLoad("Pololu Maestro Servo Controller", 5.0, avg_current_a=0.06, peak_current_a=0.10,
                          regulator_efficiency=0.88, internal_heat_fraction=1.0),
            SubsystemLoad("Main BLDC ESC Logic (Idle)", 14.8, avg_current_a=0.08, peak_current_a=0.12,
                          regulator_efficiency=1.0, internal_heat_fraction=1.0),
        ]

    @classmethod
    def default_yildirim_mission_phases(cls) -> List[MissionPhaseSpec]:
        """Reference TEKNOFEST 2027 Temel Gorev mission electrical profile for YILDIRIM."""
        # Phase 1: 60s mandatory pre-movement arming standby
        phase1_loads = cls._standby_avionics_loads()

        # Phase 2: 10s pre-movement acoustic pinger / buzzer warning
        phase2_loads = cls._standby_avionics_loads() + [
            SubsystemLoad("Acoustic Pinger / Warning Buzzer", 12.0, avg_current_a=0.45, peak_current_a=0.60,
                          regulator_efficiency=0.90, internal_heat_fraction=0.60),
        ]

        # Phase 3: Stage 1 (3-minute = 180s autonomous cruise + 180-deg turn maneuver)
        # Main BLDC motor at ~2.5 m/s cruise draws ~12A avg, ~22A peak acceleration/turn.
        # Only ESC switching & wiring losses (~12%) heat the sealed electronics bay; motor is aft wet-cooled.
        phase3_loads = cls._standby_avionics_loads() + [
            SubsystemLoad("Main BLDC Propulsion (Cruise + Turn)", 14.8, avg_current_a=12.0, peak_current_a=22.0,
                          regulator_efficiency=1.0, internal_heat_fraction=0.12),
            SubsystemLoad("4x X-Rudder Digital Servos", 6.0, avg_current_a=1.60, peak_current_a=4.80,
                          regulator_efficiency=0.88, internal_heat_fraction=0.45),
        ]

        # Phase 4: Stage 2 (1-minute = 60s cruise + yunuslama pitch-up + mechanical hatch + igniter pulse)
        # Includes high-thrust yunuslama approach, hatch release servo, and 2s igniter MOSFET pulse (8A peak,
        # amortized as ~0.27A avg over 60s, full 8A counted in simultaneous peak load).
        phase4_loads = cls._standby_avionics_loads() + [
            SubsystemLoad("Main BLDC Propulsion (Cruise + Yunuslama)", 14.8, avg_current_a=15.0, peak_current_a=28.0,
                          regulator_efficiency=1.0, internal_heat_fraction=0.12),
            SubsystemLoad("4x X-Rudder Digital Servos (Pitch-Up)", 6.0, avg_current_a=2.20, peak_current_a=5.60,
                          regulator_efficiency=0.88, internal_heat_fraction=0.45),
            SubsystemLoad("Mechanical Hatch Release Servo", 6.0, avg_current_a=0.25, peak_current_a=2.20,
                          regulator_efficiency=0.88, internal_heat_fraction=0.50),
            SubsystemLoad("Igniter MOSFET Pulse (2s @ 8A)", 14.8, avg_current_a=0.27, peak_current_a=8.00,
                          regulator_efficiency=1.0, internal_heat_fraction=0.10),
        ]

        return [
            MissionPhaseSpec(
                name="Pre-Movement Arming Standby",
                duration_s=60.0,
                loads=phase1_loads,
                is_moving=False,
                description="60s mandatory static arming & sensor calibration",
            ),
            MissionPhaseSpec(
                name="Pre-Movement Acoustic Warning",
                duration_s=10.0,
                loads=phase2_loads,
                is_moving=False,
                description="10s acoustic pinger/buzzer safety alert prior to launch",
            ),
            MissionPhaseSpec(
                name="Stage 1: Autonomous Cruise & 180-deg Turn",
                duration_s=180.0,
                loads=phase3_loads,
                is_moving=True,
                description="3-min submerged autonomous navigation, 180-deg turn, return",
            ),
            MissionPhaseSpec(
                name="Stage 2: Cruise, Yunuslama & Rocket Ignition",
                duration_s=60.0,
                loads=phase4_loads,
                is_moving=True,
                description="1-min sprint, >=30-deg pitch-up, hatch open & igniter pulse",
            ),
        ]

    def analyze_power_and_battery(self) -> Dict[str, Any]:
        """Compute phase-by-phase power/energy budget, C-rate, voltage sag, and reserve margin."""
        v_nom = self.battery.nominal_voltage_v
        phase_reports: List[Dict[str, Any]] = []

        total_duration_s = 0.0
        total_energy_wh = 0.0
        total_capacity_mah = 0.0
        worst_peak_power_w = 0.0
        worst_peak_current_a = 0.0
        worst_peak_phase = ""

        for phase in self.phases:
            avg_p = phase.avg_power_w
            peak_p = phase.peak_power_w
            avg_i = avg_p / v_nom
            peak_i = peak_p / v_nom
            energy_wh = avg_p * (phase.duration_s / 3600.0)
            cap_mah = avg_i * (phase.duration_s / 3600.0) * 1000.0

            total_duration_s += phase.duration_s
            total_energy_wh += energy_wh
            total_capacity_mah += cap_mah

            if peak_i > worst_peak_current_a:
                worst_peak_current_a = peak_i
                worst_peak_power_w = peak_p
                worst_peak_phase = phase.name

            phase_reports.append({
                "phase": phase.name,
                "duration_s": round(phase.duration_s, 1),
                "avg_power_w": round(avg_p, 2),
                "peak_power_w": round(peak_p, 2),
                "avg_current_a": round(avg_i, 2),
                "peak_current_a": round(peak_i, 2),
                "energy_wh": round(energy_wh, 3),
                "capacity_mah": round(cap_mah, 1),
                "internal_heat_w": round(phase.internal_heat_w, 2),
            })

        usable_energy_wh = self.battery.total_energy_wh
        energy_used_pct = (total_energy_wh / usable_energy_wh) * 100.0 if usable_energy_wh > 0 else 100.0
        reserve_margin_pct = max(0.0, 100.0 - energy_used_pct)
        end_soc_fraction = max(0.0, 1.0 - (total_capacity_mah / self.battery.capacity_mah))

        # C-rate checks
        peak_c_rate = worst_peak_current_a / self.battery.capacity_ah
        c_rate_continuous_ok = peak_c_rate <= self.battery.continuous_c_rating
        c_rate_burst_ok = peak_c_rate <= self.battery.burst_c_rating

        # Voltage sag under worst-case peak load at end-of-mission SOC (conservative)
        ocv_end_v = self.battery.estimate_ocv_at_soc(end_soc_fraction)
        voltage_sag_v = worst_peak_current_a * self.battery.total_esr_ohm
        min_loaded_voltage_v = ocv_end_v - voltage_sag_v
        voltage_sag_ok = min_loaded_voltage_v >= self.battery.safe_cutoff_voltage_v

        reserve_margin_ok = reserve_margin_pct >= self.battery.min_reserve_margin_pct

        return {
            "phases": phase_reports,
            "total_duration_s": round(total_duration_s, 1),
            "total_energy_wh": round(total_energy_wh, 3),
            "total_capacity_mah": round(total_capacity_mah, 1),
            "battery_capacity_mah": self.battery.capacity_mah,
            "battery_total_energy_wh": round(usable_energy_wh, 2),
            "energy_used_pct": round(energy_used_pct, 2),
            "reserve_margin_pct": round(reserve_margin_pct, 2),
            "end_of_mission_soc_pct": round(end_soc_fraction * 100.0, 2),
            "worst_peak_phase": worst_peak_phase,
            "worst_peak_power_w": round(worst_peak_power_w, 2),
            "worst_peak_current_a": round(worst_peak_current_a, 2),
            "peak_c_rate": round(peak_c_rate, 2),
            "continuous_c_rating": self.battery.continuous_c_rating,
            "burst_c_rating": self.battery.burst_c_rating,
            "pack_esr_ohm": round(self.battery.total_esr_ohm, 4),
            "end_of_mission_ocv_v": round(ocv_end_v, 2),
            "peak_voltage_sag_v": round(voltage_sag_v, 2),
            "min_loaded_voltage_v": round(min_loaded_voltage_v, 2),
            "safe_cutoff_voltage_v": round(self.battery.safe_cutoff_voltage_v, 2),
            "voltage_margin_v": round(min_loaded_voltage_v - self.battery.safe_cutoff_voltage_v, 2),
            "c_rate_continuous_ok": c_rate_continuous_ok,
            "c_rate_burst_ok": c_rate_burst_ok,
            "voltage_sag_ok": voltage_sag_ok,
            "reserve_margin_ok": reserve_margin_ok,
            "power_system_compliant": c_rate_continuous_ok and voltage_sag_ok and reserve_margin_ok,
        }

    def analyze_thermal(self, hull: ThermalHullSpec = None) -> Dict[str, Any]:
        """Compute transient and steady-state internal air temperature rise inside the sealed hull."""
        h = hull or self.hull
        t_current = h.ambient_water_temp_c
        max_transient_temp_c = t_current
        max_steady_state_temp_c = t_current
        phase_thermal: List[Dict[str, Any]] = []

        for phase in self.phases:
            r_th = h.thermal_resistance_k_w(is_moving=phase.is_moving)
            tau_s = r_th * h.internal_thermal_mass_j_k
            q_in = phase.internal_heat_w
            t_ss = h.ambient_water_temp_c + q_in * r_th

            # Exact first-order lumped-capacitance step response
            t_end = t_ss + (t_current - t_ss) * math.exp(-phase.duration_s / tau_s)
            phase_peak_t = max(t_current, t_end)

            max_transient_temp_c = max(max_transient_temp_c, phase_peak_t)
            max_steady_state_temp_c = max(max_steady_state_temp_c, t_ss)

            phase_thermal.append({
                "phase": phase.name,
                "duration_s": round(phase.duration_s, 1),
                "internal_heat_w": round(q_in, 2),
                "r_th_k_w": round(r_th, 3),
                "tau_s": round(tau_s, 1),
                "steady_state_temp_c": round(t_ss, 2),
                "end_temp_c": round(t_end, 2),
                "temp_rise_c": round(t_end - h.ambient_water_temp_c, 2),
            })
            t_current = t_end

        transient_rise_c = max_transient_temp_c - h.ambient_water_temp_c
        steady_rise_c = max_steady_state_temp_c - h.ambient_water_temp_c
        thermal_margin_c = h.max_allowable_temp_c - max_transient_temp_c
        thermal_compliant = (max_transient_temp_c <= h.max_allowable_temp_c)

        return {
            "hull_material": h.material_name,
            "ambient_water_temp_c": h.ambient_water_temp_c,
            "max_allowable_temp_c": h.max_allowable_temp_c,
            "r_th_standby_k_w": round(h.thermal_resistance_k_w(is_moving=False), 3),
            "r_th_cruise_k_w": round(h.thermal_resistance_k_w(is_moving=True), 3),
            "peak_transient_temp_c": round(max_transient_temp_c, 2),
            "peak_transient_rise_c": round(transient_rise_c, 2),
            "peak_steady_state_temp_c": round(max_steady_state_temp_c, 2),
            "peak_steady_state_rise_c": round(steady_rise_c, 2),
            "thermal_margin_c": round(thermal_margin_c, 2),
            "thermal_compliant": thermal_compliant,
            "phases": phase_thermal,
        }

    def run_full_analysis(self) -> Dict[str, Any]:
        """Run combined power, battery, and thermal compliance analysis."""
        power = self.analyze_power_and_battery()
        thermal = self.analyze_thermal()
        return {
            "power": power,
            "thermal": thermal,
            "overall_compliant": power["power_system_compliant"] and thermal["thermal_compliant"],
        }


def print_engineering_report() -> None:
    analyzer = PowerThermalBudgetAnalyzer()
    power = analyzer.analyze_power_and_battery()
    al_thermal = analyzer.analyze_thermal(ThermalHullSpec.aluminum_6061())
    pmma_thermal = analyzer.analyze_thermal(ThermalHullSpec.cast_acrylic_pmma())

    print("=" * 96)
    print("YILDIRIM AUTONOMOUS UNDERWATER ROCKET - ELECTRICAL POWER & THERMAL BUDGET (TEKNOFEST 2027)")
    print("=" * 96)

    print("\n[1] MISSION PHASE POWER & ENERGY BUDGET")
    header = (
        f"{'Phase':<44} | {'Dur(s)':>6} | {'Avg(W)':>7} | {'Pk(W)':>7} | "
        f"{'Avg(A)':>6} | {'Pk(A)':>6} | {'E(Wh)':>6} | {'mAh':>6} | {'Q_in(W)':>7}"
    )
    print(header)
    print("-" * len(header))
    for p in power["phases"]:
        print(
            f"{p['phase']:<44} | {p['duration_s']:>6.1f} | {p['avg_power_w']:>7.2f} | {p['peak_power_w']:>7.2f} | "
            f"{p['avg_current_a']:>6.2f} | {p['peak_current_a']:>6.2f} | {p['energy_wh']:>6.2f} | "
            f"{p['capacity_mah']:>6.1f} | {p['internal_heat_w']:>7.2f}"
        )
    print("-" * len(header))
    print(
        f"{'TOTAL MISSION':<44} | {power['total_duration_s']:>6.1f} | {'-':>7} | "
        f"{power['worst_peak_power_w']:>7.2f} | {'-':>6} | {power['worst_peak_current_a']:>6.2f} | "
        f"{power['total_energy_wh']:>6.2f} | {power['total_capacity_mah']:>6.1f} | {'-':>7}"
    )

    print("\n[2] 4S Li-Po BATTERY CAPACITY, C-RATE & VOLTAGE SAG CHECK")
    print(f"  Pack Spec            : 4S {power['battery_capacity_mah']:.0f} mAh ({power['battery_total_energy_wh']:.2f} Wh nominal, ESR={power['pack_esr_ohm']*1000:.1f} mOhm)")
    print(f"  Energy Consumed      : {power['total_energy_wh']:.2f} Wh / {power['total_capacity_mah']:.1f} mAh ({power['energy_used_pct']:.1f}% used)")
    print(f"  Reserve Energy Margin: {power['reserve_margin_pct']:.1f}% (Min Required: >=20.0%) -> {'PASS' if power['reserve_margin_ok'] else 'FAIL'}")
    print(f"  Worst-Case Peak Load : {power['worst_peak_current_a']:.2f} A ({power['worst_peak_power_w']:.1f} W) during '{power['worst_peak_phase']}'")
    print(f"  Peak C-Rate          : {power['peak_c_rate']:.2f}C (Continuous Limit: {power['continuous_c_rating']:.0f}C, Burst: {power['burst_c_rating']:.0f}C) -> {'PASS' if power['c_rate_continuous_ok'] else 'FAIL'}")
    print(f"  Voltage Sag @ End-SOC: OCV={power['end_of_mission_ocv_v']:.2f} V - Sag={power['peak_voltage_sag_v']:.2f} V = {power['min_loaded_voltage_v']:.2f} V")
    print(f"  Safe Cutoff Limit    : {power['safe_cutoff_voltage_v']:.2f} V (Margin: +{power['voltage_margin_v']:.2f} V) -> {'PASS' if power['voltage_sag_ok'] else 'FAIL'}")

    print("\n[3] SEALED-TUBE INTERNAL THERMAL RISE (T_water = 25.0 C, Limit = 65.0 C)")
    t_header = (
        f"{'Hull Material':<22} | {'R_th(stby)':>10} | {'R_th(crz)':>9} | "
        f"{'Peak Trans(C)':>13} | {'Rise(C)':>7} | {'Steady(C)':>9} | {'Margin(C)':>9} | {'Status':>6}"
    )
    print(t_header)
    print("-" * len(t_header))
    for th in (al_thermal, pmma_thermal):
        status = "PASS" if th["thermal_compliant"] else "FAIL"
        print(
            f"{th['hull_material']:<22} | {th['r_th_standby_k_w']:>10.3f} | {th['r_th_cruise_k_w']:>9.3f} | "
            f"{th['peak_transient_temp_c']:>13.2f} | {th['peak_transient_rise_c']:>7.2f} | "
            f"{th['peak_steady_state_temp_c']:>9.2f} | {th['thermal_margin_c']:>9.2f} | {status:>6}"
        )
    print("=" * 96)


if __name__ == "__main__":
    print_engineering_report()
