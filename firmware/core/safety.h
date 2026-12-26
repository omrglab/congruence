// Encoder decode, homing maths and the laser interlock decision.
#pragma once
#include <cmath>
#include <cstdint>
namespace safety {
// MT6835 burst read: send A0 03, clock 4 bytes; b = those 4 bytes. (Layout + CRC as in the SimpleFOC driver: confirm on hardware.)
inline bool mt6835(const uint8_t b[4], double& deg) {
    uint8_t c = 0;
    for (int i = 0; i < 3; i++) { c ^= b[i]; for (int k = 0; k < 8; k++) c = c & 0x80 ? (c << 1) ^ 0x07 : c << 1; }
    if (c != b[3] || (b[2] & 0x07)) return false;   // bad CRC, or overspeed / weak field / undervoltage
    deg = (((uint32_t)b[0] << 13) | ((uint32_t)b[1] << 5) | (b[2] >> 3)) * (360.0 / 2097152.0);
    return true;
}
// Pan position at the index edge. 7.5:1 means the motor encoder reads cal or cal + 180 there, on alternate turns.
// The edge only has to be good to +-12 deg of pan; the encoder supplies the precision.
inline bool pan_at_index(double enc_deg, double cal_deg, double& pan_deg) {
    double e = std::remainder(enc_deg - cal_deg, 180.0);
    pan_deg = e / 7.5;
    return std::fabs(e) < 60.0;                    // further out = wrong calibration or a slipped pulley
}
struct Inputs {
    int64_t now_us, pan_enc_us, tilt_enc_us, link_us, command_us;    // last good reading of each
    double pan_err, tilt_err;                      // |commanded - encoder| at the mirror, deg
    bool pan_homed, tilt_homed, driver_fault, enable;
};
enum Fault : uint32_t { NOT_HOMED = 1, PAN_ENC = 2, TILT_ENC = 4, LINK = 8, FOLLOW = 16, DRIVER = 32, DISABLED = 64, COMMAND = 128 };
struct Interlock {
    double max_err = 0.5;                          // deg; one lost electrical cycle (4 full steps) is 0.96 pan, 1.44 tilt
    int64_t enc_us = 5000, link_us = 10000, cmd_us = 1000000, settle_us = 250000;
    uint32_t why = NOT_HOMED, latched = 0; int64_t good_since = -1;
    static bool late(int64_t now, int64_t t, int64_t lim) { return t < 0 || now < t || now - t > lim; }
    // true = position valid, keep the relay pump running. Written so that NaN or a missing timestamp opens the loop.
    bool update(const Inputs& i) {
        uint32_t w = 0;
        if (!(i.pan_homed && i.tilt_homed)) w |= NOT_HOMED;
        if (late(i.now_us, i.pan_enc_us, enc_us)) w |= PAN_ENC;
        if (late(i.now_us, i.tilt_enc_us, enc_us + link_us)) w |= TILT_ENC;
        if (late(i.now_us, i.link_us, link_us)) w |= LINK;
        if (late(i.now_us, i.command_us, cmd_us)) w |= COMMAND;
        if (!(std::fabs(i.pan_err) < max_err && std::fabs(i.tilt_err) < max_err)) w |= FOLLOW;
        if (i.driver_fault) w |= DRIVER;
        if (!i.enable) w |= DISABLED;
        // once homed, a lost position or a driver fault needs a re-home, not just a good reading
        if (!(w & NOT_HOMED)) latched |= w & (FOLLOW | DRIVER);
        why = w | latched;
        if (why) { good_since = -1; return false; }
        if (good_since < 0) good_since = i.now_us;
        return i.now_us - good_since >= settle_us;
    }
    void rehomed() { latched = 0; good_since = -1; }
};
}  // namespace safety
