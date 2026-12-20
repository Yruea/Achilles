// Achilles control board firmware (ESP32-S3-WROOM-1, Arduino core).
//
// Thin hardware layer around lib/achilles_core: UART in, PWM/GPIO out. All
// decisions (failsafe, arming, mixing, battery) live in the core so they are
// unit-tested on the host: make -C firmware/test/host
//
// Pin map: pcb/generate_netlist.py (rev B) is the source of truth.
#include <Arduino.h>
#include <esp_task_wdt.h>
#include "control.h"
#include "crsf.h"

namespace pin {
constexpr int CRSF_RX = 4;     // from receiver TX (J2.3)
constexpr int CRSF_TX = 5;     // to receiver RX (J2.4), telemetry
constexpr int IN1 = 6, IN2 = 7;     // DRV8262 bridge A -> left motor (M1)
constexpr int IN3 = 17, IN4 = 18;   // DRV8262 bridge B -> right motor (M2)
constexpr int NSLEEP = 15;
constexpr int WEAPON = 16;     // into the 74LVC1G08 gate, then J3 to the ESC
constexpr int VBAT = 8;        // ADC1_CH7, 56k/10k divider
constexpr int ARM_SENSE = 12;  // physical arm switch (10k pull-down on board)
constexpr int NFAULT = 13;     // DRV8262 fault, open drain, 10k pull-up
constexpr int LED = 14;
constexpr int IPROPI1 = 9, IPROPI2 = 10;  // ADC1_CH8/CH9: current mirrors, 2.2k to GND
}

constexpr float VBAT_RATIO = (56.0f + 10.0f) / 10.0f;
// DRV8262 IPROPI: 212 uA per A into 2.2 kOhm
constexpr float AMPS_PER_VOLT = 1.0f / (212e-6f * 2200.0f);
constexpr uint32_t DRIVE_HZ = 20000, DRIVE_BITS = 10;
constexpr uint32_t WEAPON_HZ = 50, WEAPON_BITS = 16;   // standard servo frame
constexpr uint32_t DRIVE_MAX = (1u << DRIVE_BITS) - 1;

static crsf::Parser parser;
static ctl::Controller controller;
static HardwareSerial crsfSerial(1);

#if ESP_ARDUINO_VERSION_MAJOR >= 3
static void pwm_attach(int p, uint32_t hz, uint32_t bits, int) { ledcAttach(p, hz, bits); }
static void pwm_write(int p, int, uint32_t duty) { ledcWrite(p, duty); }
#else
static void pwm_attach(int p, uint32_t hz, uint32_t bits, int ch) { ledcSetup(ch, hz, bits); ledcAttachPin(p, ch); }
static void pwm_write(int, int ch, uint32_t duty) { ledcWrite(ch, duty); }
#endif

// DRV8262 dual-bridge PWM interface (MODE2 high): IN1/IN2 = 1/0 forward,
// 0/1 reverse, 1/1 brake (high-side slow decay), 0/0 coast (SLVSFV5C Table 6-4).
// Drive/brake PWM (slow decay):
// hold one input high and PWM the other, so speed tracks duty linearly and
// the motor brakes between pulses instead of freewheeling.
static void bridge(int pa, int ca, int pb, int cb, float duty) {
    uint32_t off = (uint32_t)((1.0f - fabsf(duty)) * DRIVE_MAX + 0.5f);
    if (duty >= 0) { pwm_write(pa, ca, DRIVE_MAX); pwm_write(pb, cb, off); }
    else           { pwm_write(pa, ca, off);       pwm_write(pb, cb, DRIVE_MAX); }
}

static void outputs_safe() {
    static const int ins[4] = {pin::IN1, pin::IN2, pin::IN3, pin::IN4};
    digitalWrite(pin::NSLEEP, LOW);
    for (int c = 0; c < 4; ++c) pwm_write(ins[c], c, 0);
    pwm_write(pin::WEAPON, 4, 0);
}

void setup() {
    pinMode(pin::NSLEEP, OUTPUT);
    digitalWrite(pin::NSLEEP, LOW);
    pinMode(pin::LED, OUTPUT);
    pinMode(pin::ARM_SENSE, INPUT);    // board pull-down
    pinMode(pin::NFAULT, INPUT);       // board pull-up
    pwm_attach(pin::IN1, DRIVE_HZ, DRIVE_BITS, 0);
    pwm_attach(pin::IN2, DRIVE_HZ, DRIVE_BITS, 1);
    pwm_attach(pin::IN3, DRIVE_HZ, DRIVE_BITS, 2);
    pwm_attach(pin::IN4, DRIVE_HZ, DRIVE_BITS, 3);
    pwm_attach(pin::WEAPON, WEAPON_HZ, WEAPON_BITS, 4);
    outputs_safe();
    analogReadResolution(12);
    analogSetPinAttenuation(pin::VBAT, ADC_11db);
    analogSetPinAttenuation(pin::IPROPI1, ADC_11db);
    analogSetPinAttenuation(pin::IPROPI2, ADC_11db);
    crsfSerial.begin(420000, SERIAL_8N1, pin::CRSF_RX, pin::CRSF_TX);
    Serial.begin(115200);              // USB CDC: debug only
#if ESP_ARDUINO_VERSION_MAJOR >= 3
    esp_task_wdt_config_t wdt = {.timeout_ms = 250, .idle_core_mask = 0, .trigger_panic = true};
    esp_task_wdt_reconfigure(&wdt);
#else
    esp_task_wdt_init(1, true);        // 1 s minimum on the v2 API
#endif
    esp_task_wdt_add(nullptr);         // a hung loop resets the MCU; pull-downs hold outputs off
}

void loop() {
    static uint32_t next_tick = 0, next_telem = 0;
    static ctl::Inputs in;
    while (crsfSerial.available()) {
        if (parser.feed((uint8_t)crsfSerial.read()) && parser.channels(in.ch)) in.frame = true;
    }
    uint32_t now = millis();
    if ((int32_t)(now - next_tick) < 0) return;
    next_tick = now + 10;              // 100 Hz control loop
    esp_task_wdt_reset();

    in.now_ms = now;
    in.arm_switch = digitalRead(pin::ARM_SENSE) == HIGH;
    in.driver_fault = digitalRead(pin::NFAULT) == LOW;
    in.vbat = analogReadMilliVolts(pin::VBAT) * 1e-3f * VBAT_RATIO;
    ctl::Outputs o = controller.update(in);
    in.frame = false;

    if (o.drive_enable) {
        digitalWrite(pin::NSLEEP, HIGH);
        bridge(pin::IN1, 0, pin::IN2, 1, o.left);
        bridge(pin::IN3, 2, pin::IN4, 3, o.right);
    } else {
        outputs_safe();
    }
    // servo pulse: width_us / 20000 us of the 16-bit period
    uint32_t wduty = (uint32_t)((uint64_t)o.weapon_us * ((1u << WEAPON_BITS) - 1) * WEAPON_HZ / 1000000u);
    pwm_write(pin::WEAPON, 4, wduty);
    digitalWrite(pin::LED, ctl::led_on(o.led, now) ? HIGH : LOW);

    if ((int32_t)(now - next_telem) >= 0) {
        next_telem = now + 500;
        float amps = (analogReadMilliVolts(pin::IPROPI1) + analogReadMilliVolts(pin::IPROPI2)) * 1e-3f *
                     AMPS_PER_VOLT;
        float v = controller.vbat_filtered();
        float cell = v / controller.config().cells;
        int pct = (int)((cell - 3.3f) / (4.2f - 3.3f) * 100.f);
        pct = pct < 0 ? 0 : (pct > 100 ? 100 : pct);
        uint8_t buf[16];
        size_t n = crsf::build_battery_frame(v, amps, 0, (uint8_t)pct, buf);
        crsfSerial.write(buf, n);
    }
}
