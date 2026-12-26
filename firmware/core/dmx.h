// Art-Net 4 and sACN (E1.31) receive, Art-Net poll reply, and the DMX channel map (see ../PROTOCOL.md).
#pragma once
#include <cstdint>
#include <cstddef>
#include <cstring>
#include <cstdio>
namespace dmx {
constexpr uint16_t ARTNET_PORT = 6454, SACN_PORT = 5568;
struct Frame { const uint8_t* data = nullptr; int len = 0, universe = 0; uint8_t seq = 0, priority = 100; bool ended = false; const uint8_t* cid = nullptr; };
enum Art { ART_NONE, ART_DMX, ART_SYNC, ART_POLL };
inline Art artnet(const uint8_t* d, size_t n, Frame& f) {
    if (n < 10 || memcmp(d, "Art-Net", 8)) return ART_NONE;
    int op = d[8] | d[9] << 8;
    if (op == 0x2000) return ART_POLL;
    if (op == 0x5200) return ART_SYNC;
    if (op != 0x5000 || n < 20) return ART_NONE;
    int len = d[16] << 8 | d[17]; if (len < 2 || len > 512 || (size_t)len + 18 > n) return ART_NONE;
    f = Frame(); f.data = d + 18; f.len = len; f.universe = d[14] | (d[15] & 0x7F) << 8; f.seq = d[12];
    return ART_DMX;
}
inline bool sacn(const uint8_t* d, size_t n, Frame& f) {
    if (n < 126 || d[0] != 0 || d[1] != 0x10 || memcmp(d + 4, "ASC-E1.17\0\0\0", 12)) return false;
    auto be32 = [&](int i) { return (uint32_t)d[i] << 24 | d[i + 1] << 16 | d[i + 2] << 8 | d[i + 3]; };
    if (be32(18) != 4 || be32(40) != 2 || d[117] != 2 || d[118] != 0xA1 || d[125] != 0) return false;      // start code 0 only
    int count = (d[123] << 8 | d[124]) - 1; if (count < 1 || count > 512 || (size_t)count + 126 > n || d[112] & 0x80) return false;      // 0x80 = preview
    f = Frame(); f.data = d + 126; f.len = count; f.universe = d[113] << 8 | d[114]; f.seq = d[111]; f.priority = d[108]; f.ended = d[112] & 0x40; f.cid = d + 22;
    return true;
}
inline bool seq_old(uint8_t now, uint8_t last) { int8_t k = (int8_t)(now - last); return k <= 0 && k > -20; }      // E1.31 rule
inline size_t poll_reply(uint8_t* o, const uint8_t ip[4], const uint8_t mac[6], int universe, int unit, bool armed) {
    memset(o, 0, 239); memcpy(o, "Art-Net", 8); o[9] = 0x21; memcpy(o + 10, ip, 4); o[14] = 0x36; o[15] = 0x19; o[17] = 1;
    o[18] = universe >> 8 & 0x7F; o[19] = universe >> 4 & 15; o[20] = 0xFF; o[21] = 0xFF; o[23] = 0xE0;
    snprintf((char*)o + 26, 18, "Mirror %d", unit); snprintf((char*)o + 44, 64, "Laser Mirror head %d", unit); snprintf((char*)o + 108, 64, "#0001 [0000] %s", armed ? "position valid" : "interlock open");
    o[173] = 1; o[174] = 0x80; o[182] = 0x80; o[190] = universe & 15; memcpy(o + 201, mac, 6); memcpy(o + 207, ip, 4); o[211] = 1; o[212] = 0x08;      // 15-bit port address
    return 239;
}
constexpr int FOOTPRINT[3] = {0, 8, 18};
struct Look { double pan = 0, tilt = 0, pan_rate = 0, tilt_rate = 0, speed = 1; bool spin = false, enable = false, home = false; uint8_t ring[3] = {}, arms[3] = {}; };
inline bool decode(const Frame& f, int address, int mode, double vmax, Look& o) {
    int i = address - 1; if (mode < 1 || mode > 2 || i < 0 || i + FOOTPRINT[mode] > f.len) return false;
    const uint8_t* c = f.data + i; o = Look(); const uint8_t *sp, *ct;
    if (mode == 1) {
        o.pan = ((c[0] << 8 | c[1]) - 32768) * (540.0 / 65536); o.tilt = ((c[2] << 8 | c[3]) - 32768) * (360.0 / 65536); sp = c + 4; ct = c + 5;
        for (int k = 0; k < 3; k++) { o.ring[k] = c[6]; o.arms[k] = c[7]; }
    } else {
        o.pan = ((c[0] << 16 | c[1] << 8 | c[2]) - 8388608) * (540.0 / 16777216); o.tilt = ((c[3] << 16 | c[4] << 8 | c[5]) - 8388608) * (360.0 / 16777216);
        auto rate = [&](int x) { return x == 0 || (x > 126 && x < 130) ? 0.0 : (x < 128 ? x - 127 : x - 128) / 127.0 * vmax; };      // 0 = stopped, so an all-zero universe stands still
        o.pan_rate = rate(c[6]); o.tilt_rate = rate(c[7]); o.spin = o.pan_rate != 0 || o.tilt_rate != 0; sp = c + 8; ct = c + 9;
        for (int k = 0; k < 3; k++) { o.ring[k] = c[10 + k] * c[13] / 255; o.arms[k] = c[14 + k] * c[17] / 255; }
    }
    o.speed = 1 - *sp / 255.0 * 0.99; o.enable = *ct >= 200; o.home = *ct >= 100 && *ct < 110;      // control at 0 = interlock open
    return true;
}
}  // namespace dmx
