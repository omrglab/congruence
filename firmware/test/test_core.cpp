// PC tests of the core. Axis plant = 2nd-order belt mode driven by the real microstep output. Build: see README.
#include "../core/motion.h"
#include "../core/unit.h"
#include "../core/link.h"
#include "../core/safety.h"
#include "../core/leds.h"
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <algorithm>
using namespace motion;
static int fails = 0;
#define CHECK(c, ...) do { bool ok_ = (c); if (!ok_) fails++; printf("%s ", ok_ ? "ok  " : "FAIL"); printf(__VA_ARGS__); printf("\n"); } while (0)

struct Plant { double w, z, x, v = 0; void step(double u, double du) { const int S = 10; double h = DT / S;
    for (int i = 0; i < S; i++) { double a = w * w * (u - x) + 2 * z * w * (du - v); v += a * h; x += v * h; } } };
struct Res { double t_cmd, t_settle, resid50, vmax, amax; bool exact; };

static Res move(double spd, double hz_model, double hz_true, double dist, bool shaped, double start = 0) {
    const double box = spd == unit::PAN_SPD ? unit::PAN_BOX_MS : unit::TILT_BOX_MS;
    Axis a; a.init(start, spd, shaped ? hz_model : 0, unit::ZETA, shaped ? box : 0);
    Plant pl{2 * M_PI * hz_true, unit::ZETA, start};
    std::vector<double> y; double lu = start, lo = start, lv = 0, vm = 0, am = 0; int done = 0; int64_t sum = a.steps;
    for (int i = 0; i < TICK_HZ * 2; i++) {
        sum += a.tick(start + dist);
        double u = sum / spd; pl.step(u, (u - lu) / DT); lu = u; y.push_back(pl.x);
        double v = (a.out - lo) / DT; vm = std::max(vm, std::fabs(v)); am = std::max(am, std::fabs(v - lv) / DT); lo = a.out; lv = v;
        if (std::fabs(a.f.p - start - dist) > 1e-6) done = i;
    }
    int last = 0; double r = 0; double goal = llround((start + dist) * spd) / spd;
    int stop = done + (shaped ? (int)(box * 1e-3 * TICK_HZ + a.zv.lag) : 0);
    for (int i = 0; i < (int)y.size(); i++) { double e = std::fabs(y[i] - goal); if (e > 0.005) last = i; if (i > stop + TICK_HZ / 20) r = std::max(r, e); }
    return {done * DT, last * DT, r, vm, am, sum == llround((start + dist) * spd)};
}

static void test_moves() {
    struct A { const char* n; double spd, hz, dist; } ax[] = {{"pan", unit::PAN_SPD, unit::PAN_HZ, 180}, {"tilt", unit::TILT_SPD, unit::TILT_HZ, 90}};
    for (auto& x : ax) {
        CHECK(1 / x.spd <= 0.005, "%s microstep %.5f deg (spec 0.005)", x.n, 1 / x.spd);
        Res raw = move(x.spd, x.hz, x.hz, x.dist, false);
        printf("     %s %.0f deg UNSHAPED: settled %.0f ms, residual 50 ms after stop %.4f deg\n", x.n, x.dist, raw.t_settle * 1e3, raw.resid50);
        for (double err : {0.0, 0.1, -0.1, 0.2, -0.2}) {
            Res r = move(x.spd, x.hz, x.hz * (1 + err), x.dist, true);
            CHECK(r.exact && r.resid50 <= 0.005, "%s %.0f deg, belt mode %+.0f%% off: settled %.0f ms, residual %.4f deg", x.n, x.dist, err * 100, r.t_settle * 1e3, r.resid50);
            CHECK(r.vmax <= 360.01 && r.amax <= 8594 * 1.001, "%s limits: %.1f deg/s, %.0f deg/s2", x.n, r.vmax, r.amax);
        }
        Res far = move(x.spd, x.hz, x.hz, -7, true, 360.0 * 100000);
        CHECK(far.exact && far.resid50 <= 0.005, "%s after 100000 turns: residual %.4f deg", x.n, far.resid50);
    }
}
static void test_random_targets() {                 // target changes mid-move at random: limits must still hold, and it must land
    srand(1); Axis a; a.init(0, unit::PAN_SPD, unit::PAN_HZ, unit::ZETA, unit::PAN_BOX_MS);
    double t = 0, lo = 0, lv = 0, vm = 0, am = 0; int32_t nm = 0; int64_t s = 0;
    for (int i = 0; i < TICK_HZ * 60; i++) {
        if (rand() % 400 == 0) t = nearest(rand() % 3600 / 10.0, a.f.p);
        int32_t n = a.tick(t); s += n; nm = std::max(nm, (int32_t)std::abs(n));
        double v = (a.out - lo) / DT; vm = std::max(vm, std::fabs(v)); am = std::max(am, std::fabs(v - lv) / DT); lo = a.out; lv = v;
    }
    for (int i = 0; i < TICK_HZ; i++) s += a.tick(t);
    CHECK(vm <= 360.01 && am <= 8594 * 1.001, "60 s random targets: %.1f deg/s, %.0f deg/s2, max %d steps/tick", vm, am, nm);
    CHECK(s == llround(t * unit::PAN_SPD), "random targets: no step drift");
}
static void test_stream() {                         // 60 Hz sine with network jitter -> tracking error and latency
    for (bool pan : {true, false}) for (double hz : {60.0, 44.0}) {
        srand(2); Stream st; st.delay_us = (int64_t)(1e6 / hz) + 4000;
        Axis a; pan ? a.init(0, unit::PAN_SPD, unit::PAN_HZ, unit::ZETA, unit::PAN_BOX_MS) : a.init(0, unit::TILT_SPD, unit::TILT_HZ, unit::ZETA, unit::TILT_BOX_MS);
        auto path = [](double t) { return 20 * (1 - std::cos(2 * M_PI * 0.5 * t)); };
        std::vector<std::pair<int64_t, int64_t>> net; for (int k = 0; k < 6 * hz; k++) { int64_t t = (int64_t)(k * 1e6 / hz); net.push_back({t + rand() % 4000, t}); }
        std::vector<double> o; size_t j = 0;
        for (int i = 0; i < TICK_HZ * 6; i++) { int64_t now = i * 250LL; while (j < net.size() && net[j].first <= now) { st.push(net[j].second, path(net[j].second * 1e-6)); j++; }
            double p = 0, v = 0; st.sample(now, p, v); a.tick(p, v); o.push_back(a.out); }
        double best = 1e9; int lat = 0;
        for (int d = 0; d < 400; d++) { double m = 0; for (int i = TICK_HZ; i < TICK_HZ * 5; i++) m = std::max(m, std::fabs(o[i] - path((i - d) * DT))); if (m < best) { best = m; lat = d; } }
        CHECK(lat * DT <= (hz > 50 ? 0.030 : 0.040), "%s stream %.0f Hz + 4 ms jitter: latency %.1f ms, path error %.4f deg", pan ? "pan" : "tilt", hz, lat * DT * 1e3, best);
        CHECK(st.stale(7000000) && !st.push(0, 1), "stream %.0f Hz: goes stale, rejects old packets", hz);
    }
}
static void test_link() {
    srand(3); link485::Decoder d; int good = 0, wrong = 0, sent = 20000, hurt = 0, clean = 0;
    for (int k = 0; k < sent; k++) {
        uint8_t p[48], w[link485::MAX_WIRE]; size_t n = rand() % 49; for (size_t i = 0; i < n; i++) p[i] = rand() % 4 ? rand() : 0;
        size_t m = link485::encode(1, k, p, n, w); bool h = k % 5 == 0; if (h) { w[rand() % m] ^= 1 << (rand() % 8); hurt++; } else clean++;
        for (size_t i = 0; i < m; i++) if (d.feed(w[i])) { if (d.len == n && d.seq == (uint8_t)k && !memcmp(d.payload, p, n)) good++; else wrong++; }
    }
    CHECK(wrong == 0, "link: %d frames, %d corrupted, %d wrong frames accepted", sent, hurt, wrong);
    CHECK(good >= clean - hurt, "link: %d of %d clean frames received (a hit on the end byte also costs the next one)", good, clean);
    CHECK(link485::crc16((const uint8_t*)"123456789", 9) == 0x29B1, "crc16 reference value");
    for (int i = 0; i < 2000000; i++) d.feed(rand());
    CHECK(true, "link: 2 MB of noise survived, %u bad", d.bad);
}
static void test_safety() {
    using namespace safety; double pan; bool ok = true;
    for (double off = -7; off <= 7; off += 0.5) for (int turn = 0; turn < 4; turn++) {
        double enc = std::fmod((off + turn * 360) * 7.5 + 123.4 + 36000, 360.0);
        ok &= pan_at_index(enc, 123.4, pan) && std::fabs(pan - off) < 1e-9; }
    CHECK(ok, "homing: pan recovered exactly at the index on every turn, edge off by up to 7 deg");
    CHECK(!pan_at_index(123.4 + 80, 123.4, pan), "homing: rejects a slipped pulley");
    uint32_t raw = 1234567; uint8_t b[4] = {(uint8_t)(raw >> 13), (uint8_t)(raw >> 5), (uint8_t)(raw << 3), 0}; uint8_t c = 0; double deg;
    for (int i = 0; i < 3; i++) { c ^= b[i]; for (int k = 0; k < 8; k++) c = c & 0x80 ? (c << 1) ^ 7 : c << 1; } b[3] = c;
    CHECK(mt6835(b, deg) && std::fabs(deg - raw * 360.0 / 2097152) < 1e-9, "encoder frame decodes"); b[1] ^= 4; CHECK(!mt6835(b, deg), "encoder bad CRC rejected");
    auto good = [](int64_t t) { return Inputs{t, t, t, t, t, 0.01, 0.01, true, true, false, true}; };
    auto armed = [&](Interlock& k) { bool r = false; for (int64_t t = 0; t <= 300000; t += 250) r = k.update(good(t)); return r; };
    Interlock k; CHECK(!k.update(good(0)), "interlock: open at first good reading"); CHECK(armed(k), "interlock: closes after 250 ms good");
    struct T { const char* n; void (*f)(Inputs&); bool latch; } ts[] = {
        {"not homed", [](Inputs& i) { i.pan_homed = false; }, false}, {"pan encoder silent", [](Inputs& i) { i.pan_enc_us -= 6000; }, false},
        {"tilt encoder silent", [](Inputs& i) { i.tilt_enc_us -= 16000; }, false}, {"yoke link lost", [](Inputs& i) { i.link_us -= 11000; }, false},
        {"no command 1 s", [](Inputs& i) { i.command_us = -1; }, false}, {"lost steps", [](Inputs& i) { i.tilt_err = -0.9; }, true},
        {"NaN error", [](Inputs& i) { i.pan_err = NAN; }, true}, {"driver fault", [](Inputs& i) { i.driver_fault = true; }, true}, {"disabled", [](Inputs& i) { i.enable = false; }, false}};
    for (auto& t : ts) { Interlock x; armed(x); Inputs i = good(301000); t.f(i); bool open = !x.update(i), back = false; for (int64_t u = 301250; u < 700000; u += 250) back = x.update(good(u));
        CHECK(open && back == !t.latch, "interlock: %-20s opens at once, %s", t.n, t.latch ? "stays open until re-homed" : "recovers after 250 ms"); }
}
static void test_leds() {
    auto watts = [](uint32_t c, int n) { return n * leds::PER_CHANNEL * ((c >> 16 & 255) + (c >> 8 & 255) + (c & 255)) / 255.0; }; double most = 0, arms = 0; bool dim = true;
    for (uint32_t c = 0; c < 0x1000000; c += 0x10307) { uint32_t q = leds::limit(c, 45, leds::RING_W); most = std::max(most, watts(q, 45)); arms = std::max(arms, watts(leds::limit(c, leds::ARM_LEDS, leds::ARM_W), leds::ARM_LEDS)); if (watts(c, 45) <= leds::RING_W && q != c) dim = false; }
    CHECK(most <= leds::RING_W && arms <= leds::ARM_W && dim, "LED power: ring at most %.2f W, each arm %.2f W, dim colours unchanged", most, arms);
}
int main() { test_moves(); test_random_targets(); test_stream(); test_link(); test_safety(); test_leds(); printf("\n%s: %d failed\n", fails ? "FAIL" : "ALL PASS", fails); return fails != 0; }
