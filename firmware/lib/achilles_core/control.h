// Achilles control core: arming state machine, failsafe, drive mixing,
// battery monitoring and status LED patterns. Pure logic, no hardware calls,
// so it runs under the host unit tests exactly as on the ESP32-S3.
#pragma once
#include <stdint.h>

namespace ctl {

struct Config {
    // channel indices (0-based) on the radio
    int ch_steer = 0;        // aileron
    int ch_throttle = 1;     // elevator
    int ch_weapon = 2;       // left stick (throttle) -> weapon speed
    int ch_arm = 4;          // AUX1 two-position switch: weapon arm
    int ch_invert = 5;       // AUX2: drive inverted (bot upside down)

    float expo = 0.30f;          // 0 = linear, 1 = cubic
    float steer_rate = 0.70f;    // steering authority vs throttle
    float deadband = 0.03f;      // stick noise around centre
    float motor_v_max = 12.6f;   // gearmotors are 12 V parts; cap average volts
    int cells = 4;
    float cell_low = 3.5f;       // V/cell for the low-battery warning
    uint32_t failsafe_ms = 100;  // link loss -> all outputs off
    float weapon_rest = 0.05f;   // weapon stick must be below this to arm
    int weapon_us_min = 1000, weapon_us_max = 2000;
    bool reverse_left = false, reverse_right = true;  // motors face each other
};

enum class State : uint8_t { NoLink, Disarmed, Armed, Failsafe };
enum class Led : uint8_t { SlowBlink, Solid, FastBlink, DoubleBlink, TripleBlink };

struct Inputs {
    uint32_t now_ms = 0;
    bool frame = false;          // a fresh RC channels frame arrived this tick
    uint16_t ch[16] = {};        // raw CRSF values (valid when frame)
    bool arm_switch = false;     // physical arm toggle (also gates the ESC in hardware)
    bool driver_fault = false;   // DRV8262 nFAULT asserted
    float vbat = 0.f;            // volts at the battery
};

struct Outputs {
    float left = 0.f, right = 0.f;  // signed duty, already voltage-capped, -1..1
    bool drive_enable = false;      // DRV8262 nSLEEP
    int weapon_us = 0;              // ESC pulse width; 0 = hold the line low
    Led led = Led::SlowBlink;
    bool low_battery = false;
};

class Controller {
public:
    explicit Controller(const Config& c = Config()) : cfg_(c) {}
    Outputs update(const Inputs& in);
    State state() const { return state_; }
    float vbat_filtered() const { return vbat_f_; }
    const Config& config() const { return cfg_; }

private:
    Config cfg_;
    State state_ = State::NoLink;
    uint32_t last_frame_ms_ = 0;
    bool had_frame_ = false;
    bool need_arm_release_ = true;  // arm switch must be seen OFF before arming
    uint16_t ch_[16] = {};
    float vbat_f_ = 0.f;
    bool low_ = false;
};

// helpers (exposed for tests)
float apply_expo(float x, float expo);
float deadband(float x, float db);
void mix(float throttle, float steer, bool inverted, float* left, float* right);
bool led_on(Led p, uint32_t now_ms);

}  // namespace ctl
