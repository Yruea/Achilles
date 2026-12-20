#include "crsf.h"

namespace crsf {

uint8_t crc8(const uint8_t* data, size_t n) {
    uint8_t crc = 0;
    for (size_t i = 0; i < n; ++i) {
        crc ^= data[i];
        for (int k = 0; k < 8; ++k) crc = (crc & 0x80) ? (uint8_t)((crc << 1) ^ 0xD5) : (uint8_t)(crc << 1);
    }
    return crc;
}

bool Parser::feed(uint8_t b) {
    if (pos_ == 0) {
        // receivers address frames to the FC (0xC8); some send 0xEE/0xEA
        if (b != SYNC && b != 0xEE && b != 0xEA) return false;
        buf_[pos_++] = b;
        return false;
    }
    if (pos_ == 1) {
        if (b < 2 || b > MAX_FRAME - 2) {  // impossible length: resync
            ++framing_errors;
            pos_ = 0;
            return false;
        }
        buf_[pos_++] = b;
        return false;
    }
    buf_[pos_++] = b;
    size_t total = (size_t)buf_[1] + 2;
    if (pos_ < total) return false;
    pos_ = 0;
    uint8_t crc = crc8(buf_ + 2, total - 3);
    if (crc != buf_[total - 1]) {
        ++crc_errors;
        return false;
    }
    ++frames_ok;
    return true;
}

bool Parser::channels(uint16_t out[16]) const {
    if (type() != TYPE_RC_CHANNELS || payload_len() < 22) return false;
    const uint8_t* p = payload();
    uint32_t acc = 0;
    int bits = 0, ch = 0;
    for (int i = 0; i < 22 && ch < 16; ++i) {
        acc |= (uint32_t)p[i] << bits;
        bits += 8;
        while (bits >= 11 && ch < 16) {
            out[ch++] = acc & 0x7FF;
            acc >>= 11;
            bits -= 11;
        }
    }
    return ch == 16;
}

bool Parser::link_stats(LinkStats* o) const {
    if (type() != TYPE_LINK_STATS || payload_len() < 10) return false;
    const uint8_t* p = payload();
    o->uplink_rssi1 = p[0]; o->uplink_rssi2 = p[1]; o->uplink_lq = p[2];
    o->uplink_snr = (int8_t)p[3]; o->active_antenna = p[4]; o->rf_mode = p[5];
    o->tx_power = p[6]; o->downlink_rssi = p[7]; o->downlink_lq = p[8];
    o->downlink_snr = (int8_t)p[9];
    return true;
}

float to_unit(uint16_t v) {
    float x = (float)((int)v - CH_MID) / (float)(CH_MAX - CH_MID);
    return x < -1.f ? -1.f : (x > 1.f ? 1.f : x);
}

int to_us(uint16_t v) { return 1500 + (int)(((int)v - CH_MID) * 5 / 8); }

size_t build_channels_frame(const uint16_t ch[16], uint8_t* out) {
    out[0] = SYNC; out[1] = 24; out[2] = TYPE_RC_CHANNELS;
    uint8_t* p = out + 3;
    for (int i = 0; i < 22; ++i) p[i] = 0;
    uint32_t acc = 0; int bits = 0, n = 0;
    for (int c = 0; c < 16; ++c) {
        acc |= (uint32_t)(ch[c] & 0x7FF) << bits;
        bits += 11;
        while (bits >= 8) { p[n++] = acc & 0xFF; acc >>= 8; bits -= 8; }
    }
    out[25] = crc8(out + 2, 23);
    return 26;
}

size_t build_battery_frame(float volts, float amps, uint32_t mah, uint8_t pct, uint8_t* out) {
    uint16_t dv = (uint16_t)(volts * 10.f + 0.5f);   // 0.1 V, big endian
    uint16_t da = (uint16_t)(amps * 10.f + 0.5f);    // 0.1 A
    out[0] = SYNC; out[1] = 10; out[2] = TYPE_BATTERY;
    out[3] = dv >> 8; out[4] = dv & 0xFF;
    out[5] = da >> 8; out[6] = da & 0xFF;
    out[7] = (mah >> 16) & 0xFF; out[8] = (mah >> 8) & 0xFF; out[9] = mah & 0xFF;
    out[10] = pct;
    out[11] = crc8(out + 2, 9);
    return 12;
}

}  // namespace crsf
