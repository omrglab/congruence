// Whole-head tests on the simulated head: boot, both protocols, latency by rate, loss, takeover, interlock, fuzzing.
#include "../sim/plant.h"
#include <cstdio>
#include <functional>
#include <random>
#include <memory>
static int fails = 0;
#define CHECK(c, ...) do { bool k_ = (c); printf(k_ ? "ok   " : "FAIL "); printf(__VA_ARGS__); printf("\n"); fails += !k_; } while (0)
using namespace lmp; using Bytes = std::vector<uint8_t>; using sim::Head;
static std::mt19937 rng(7);
static double rnd() { return std::uniform_real_distribution<double>(0, 1)(rng); }
template <class T> static void put(Bytes& b, const T& x) { const uint8_t* p = (const uint8_t*)&x; b.insert(b.end(), p, p + sizeof x); }
static const head::Peer TD{{10, 0, 0, 2}, 5000}, DESK{{10, 0, 0, 3}, 6454};
static uint16_t seqn = 0;
static Bytes hdr(uint8_t type, int64_t t, int count = 1, int samples = 1, uint16_t session = 77) { Header h = make(type, session, ++seqn, t); h.count = count; h.samples = samples; Bytes b; put(b, h); return b; }
static Bytes motion_pkt(int64_t t, std::vector<std::pair<double, double>> s, int dt, bool en = true, uint16_t session = 77, int delay_us = 0) {
    Bytes b = hdr(MOTION, t, 1, (int)s.size(), session); b[16] = delay_us & 255; b[17] = delay_us >> 8; put(b, MotionHead{(uint16_t)dt, ANGLE, 0}); put(b, UnitHead{ALL, (uint8_t)en}); for (auto& q : s) { put(b, rt::to_turn(q.first)); put(b, rt::to_turn(q.second)); } return b; }
static Bytes art(int universe, uint8_t seq, const uint8_t* d, int n) { Bytes b(18 + n); memcpy(b.data(), "Art-Net", 8); b[9] = 0x50; b[11] = 14; b[12] = seq; b[14] = universe & 255; b[15] = universe >> 8; b[16] = n >> 8; b[17] = n; memcpy(&b[18], d, n); return b; }
static Bytes sacn(int universe, uint8_t seq, uint8_t prio, uint8_t cid, const uint8_t* d, int n, uint8_t opt = 0) {
    Bytes b(126 + n); b[1] = 0x10; memcpy(&b[4], "ASC-E1.17\0\0\0", 12); b[21] = 4; memset(&b[22], cid, 16); b[43] = 2; b[108] = prio; b[111] = seq; b[112] = opt; b[113] = universe >> 8; b[114] = universe; b[117] = 2; b[118] = 0xA1; b[122] = 1; b[123] = (n + 1) >> 8; b[124] = n + 1; memcpy(&b[126], d, n); return b; }
static void dmx18(uint8_t* c, double pan, double tilt, uint8_t ctl) { memset(c, 0, 18); uint32_t p = (uint32_t)llround(pan / 540 * 16777216 + 8388608), t = (uint32_t)llround(tilt / 360 * 16777216 + 8388608); c[0] = p >> 16; c[1] = p >> 8; c[2] = p; c[3] = t >> 16; c[4] = t >> 8; c[5] = t; c[6] = c[7] = 128; c[9] = ctl; }
static double mod(double a) { return std::fabs(std::remainder(a, 360.0)); }
static void nat(Head& h, const Bytes& b, const head::Peer& p = TD) { h.net.native(h.now, p, b.data(), b.size(), h.base.view); }
static std::unique_ptr<Head> ready(int unit = 1, double p0 = 140, double t0 = -35) { auto h = std::make_unique<Head>(unit, p0, t0); h->run(9.5); return h; }

// run `secs` of a stream; f(t) = path; deliver = how the packet is made. Sender clock is far from the head's.
static const int64_t SCLK = 5000000000LL;
static std::pair<double, double> path(double t) { return {20 * std::sin(2 * M_PI * 0.7 * t) + 8 * std::sin(2 * M_PI * 1.9 * t), 15 * std::sin(2 * M_PI * 0.9 * t + 1)}; }
struct Res { double lag_p, lag_t, err_p, err_t; };
static Res stream(Head& h, double hz, double jitter_ms, double loss, int samples, bool artnet, bool* armed_all = nullptr, int delay_us = 0) {
    struct D { int64_t at; Bytes b; }; std::vector<D> q; int64_t t0 = h.now, dt = llround(1e6 / hz); int k = 0; std::vector<double> P, T; uint8_t as = 0; bool ok = true;
    while (h.now < t0 + 7000000) {
        while (t0 + k * dt <= h.now) {
            int64_t ts = k * dt; std::vector<std::pair<double, double>> s; for (int i = samples - 1; i >= 0; i--) s.push_back(path((ts - i * dt) * 1e-6)); Bytes b;
            if (artnet) { uint8_t c[18]; dmx18(c, s.back().first, s.back().second, 255); if (!++as) as = 1; b = art(0, as, c, 18); } else b = motion_pkt(ts + SCLK, s, (int)dt, true, 77, delay_us);
            if (rnd() >= loss) q.push_back({t0 + ts + 300 + (int64_t)(rnd() * jitter_ms * 1000), b});
            k++; }
        for (size_t i = 0; i < q.size();) if (q[i].at <= h.now) { if (artnet) h.net.artnet(h.now, DESK, q[i].b.data(), q[i].b.size(), h.base.view); else nat(h, q[i].b); q.erase(q.begin() + i); } else i++;
        h.tick(); if (h.now > t0 + 4000000) { P.push_back(h.pan()); T.push_back(h.tilt()); ok &= h.pump; }
    }
    if (armed_all) *armed_all = ok;
    Res r{0, 0, 1e9, 1e9};
    for (int ax = 0; ax < 2; ax++) for (double lag = 0; lag < 0.08; lag += 0.0001) { double m = 0, s0 = (ax ? T : P)[0]; (void)s0; for (size_t i = 0; i < P.size(); i += 8) { double t = 4.0 + (i + 1) * 0.00025 - lag; auto w = path(t); double e = mod(ax ? T[i] - w.second : P[i] - w.first); if (e > m) m = e; } double& be = ax ? r.err_t : r.err_p; if (m < be) { be = m; (ax ? r.lag_t : r.lag_p) = lag * 1000; } }
    return r;
}
static void test_boot() {
    for (double p0 : {140.0, 3.0, -0.5, 359.0}) { Head h(1, p0, -35); double moved = h.pan(); h.run(9.5); moved = h.pan() - moved; CHECK(h.base.state == rt::RUN && mod(h.base.pan() - h.pan()) < 0.002 && mod(h.base.tilt_pos - h.tilt()) < 0.002 && moved < 372 && !h.pump, "boot from pan %.1f: homed, knows where it is, moved %.0f deg, interlock open", p0, moved); }
    Head u(1, 100, 20, false); u.run(9.5); CHECK(u.base.state == rt::UNCALIBRATED && !u.pump, "uncalibrated head refuses to run");
    Bytes c = hdr(CTRL, 0); put(c, CtrlRec{ALL, OP_CAL_PAN, 0}); nat(u, c); u.run(9.5);
    double jog = 0; for (int i = 0; i < 1500; i++) { jog = u.enc_b - 0.0; nat(u, motion_pkt(i * 1000, {{0, jog}}, 1000)); u.run(0.001); }      // jog on the raw encoder angle until vertical
    bool open = !u.pump; c = hdr(CTRL, 0); put(c, CtrlRec{ALL, OP_CAL_TILT, 0}); nat(u, c); u.run(1.5); CHECK(open && u.base.state == rt::RUN && u.yoke.state == rt::RUN && mod(u.base.pan() - u.pan()) < 0.01 && mod(u.base.tilt_pos - u.tilt()) < 0.01 && std::fabs(u.net.cfg[settings::pan_cal] - u.enc_a) < 0.5, "calibration over the network: pan, then tilt (off by %.4f / %.4f deg)", mod(u.base.pan() - u.pan()), mod(u.base.tilt_pos - u.tilt()));
}
static void test_rates() {
    struct R { double hz, j; int n; double loss; bool art; double lim = 0.05; int delay = 0; bool coast = true; } rs[] = {{44, 2, 1, 0, true, 0.1}, {60, 2, 1, 0, false}, {120, 2, 1, 0, false}, {240, 1, 1, 0, false}, {240, 2, 4, 0, false}, {240, 2, 4, 0.01, false}, /* design case: fixed 8 ms buffer, then 1 % of frames never made */ {240, 2, 4, 0, false, 0.03, 8000}, {240, 2, 1, 0.01, false, 0.05, 8000}, {240, 2, 1, 0.01, false, 9, 8000, false}, {500, 1, 1, 0, false}, {1000, 1, 1, 0, false}, {1000, 0.2, 1, 0, false}, {1000, 1, 1, 0.02, false, 0.05, 5000}, {1000, 1, 4, 0.02, false, 0.03, 5000}};
    for (auto& r : rs) { auto h = ready(); h->base.sp.coast_us = h->base.st.coast_us = r.coast ? 10000 : 0; bool a; Res x = stream(*h, r.hz, r.j, r.loss, r.n, r.art, &a, r.delay); CHECK(a && x.err_p < r.lim && x.err_t < r.lim && std::fabs(x.lag_p - x.lag_t) < 0.4, "%s %4.0f Hz, jitter %.1f ms, loss %.0f%%, %d sample(s): latency pan %.1f / tilt %.1f ms, path error %.4f / %.4f deg, buffer %.1f ms%s%s", r.art ? "Art-Net" : "native ", r.hz, r.j, r.loss * 100, r.n, x.lag_p, x.lag_t, x.err_p, x.err_t, h->base.view.delay / 1000.0, r.delay ? " fixed" : "", r.coast ? "" : ", COASTING OFF for comparison"); }
}
static void test_safety() {
    auto feed = [](Head& h, double s, bool en, int64_t& t) { for (int64_t e = h.now + (int64_t)(s * 1e6); h.now < e; t += 1000) { nat(h, motion_pkt(t, {{10, 5}}, 1000, en)); h.run(0.001); } };
    auto opens = [](Head& h, double lim) { int64_t t = h.now; while (h.pump && h.now < t + (int64_t)(lim * 1e6)) h.tick(); return h.pump ? -1.0 : (h.now - t) / 1000.0; };
    int64_t t = 0; auto h = ready(); feed(*h, 1, false, t); CHECK(!h->pump, "no enable flag: interlock stays open"); feed(*h, 1, true, t); CHECK(h->pump, "enable flag: interlock closes");
    double ms = opens(*h, 3); CHECK(ms > 900 && ms < 1010, "sender dies: interlock opens after %.0f ms", ms);
    feed(*h, 1, true, t); CHECK(h->pump, "sender returns: closes again"); h->link = false; ms = opens(*h, 1); CHECK(ms > 0 && ms < 15, "yoke link cut: opens after %.1f ms", ms); h->link = true; feed(*h, 1, true, t); CHECK(h->pump, "link back: closes again");
    h->enc_tilt = false; ms = opens(*h, 1); CHECK(ms > 0 && ms < 25, "tilt encoder dead: opens after %.1f ms", ms); h->enc_tilt = true; feed(*h, 1, true, t); CHECK(h->pump, "encoder back: closes again");
    h->tilt0 += 1.44; ms = opens(*h, 1); CHECK(ms >= 0 && ms < 5, "tilt loses steps: opens after %.2f ms", ms); feed(*h, 1, true, t); CHECK(!h->pump, "stays open");
    Bytes c = hdr(CTRL, 0); put(c, CtrlRec{ALL, OP_HOME, 0}); nat(*h, c); h->run(0.1); feed(*h, 11, true, t); CHECK(h->pump && mod(h->tilt() - 5) < 0.01 && mod(h->pan() - 10) < 0.01, "home command: recovers, aims at %.3f / %.3f (asked 10 / 5)", std::remainder(h->pan(), 360), std::remainder(h->tilt(), 360));
    c = hdr(SET, 0); put(c, SetRec{1, settings::vmax, 100}); nat(*h, c); CHECK(h->net.cfg[settings::vmax] == 360, "settings refused while the interlock is closed");
    c = hdr(CTRL, 0); put(c, CtrlRec{ALL, OP_STOP, 0}); nat(*h, c, DESK); ms = opens(*h, 1); CHECK(ms >= 0 && ms < 2, "stop from any computer: opens after %.2f ms", ms);
    h->run(0.01); feed(*h, 1, true, t); bool held = !h->pump && (h->base.view.why & 256); feed(*h, 0.1, false, t); feed(*h, 1, true, t); CHECK(held && h->pump, "stop holds while the show keeps sending enable; off and on again releases it");
}
static void test_dropout() {      // sender dies in mid-move, and jumps between far targets with a packet missing after the jump
    auto h = ready(); int64_t t = 0; double p = 0, top = -1e9; for (int i = 0; i < 480; i++, t += 4167) { p = i < 240 ? 0 : (i - 240) * 100 * 0.004167; nat(*h, motion_pkt(t, {{p, 0}}, 4167)); h->run(0.004167); }
    for (int i = 0; i < 2000; i++) { h->tick(); top = std::fmax(top, h->pan()); } double turn = std::round((h->pan() - p) / 360) * 360; CHECK(mod(h->pan() - p) < 0.01 && top - turn - p < 2.5, "sender dies at 100 deg/s: settles on the last commanded point, %.2f deg past it on the way", top - turn - p);
    auto k = ready(); t = 0; double hi = -1e9; for (int i = 0; i < 720; i++, t += 4167) { if (i != 481 && i != 482) nat(*k, motion_pkt(t, {{i < 480 ? 0.0 : 60.0, 0}}, 4167)); k->run(0.004167); if (i > 480) hi = std::fmax(hi, k->base.tgt_p); } CHECK(hi - k->base.tgt_p < 9 && mod(k->pan() - 60) < 0.01, "60 deg jump with two frames missing: no runaway (target %.2f deg over at most)", hi - k->base.tgt_p);
}
static void test_sources() {
    auto h = ready(); uint8_t c[18]; uint8_t s = 0; int64_t t = 0; auto a = [&](double sec, double pan, bool sync = false) { for (int i = 0; i < sec * 40; i++) { dmx18(c, pan, 0, 255); if (!++s) s = 1; Bytes b = art(0, s, c, 18); h->net.artnet(h->now, DESK, b.data(), b.size(), h->base.view); if (sync) { uint8_t y[14] = "Art-Net"; y[9] = 0x52; y[11] = 14; h->net.artnet(h->now, DESK, y, 14, h->base.view); } h->run(0.025); } };
    auto e = [&](double sec, double pan, uint8_t cid, uint8_t pr, uint8_t opt = 0) { for (int i = 0; i < sec * 40; i++) { dmx18(c, pan, 0, 255); s++; Bytes b = sacn(1, s, pr, cid, c, 18, opt); h->net.sacn(h->now, b.data(), b.size()); h->run(0.025); } };
    auto at = [&](double p) { return mod(h->pan() - p) < 0.01; };
    a(2, 30); CHECK(at(30) && h->pump, "Art-Net drives the head"); a(2, 35, true); CHECK(at(35), "with ArtSync too"); e(2, 50, 1, 100); CHECK(at(50) && h->net.src == head::SACN, "sACN takes over"); a(1, 30); CHECK(at(50), "Art-Net then ignored");
    e(1, 60, 2, 90); CHECK(at(50), "lower-priority sACN source ignored"); e(2, 60, 2, 150); CHECK(at(60), "higher-priority sACN source takes over");
    for (int i = 0; i < 1500; i++, t += 1000) { nat(*h, motion_pkt(t, {{-40, 0}}, 1000)); if (i % 25 == 0) { dmx18(c, 60, 0, 255); s++; Bytes b = sacn(1, s, 150, 2, c, 18); h->net.sacn(h->now, b.data(), b.size()); } h->run(0.001); } CHECK(at(-40) && h->pump, "native protocol takes over from sACN while it keeps sending");
    for (int i = 0; i < 100; i++) { nat(*h, motion_pkt(t, {{90, 0}}, 1000, true, 99), DESK); h->run(0.001); } CHECK(at(-40), "second native sender ignored");
    e(4, 60, 2, 150); CHECK(at(60), "native sender gone: sACN gets it back"); Bytes b = sacn(1, ++s, 150, 2, c, 18, 0x40); h->net.sacn(h->now, b.data(), b.size()); h->run(0.01); CHECK(h->net.src == head::NONE && !h->pump, "sACN 'stream ended': released, interlock open");
    memset(c, 0, 18); b = art(0, 0, c, 18); for (int i = 0; i < 80; i++) { h->net.artnet(h->now, DESK, b.data(), b.size(), h->base.view); h->run(0.025); } CHECK(!h->pump && std::fabs(h->base.vp) < 1e-9, "all-zero DMX: interlock open, not spinning");
    uint8_t p[14] = "Art-Net"; p[9] = 0x20; p[11] = 14; h->null.sent.clear(); h->net.artnet(h->now, DESK, p, 14, h->base.view); CHECK(h->null.sent.size() == 1 && h->null.sent[0].d.size() == 239 && h->null.sent[0].d[9] == 0x21, "answers ArtPoll");
}
static void test_modes() {
    auto a = ready(1, 140, -35), b = ready(2, 20, 80); int64_t t = 1000000; Bytes c = hdr(CUE, t); put(c, CueRec{ALL, 1, ANGLE, 0, rt::to_turn(75), rt::to_turn(-20), 0, (uint64_t)t + 900000}); double pa = 1, pb = 1; 
    for (int i = 0; i < 1500; i++) { if (i == 0) { nat(*a, c); nat(*b, c); } else { Bytes k = hdr(KEEP, t + i * 1000); k.push_back(ALL); k.push_back(1); nat(*a, k); nat(*b, k); } a->run(0.001); b->run(0.001); if (i == 930) { pa = std::fmax(mod(a->pan() - 75), mod(a->tilt() + 20)); pb = std::fmax(mod(b->pan() - 75), mod(b->tilt() + 20)); } }
    CHECK(pa < 0.02 && pb < 0.02 && a->pump, "timed cue: two heads from different places land together (off %.4f / %.4f deg, 30 ms after the end time)", pa, pb);
    double p0 = a->pan(); for (int i = 0; i < 2000; i++) { Bytes k = hdr(SPIN, t + 2000000 + i * 1000); put(k, SpinRec{1, 1, 0, 180000, -90000}); nat(*a, k); if (i == 1000) p0 = a->pan(); a->run(0.001); } CHECK(std::fabs(a->pan() - p0 - 180) < 0.5, "spin: 180 deg/s asked, %.2f measured", a->pan() - p0);
    int64_t T = t + 5000000; for (int i = 0; i < 1500; i++) { nat(*a, motion_pkt(T + i * 1000, {{30, 0}}, 1000)); a->run(0.001); } CHECK(mod(a->pan() - 30) < 0.01, "sender clock jumps 1 s after a spin: resyncs, back to angles, no unwinding");
    // points: reflect the beam off the real mirror and see where it lands
    auto h = ready(); auto set = [&](int k, double v) { Bytes s = hdr(SET, 0); put(s, SetRec{ALL, (uint8_t)k, v}); nat(*h, s); h->run(0.001); };
    set(settings::head_x, 1500); set(settings::head_y, 200); set(settings::head_z, 900); set(settings::head_yaw, 25); set(settings::head_pitch, 3); set(settings::head_roll, -4); set(settings::laser_x, -2000); set(settings::laser_y, -8000); set(settings::laser_z, 2500);
    double worst = 0; for (int k = 0; k < 40; k++) { aim::V tg{rnd() * 20000 - 10000, -3000 - rnd() * 20000, rnd() * 8000};
        for (int i = 0; i < 1200; i++) { T += 1000; Bytes m = hdr(MOTION, T + 9000000); put(m, MotionHead{1000, POINT, 0}); put(m, UnitHead{ALL, 1}); put(m, (int32_t)llround(tg.x * 100)); put(m, (int32_t)llround(tg.y * 100)); put(m, (int32_t)llround(tg.z * 100)); nat(*h, m); h->run(0.001); }
        aim::V L{-2000, -8000, 2500}, H = h->net.pose.pos, in = aim::unit(H - L), n = h->net.pose.to_world(aim::normal(h->pan(), h->tilt())), out = in - n * (2 * aim::dot(in, n)), to = tg - H; double d = aim::dot(to, out); aim::V miss = to - out * d; double m = std::sqrt(aim::dot(miss, miss)); if (d < 0) m = 1e9; if (m > worst) worst = m; }
    CHECK(worst < 5, "3D points: 40 random targets up to 25 m away, worst miss %.2f mm (perfect geometry)", worst);
}
static void test_fuzz() {
    auto h = ready(); int64_t t = 0; for (int i = 0; i < 300000; i++) { Bytes b; int k = rng() % 6; uint8_t c[18]; dmx18(c, 0, 0, 0);
        if (k == 0) b = motion_pkt(t += 1000, {{1, 2}, {3, 4}}, 500); else if (k == 1) { b = hdr(CUE, t); put(b, CueRec{ALL, 1, POINT, 0, 1, 2, 3, 4}); } else if (k == 2) b = art(0, i, c, 18); else if (k == 3) b = sacn(1, i, 100, 1, c, 18); else { b.resize(rng() % 300); for (auto& x : b) x = rng(); if (b.size() > 20) { b[0] = 'L'; b[1] = 'M'; b[2] = 1; b[3] = rng() % 10; } }
        for (int n = rng() % 4; n--;) if (b.size()) b[rng() % b.size()] = rng();
        if (rng() % 4 == 0) b.resize(rng() % (b.size() + 1));
        uint8_t* ex = (uint8_t*)malloc(b.size() ? b.size() : 1); if (b.size()) memcpy(ex, b.data(), b.size()); h->net.native(h->now, TD, ex, b.size(), h->base.view); h->net.artnet(h->now, DESK, ex, b.size(), h->base.view); h->net.sacn(h->now, ex, b.size()); free(ex); if (i % 8 == 0) h->tick(); h->null.sent.clear(); }
    CHECK(std::isfinite(h->pan()) && std::isfinite(h->tilt()) && std::isfinite(h->base.ax.out), "300000 damaged packets: no crash, angles still finite");
}
int main() { test_boot(); test_rates(); test_safety(); test_dropout(); test_sources(); test_modes(); test_fuzz(); printf("\n%s: %d failed\n", fails ? "FAIL" : "ALL PASS", fails); return fails != 0; }
