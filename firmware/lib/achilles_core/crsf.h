// CRSF (Crossfire / ExpressLRS serial protocol) frame parser and telemetry
// encoder. No hardware dependencies: fed one byte at a time from the UART.
//
// Frame: [sync/addr][len][type][payload ... ][crc8]
//   len counts type + payload + crc (so a frame is len + 2 bytes)
//   crc8 is CRC-8/DVB-S2 (poly 0xD5) over type + payload
// RC channels (type 0x16): 16 channels x 11 bits, little-endian bit packed,
// 22 payload bytes. ExpressLRS sends 172..1811 with 992 at centre.
#pragma once
#include <stddef.h>
#include <stdint.h>

namespace crsf {

constexpr uint8_t ADDR_FC = 0xC8;          // flight controller (us)
constexpr uint8_t SYNC = 0xC8;
constexpr uint8_t TYPE_BATTERY = 0x08;
constexpr uint8_t TYPE_LINK_STATS = 0x14;
constexpr uint8_t TYPE_RC_CHANNELS = 0x16;
constexpr size_t MAX_FRAME = 64;
constexpr int CH_MIN = 172, CH_MID = 992, CH_MAX = 1811;

uint8_t crc8(const uint8_t* data, size_t n);

struct LinkStats {
    uint8_t uplink_rssi1, uplink_rssi2, uplink_lq;
    int8_t uplink_snr;
    uint8_t active_antenna, rf_mode, tx_power;
    uint8_t downlink_rssi, downlink_lq;
    int8_t downlink_snr;
};

class Parser {
public:
    // Returns true when a complete, CRC-valid frame ended with this byte.
    bool feed(uint8_t b);
    uint8_t type() const { return buf_[2]; }
    const uint8_t* payload() const { return buf_ + 3; }
    uint8_t payload_len() const { return buf_[1] - 2; }

    // Valid after feed() returned true for an RC channels frame.
    bool channels(uint16_t out[16]) const;
    bool link_stats(LinkStats* out) const;

    uint32_t frames_ok = 0, crc_errors = 0, framing_errors = 0;

private:
    uint8_t buf_[MAX_FRAME];
    size_t pos_ = 0;
};

// Normalise an 11-bit CRSF channel to -1..+1 (centre 992).
float to_unit(uint16_t v);
// 1000..2000 us equivalent, as most radios display it.
int to_us(uint16_t v);

// Pack 16 channels (test helper and loopback).
size_t build_channels_frame(const uint16_t ch[16], uint8_t* out);
// Battery sensor telemetry frame back to the receiver (shown on the radio).
size_t build_battery_frame(float volts, float amps, uint32_t mah, uint8_t pct, uint8_t* out);

}  // namespace crsf
