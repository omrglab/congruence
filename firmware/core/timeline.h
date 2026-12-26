// Sender clock -> local clock, and how long to wait before playing a setpoint.
// Offset = the fastest recent packet (one way). Every head hears the same broadcast, so heads agree with each other closely
// even though the fixed network delay is unknown.
#pragma once
#include <cmath>
#include <cstdint>
namespace timeline {
struct Timeline {
    static constexpr int64_t WIN = 1000000, MARGIN = 500;
    bool have = false, settled = false, jumped = false; int64_t off = 0, best[2] = {}, gap[2] = {}, win = 0, newest = 0, last = 0;
    void reset() { have = false; }
    static int64_t clamp(int64_t x, int64_t lo, int64_t hi) { return x < lo ? lo : x > hi ? hi : x; }
    // call once per packet with the time of its newest sample; returns the offset to add to every sender time in it
    int64_t arrive(int64_t now, int64_t t_newest) {
        int64_t d = now - t_newest;
        jumped = have && (d - off > 500000 || d - off < -50000); if (jumped) have = false;      // sender clock jumped
        if (!have) { have = true; settled = false; off = best[0] = best[1] = d; gap[0] = gap[1] = 0; win = last = now; newest = t_newest + off; return off; }
        if (now - win > WIN) { best[1] = best[0]; best[0] = d; gap[1] = gap[0]; gap[0] = 0; win = now; settled = true; }
        if (d < best[0]) best[0] = d;
        int64_t want = best[0] < best[1] ? best[0] : best[1], s = 20 + (now - last) / 200;      // slew: no visible time jump
        off += clamp(want - off, -s, s); last = now;
        int64_t g = now - newest;                                                 // how long the previous newest point had to last
        if (g > gap[0]) gap[0] = g < 100000 ? g : 100000;
        newest = t_newest + off;
        return off;
    }
    int64_t need() const { int64_t g = (gap[0] > gap[1] ? gap[0] : gap[1]) + MARGIN; return !settled && g < 20000 ? 20000 : g; }  // smallest delay that never runs dry (last 1-2 s; 20 ms until the first second is measured)
};
// DMX has no timestamps. Its frames are sent at a steady rate, so smooth the arrival times instead of passing network jitter to the motors.
struct SteadyClock {
    double t = 0, period = 0; int64_t last = 0;
    void reset() { period = 0; }
    int64_t stamp(int64_t now) {
        double e = now - (t + period); int64_t gap = now - last; last = now;
        if (period <= 0 || std::fabs(e) > 0.6 * period + 3000) { t = now; period = gap < 200000 && gap > 1000 ? gap : 0; return now; }
        t += period + 0.1 * e; period += 0.01 * e; return (int64_t)t;
    }
};
}  // namespace timeline
