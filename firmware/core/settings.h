// Every setting is one double with a key number, so the network tools, web page and storage share one table.
#pragma once
#include <cmath>
#include <cstdint>
#include <cstring>
#include "link.h"
namespace settings {
#define LM_SETTINGS(X) \
    /* key            default   min      max      */ \
    X(unit,            1,       1,       250) \
    X(ip_a,            192,     0,       255)  X(ip_b, 168, 0, 255)  X(ip_c, 10, 0, 255)  X(ip_d, 0, 0, 255)   /* d 0 = 100 + unit */ \
    X(mask_bits,       24,      8,       30) \
    X(artnet_universe, 0,       0,       32767) \
    X(sacn_universe,   1,       1,       63999) \
    X(dmx_address,     1,       1,       512) \
    X(dmx_mode,        2,       1,       2) \
    X(pan_cal,        -1,      -1,       360)      /* motor encoder at the index edge, -1 = not calibrated */ \
    X(tilt_cal,       -1,      -1,       360)      /* tilt encoder with the mirror vertical, -1 = not calibrated */ \
    X(pan_offset,      0,      -180,     180)  X(tilt_offset, 0, -180, 180) \
    X(pan_sign,        1,      -1,       1)    X(tilt_sign, 1, -1, 1) \
    X(pan_enc_sign,    1,      -1,       1)    X(tilt_enc_sign, 1, -1, 1) \
    X(vmax,            360,     1,       540)  X(amax, 8594, 100, 14324) \
    X(pan_hz,          81,      0,       400)  X(tilt_hz, 137, 0, 400)  X(zeta, 0.02, 0, 0.5) \
    X(pan_box_ms,      12,      0.25,    30)   X(tilt_box_ms, 8, 0.25, 30) \
    X(pan_amps,        1.4,     0.1,     1.4)  X(tilt_amps, 1.4, 0.1, 1.4) \
    X(max_err,         0.5,     0.05,    5) \
    X(cmd_timeout_ms,  1000,    20,      5000) \
    X(delay_min_us,    0,       0,       60000) \
    X(head_x, 0, -1e5, 1e5) X(head_y, 0, -1e5, 1e5) X(head_z, 0, -1e5, 1e5)            /* mm, world */ \
    X(head_yaw, 0, -360, 360) X(head_pitch, 0, -360, 360) X(head_roll, 0, -360, 360) \
    X(laser_x, 0, -1e6, 1e6) X(laser_y, -5000, -1e6, 1e6) X(laser_z, 0, -1e6, 1e6) \
    X(ring_leds,       45,      0,       144)
enum Key : uint8_t {
#define X(n, d, lo, hi) n,
    LM_SETTINGS(X)
#undef X
    COUNT
};
struct Info { const char* name; double def, lo, hi; };
inline const Info& info(int k) {
    static const Info t[] = {
#define X(n, d, lo, hi) {#n, d, lo, hi},
        LM_SETTINGS(X)
#undef X
    };
    return t[k];
}
struct Settings {
    uint32_t magic = 0x4C4D5331; double v[COUNT]; uint16_t crc = 0;
    Settings() { defaults(); }
    void defaults() { for (int k = 0; k < COUNT; k++) v[k] = info(k).def; }
    double operator[](Key k) const { return v[k]; }
    bool set(int k, double x) {
        if (k < 0 || k >= COUNT || !(x >= info(k).lo && x <= info(k).hi)) return false;      // also rejects NaN
        const char* n = info(k).name; size_t l = strlen(n);
        if (l > 5 && !strcmp(n + l - 5, "_sign") && std::fabs(x) != 1) return false;
        v[k] = x; return true;
    }
    uint16_t sum() const { return link485::crc16((const uint8_t*)v, sizeof v) ^ COUNT; }      // a new table size also invalidates old flash
    void seal() { crc = sum(); }
    bool valid() const { return magic == 0x4C4D5331 && crc == sum(); }
};
}  // namespace settings
