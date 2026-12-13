/**
 * @file test_firmware_host.cpp
 * @brief Native C++17 Host-Side Unit Tests for STM32F407 Firmware Modules
 * Compiles and executes the REAL production headers & C sources:
 * - firmware/include/navigation/pid.hpp
 * - firmware/include/navigation/control_allocation.hpp
 * - firmware/include/navigation/eskf.hpp
 * - firmware/include/mission/safe_to_arm.hpp (YILDIRIM C++17 SafetyInterlock)
 * - firmware/src/mission/mission_manager.c (2026 V1.6 Safe-to-Arm Interlock)
 */

#include <cassert>
#include <cmath>
#include <iostream>
#include <limits>

#include "navigation/pid.hpp"
#include "navigation/control_allocation.hpp"
#include "navigation/eskf.hpp"
#include "navigation/gain_scheduler.hpp"
#include "mission/safe_to_arm.hpp"
#include "mission/mission_manager.h"

static bool approx(float a, float b, float tol = 1e-2f) {
    return std::fabs(a - b) <= tol;
}

static void test_pid_controller() {
    Navigation::PID pid(2.0f, 0.5f, 0.1f, -10.0f, 10.0f, true);
    pid.setSetpoint(5.0f);
    float out1 = pid.update(0.0f, 0.02f);
    assert(out1 > 9.9f && out1 <= 10.0f); // clamped at maxOutput

    pid.reset();
    pid.setSetpoint(1.0f);
    float out2 = pid.update(1.0f, 0.02f);
    assert(approx(out2, 0.0f));
    std::cout << "[PASS] C++ Navigation::PID\n";
}

static void test_control_allocator_and_fault_tolerance() {
    Navigation::ControlAllocator alloc(Navigation::FinConfiguration::X_RUDDER, 25.0f, 1000.0f);

    // Pure pitch-up
    auto angles = alloc.allocate(1.0f, 0.0f, 0.0f, 0.1f);
    assert(angles.fin1_deg > 10.0f);
    assert(angles.fin2_deg > 10.0f);
    assert(angles.fin3_deg < -10.0f);
    assert(angles.fin4_deg < -10.0f);

    // PWM bounds check
    auto pwms = alloc.toPwm(angles);
    assert(pwms.pwm1_us > 1500 && pwms.pwm1_us <= 2000);
    assert(pwms.pwm3_us >= 1000 && pwms.pwm3_us < 1500);

    // Disable fin 0 and verify isolation + 4/3 fault gain compensation
    alloc.setFinHealth(0, false);
    auto faultAngles = alloc.allocate(0.5f, 0.0f, 0.0f, 0.1f);
    assert(approx(faultAngles.fin1_deg, 0.0f));
    assert(faultAngles.fin2_deg > 10.0f);
    std::cout << "[PASS] C++ Navigation::ControlAllocator (X-Rudder + Fault Tolerance)\n";
}

static void test_eskf_zero_allocation() {
    Navigation::UnderwaterESKF eskf;
    for (int i = 0; i < 60; ++i) {
        eskf.predict(0.0f, 0.0f, 0.02f);
        eskf.update(1.50f, 12.0f);
    }
    assert(approx(eskf.getEstimatedDepth(), 1.50f, 0.15f));
    assert(approx(eskf.getEstimatedPitch(), 12.0f, 1.0f));
    std::cout << "[PASS] C++ Navigation::UnderwaterESKF\n";
}

static void test_mission_manager_safe_to_arm_2026_v16() {
    Mission_Init();
    MissionTelemetry_t t{};

    // Case 1: Submerged -> MUST NOT arm
    t.depth_m = 1.20f;
    t.pitch_deg = 38.0f;
    t.roll_deg = 0.0f;
    t.hatch_open = true;
    t.estop_triggered = false;
    t.uptime_ms = 75000U;
    Mission_UpdateTelemetry(&t);
    assert(!Mission_IsSafeToArm());

    // Case 2: Surfaced, pitch >= 30, roll OK, hatch open, >=60s -> MUST arm
    t.depth_m = 0.02f;
    Mission_UpdateTelemetry(&t);
    assert(Mission_IsSafeToArm());

    // Case 3: Before 60s lockout -> MUST NOT arm
    t.uptime_ms = 45000U;
    Mission_UpdateTelemetry(&t);
    assert(!Mission_IsSafeToArm());

    // Case 4: E-stop active -> MUST NOT arm
    t.uptime_ms = 80000U;
    t.estop_triggered = true;
    Mission_UpdateTelemetry(&t);
    assert(!Mission_IsSafeToArm());

    // Case 5: Pitch < 30 deg -> MUST NOT arm
    t.estop_triggered = false;
    t.pitch_deg = 22.0f;
    Mission_UpdateTelemetry(&t);
    assert(!Mission_IsSafeToArm());

    std::cout << "[PASS] C MissionManager 2026 V1.6 Safe-to-Arm Interlock\n";
}

static yildirim::InterlockInput make_nominal_launch_input() {
    yildirim::InterlockInput in{};
    in.elapsed_since_power_on_ms = 65000U;
    in.pinger_active_ms = 12000U;
    in.estop_pressed = false;
    in.depth_m = 0.05f;
    in.pitch_deg = 42.0f;
    in.roll_deg = -4.5f;
    in.hatch_open = true;
    in.battery_voltage_v = 14.8f;
    in.arm_command_valid = true;
    return in;
}

static void test_yildirim_safety_interlock() {
    constexpr yildirim::SafetyInterlock interlock{};

    // Compile-time constexpr & noexcept guarantees
    constexpr yildirim::InterlockInput default_in{};
    constexpr auto default_status = interlock.evaluate(default_in);
    static_assert(!default_status.safe_to_arm, "Default input must be fail-safe blocked");
    static_assert(!default_status.motor_allowed, "Default input must block motor start");
    static_assert(noexcept(interlock.evaluate(default_in)), "evaluate() must be noexcept");
    static_assert(noexcept(interlock.isSafeToArm(default_in)), "isSafeToArm() must be noexcept");

    // 1. All-green nominal surface launch
    {
        auto in = make_nominal_launch_input();
        auto st = interlock.evaluate(in);
        assert(st.safe_to_arm);
        assert(st.motor_allowed);
        assert(st.isClear());
        assert(st.fault_mask == 0U);
        assert(interlock.isSafeToArm(in));
        assert(interlock.isMotorStartAllowed(in));
    }

    // 2. Exact boundary thresholds must pass
    {
        yildirim::InterlockInput in{};
        in.elapsed_since_power_on_ms = 60000U;
        in.pinger_active_ms = 10000U;
        in.estop_pressed = false;
        in.depth_m = 0.15f;
        in.pitch_deg = 30.0f;
        in.roll_deg = -20.0f;
        in.hatch_open = true;
        in.battery_voltage_v = 13.2f;
        in.arm_command_valid = true;
        auto st = interlock.evaluate(in);
        assert(st.safe_to_arm);
        assert(st.motor_allowed);
        assert(st.isClear());
    }

    // 3. < 60s post-energization lockout
    {
        auto in = make_nominal_launch_input();
        in.elapsed_since_power_on_ms = 59999U;
        auto st = interlock.evaluate(in);
        assert(!st.safe_to_arm);
        assert(!st.motor_allowed);
        assert(st.hasFault(yildirim::InterlockFault::POWER_ON_LOCKOUT));
        assert(st.fault_mask == static_cast<uint16_t>(yildirim::InterlockFault::POWER_ON_LOCKOUT));
    }

    // 4. < 10s acoustic pinger warning
    {
        auto in = make_nominal_launch_input();
        in.pinger_active_ms = 9999U;
        auto st = interlock.evaluate(in);
        assert(!st.safe_to_arm);
        assert(!st.motor_allowed);
        assert(st.hasFault(yildirim::InterlockFault::PINGER_WARNING_SHORT));
        assert(st.fault_mask == static_cast<uint16_t>(yildirim::InterlockFault::PINGER_WARNING_SHORT));
    }

    // 5. Emergency stop hard override
    {
        auto in = make_nominal_launch_input();
        in.estop_pressed = true;
        auto st = interlock.evaluate(in);
        assert(!st.safe_to_arm);
        assert(!st.motor_allowed);
        assert(st.hasFault(yildirim::InterlockFault::ESTOP_ACTIVE));
    }

    // 6. Too deep (> 0.15 m) -> rocket arming blocked, underwater motor still allowed
    {
        auto in = make_nominal_launch_input();
        in.depth_m = 0.16f;
        auto st = interlock.evaluate(in);
        assert(!st.safe_to_arm);
        assert(st.motor_allowed);
        assert(st.hasFault(yildirim::InterlockFault::DEPTH_EXCEEDED));
    }

    // 7. Insufficient pitch (< 30.0 deg)
    {
        auto in = make_nominal_launch_input();
        in.pitch_deg = 29.9f;
        auto st = interlock.evaluate(in);
        assert(!st.safe_to_arm);
        assert(st.hasFault(yildirim::InterlockFault::PITCH_INSUFFICIENT));
    }

    // 8. Excessive roll (|roll| > 20.0 deg, both positive and negative)
    {
        auto in = make_nominal_launch_input();
        in.roll_deg = 20.5f;
        auto st_pos = interlock.evaluate(in);
        assert(!st_pos.safe_to_arm);
        assert(st_pos.hasFault(yildirim::InterlockFault::ROLL_EXCEEDED));

        in.roll_deg = -20.5f;
        auto st_neg = interlock.evaluate(in);
        assert(!st_neg.safe_to_arm);
        assert(st_neg.hasFault(yildirim::InterlockFault::ROLL_EXCEEDED));
    }

    // 9. Closed mechanical hatch
    {
        auto in = make_nominal_launch_input();
        in.hatch_open = false;
        auto st = interlock.evaluate(in);
        assert(!st.safe_to_arm);
        assert(st.hasFault(yildirim::InterlockFault::HATCH_CLOSED));
    }

    // 10. Low battery voltage (< 13.2 V)
    {
        auto in = make_nominal_launch_input();
        in.battery_voltage_v = 13.19f;
        auto st = interlock.evaluate(in);
        assert(!st.safe_to_arm);
        assert(st.hasFault(yildirim::InterlockFault::LOW_BATTERY));
    }

    // 11. Missing valid arm command
    {
        auto in = make_nominal_launch_input();
        in.arm_command_valid = false;
        auto st = interlock.evaluate(in);
        assert(!st.safe_to_arm);
        assert(st.hasFault(yildirim::InterlockFault::ARM_COMMAND_INVALID));
    }

    // 12. NaN sensor telemetry must fail safe
    {
        auto in = make_nominal_launch_input();
        in.depth_m = std::numeric_limits<float>::quiet_NaN();
        in.battery_voltage_v = std::numeric_limits<float>::quiet_NaN();
        auto st = interlock.evaluate(in);
        assert(!st.safe_to_arm);
        assert(st.hasFault(yildirim::InterlockFault::DEPTH_EXCEEDED));
        assert(st.hasFault(yildirim::InterlockFault::LOW_BATTERY));
    }

    // 13. Multiple simultaneous faults accumulate cleanly in bitmask
    {
        auto in = make_nominal_launch_input();
        in.elapsed_since_power_on_ms = 15000U;
        in.hatch_open = false;
        in.battery_voltage_v = 12.0f;
        auto st = interlock.evaluate(in);
        assert(!st.safe_to_arm);
        assert(!st.motor_allowed);
        const uint16_t expected =
            yildirim::InterlockFault::POWER_ON_LOCKOUT |
            yildirim::InterlockFault::HATCH_CLOSED |
            yildirim::InterlockFault::LOW_BATTERY;
        assert(st.fault_mask == expected);
    }

    std::cout << "[PASS] C++ yildirim::SafetyInterlock (TEKNOFEST Safe-to-Arm)\n";
}

static void test_yildirim_gain_scheduler_and_sensor_health() {
    // Compile-time constexpr & noexcept guarantees
    constexpr yildirim::GainScheduleConfig cfg{};
    constexpr float nominal_scale = yildirim::computeHydrodynamicGainScale(2.2f, cfg);
    static_assert(nominal_scale > 0.99f && nominal_scale < 1.01f, "Nominal gain scale must be 1.0");
    static_assert(noexcept(yildirim::computeHydrodynamicGainScale(2.2f, cfg)), "Must be noexcept");

    // Low speed boosts fin authority (clamped at 4.0), high speed attenuates (clamped at 0.4)
    assert(approx(yildirim::computeHydrodynamicGainScale(0.0f, cfg), 4.0f, 1e-3f));
    assert(approx(yildirim::computeHydrodynamicGainScale(1.1f, cfg), 4.0f, 1e-3f));
    assert(approx(yildirim::computeHydrodynamicGainScale(4.4f, cfg), 0.4f, 1e-3f));
    assert(approx(yildirim::computeHydrodynamicGainScale(2.2f, cfg), 1.0f, 1e-3f));

    // Sensor health monitor: nominal -> outlier rejection -> stuck & I2C lock detection
    yildirim::SensorHealthConfig scfg{};
    scfg.max_stuck_samples = 3U;
    scfg.max_consecutive_faults = 2U;
    yildirim::SensorHealthMonitor mon(scfg);

    auto s1 = mon.update(1.50f, 2.0f, 0.5f, 179.0f);
    assert(s1.depth_healthy && s1.imu_healthy);
    assert(!s1.outlier_rejected);
    assert(!s1.i2c_bus_lock_suspected);

    // Wrap-around yaw from +179 to -179 deg is only 2 deg delta -> valid
    auto s2 = mon.update(1.52f, 2.2f, 0.4f, -179.0f);
    assert(s2.depth_healthy && s2.imu_healthy);
    assert(!s2.outlier_rejected);

    // Sudden 5m depth spike -> rejected, holds previous valid depth (1.52 m)
    auto s3 = mon.update(6.50f, 2.3f, 0.4f, -178.5f);
    assert(s3.outlier_rejected);
    assert(approx(s3.filtered_depth_m, 1.52f, 1e-3f));

    // NaN / Inf + stuck samples on both sensors -> triggers i2c_bus_lock_suspected
    for (int i = 0; i < 6; ++i) {
        s3 = mon.update(std::numeric_limits<float>::quiet_NaN(), 2.3f, 0.4f, -178.5f);
    }
    assert(!s3.depth_healthy);
    assert(!s3.imu_healthy);
    assert(s3.i2c_bus_lock_suspected);

    std::cout << "[PASS] C++ yildirim::GainScheduler & SensorHealthMonitor\n";
}

int main() {
    test_pid_controller();
    test_control_allocator_and_fault_tolerance();
    test_eskf_zero_allocation();
    test_mission_manager_safe_to_arm_2026_v16();
    test_yildirim_safety_interlock();
    test_yildirim_gain_scheduler_and_sensor_health();
    std::cout << "ALL NATIVE C/C++ FIRMWARE HOST TESTS PASSED!\n";
    return 0;
}
