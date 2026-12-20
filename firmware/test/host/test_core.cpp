// Host unit tests for the firmware core. Build and run:
//   make -C firmware/test/host
#include <cmath>
#include <cstdio>
#include <cstring>
#include "control.h"
#include "crsf.h"

static int fails = 0, checks = 0;
#define CHECK(c) do { ++checks; if (!(c)) { ++fails; std::printf("FAIL %s:%d  %s\n", __FILE__, __LINE__, #c); } } while (0)
#define NEAR(a, b, tol) CHECK(std::fabs((a) - (b)) <= (tol))

using namespace ctl;

static uint16_t U(float x) {  // -1..1 -> CRSF value
    return (uint16_t)std::lround(crsf::CH_MID + x * (crsf::CH_MAX - crsf::CH_MID));
}

struct Sim {
    Controller c;
    Inputs in;
    uint16_t ch[16];
    Sim() { for (auto& v : ch) v = crsf::CH_MID; ch[2] = crsf::CH_MIN; ch[4] = crsf::CH_MIN; ch[5] = crsf::CH_MIN;
            in.vbat = 16.0f; in.arm_switch = true; }
    // run ms milliseconds at 100 Hz with frames every 4 ms worth (one per tick)
    Outputs run(uint32_t ms, bool frames = true) {
        Outputs o;
        for (uint32_t t = 0; t < ms; t += 10) {
            in.now_ms += 10;
            in.frame = frames;
            // round-trip through the real wire format
            uint8_t buf[64]; size_t n = crsf::build_channels_frame(ch, buf);
            crsf::Parser p; bool got = false;
            for (size_t i = 0; i < n; ++i) got = p.feed(buf[i]);
            CHECK(got);
            p.channels(in.ch);
            o = c.update(in);
        }
        return o;
    }
};

static void test_crsf() {
    uint16_t ch[16];
    for (int i = 0; i < 16; ++i) ch[i] = (uint16_t)(172 + i * 100);
    uint8_t buf[64];
    size_t n = crsf::build_channels_frame(ch, buf);
    CHECK(n == 26);
    crsf::Parser p;
    int done = 0;
    // leading garbage, then the frame
    uint8_t junk[] = {0x00, 0x13, 0xC8, 0x01};  // 0xC8 then a bad length 1 -> resync
    for (uint8_t b : junk) done += p.feed(b);
    for (size_t i = 0; i < n; ++i) done += p.feed(buf[i]);
    CHECK(done == 1);
    uint16_t out[16];
    CHECK(p.channels(out));
    for (int i = 0; i < 16; ++i) CHECK(out[i] == ch[i]);
    // corrupt one byte: CRC must reject
    buf[10] ^= 0x40;
    done = 0;
    for (size_t i = 0; i < n; ++i) done += p.feed(buf[i]);
    CHECK(done == 0 && p.crc_errors == 1);
    // known CRC-8/DVB-S2 check value for "123456789" is 0xBC
    CHECK(crsf::crc8((const uint8_t*)"123456789", 9) == 0xBC);
    // channel scaling
    NEAR(crsf::to_unit(crsf::CH_MID), 0.f, 1e-6);
    NEAR(crsf::to_unit(crsf::CH_MAX), 1.f, 1e-6);
    NEAR(crsf::to_unit(crsf::CH_MIN), -1.f, 0.002);
    CHECK(crsf::to_us(crsf::CH_MID) == 1500);
    CHECK(std::abs(crsf::to_us(crsf::CH_MIN) - 988) <= 1 && std::abs(crsf::to_us(crsf::CH_MAX) - 2012) <= 1);
    // battery telemetry frame parses as a valid frame
    n = crsf::build_battery_frame(15.2f, 3.4f, 120, 80, buf);
    done = 0;
    for (size_t i = 0; i < n; ++i) done += p.feed(buf[i]);
    CHECK(done == 1 && p.type() == crsf::TYPE_BATTERY);
    CHECK(p.payload()[0] == 0 && p.payload()[1] == 152);
}

static void test_mixing() {
    float l, r;
    mix(1, 0, false, &l, &r); NEAR(l, 1, 1e-6); NEAR(r, 1, 1e-6);
    mix(0, 1, false, &l, &r); NEAR(l, 1, 1e-6); NEAR(r, -1, 1e-6);
    mix(1, 1, false, &l, &r); NEAR(l, 1, 1e-6); NEAR(r, 0, 1e-6);   // normalised, no clipping
    mix(0.5f, 0.2f, true, &l, &r); NEAR(l, -0.3f, 1e-6); NEAR(r, -0.7f, 1e-6);
    NEAR(apply_expo(1, 0.3f), 1, 1e-6);
    NEAR(apply_expo(-1, 0.3f), -1, 1e-6);
    CHECK(apply_expo(0.5f, 0.3f) < 0.5f);
    NEAR(deadband(0.02f, 0.03f), 0, 1e-6);
    NEAR(deadband(1.f, 0.03f), 1, 1e-6);
}

static void test_failsafe_and_arming() {
    Sim s;
    Outputs o = s.c.update(s.in);           // nothing received yet
    CHECK(s.c.state() == State::NoLink && !o.drive_enable && o.weapon_us == 0);
    CHECK(o.led == Led::FastBlink);

    o = s.run(200);                          // link up, arm switch low
    CHECK(s.c.state() == State::Disarmed && o.drive_enable && o.weapon_us == 1000);

    s.ch[4] = U(1);                          // arm with weapon stick at rest
    o = s.run(50);
    CHECK(s.c.state() == State::Armed && o.led == Led::Solid);
    s.ch[2] = U(1);                          // full weapon
    o = s.run(20);
    CHECK(o.weapon_us == 2000);

    // link loss: everything off within the failsafe window
    s.in.now_ms += 0;
    Outputs f;
    uint32_t t0 = s.in.now_ms, off_at = 0;
    for (int i = 0; i < 30; ++i) {
        s.in.now_ms += 10; s.in.frame = false;
        f = s.c.update(s.in);
        if (!off_at && f.weapon_us == 0 && !f.drive_enable) off_at = s.in.now_ms;
    }
    CHECK(off_at && off_at - t0 <= 110);
    CHECK(s.c.state() == State::Failsafe && f.left == 0 && f.right == 0);

    // link back with the switch still on: must NOT re-arm until the switch is cycled
    o = s.run(100);
    CHECK(s.c.state() == State::Disarmed && o.weapon_us == 1000);
    s.ch[4] = U(-1); o = s.run(30);
    s.ch[4] = U(1);  o = s.run(30);
    CHECK(s.c.state() == State::Disarmed);   // weapon stick still high: refuses
    s.ch[2] = U(-1); o = s.run(30);
    CHECK(s.c.state() == State::Armed);

    // physical arm switch off disarms immediately
    s.in.arm_switch = false; o = s.run(10);
    CHECK(s.c.state() == State::Disarmed && o.weapon_us == 1000);
}

static void test_drive_cap_and_battery() {
    Sim s;
    s.ch[1] = U(1);                          // full forward
    s.in.vbat = 16.8f;
    Outputs o = s.run(300);
    NEAR(o.left, 12.6f / 16.8f, 0.01f);       // average motor voltage capped at 12.6 V
    NEAR(o.right, -12.6f / 16.8f, 0.01f);     // right motor mirrored
    s.in.vbat = 12.0f;                        // below the cap: full duty
    o = s.run(3000);
    NEAR(o.left, 1.0f, 0.01f);
    CHECK(o.low_battery && o.led == Led::DoubleBlink);   // 12.0 V < 14.0 V
    s.in.vbat = 14.1f; o = s.run(3000);
    CHECK(o.low_battery);                     // hysteresis holds until 14.2 V
    s.in.vbat = 15.0f; o = s.run(5000);
    CHECK(!o.low_battery);
    s.in.driver_fault = true; o = s.run(10);
    CHECK(o.led == Led::TripleBlink);
}

static void test_led() {
    CHECK(led_on(Led::Solid, 123));
    CHECK(led_on(Led::SlowBlink, 100) && !led_on(Led::SlowBlink, 600));
    CHECK(led_on(Led::DoubleBlink, 250) && !led_on(Led::DoubleBlink, 200) && !led_on(Led::DoubleBlink, 800));
}

int main() {
    test_crsf();
    test_mixing();
    test_failsafe_and_arming();
    test_drive_cap_and_battery();
    test_led();
    std::printf("%d checks, %d failures\n", checks, fails);
    return fails ? 1 : 0;
}
