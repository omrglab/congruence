// Motion core: portable C++17, no hardware calls. Same code runs on the RP2350 and in the PC tests.
// setpoints -> fixed-delay interpolation -> time-optimal follower (speed + accel limits) -> box filter (jerk limit)
//           -> ZV shaper (cancels the belt mode) -> whole microsteps per tick
#pragma once
#include <cmath>
#include <cstdint>
#include <cstddef>

namespace motion {
constexpr int TICK_HZ = 4000;
constexpr double DT = 1.0 / TICK_HZ;

struct Limits { double vmax, amax; };              // deg/s, deg/s2 at the mirror

// Discrete time-optimal tracker (Han). Lands on the target without chatter.
inline double fhan(double x1, double x2, double r, double h) {
    double d = r * h * h, a0 = h * x2, y = x1 + a0;
    double a1 = std::sqrt(d * (d + 8 * std::fabs(y)));
    double a2 = a0 + (y > 0 ? 1 : y < 0 ? -1 : 0) * (a1 - d) / 2;
    double a = std::fabs(y) < d ? a0 + y : a2;
    return std::fabs(a) <= d ? -r * a / d : (a > 0 ? -r : r);
}

struct Follower {
    double p = 0, v = 0;
    void reset(double pos) { p = pos; v = 0; }
    double step(double target, double vtarget, const Limits& L) {
        double a = fhan(p - target, v - vtarget, L.amax, DT);
        double vn = v + a * DT;
        if (vn > L.vmax) vn = L.vmax;
        if (vn < -L.vmax) vn = -L.vmax;
        p += v * DT;                                // same discretisation fhan assumes
        v = vn;
        return p;
    }
};

// Ring of recent positions, shared by the two filters. Values are kept relative to `ref`, so endless rotation loses no precision.
template <size_t N> struct Delay {
    double b[N] = {}; size_t i = 0;
    void reset(double x) { for (auto& e : b) e = x; }
    void push(double x) { i = (i + 1) % N; b[i] = x; }
    double at(size_t k) const { return b[(i + N - k) % N]; }
};

template <size_t MAXN> struct BoxFilter {           // moving average = jerk limit; exact at rest (sum recomputed once per wrap)
    Delay<MAXN> d; size_t n = 1, k = 0; double sum = 0;
    void reset(double x, size_t len) { n = len < 1 ? 1 : len >= MAXN ? MAXN - 1 : len; d.reset(x); sum = x * n; k = 0; }
    double step(double x) {
        double old = d.at(n - 1);
        d.push(x); sum += x - old;
        if (++k >= MAXN) { k = 0; sum = 0; for (size_t j = 0; j < n; j++) sum += d.at(j); }
        return sum / n;
    }
};

template <size_t MAXN> struct ZvShaper {            // two impulses half a vibration period apart
    Delay<MAXN> d; double a1 = 1, lag = 0;
    void reset(double x) { d.reset(x); }
    void tune(double hz, double zeta) {
        if (hz <= 0) { a1 = 1; lag = 0; return; }
        double s = std::sqrt(1 - zeta * zeta), K = std::exp(-zeta * M_PI / s);
        a1 = 1 / (1 + K); lag = TICK_HZ / (2 * hz * s);
        if (lag > MAXN - 2) lag = MAXN - 2;
    }
    double step(double x) {
        d.push(x);
        size_t k = (size_t)lag; double f = lag - k;
        return a1 * x + (1 - a1) * ((1 - f) * d.at(k) + f * d.at(k + 1));
    }
};

// Live setpoints with sender timestamps (us, already in local time), replayed a fixed delay later: network jitter does not reach the motor.
// 256 points = 256 ms at 1000 Hz.
struct Stream {
    static constexpr int N = 256; static constexpr double COAST_VMAX = 540; int64_t coast_us = 10000;
    struct P { int64_t t; double p, v; } q[N]; int head = 0, n = 0; int64_t delay_us = 20000, stale_us = 100000;
    P& at(int i) { return q[(head + i) % N]; }
    const P& at(int i) const { return q[(head + i) % N]; }
    void clear() { n = 0; }
    bool push(int64_t t, double p) {                // rejects late / duplicate packets
        if (n && t <= at(n - 1).t) return false;
        double v = n ? (p - at(n - 1).p) / ((t - at(n - 1).t) * 1e-6) : 0;
        if (n == N) { head = (head + 1) % N; n--; }
        n++; at(n - 1) = {t, p, v};
        return true;
    }
    bool sample(int64_t now, double& p, double& v) const {   // false = nothing to play yet
        int64_t t = now - delay_us;
        if (!n || t < at(0).t) return false;
        int lo = 0, hi = n - 1;
        if (t >= at(hi).t) {                         // ran dry: coast through a late or lost packet, then settle on the last commanded point
            const P& e = at(hi); bool c = t - e.t <= coast_us && std::fabs(e.v) <= COAST_VMAX;      // a faster "speed" is a jump between two targets: never coast on that
            v = c ? e.v : 0; p = e.p + v * ((t - e.t) * 1e-6); return true;
        }
        while (hi - lo > 1) { int m = (lo + hi) / 2; (at(m).t <= t ? lo : hi) = m; }
        const P &a = at(lo), &b = at(hi);
        double T = (b.t - a.t) * 1e-6, s = (t - a.t) * 1e-6 / T, s2 = s * s, s3 = s2 * s;
        p = (2 * s3 - 3 * s2 + 1) * a.p + (s3 - 2 * s2 + s) * T * a.v + (3 * s2 - 2 * s3) * b.p + (s3 - s2) * T * b.v;
        v = ((6 * s2 - 6 * s) * (a.p - b.p)) / T + (3 * s2 - 4 * s + 1) * a.v + (3 * s2 - 2 * s) * b.v;
        return true;
    }
    bool stale(int64_t now) const { return !n || now - at(n - 1).t > stale_us; }
};

// Timed move: leaves the present position and speed, arrives at rest at t1. All heads given the same t1 land together.
struct Cue {
    int64_t t0 = 0, t1 = 0; double p0 = 0, v0 = 0, p1 = 0;
    void sample(int64_t now, double& p, double& v) const {
        if (now >= t1 || t1 <= t0) { p = p1; v = 0; return; }
        double T = (t1 - t0) * 1e-6, s = (now - t0) * 1e-6 / T, s2 = s * s, s3 = s2 * s, d = p1 - p0, w = v0 * T;
        p = p0 + w * s + (10 * d - 6 * w) * s3 + (8 * w - 15 * d) * s3 * s + (6 * d - 3 * w) * s3 * s2;
        v = (w + 3 * (10 * d - 6 * w) * s2 + 4 * (8 * w - 15 * d) * s3 + 5 * (6 * d - 3 * w) * s3 * s) / T;
    }
};

struct Axis {
    double lag_us(double box_ms) const { return box_ms * 500 + (1 - zv.a1) * zv.lag * 1e6 / TICK_HZ; }   // delay of the two filters
    Limits lim{360, 8594};                          // 150 rad/s2
    double steps_per_deg = 0;
    Follower f; BoxFilter<128> box; ZvShaper<128> zv;
    double out = 0; int64_t steps = 0;
    void init(double pos, double spd, double hz, double zeta, double box_ms) {
        steps_per_deg = spd; f.reset(pos); box.reset(pos, (size_t)(box_ms * 1e-3 * TICK_HZ + 0.5));
        zv.tune(hz, zeta); zv.reset(pos); out = pos; steps = llround(pos * spd);
    }
    int32_t tick(double target, double vtarget = 0) {        // -> signed microsteps for this tick
        out = zv.step(box.step(f.step(target, vtarget, lim)));
        int64_t s = llround(out * steps_per_deg);
        int32_t n = (int32_t)(s - steps);
        steps = s;
        return n;
    }
};

inline double nearest(double target_deg, double from) {      // shortest way round to an absolute heading
    return from + std::remainder(target_deg - from, 360.0);
}
}  // namespace motion
