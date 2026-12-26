// Network half of the head: turns LMP / sACN / Art-Net packets into motion commands and decides who is in control.
// Priority: LMP > sACN > Art-Net > jogging from the web page. A higher one takes over at once; a lower one waits until the higher has been silent.
#pragma once
#include <initializer_list>
#include "rt.h"
#include "proto.h"
#include "dmx.h"
#include "aim.h"
namespace head {
enum Source : uint8_t { NONE, WEB, ARTNET, SACN, NATIVE };
struct Peer { uint8_t ip[4] = {}; uint16_t port = 0; bool operator==(const Peer& o) const { return !memcmp(ip, o.ip, 4) && port == o.port; } };
struct Hw {                                          // what the platform provides
    virtual void send(const Peer& to, const void* d, size_t n) = 0;      // from the socket the request came in on
    virtual void leds(int zone, uint8_t r, uint8_t g, uint8_t b) = 0;
    virtual void identify(int seconds) = 0;
    virtual bool save(const settings::Settings&) = 0;                     // refused while armed
    virtual void reboot() = 0;
    virtual ~Hw() {}
};
struct Near { uint8_t uid[8] = {}, ip[4] = {}, unit = 0; char port[8] = ""; int64_t seen = 0; };      // other heads on the network
struct Net {
    settings::Settings saved, boot; Near nearby[40]; int64_t scanned = -10000000;
    settings::Settings cfg; Hw* hw = nullptr; rt::Queue<rt::Cmd, 256>* out = nullptr; int64_t t_last = INT64_MIN; double cal_p = -1, cal_t = -1; uint8_t uid[8] = {}, mac[6] = {}, ip[4] = {};
    Source src = NONE; int64_t heard = 0, telem_at = 0; int telem_us = 0; Peer peer, watcher; uint16_t session = 0, seq = 0, tx = 0; timeline::Timeline tl; timeline::SteadyClock dclk; aim::Pose pose; double pan = 0, tilt = 0; int32_t rp = 0, rt_ = 0; bool have = false, enable = false;
    uint32_t rx = 0, lost = 0, late = 0, foreign = 0, dropped = 0, rate_n = 0; uint16_t rate = 0, delay = 0; int64_t rate_at = 0;
    uint8_t cid[16] = {}, dseq = 0, prio = 0; bool homed_req = false; int64_t sync_at = -10000000; dmx::Look held; bool pending = false; Peer dpeer;
    void init(const settings::Settings& s, Hw* h, rt::Queue<rt::Cmd, 256>* q) { cfg = saved = boot = s; hw = h; out = q; load(); for (int i = 0; i < 4; i++) ip[i] = ip_of(i); }
    void load() {
        using namespace settings; pose.set({cfg[head_x], cfg[head_y], cfg[head_z]}, cfg[head_yaw], cfg[head_pitch], cfg[head_roll]);
    }
    uint8_t ip_of(int i) const { using namespace settings; int d = (int)cfg[ip_d]; return i == 0 ? cfg[ip_a] : i == 1 ? cfg[ip_b] : i == 2 ? cfg[ip_c] : d ? d : 100 + (int)cfg[settings::unit] % 150; }      // address after the next restart
    bool unsaved() const { return memcmp(cfg.v, saved.v, sizeof cfg.v) != 0; }
    bool needs_restart() const { using namespace settings; for (int k : {(int)ip_a, (int)ip_b, (int)ip_c, (int)ip_d, (int)mask_bits, (int)sacn_universe}) if (cfg.v[k] != boot.v[k]) return true; return ip_of(3) != ip[3]; }
    void change(int k, double x) { if (cfg.set(k, x)) { load(); push({rt::CFG, false, k, 0, x, 0, 1}); } }
    void meet(int64_t now, const uint8_t* id, const uint8_t* a, uint8_t u, const char* port) {
        Near* n = nullptr; for (auto& p : nearby) if (p.seen && !memcmp(p.uid, id, 8)) n = &p;
        if (!n) for (auto& p : nearby) if (!n && (!p.seen || now - p.seen > 10000000)) n = &p;
        if (n) { memcpy(n->uid, id, 8); memcpy(n->ip, a, 4); n->unit = u; snprintf(n->port, sizeof n->port, "%s", port); n->seen = now; }
    }
    void scan(int64_t now) {                         // ask who is there, at most every 2 s; the answers arrive as INFO packets
        if (now - scanned < 2000000) return;
        scanned = now; Peer all; memset(all.ip, 255, 4); all.port = lmp::PORT; auto h = lmp::make(lmp::DISCOVER, session, tx++, now); h.count = 0; hw->send(all, &h, sizeof h);
    }
    // Slow move from the web page, laser always off. nullptr = accepted
    const char* jog(int64_t now, double p, double t, const rt::View& v) {
        if (v.state != rt::RUN) return "The head is not homed yet";
        if (v.yoke_state != rt::RUN && v.yoke_state != rt::UNCALIBRATED) return "The yoke is not ready yet";
        if (src > WEB && now - heard <= timeout(src)) return "A show source is controlling this head";
        double dist = std::fmax(std::fabs(std::remainder(p - v.pan_cmd, 360.0)), std::fabs(std::remainder(t - v.tilt_cmd, 360.0))), s = 0.25 + dist / 45;
        if (!claim(WEB, now, true)) return "A show source is controlling this head";
        enable = false; push({rt::CUE, false, now + (int64_t)(s * 1e6), 0, p, t, 1}); return nullptr;
    }
    bool mine(uint8_t u) const { return u == lmp::ALL || u == (uint8_t)cfg[settings::unit]; }
    void push(const rt::Cmd& c) { if (!out->put(c)) dropped++; }
    int64_t timeout(Source s) const { return s == NATIVE ? 1000000 : s == WEB ? 10000000 : 2500000; }
    bool claim(Source s, int64_t now, bool same) {   // may this packet drive the head?
        if (src != NONE && now - heard > timeout(src)) release();
        if (src == s && !same) { foreign++; return false; }
        if (src > s) return false;
        if (src != s) { src = s; tl.reset(); dclk.reset(); t_last = INT64_MIN; have = false; pending = false; push({rt::ACQUIRE, false, now, 0, 0, 0, 1}); }
        heard = now; rate_n++; return true;
    }
    void release() { src = NONE; enable = false; push({rt::RELEASE, false, 0, 0, 0, 0, 1}); }
    int64_t pick_delay(int64_t need, uint16_t asked) { double lo = cfg[settings::delay_min_us]; int64_t d = asked ? asked : need; if (d < lo) d = (int64_t)lo; if (d > 65000) d = 65000; delay = (uint16_t)d; return d; }
    void angle(int32_t p, int32_t t) {               // wire angles wrap every 256 turns: follow them endlessly
        if (!have) { have = true; rp = p; rt_ = t; pan = p * lmp::DEG; tilt = t * lmp::DEG; return; }
        pan = rt::from_turn(p, rp, pan); tilt = rt::from_turn(t, rt_, tilt);
    }
    bool point(int32_t x, int32_t y, int32_t z) {
        using namespace settings; have = true; bool ok = aim::solve(pose, {cfg[laser_x], cfg[laser_y], cfg[laser_z]}, {x * lmp::POINT_MM, y * lmp::POINT_MM, z * lmp::POINT_MM}, pan, tilt);
        rp = rt::to_turn(pan); rt_ = rt::to_turn(tilt); return ok;
    }
    static int32_t i32(const uint8_t* p) { return lmp::get<int32_t>(p); }
    void native(int64_t now, const Peer& from, const uint8_t* d, size_t n, const rt::View& v) {
        lmp::Header h; if (!lmp::header(d, n, h)) return;
        const uint8_t *p = d + sizeof h, *e = d + n; uint8_t me = (uint8_t)cfg[settings::unit];
        auto room = [&](size_t k) { return (size_t)(e - p) >= k; };
        if (h.type == lmp::MOTION || h.type == lmp::CUE || h.type == lmp::SPIN || h.type == lmp::KEEP) {
            size_t body = 0, w = 0; lmp::MotionHead mh{};
            if (h.type == lmp::MOTION) { if (!room(sizeof mh)) return; mh = lmp::get<lmp::MotionHead>(p); p += sizeof mh; w = mh.space == lmp::POINT ? 12 : 8; if (mh.space > 1 || !h.samples || (h.samples > 1 && !mh.dt_us)) return; body = 2 + w * h.samples; }
            else body = h.type == lmp::CUE ? sizeof(lmp::CueRec) : h.type == lmp::SPIN ? sizeof(lmp::SpinRec) : 2;
            if (!room(body * h.count)) return;
            const uint8_t* r = nullptr; for (int i = 0; i < h.count && !r; i++) if (mine(p[i * body])) r = p + i * body;
            if (!r) return;
            bool same = from == peer && h.session == session, fresh = src != NATIVE;
            if (!claim(NATIVE, now, same)) return;
            if (fresh) { peer = from; session = h.session; seq = h.seq - 1; }
            int16_t ds = (int16_t)(h.seq - seq); if (ds <= 0) { late++; return; }
            lost += ds - 1; seq = h.seq; rx++; enable = r[1] & lmp::ENABLE;
            int64_t off = tl.arrive(now, (int64_t)h.t_us); if (tl.jumped) t_last = INT64_MIN;
            if (h.type == lmp::KEEP) { push({rt::KEEP, enable, now, 0, 0, 0, 1}); return; }
            if (h.type == lmp::SPIN) { auto s = lmp::get<lmp::SpinRec>(r); push({rt::SPIN, enable, now, 0, s.pan * 1e-3, s.tilt * 1e-3, 1}); have = false; return; }
            if (h.type == lmp::CUE) { auto c = lmp::get<lmp::CueRec>(r); if (c.space == lmp::POINT ? point(c.a, c.b, c.c) : (angle(c.a, c.b), true)) push({rt::CUE, enable, (int64_t)c.t_end + off, 0, pan, tilt, 1}); else push({rt::KEEP, false, now, 0, 0, 0, 1}); return; }
            int64_t dl = pick_delay(tl.need(), h.delay_us);
            for (int k = 0; k < h.samples; k++) {
                const uint8_t* s = r + 2 + k * w; bool ok = true; int64_t ts = (int64_t)h.t_us - (int64_t)(h.samples - 1 - k) * mh.dt_us;
                if (ts <= t_last) continue;          // already have it: packets may repeat recent samples to cover losses
                t_last = ts;
                if (mh.space == lmp::POINT) ok = point(i32(s), i32(s + 4), i32(s + 8)); else angle(i32(s), i32(s + 4));
                if (ok) push({rt::SAMPLE, enable, ts + off, dl, pan, tilt, 1}); else push({rt::KEEP, false, now, 0, 0, 0, 1});      // unreachable point: hold, laser off
            }
            return;
        }
        size_t sz = h.type == lmp::LED ? sizeof(lmp::LedRec) : h.type == lmp::CTRL ? sizeof(lmp::CtrlRec) : h.type == lmp::SET ? sizeof(lmp::SetRec) : h.type == lmp::GET ? sizeof(lmp::GetRec) : 0;
        if (h.type == lmp::INFO && n >= sizeof(lmp::InfoPkt)) { auto q = lmp::get<lmp::InfoPkt>(d); if (memcmp(q.uid, uid, 8)) meet(now, q.uid, q.ip, q.unit, ""); return; }
        if (h.type == lmp::DISCOVER) { info(now, from, me); return; }
        if (!sz || !room(sz * h.count)) return;
        for (int i = 0; i < h.count; i++, p += sz) if (mine(*p)) {
            if (h.type == lmp::LED) { auto l = lmp::get<lmp::LedRec>(p); for (int z = 0; z < 3; z++) if (l.zone == z || l.zone == lmp::ZONE_ALL) hw->leds(z, l.r, l.g, l.b); }
            else if (h.type == lmp::GET) value(now, from, me, p[1]);
            else if (h.type == lmp::SET) { auto s = lmp::get<lmp::SetRec>(p); if (!v.armed && s.key < settings::COUNT) change(s.key, s.value); value(now, from, me, s.key); }      // refused while the laser may be on
            else ctrl(now, from, me, lmp::get<lmp::CtrlRec>(p), v);
        }
    }
    void ctrl(int64_t now, const Peer& from, uint8_t me, const lmp::CtrlRec& c, const rt::View& v) {
        switch (c.op) {
        case lmp::OP_STOP: push({rt::STOP, false, now, 0, 0, 0, 1}); break;                                    // anyone may stop a head
        case lmp::OP_HOME: push({rt::HOME, false, now, 0, 0, 0, 1}); break;
        case lmp::OP_IDENTIFY: hw->identify(c.arg ? c.arg : 5); break;
        case lmp::OP_TELEM_HZ: watcher = from; telem_us = c.arg ? 1000000 / (c.arg > 1000 ? 1000 : c.arg) : 0; telem_at = now; break;
        default: if (v.armed) return;                                                                         // the rest only with the interlock open
            if (c.op == lmp::OP_CAL_PAN) push({rt::CAL_PAN, false, now, 0, 0, 0, 1});
            if (c.op == lmp::OP_CAL_TILT) push({rt::CAL_TILT, false, now, 0, 0, 0, 1});
            if (c.op == lmp::OP_SAVE) { if (hw->save(cfg)) saved = cfg; value(now, from, me, settings::unit); }
            if (c.op == lmp::OP_DEFAULTS) { cfg.defaults(); load(); for (int k = 0; k < settings::COUNT; k++) push({rt::CFG, false, k, 0, cfg.v[k], 0, 1}); }
            if (c.op == lmp::OP_REBOOT) hw->reboot();
        }
    }
    void value(int64_t now, const Peer& to, uint8_t me, uint8_t key) {
        if (key >= settings::COUNT) return;
        lmp::ValuePkt q{}; q.h = lmp::make(lmp::VALUE, session, tx++, now); q.unit = me; q.key = key; q.value = cfg.v[key]; strncpy(q.name, settings::info(key).name, 19); hw->send(to, &q, sizeof q);
    }
    void info(int64_t now, const Peer& to, uint8_t me) {
        lmp::InfoPkt q{}; q.h = lmp::make(lmp::INFO, session, tx++, now); q.unit = me; q.fw_minor = 1; q.hw = 4; memcpy(q.uid, uid, 8); memcpy(q.ip, ip, 4); memcpy(q.mac, mac, 6);
        q.artnet = cfg[settings::artnet_universe]; q.sacn = cfg[settings::sacn_universe]; q.dmx = cfg[settings::dmx_address]; hw->send(to, &q, sizeof q);
    }
    void apply(int64_t now, const dmx::Look& k) {
        int64_t ts = dclk.stamp(now); ts += tl.arrive(now, ts); int64_t dl = pick_delay(tl.need(), 0); enable = k.enable; rx++;
        for (int i = 0; i < 2; i++) { const uint8_t* c = i ? k.arms : k.ring; hw->leds(i ? 1 : 0, c[0], c[1], c[2]); if (i) hw->leds(2, c[0], c[1], c[2]); }
        if (k.home && !homed_req) push({rt::HOME, false, now, 0, 0, 0, 1});
        homed_req = k.home;
        if (k.spin) push({rt::SPIN, enable, now, 0, k.pan_rate, k.tilt_rate, k.speed}); else push({rt::SAMPLE, enable, ts, dl, k.pan, k.tilt, k.speed});
    }
    void artnet(int64_t now, const Peer& from, const uint8_t* d, size_t n, const rt::View& v) {
        dmx::Frame f; int a = dmx::artnet(d, n, f);
        if (a == dmx::ART_POLL) { uint8_t o[239]; Peer to = from; to.port = dmx::ARTNET_PORT; hw->send(to, o, dmx::poll_reply(o, ip, mac, (int)cfg[settings::artnet_universe], (int)cfg[settings::unit], v.armed)); return; }
        if (a == dmx::ART_SYNC) { if (src == ARTNET && !memcmp(from.ip, dpeer.ip, 4)) { sync_at = now; if (pending) { pending = false; apply(now, held); } } return; }
        dmx::Look k; if (a != dmx::ART_DMX || f.universe != (int)cfg[settings::artnet_universe] || !dmx::decode(f, (int)cfg[settings::dmx_address], (int)cfg[settings::dmx_mode], cfg[settings::vmax], k)) return;
        bool fresh = src != ARTNET; if (!claim(ARTNET, now, !memcmp(from.ip, dpeer.ip, 4))) return;
        if (fresh) dpeer = from; else if (f.seq && dseq && dmx::seq_old(f.seq, dseq)) { late++; return; }
        dseq = f.seq; if (now - sync_at < 4000000) { held = k; pending = true; } else apply(now, k);      // Art-Net rule: wait for ArtSync while they keep coming
    }
    void sacn(int64_t now, const uint8_t* d, size_t n) {
        dmx::Frame f; dmx::Look k; if (!dmx::sacn(d, n, f) || f.universe != (int)cfg[settings::sacn_universe]) return;
        bool same = !memcmp(f.cid, cid, 16);
        if (f.ended) { if (src == SACN && same) release(); return; }
        if (!dmx::decode(f, (int)cfg[settings::dmx_address], (int)cfg[settings::dmx_mode], cfg[settings::vmax], k)) return;
        bool fresh = src != SACN, take = !fresh && !same && f.priority > prio;      // a higher-priority sACN source takes over
        if (!claim(SACN, now, same || take)) return;
        if (fresh || take) { memcpy(cid, f.cid, 16); if (take) { tl.reset(); push({rt::ACQUIRE, false, now, 0, 0, 0, 1}); } } else if (dmx::seq_old(f.seq, dseq)) { late++; return; }
        prio = f.priority; dseq = f.seq; apply(now, k);
    }
    void poll(int64_t now, const rt::View& v, uint16_t tick_max = 0) {      // often, from the network core
        if (src != NONE && now - heard > timeout(src)) release();
        if (now - rate_at >= 1000000) { rate = (uint16_t)(rate_n * 1000000.0 / (now - rate_at) + .5); rate_n = 0; rate_at = now; }
        if (v.cal_pan >= 0 && v.cal_pan != cal_p) cfg.v[settings::pan_cal] = v.cal_pan;
        if (v.cal_tilt >= 0 && v.cal_tilt != cal_t) cfg.v[settings::tilt_cal] = v.cal_tilt;
        cal_p = v.cal_pan; cal_t = v.cal_tilt;
        if (telem_us && now >= telem_at) {
            telem_at += telem_us; if (telem_at < now) telem_at = now + telem_us;
            lmp::Telem q{}; q.h = lmp::make(lmp::TELEM, session, tx++, now); q.unit = cfg[settings::unit]; q.state = v.state | v.yoke_state << 4; q.source = src; q.armed = v.armed; q.why = v.why;
            q.pan_cmd = rt::to_turn(v.pan_cmd); q.tilt_cmd = rt::to_turn(v.tilt_cmd); q.pan = rt::to_turn(v.pan); q.tilt = rt::to_turn(v.tilt); q.delay_us = v.delay < 0 ? 0 : v.delay; q.need_us = tl.have ? tl.need() : 0; q.rate_hz = rate;
            q.vbus_10mv = v.vbus; q.rx = rx; q.lost = lost; q.late = late + foreign + dropped; q.link_bad = v.bad; q.drv = v.yoke_faults; q.tick_max_us = tick_max; hw->send(watcher, &q, sizeof q);
        }
    }
};
}  // namespace head
