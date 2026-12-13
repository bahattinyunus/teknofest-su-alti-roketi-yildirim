/**
 * @file gain_scheduler.hpp
 * @brief Zero-allocation C++17 Hydrodynamic Gain Scheduler & Sensor Health Monitor
 *        for ARAT's YILDIRIM Autonomous Underwater Rocket (STM32F407VG).
 *
 * Parity header matching `src/navigation/yildirim_gnc.py`:
 * - Speed-dependent hydrodynamic fin authority scaling:
 *   gain_scale = clamp((v_ref / max(v_x, v_min))^2, min_scale, max_scale)
 * - Innovation-gated outlier rejection, NaN/Inf/bounds checks, stuck-sensor
 *   detection, and shared I2C bus-lock suspicion for BNO055 & MS5837.
 */

#ifndef YILDIRIM_NAVIGATION_GAIN_SCHEDULER_HPP
#define YILDIRIM_NAVIGATION_GAIN_SCHEDULER_HPP

#include <algorithm>
#include <cmath>
#include <cstdint>

namespace yildirim {

struct GainScheduleConfig {
    float v_ref_m_s = 2.2f;
    float v_min_m_s = 0.7f;
    float min_scale = 0.40f;
    float max_scale = 4.00f;
};

constexpr float computeHydrodynamicGainScale(
    float surge_m_s,
    const GainScheduleConfig& cfg = GainScheduleConfig{}) noexcept {
    const float v_eff = (surge_m_s > cfg.v_min_m_s) ? surge_m_s : cfg.v_min_m_s;
    const float ratio = cfg.v_ref_m_s / v_eff;
    const float raw_scale = ratio * ratio;
    if (raw_scale < cfg.min_scale) {
        return cfg.min_scale;
    }
    if (raw_scale > cfg.max_scale) {
        return cfg.max_scale;
    }
    return raw_scale;
}

struct SensorHealthConfig {
    float min_depth_m = -0.5f;
    float max_depth_m = 15.0f;
    float max_depth_jump_m = 0.80f;
    float max_pitch_deg = 89.9f;
    float max_roll_deg = 180.0f;
    float max_attitude_jump_deg = 25.0f;
    float stuck_epsilon = 1e-5f;
    uint16_t max_stuck_samples = 15U;
    uint16_t max_consecutive_faults = 5U;
};

struct SensorHealthState {
    float filtered_depth_m = 0.0f;
    float filtered_pitch_deg = 0.0f;
    float filtered_roll_deg = 0.0f;
    float filtered_yaw_deg = 0.0f;
    bool depth_healthy = true;
    bool imu_healthy = true;
    bool i2c_bus_lock_suspected = false;
    bool outlier_rejected = false;
};

class SensorHealthMonitor {
public:
    constexpr explicit SensorHealthMonitor(
        const SensorHealthConfig& cfg = SensorHealthConfig{}) noexcept
        : cfg_(cfg) {}

    void reset() noexcept {
        initialized_depth_ = false;
        initialized_imu_ = false;
        last_valid_depth_m_ = 0.0f;
        last_valid_pitch_deg_ = 0.0f;
        last_valid_roll_deg_ = 0.0f;
        last_valid_yaw_deg_ = 0.0f;
        raw_prev_depth_m_ = 0.0f;
        raw_prev_pitch_deg_ = 0.0f;
        raw_prev_roll_deg_ = 0.0f;
        raw_prev_yaw_deg_ = 0.0f;
        depth_stuck_count_ = 0U;
        imu_stuck_count_ = 0U;
        depth_fault_count_ = 0U;
        imu_fault_count_ = 0U;
    }

    static float wrapAngleDeg(float deg) noexcept {
        float wrapped = std::fmod(deg + 180.0f, 360.0f);
        if (wrapped < 0.0f) {
            wrapped += 360.0f;
        }
        return wrapped - 180.0f;
    }

    SensorHealthState update(
        float depth_m,
        float pitch_deg,
        float roll_deg,
        float yaw_deg) noexcept {
        SensorHealthState out{};

        // 1. MS5837 Depth Health Check
        bool depth_valid_now = std::isfinite(depth_m) &&
                               (depth_m >= cfg_.min_depth_m) &&
                               (depth_m <= cfg_.max_depth_m);
        if (depth_valid_now && initialized_depth_) {
            if (std::fabs(depth_m - last_valid_depth_m_) > cfg_.max_depth_jump_m) {
                depth_valid_now = false;
                out.outlier_rejected = true;
            } else if (std::fabs(depth_m - raw_prev_depth_m_) <= cfg_.stuck_epsilon) {
                if (depth_stuck_count_ < 0xFFFFU) {
                    ++depth_stuck_count_;
                }
                if (depth_stuck_count_ >= cfg_.max_stuck_samples) {
                    depth_valid_now = false;
                }
            } else {
                depth_stuck_count_ = 0U;
            }
        }

        if (std::isfinite(depth_m)) {
            raw_prev_depth_m_ = depth_m;
        }

        if (depth_valid_now) {
            last_valid_depth_m_ = depth_m;
            initialized_depth_ = true;
            depth_fault_count_ = 0U;
        } else {
            if (depth_fault_count_ < 0xFFFFU) {
                ++depth_fault_count_;
            }
        }

        // 2. BNO055 IMU Health Check
        bool imu_valid_now = std::isfinite(pitch_deg) &&
                             std::isfinite(roll_deg) &&
                             std::isfinite(yaw_deg) &&
                             (std::fabs(pitch_deg) <= cfg_.max_pitch_deg) &&
                             (std::fabs(roll_deg) <= cfg_.max_roll_deg);

        const float norm_yaw = std::isfinite(yaw_deg) ? wrapAngleDeg(yaw_deg) : 0.0f;

        if (imu_valid_now && initialized_imu_) {
            const float dp = std::fabs(pitch_deg - last_valid_pitch_deg_);
            const float dr = std::fabs(wrapAngleDeg(roll_deg - last_valid_roll_deg_));
            const float dy = std::fabs(wrapAngleDeg(norm_yaw - last_valid_yaw_deg_));

            if (dp > cfg_.max_attitude_jump_deg ||
                dr > cfg_.max_attitude_jump_deg ||
                dy > cfg_.max_attitude_jump_deg) {
                imu_valid_now = false;
                out.outlier_rejected = true;
            } else if (std::fabs(pitch_deg - raw_prev_pitch_deg_) <= cfg_.stuck_epsilon &&
                       std::fabs(roll_deg - raw_prev_roll_deg_) <= cfg_.stuck_epsilon &&
                       std::fabs(wrapAngleDeg(norm_yaw - raw_prev_yaw_deg_)) <= cfg_.stuck_epsilon) {
                if (imu_stuck_count_ < 0xFFFFU) {
                    ++imu_stuck_count_;
                }
                if (imu_stuck_count_ >= cfg_.max_stuck_samples) {
                    imu_valid_now = false;
                }
            } else {
                imu_stuck_count_ = 0U;
            }
        }

        if (std::isfinite(pitch_deg) && std::isfinite(roll_deg) && std::isfinite(yaw_deg)) {
            raw_prev_pitch_deg_ = pitch_deg;
            raw_prev_roll_deg_ = roll_deg;
            raw_prev_yaw_deg_ = norm_yaw;
        }

        if (imu_valid_now) {
            last_valid_pitch_deg_ = pitch_deg;
            last_valid_roll_deg_ = wrapAngleDeg(roll_deg);
            last_valid_yaw_deg_ = norm_yaw;
            initialized_imu_ = true;
            imu_fault_count_ = 0U;
        } else {
            if (imu_fault_count_ < 0xFFFFU) {
                ++imu_fault_count_;
            }
        }

        out.filtered_depth_m = last_valid_depth_m_;
        out.filtered_pitch_deg = last_valid_pitch_deg_;
        out.filtered_roll_deg = last_valid_roll_deg_;
        out.filtered_yaw_deg = last_valid_yaw_deg_;
        out.depth_healthy = depth_fault_count_ < cfg_.max_consecutive_faults;
        out.imu_healthy = imu_fault_count_ < cfg_.max_consecutive_faults;
        out.i2c_bus_lock_suspected = (!out.depth_healthy) && (!out.imu_healthy);
        return out;
    }

private:
    SensorHealthConfig cfg_;
    bool initialized_depth_ = false;
    bool initialized_imu_ = false;
    float last_valid_depth_m_ = 0.0f;
    float last_valid_pitch_deg_ = 0.0f;
    float last_valid_roll_deg_ = 0.0f;
    float last_valid_yaw_deg_ = 0.0f;
    float raw_prev_depth_m_ = 0.0f;
    float raw_prev_pitch_deg_ = 0.0f;
    float raw_prev_roll_deg_ = 0.0f;
    float raw_prev_yaw_deg_ = 0.0f;
    uint16_t depth_stuck_count_ = 0U;
    uint16_t imu_stuck_count_ = 0U;
    uint16_t depth_fault_count_ = 0U;
    uint16_t imu_fault_count_ = 0U;
};

} // namespace yildirim

#endif /* YILDIRIM_NAVIGATION_GAIN_SCHEDULER_HPP */
