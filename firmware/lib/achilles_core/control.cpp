#include "control.h"
#include "crsf.h"

namespace ctl {

static float clampf(float x, float lo, float hi) { return x < lo ? lo : (x > hi ? hi : x); }
static float fabsf_(float x) { return x < 0 ? -x : x; }

float deadband(float x, float db) {
    if (fabsf_(x) <= db) return 0.f;
    float s = x > 0 ? 1.f : -1.f;
    return s * (fabsf_(x) - db) / (1.f - db);
}

float apply_expo(float x, float expo) { return (1.f - expo) * x + expo * x * x * x; }

void mix(float t, float s, bool inverted, float* l, float* r) {
    float a = t + s, b = t - s;
    float m = fabsf_(a) > fabsf_(b) ? fabsf_(a) : fabsf_(b);
    if (m > 1.f) { a /= m; b /= m; }
    if (inverted) {          // upside down: sides swap and directions flip
        float na = -b, nb = -a;
        a = na; b = nb;
    }
    *l = a; *r = b;
}

bool led_on(Led p, uint32_t t) {
    switch (p) {
        case Led::Solid: return true;
        case Led::SlowBlink: return (t % 1000) < 500;
        case Led::FastBlink: return (t % 200) < 100;
        case Led::DoubleBlink: { uint32_t k = t % 1200; return k < 120 || (k >= 240 && k < 360); }
        case Led::TripleBlink: {
            uint32_t k = t % 1500;
            return k < 120 || (k >= 240 && k < 360) || (k >= 480 && k < 600);
        }
    }
    return false;
}

Outputs Controller::update(const Inputs& in) {
    Outputs o;
    if (in.frame) {
        for (int i = 0; i < 16; ++i) ch_[i] = in.ch[i];
        last_frame_ms_ = in.now_ms;
        had_frame_ = true;
    }
    bool link = had_frame_ && (in.now_ms - last_frame_ms_) <= cfg_.failsafe_ms;

    // battery: first sample seeds the filter, then a ~1 s time constant at 100 Hz
    if (in.vbat > 0.5f) vbat_f_ = vbat_f_ <= 0.f ? in.vbat : vbat_f_ + 0.01f * (in.vbat - vbat_f_);
    float low_v = cfg_.cell_low * cfg_.cells;
    // hysteresis so sag under load does not flicker the warning
    if (vbat_f_ > 5.f) low_ = low_ ? vbat_f_ < low_v + 0.2f : vbat_f_ < low_v;
    o.low_battery = low_;

    bool arm_cmd = link && crsf::to_unit(ch_[cfg_.ch_arm]) > 0.5f;
    float weapon = clampf((crsf::to_unit(ch_[cfg_.ch_weapon]) + 1.f) * 0.5f, 0.f, 1.f);

    // ---- state machine ----
    if (!link) {
        if (state_ == State::Armed || state_ == State::Disarmed) state_ = State::Failsafe;
        if (!had_frame_) state_ = State::NoLink;
        need_arm_release_ = true;    // after any link loss the arm switch must be cycled
    } else {
        if (state_ == State::NoLink || state_ == State::Failsafe) state_ = State::Disarmed;
        if (!arm_cmd || !in.arm_switch) {
            if (!arm_cmd) need_arm_release_ = false;
            if (state_ == State::Armed) state_ = State::Disarmed;
        } else if (state_ == State::Disarmed && !need_arm_release_ && weapon < cfg_.weapon_rest) {
            state_ = State::Armed;
        }
    }

    // ---- drive: works whenever the link is up (weapon arming is separate) ----
    if (link) {
        float t = apply_expo(deadband(crsf::to_unit(ch_[cfg_.ch_throttle]), cfg_.deadband), cfg_.expo);
        float s = apply_expo(deadband(crsf::to_unit(ch_[cfg_.ch_steer]), cfg_.deadband), cfg_.expo) *
                  cfg_.steer_rate;
        bool inv = crsf::to_unit(ch_[cfg_.ch_invert]) > 0.5f;
        float l, r;
        mix(t, s, inv, &l, &r);
        // 12 V motors on up to 16.8 V: cap the average voltage, not the stick
        float cap = vbat_f_ > cfg_.motor_v_max ? cfg_.motor_v_max / vbat_f_ : 1.f;
        o.left = (cfg_.reverse_left ? -l : l) * cap;
        o.right = (cfg_.reverse_right ? -r : r) * cap;
        o.drive_enable = true;
    }

    // ---- weapon ----
    if (state_ == State::Armed) {
        o.weapon_us = cfg_.weapon_us_min + (int)(weapon * (cfg_.weapon_us_max - cfg_.weapon_us_min) + 0.5f);
    } else if (link) {
        o.weapon_us = cfg_.weapon_us_min;        // ESC sees an explicit zero throttle
    } else {
        o.weapon_us = 0;                         // no link: no pulses at all
    }

    // ---- LED ----
    if (!link) o.led = Led::FastBlink;
    else if (in.driver_fault) o.led = Led::TripleBlink;
    else if (low_) o.led = Led::DoubleBlink;
    else if (state_ == State::Armed) o.led = Led::Solid;
    else o.led = Led::SlowBlink;
    return o;
}

}  // namespace ctl
