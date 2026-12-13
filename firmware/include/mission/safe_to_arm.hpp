#ifndef MISSION_SAFE_TO_ARM_HPP
#define MISSION_SAFE_TO_ARM_HPP

#include <cstdint>

namespace yildirim {

/**
 * @brief Bitmask fault flags reported by SafetyInterlock for telemetry and blackbox logging.
 */
enum class InterlockFault : uint16_t {
    NONE                 = 0U,
    POWER_ON_LOCKOUT     = static_cast<uint16_t>(1U << 0U), // < 60 s since energization
    PINGER_WARNING_SHORT = static_cast<uint16_t>(1U << 1U), // < 10 s acoustic pinger warning
    ESTOP_ACTIVE         = static_cast<uint16_t>(1U << 2U), // Emergency stop engaged
    DEPTH_EXCEEDED       = static_cast<uint16_t>(1U << 3U), // Depth > 0.15 m (or invalid)
    PITCH_INSUFFICIENT   = static_cast<uint16_t>(1U << 4U), // Pitch < 30.0 deg (or invalid)
    ROLL_EXCEEDED        = static_cast<uint16_t>(1U << 5U), // |Roll| > 20.0 deg (or invalid)
    HATCH_CLOSED         = static_cast<uint16_t>(1U << 6U), // Mechanical launch hatch not open
    LOW_BATTERY          = static_cast<uint16_t>(1U << 7U), // Battery voltage < 13.2 V (or invalid)
    ARM_COMMAND_INVALID  = static_cast<uint16_t>(1U << 8U)  // Valid arm command not asserted
};

constexpr uint16_t operator|(InterlockFault lhs, InterlockFault rhs) noexcept {
    return static_cast<uint16_t>(static_cast<uint16_t>(lhs) | static_cast<uint16_t>(rhs));
}

constexpr uint16_t operator|(uint16_t lhs, InterlockFault rhs) noexcept {
    return static_cast<uint16_t>(lhs | static_cast<uint16_t>(rhs));
}

/**
 * @brief TEKNOFEST Su Alti Roket Yarismasi safety envelope thresholds.
 */
struct InterlockLimits {
    uint32_t min_power_on_lockout_ms{60000U};
    uint32_t min_pinger_warning_ms{10000U};
    float max_launch_depth_m{0.15f};
    float min_launch_pitch_deg{30.0f};
    float max_launch_abs_roll_deg{20.0f};
    float min_battery_voltage_v{13.2f};
};

/**
 * @brief Sensor and command snapshot evaluated by SafetyInterlock.
 *        Default-initialized to fail-safe (blocked) values.
 */
struct InterlockInput {
    uint32_t elapsed_since_power_on_ms{0U};
    uint32_t pinger_active_ms{0U};
    bool estop_pressed{true};
    float depth_m{999.0f};
    float pitch_deg{0.0f};
    float roll_deg{0.0f};
    bool hatch_open{false};
    float battery_voltage_v{0.0f};
    bool arm_command_valid{false};
};

/**
 * @brief Structured result of a safety interlock evaluation.
 */
struct InterlockStatus {
    bool safe_to_arm{false};
    bool motor_allowed{false};
    uint16_t fault_mask{0U};

    constexpr bool hasFault(InterlockFault fault) const noexcept {
        return (fault_mask & static_cast<uint16_t>(fault)) != 0U;
    }

    constexpr bool isClear() const noexcept {
        return fault_mask == 0U;
    }
};

/**
 * @brief Header-only, zero-allocation C++17 safety interlock engine for YILDIRIM.
 *
 * Enforces TEKNOFEST critical safety constraints:
 *  - Mandatory 60-second post-energization motor lockout
 *  - Mandatory 10-second acoustic pinger/buzzer pre-warning before motor start
 *  - Emergency stop hard override
 *  - Water-surface rocket launch envelope (depth, pitch, roll, hatch, battery, arm command)
 */
class SafetyInterlock {
public:
    constexpr explicit SafetyInterlock(const InterlockLimits& limits = InterlockLimits{}) noexcept
        : limits_(limits) {}

    /**
     * @brief Evaluate all interlock gates and return structured status + fault bitmask.
     */
    constexpr InterlockStatus evaluate(const InterlockInput& in) const noexcept {
        uint16_t faults = 0U;

        if (in.elapsed_since_power_on_ms < limits_.min_power_on_lockout_ms) {
            faults = faults | InterlockFault::POWER_ON_LOCKOUT;
        }
        if (in.pinger_active_ms < limits_.min_pinger_warning_ms) {
            faults = faults | InterlockFault::PINGER_WARNING_SHORT;
        }
        if (in.estop_pressed) {
            faults = faults | InterlockFault::ESTOP_ACTIVE;
        }
        if (!isFinite(in.depth_m) || in.depth_m > limits_.max_launch_depth_m) {
            faults = faults | InterlockFault::DEPTH_EXCEEDED;
        }
        if (!isFinite(in.pitch_deg) || in.pitch_deg < limits_.min_launch_pitch_deg) {
            faults = faults | InterlockFault::PITCH_INSUFFICIENT;
        }
        if (!isFinite(in.roll_deg) || absFloat(in.roll_deg) > limits_.max_launch_abs_roll_deg) {
            faults = faults | InterlockFault::ROLL_EXCEEDED;
        }
        if (!in.hatch_open) {
            faults = faults | InterlockFault::HATCH_CLOSED;
        }
        if (!isFinite(in.battery_voltage_v) || in.battery_voltage_v < limits_.min_battery_voltage_v) {
            faults = faults | InterlockFault::LOW_BATTERY;
        }
        if (!in.arm_command_valid) {
            faults = faults | InterlockFault::ARM_COMMAND_INVALID;
        }

        constexpr uint16_t kMotorGateMask =
            InterlockFault::POWER_ON_LOCKOUT |
            InterlockFault::PINGER_WARNING_SHORT |
            InterlockFault::ESTOP_ACTIVE;

        const bool motor_ok = (faults & kMotorGateMask) == 0U;
        const bool arm_ok = (faults == 0U);

        return InterlockStatus{arm_ok, motor_ok, faults};
    }

    /**
     * @brief Check if propulsion motors are permitted to start (60s lockout, 10s pinger, E-stop clear).
     */
    constexpr bool isMotorStartAllowed(const InterlockInput& in) const noexcept {
        return evaluate(in).motor_allowed;
    }

    /**
     * @brief Check if all rocket arming and surface launch gates are satisfied.
     */
    constexpr bool isSafeToArm(const InterlockInput& in) const noexcept {
        return evaluate(in).safe_to_arm;
    }

    constexpr const InterlockLimits& limits() const noexcept {
        return limits_;
    }

    /**
     * @brief Zero-allocation human-readable fault label for telemetry/blackbox diagnostics.
     */
    static constexpr const char* faultName(InterlockFault fault) noexcept {
        switch (fault) {
            case InterlockFault::NONE:                 return "NONE";
            case InterlockFault::POWER_ON_LOCKOUT:     return "POWER_ON_LOCKOUT";
            case InterlockFault::PINGER_WARNING_SHORT: return "PINGER_WARNING_SHORT";
            case InterlockFault::ESTOP_ACTIVE:         return "ESTOP_ACTIVE";
            case InterlockFault::DEPTH_EXCEEDED:       return "DEPTH_EXCEEDED";
            case InterlockFault::PITCH_INSUFFICIENT:   return "PITCH_INSUFFICIENT";
            case InterlockFault::ROLL_EXCEEDED:        return "ROLL_EXCEEDED";
            case InterlockFault::HATCH_CLOSED:         return "HATCH_CLOSED";
            case InterlockFault::LOW_BATTERY:          return "LOW_BATTERY";
            case InterlockFault::ARM_COMMAND_INVALID:  return "ARM_COMMAND_INVALID";
        }
        return "UNKNOWN";
    }

private:
    InterlockLimits limits_;

    static constexpr bool isFinite(float v) noexcept {
        return (v == v) && ((v - v) == 0.0f);
    }

    static constexpr float absFloat(float v) noexcept {
        return (v < 0.0f) ? -v : v;
    }
};

} // namespace yildirim

#endif /* MISSION_SAFE_TO_ARM_HPP */
