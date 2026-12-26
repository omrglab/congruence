// Real-time half of the head, 4000 ticks/s. Base (pan, homing, interlock) and yoke (tilt). No hardware calls: the caller passes
// readings in and acts on what comes out, so the PC tests and the virtual head run this same code.
#pragma once
#include <atomic>
#include "motion.h"
#include "unit.h"
#include "safety.h"
#include "settings.h"
#include "link.h"
#include "timeline.h"
namespace rt {
using settings::Settings;
constexpr double TURN = 16777216.0;
inline int32_t to_turn(double deg) { return (int32_t)(uint32_t)(int64_t)llround(deg * (TURN / 360.0)); }      // wraps on purpose
inline double from_turn(int32_t now, int32_t& last, double acc) { acc += (int32_t)((uint32_t)now - (uint32_t)last) * (360.0 / TURN); last = now; return acc; }

template <class T, unsigned N> struct Queue {        // one writer core, one reader core. N = power of two
    T b[N]; std::atomic<uint32_t> w{0}, r{0};
    bool put(const T& x) { uint32_t i = w.load(std::memory_order_relaxed); if (i - r.load(std::memory_order_acquire) >= N) return false; b[i % N] = x; w.store(i + 1, std::memory_order_release); return true; }
    bool get(T& x) { uint32_t i = r.load(std::memory_order_relaxed); if (i == w.load(std::memory_order_acquire)) return false; x = b[i % N]; r.store(i + 1, std::memory_order_release); return true; }
};
template <class T> struct Shared {                   // newest value from one core to the other, never torn, writer never waits
    T b[2]; std::atomic<uint32_t> n{0};
    void put(const T& x) { uint32_t i = n.load(std::memory_order_relaxed); b[(i + 1) & 1] = x; n.store(i + 1, std::memory_order_release); }
    T get() const { T x; uint32_t i; do { i = n.load(std::memory_order_acquire); x = b[i & 1]; std::atomic_thread_fence(std::memory_order_acquire); } while (n.load(std::memory_order_relaxed) != i); return x; }
};
enum Kind : uint8_t { SAMPLE, CUE, SPIN, KEEP, ACQUIRE, RELEASE, HOME, STOP, CAL_PAN, CAL_TILT, CFG };
struct Cmd { Kind kind; bool enable; int64_t t, delay; double a, b, speed; };         // SAMPLE a, b = deg; CUE t = arrival; SPIN deg/s; CFG t = key, a = value
enum State : uint8_t { WAIT, ENERGISE, HOMING, RUN, FAULT, UNCALIBRATED };
struct Out { int32_t steps = 0; bool motor = false, pump = false, send = false; link485::Setpoint sp{}; };
struct View { State state = WAIT; uint8_t yoke_state = 0, yoke_faults = 0, bad = 0; bool armed = false; uint32_t why = 1; double pan_cmd = 0, tilt_cmd = 0, pan = 0, tilt = 0, cal_pan = -1, cal_tilt = -1; int64_t delay = 0; uint16_t vbus = 0; };

// Motor encoder or axis encoder -> endless degrees at the mirror
struct Encoder {
    double last = 0, acc = 0, ratio = 1, sign = 1; bool have = false; int64_t t = -1;
    void feed(int64_t now, bool ok, double deg) {
        if (!ok) return;
        if (!have) { have = true; last = deg; }
        acc += std::remainder(deg - last, 360.0) * sign / ratio; last = deg; t = now;
    }
};
// Slowly follows the wanted playback delay, so a change never shows as a jump
struct DelaySlew { double now = -1; int64_t step(double want) { if (now < 0) now = want; double d = want - now; now += d > 12.5 ? 12.5 : d < -2.5 ? -2.5 : d; return (int64_t)now; } };      // us per 250 us tick

struct Base {
    Settings cfg; motion::Axis ax; motion::Stream sp, st; motion::Cue cp, ct; safety::Interlock lock; Encoder enc; DelaySlew ds; View view;
    Queue<Cmd, 256> in;
    enum Mode : uint8_t { M_HOLD, M_STREAM, M_CUE, M_SPIN } mode = M_HOLD;
    State state = WAIT; int64_t since = 0, cmd_us = -1, link_us = -1, tilt_us = -1; uint32_t n = 0; bool enable = false, stopped = false, align = true, left_flag = false, rehome = false, cfg_sent = false;
    double off = 0, ref = 0, tgt_p = 0, tgt_t = 0, vp = 0, vt = 0, turn_p = 0, turn_t = 0, speed = 1, tilt_pos = 0, tilt_err = 99, want_delay = 20000, home_from = 0, rate_p = 0, rate_t = 0;
    int32_t tilt_raw = 0; bool tilt_have = false; link485::Status ys{}; uint32_t led_drive = 0, led_passive = 0; uint8_t mux = 0; uint32_t mux_rounds = 0; std::atomic<bool> driver_fault{false};
    void init(const Settings& s) {
        cfg = s; enc.ratio = unit::PAN_RATIO; enc.sign = s[settings::pan_enc_sign]; ax.lim = {s[settings::vmax], s[settings::amax]};
        ax.init(0, unit::PAN_SPD, s[settings::pan_hz], s[settings::zeta], s[settings::pan_box_ms]);
        lock.max_err = s[settings::max_err]; lock.cmd_us = (int64_t)(s[settings::cmd_timeout_ms] * 1000); state = WAIT;
    }
    double match_us() const {                        // tilt's filters are shorter than pan's: it waits this long, so diagonals stay straight
        motion::Axis t; t.init(0, unit::TILT_SPD, cfg[settings::tilt_hz], cfg[settings::zeta], cfg[settings::tilt_box_ms]);
        double d = ax.lag_us(cfg[settings::pan_box_ms]) - t.lag_us(cfg[settings::tilt_box_ms]); return d < 1500 ? 1500 : d;
    }
    double pan() const { return enc.acc - ref + off; }                     // measured, user degrees
    double user(double axis) const { return axis + off; }
    void go(State s, int64_t now) { state = s; since = now; }
    void hold() { mode = M_HOLD; vp = vt = 0; sp.clear(); st.clear(); align = true; }
    void status(int64_t now, const link485::Status& s) {   // a good frame came back from the yoke
        if (!tilt_have) { tilt_have = true; tilt_raw = s.pos; tilt_pos = std::remainder(s.pos * (360.0 / TURN), 360.0); }
        tilt_pos = from_turn(s.pos, tilt_raw, tilt_pos); tilt_err = s.err * 1e-3; bool was = yoke_ready(); ys = s;
        if (!was && yoke_ready()) { tilt_pos = std::remainder(tilt_pos, 360.0); tgt_t = tilt_pos; vt = 0; hold(); }      // yoke (re)started: tilt stays where it is
        link_us = now; if (!(s.faults & 1)) tilt_us = now;
    }
    bool yoke_ready() const { return ys.state == RUN || ys.state == UNCALIBRATED; }
    void configure(int k, double x) {
        using namespace settings; if (!cfg.set(k, x)) return;
        if (k == pan_cal || k == pan_offset || k == pan_sign || k == pan_enc_sign || k == pan_hz || k == zeta || k == pan_box_ms) init(Settings(cfg));      // homes again
        ax.lim.amax = cfg[amax]; lock.max_err = cfg[settings::max_err]; lock.cmd_us = (int64_t)(cfg[cmd_timeout_ms] * 1000);
    }
    void command(int64_t now, const Cmd& c) {
        if (c.kind == CFG) { configure((int)c.t, c.a); return; }
        if (c.kind == RELEASE) { enable = false; hold(); return; }
        if (c.kind == HOME) { rehome = true; return; }
        if (c.kind == STOP) { enable = false; stopped = true; hold(); return; }
        if (c.kind == CAL_PAN) { view.cal_pan = -2; cfg.v[settings::pan_cal] = -1; rehome = true; return; }
        if (c.kind == CAL_TILT) {                    // "the mirror is vertical now". Uncalibrated, tilt_pos is the raw encoder angle
            if (!yoke_ready()) return;
            double was = ys.state == RUN ? cfg[settings::tilt_cal] - cfg[settings::tilt_offset] : 0;
            view.cal_tilt = std::fmod(was + tilt_pos + 720, 360.0); cfg.v[settings::tilt_cal] = view.cal_tilt; return;
        }
        cmd_us = now;
        if (stopped && c.kind != ACQUIRE) { if (c.enable) return; stopped = false; }      // stop lasts until the sender lets go of enable
        enable = c.enable;
        if (state != RUN) return;
        if (c.kind == ACQUIRE) { hold(); ds.now = -1; return; }
        if (c.kind == KEEP) return;
        speed = c.speed;
        if (c.kind == SPIN) { mode = M_SPIN; rate_p = c.a; rate_t = c.b; align = true; return; }
        if (align) { turn_p = 360 * std::round((tgt_p - c.a) / 360); turn_t = 360 * std::round((tgt_t - c.b) / 360); align = false; }      // never unwind old turns
        double a = c.a + turn_p, b = c.b + turn_t;
        if (c.kind == SAMPLE) { if (mode != M_STREAM) { sp.clear(); st.clear(); mode = M_STREAM; } want_delay = c.delay; sp.push(c.t, a); st.push(c.t, b); }
        else { cp = {now, c.t, tgt_p, vp, a}; ct = {now, c.t, tgt_t, vt, b}; mode = M_CUE; }
    }
    float mux_value(uint8_t k) const {
        using namespace settings; using namespace link485;
        switch (k) { case M_HZ: return cfg[tilt_hz]; case M_ZETA: return cfg[zeta]; case M_BOX: return cfg[tilt_box_ms]; case M_AMPS: return cfg[tilt_amps]; case M_CAL: return cfg[tilt_cal] < 0 ? -1 : std::fmod(cfg[tilt_cal] - cfg[tilt_offset] + 360, 360.0); case M_VMAX: return cfg[vmax];
            case M_AMAX: return cfg[amax]; case M_SIGN: return cfg[tilt_sign] * 2 + cfg[tilt_enc_sign]; case M_MATCH: return match_us(); case M_LED_DRIVE: return led_drive; default: return led_passive; }
    }
    Out tick(int64_t now, bool enc_ok, double enc_deg, bool flag) {
        Out o; Cmd c; enc.feed(now, enc_ok, enc_deg);
        while (in.get(c)) command(now, c);
        bool enc_live = enc.have && now - enc.t < 5000, link_live = link_us >= 0 && now - link_us < 20000;
        double axis_target = ax.f.p, axis_v = 0;
        if (rehome) { rehome = false; hold(); lock.rehomed(); go(enc_live ? ENERGISE : WAIT, now); }
        switch (state) {
        case WAIT: if (enc_live && link_live && mux_rounds >= 2) go(ENERGISE, now); break;
        case ENERGISE:                                                     // the rotor snaps to the nearest pole: let it settle, then trust the encoder
            if (now - since > 400000) { ref = enc.acc - ax.out; off = 0; home_from = ax.f.p; left_flag = false; go(HOMING, now); } break;
        case HOMING: {
            axis_target = home_from; axis_v = 0;
            if (!left_flag && !flag) left_flag = true;
            home_from += 45.0 * motion::DT; axis_target = home_from; axis_v = 45;      // always the same way round, so always the same edge
            if (left_flag && flag) {
                double e = enc.last * enc.sign, at; e = std::fmod(e + 720, 360.0);
                if (view.cal_pan == -2) { view.cal_pan = e; cfg.v[settings::pan_cal] = e; }
                if (cfg[settings::pan_cal] < 0) { hold(); go(UNCALIBRATED, now); }
                else if (!safety::pan_at_index(e, cfg[settings::pan_cal], at)) go(FAULT, now);
                else { off = at + cfg[settings::pan_offset] - (enc.acc - ref); tgt_p = user(ax.f.p); tgt_p = std::round(tgt_p / 360) * 360; tgt_t = tilt_pos; hold(); lock.rehomed(); go(RUN, now); }
            } else if (now - since > 10000000 || std::fabs(enc.acc - ref - ax.out) > 2) go(FAULT, now);
            break; }
        case RUN: {
            sp.delay_us = st.delay_us = ds.step(want_delay); double p, v;
            if (mode == M_STREAM) { if (sp.sample(now, p, v)) { tgt_p = p; vp = v; } if (st.sample(now, p, v)) { tgt_t = p; vt = v; } }
            else if (mode == M_CUE) { cp.sample(now, tgt_p, vp); ct.sample(now, tgt_t, vt); }
            else if (mode == M_SPIN) { vp = rate_p; vt = rate_t; tgt_p += vp * motion::DT; tgt_t += vt * motion::DT; }
            ax.lim.vmax = cfg[settings::vmax] * speed; axis_target = tgt_p - off; axis_v = vp;
            if (lock.latched) { hold(); }
            break; }
        case FAULT: case UNCALIBRATED: break;
        }
        o.motor = state != WAIT; o.steps = ax.tick(axis_target, axis_v) * (int32_t)cfg[settings::pan_sign];
        safety::Inputs i{now, enc.t, tilt_us, link_us, cmd_us, enc.acc - ref - ax.out, tilt_err, state == RUN, ys.state == RUN && link_live, driver_fault.load() || (ys.faults & 2), enable};
        view.armed = o.pump = lock.update(i); view.why = lock.why | (stopped ? 256 : 0);
        if (n++ % 4 == 0) {                                                // 1000 Hz to the yoke
            o.send = true; if (!tilt_have) tgt_t = 0;
            uint8_t fl = (state != WAIT ? link485::MOTOR_ON : 0) | (state == RUN && yoke_ready() ? 0 : link485::HOLD) | (state == ENERGISE ? link485::REHOME : 0);
            o.sp = {(uint32_t)now, to_turn(tgt_t), (float)vt, fl, (uint8_t)(speed * 255), mux, mux_value(mux)}; if (++mux >= link485::M_COUNT) { mux = 0; mux_rounds++; }
        }
        view.state = state; view.yoke_state = ys.state; view.yoke_faults = ys.faults; view.bad = ys.bad; view.vbus = ys.vbus_10mv; view.delay = (int64_t)ds.now;
        view.pan_cmd = user(ax.out); view.tilt_cmd = tgt_t; view.pan = pan(); view.tilt = tilt_pos;
        return o;
    }
};

struct Yoke {
    motion::Axis ax; motion::Stream st; Encoder enc; timeline::Timeline tl; State state = WAIT; float val[link485::M_COUNT] = {}; uint32_t seen = 0; int64_t since = 0, heard = -1, base_t = 0; uint32_t last_t = 0; bool have_t = false;
    int32_t raw = 0; double acc = 0, tgt = 0, v = 0, off = 0, ref = 0, speed = 1; uint8_t flags = 0; std::atomic<bool> driver_fault{false}; uint16_t vbus = 0; bool have_pos = false;
    void init() { enc.ratio = 1; }
    double pos() const { return enc.acc - ref + off; }
    void setpoint(int64_t now, const link485::Setpoint& s) {               // now = when its last byte arrived
        base_t = have_t ? base_t + (int32_t)(s.t_us - last_t) : s.t_us; have_t = true; last_t = s.t_us;
        int64_t o = tl.arrive(now - link485::SETPOINT_WIRE_US, base_t);
        bool again = (s.flags & link485::REHOME) && !(flags & link485::REHOME);
        if (s.mux < link485::M_COUNT) { bool ch = val[s.mux] != s.val; val[s.mux] = s.val; seen |= 1u << s.mux; if (ch && state >= RUN && s.mux < link485::M_LED_DRIVE && s.mux != link485::M_AMPS && s.mux != link485::M_VMAX && s.mux != link485::M_AMAX) state = WAIT; }
        if (again && state > ENERGISE) state = WAIT;
        flags = s.flags; speed = s.speed / 255.0; heard = now;
        acc = from_turn(s.pos, raw, acc);
        if (flags & link485::HOLD) { st.clear(); have_pos = false; }
        else { if (!have_pos) { have_pos = true; acc = std::remainder(s.pos * (360.0 / TURN), 360.0); acc += 360 * std::round((pos() - acc) / 360); raw = s.pos; } st.push(base_t + o, acc); }
    }
    bool configured() const { return seen == (1u << link485::M_COUNT) - 1; }
    int32_t tick(int64_t now, bool ok, double deg, bool& motor) {
        enc.feed(now, ok, deg); bool live = enc.have && now - enc.t < 5000, link = heard >= 0 && now - heard < 20000; double t = ax.f.p, tv = 0;
        if (!(flags & link485::MOTOR_ON) && link) state = WAIT;
        switch (state) {
        case WAIT: if (live && link && configured() && (flags & link485::MOTOR_ON)) {
                enc.sign = std::fabs(val[link485::M_SIGN]) > 2 ? (val[link485::M_SIGN] > 0 ? 1 : -1) : (val[link485::M_SIGN] > 0 ? -1 : 1);
                ax.init(0, unit::TILT_SPD, val[link485::M_HZ], val[link485::M_ZETA], val[link485::M_BOX]); ax.lim = {val[link485::M_VMAX], val[link485::M_AMAX]}; st.clear(); have_pos = false; state = ENERGISE; since = now; } break;
        case ENERGISE: if (now - since > 300000) {                          // the encoder sits on the tilt axis: no homing move needed
                ref = enc.acc; off = std::remainder(enc.last * enc.sign - (val[link485::M_CAL] < 0 ? 0 : val[link485::M_CAL]), 360.0); state = val[link485::M_CAL] < 0 ? UNCALIBRATED : RUN; } break;
        case RUN: case UNCALIBRATED: st.delay_us = (int64_t)val[link485::M_MATCH]; ax.lim = {val[link485::M_VMAX] * speed, val[link485::M_AMAX]}; if (link && st.sample(now, tgt, v)) { t = tgt - off; tv = v; } break;
        default: break;
        }
        motor = state != WAIT;          // link lost: keep holding, the base has already opened the interlock
        int s = val[link485::M_SIGN] > 0 ? 1 : -1;
        return state == WAIT ? 0 : ax.tick(t, tv) * s;
    }
    link485::Status status(int64_t now, uint8_t bad) const {
        double e = (enc.acc - ref - ax.out) * 1000; if (!(std::fabs(e) < 32000)) e = 32000;
        return {to_turn(pos()), (int16_t)e, state, (uint8_t)((enc.have && now - enc.t < 5000 ? 0 : 1) | (driver_fault.load() ? 2 : 0)), vbus, bad, (uint8_t)(enc.have ? (int)(enc.last / 360 * 255) : 0)};
    }
};
}  // namespace rt
