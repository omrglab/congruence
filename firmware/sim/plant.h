// A whole head in software: the real network, base and yoke code around ideal motors, encoders, index sensor and RS-485 link.
// No belts, friction or torque limits: it checks logic, timing and latency, not mechanics.
#pragma once
#include "../core/head.h"
#include <vector>
namespace sim {
struct NullHw : head::Hw {
    struct Pkt { head::Peer to; std::vector<uint8_t> d; }; std::vector<Pkt> sent; uint8_t led[3][3] = {}; int saves = 0;
    void send(const head::Peer& to, const void* d, size_t n) override { sent.push_back({to, {(const uint8_t*)d, (const uint8_t*)d + n}}); }
    void leds(int z, uint8_t r, uint8_t g, uint8_t b) override { led[z][0] = r; led[z][1] = g; led[z][2] = b; }
    void identify(int) override {} bool save(const settings::Settings&) override { saves++; return true; } bool restart = false; void reboot() override { restart = true; }
};
struct Head {
    head::Net net; rt::Base base; rt::Yoke yoke; NullHw null; int64_t now = 0, yoke_off = 987654321; double yoke_ppm = 40;
    int64_t pan_steps = 0, tilt_steps = 0; double pan0, tilt0, enc_a = 211.3, enc_b = 77.7; bool link = true, enc_pan = true, enc_tilt = true, pump = false;
    struct Msg { int64_t at; link485::Setpoint sp; link485::Status st; bool up; }; std::vector<Msg> wire;
    explicit Head(int unit = 1, double p0 = 140, double t0 = -35, bool calibrated = true, head::Hw* hw = nullptr, const settings::Settings* old = nullptr) : pan0(p0), tilt0(t0) {
        settings::Settings s; s.v[settings::unit] = unit; if (calibrated) { s.v[settings::pan_cal] = enc_a; s.v[settings::tilt_cal] = enc_b; }
        if (old) s = *old;
        net.init(s, hw ? hw : &null, &base.in); base.init(s); yoke.init();
    }
    static double wrap(double a) { a = std::fmod(a, 360.0); return a < 0 ? a + 360 : a; }
    double pan() const { return pan0 + pan_steps / unit::PAN_SPD; }        // where the mirror really is
    double tilt() const { return tilt0 + tilt_steps / unit::TILT_SPD; }
    int64_t yclk(int64_t t) const { return (int64_t)(t * (1 + yoke_ppm * 1e-6)) + yoke_off; }
    void tick() {
        now += 250;
        for (size_t i = 0; i < wire.size();) if (wire[i].at <= now) {
            Msg m = wire[i]; wire.erase(wire.begin() + i); if (!link) continue;
            if (m.up) base.status(now, m.st); else { yoke.setpoint(yclk(m.at), m.sp); Msg r{}; r.at = m.at + 200; r.up = true; r.st = yoke.status(yclk(m.at), 0); wire.push_back(r); }
        } else i++;
        rt::Out o = base.tick(now, enc_pan, wrap(pan() * 7.5 + enc_a), wrap(pan()) < 8); pan_steps += o.steps; pump = o.pump;
        if (o.send) { Msg m{}; m.at = now + link485::SETPOINT_WIRE_US + 10; m.sp = o.sp; wire.push_back(m); }
        bool mot; tilt_steps += yoke.tick(yclk(now), enc_tilt, wrap(tilt() + enc_b), mot);
        net.poll(now, base.view);
    }
    void run(double s) { for (int64_t e = now + (int64_t)(s * 1e6); now < e;) tick(); }
};
}  // namespace sim
