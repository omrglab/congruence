// The configurator's web server: one HTTP request in, one response out. No sockets here: the W5500 and the virtual heads carry the bytes.
// The web page can never ask for the laser: jogging always sends enable = off, and settings are refused while the interlock is closed.
#pragma once
#include <cstdarg>
#include <cstdlib>
#include "head.h"
#include "web_page.h"
namespace web {
struct Conn {
    char in[2049]; size_t n = 0; char out[3600]; size_t out_n = 0; const uint8_t* body = nullptr; size_t body_n = 0, sent = 0; bool ready = false;
    void reset() { n = out_n = body_n = sent = 0; body = nullptr; ready = false; }
    size_t total() const { return out_n + body_n; }
    size_t next(const uint8_t*& p) const { if (sent < out_n) { p = (const uint8_t*)out + sent; return out_n - sent; } size_t k = sent - out_n; p = body + k; return body_n - k; }
};
struct Text { char* b; size_t cap, n = 0; bool full = false; void add(const char* f, ...) { va_list a; va_start(a, f); int k = vsnprintf(b + n, cap - n, f, a); va_end(a); if (k < 0 || (size_t)k >= cap - n) full = true; else n += k; } };
inline double fin(double x) { return std::isfinite(x) ? x : 0; }
inline bool ip4(const char* s, size_t n, uint8_t ip[4]) {      // "a.b.c.d" with an optional ":port"
    char t[24]; if (n >= sizeof t) return false;
    memcpy(t, s, n); t[n] = 0; unsigned a[4]; int k = 0; if (sscanf(t, "%u.%u.%u.%u%n", a, a + 1, a + 2, a + 3, &k) != 4 || (t[k] && t[k] != ':')) return false;
    for (int i = 0; i < 4; i++) { if (a[i] > 255) return false; ip[i] = a[i]; }
    return true;
}
// value of a header, empty if absent
inline const char* field(const char* req, const char* name, size_t& len) {
    size_t k = strlen(name); len = 0;
    for (const char* p = strstr(req, "\r\n"); p && p[2] != '\r'; p = strstr(p + 2, "\r\n")) { const char* l = p + 2; size_t i = 0; while (i < k && l[i] && (l[i] | 32) == (name[i] | 32)) i++; if (i == k && l[k] == ':') { l += k + 1; while (*l == ' ') l++; const char* e = strstr(l, "\r\n"); len = e ? e - l : 0; return l; } }
    return "";
}
struct Server {
    head::Net* net = nullptr; uint8_t mask_bits = 24; bool local = false;      // local = virtual heads on this PC
    // Only pages that came from a head may talk to a head: other web sites open in the same browser are turned away.
    bool trusted(const char* s, size_t n) const {
        if (n > 7 && !strncmp(s, "http://", 7)) { s += 7; n -= 7; }
        uint8_t a[4]; if (!ip4(s, n, a)) return false;
        if (local) return a[0] == 127;
        uint32_t x = 0, y = 0; for (int i = 0; i < 4; i++) { x = x << 8 | a[i]; y = y << 8 | net->ip[i]; }
        return !mask_bits || (x ^ y) >> (32 - mask_bits) == 0;
    }
    static void finish(Conn& c, int code, const char* type, const char* origin, size_t on, const char* data, size_t n, const char* extra = "") {
        char h[420]; int k = snprintf(h, sizeof h, "HTTP/1.1 %d %s\r\nContent-Type: %s\r\nContent-Length: %u\r\nConnection: close\r\nCache-Control: no-store\r\nX-Content-Type-Options: nosniff\r\nX-Frame-Options: DENY\r\n%s", code, code == 200 ? "OK" : code == 204 ? "No Content" : "Refused", type, (unsigned)n, extra);
        if (on) k += snprintf(h + k, sizeof h - k, "Access-Control-Allow-Origin: %.*s\r\nAccess-Control-Allow-Headers: X-LM\r\nVary: Origin\r\n", (int)on, origin);
        k += snprintf(h + k, sizeof h - k, "\r\n"); if (data) { memmove(c.out + k, data, n); c.out_n = k + n; } else c.out_n = k;
        memcpy(c.out, h, k); c.ready = true;
    }
    // Call after new bytes were added to c.in. When c.ready turns true, send c.out then c.body and close.
    void feed(Conn& c, int64_t now, const rt::View& v, uint32_t tick_max) {
        if (c.ready) return;
        c.in[c.n] = 0; char* e = strstr(c.in, "\r\n\r\n");
        if (!e) { if (c.n >= sizeof c.in - 1) reply(c, 431, "", 0, "request too large"); return; }
        size_t l; const char* f = field(c.in, "Content-Length", l); size_t want = l ? strtoul(f, nullptr, 10) : 0, have = c.n - (e + 4 - c.in);
        if (want > sizeof c.in - 1 - (size_t)(e + 4 - c.in)) return reply(c, 413, "", 0, "request too large");
        if (have < want) return;
        char* body = e + 4; body[want] = 0; size_t on, hn; const char *o = field(c.in, "Origin", on), *host = field(c.in, "Host", hn);
        if (!trusted(host, hn) || (on && !trusted(o, on))) return reply(c, 403, "", 0, "open this page by the head's IP address");
        char path[32] = "", method[8] = ""; sscanf(c.in, "%7s %31s", method, path); if (char* q = strchr(path, '?')) *q = 0;
        if (!strcmp(method, "OPTIONS")) return finish(c, 204, "text/plain", o, on, "", 0);
        if (!strcmp(method, "GET")) {
            if (!strcmp(path, "/")) { finish(c, 200, "text/html; charset=utf-8", o, 0, nullptr, sizeof PAGE, "Content-Encoding: gzip\r\n"); c.body = PAGE; c.body_n = sizeof PAGE; return; }
            Text t{c.out + 420, sizeof c.out - 420};
            if (!strcmp(path, "/api/status")) status(t, v, tick_max); else if (!strcmp(path, "/api/settings")) list(t); else if (!strcmp(path, "/api/heads")) heads(t, now); else return reply(c, 404, o, on, "not found");
            if (t.full) return reply(c, 500, o, on, "answer too long");
            return finish(c, 200, "application/json", o, on, t.b, t.n);
        }
        if (strcmp(method, "POST")) return reply(c, 405, o, on, "not allowed");
        field(c.in, "X-LM", l); if (!l) return reply(c, 403, o, on, "missing header");      // forces browsers to ask first (CORS)
        if (!strcmp(path, "/api/set")) return set(c, now, o, on, body, v);
        if (!strcmp(path, "/api/do")) return act(c, now, o, on, body, v);
        reply(c, 404, o, on, "not found");
    }
    static void reply(Conn& c, int code, const char* o, size_t on, const char* msg, const char* key = "") { char t[160]; int n = snprintf(t, sizeof t, "{\"ok\":%s,\"error\":\"%s\",\"key\":\"%s\"}", code == 200 ? "true" : "false", msg, key); finish(c, code, "application/json", o, on, t, n); }
    void status(Text& t, const rt::View& v, uint32_t tick_max) {
        const auto& s = net->cfg; using namespace settings; t.add("{\"unit\":%d,\"uid\":\"", (int)s[settings::unit]); for (uint8_t b : net->uid) t.add("%02x", b);
        t.add("\",\"fw\":\"0.1\",\"ip\":\"%d.%d.%d.%d\",\"state\":%d,\"yoke\":%d,\"source\":%d,\"armed\":%d,\"why\":%lu", net->ip[0], net->ip[1], net->ip[2], net->ip[3], v.state, v.yoke_state, net->src, v.armed, (unsigned long)v.why);
        t.add(",\"pan\":%.4f,\"tilt\":%.4f,\"panCmd\":%.4f,\"tiltCmd\":%.4f,\"volts\":%.2f,\"rate\":%u,\"buffer\":%.1f,\"packets\":%lu,\"lost\":%lu,\"late\":%lu,\"linkBad\":%d,\"tick\":%lu", fin(v.pan), fin(v.tilt), fin(v.pan_cmd), fin(v.tilt_cmd), v.vbus / 100.0, net->rate, v.delay > 0 ? v.delay / 1000.0 : 0, (unsigned long)net->rx, (unsigned long)net->lost, (unsigned long)net->late, v.bad, (unsigned long)tick_max);
        t.add(",\"unsaved\":%d,\"restart\":%d,\"panCal\":%d,\"tiltCal\":%d,\"mode\":%d,\"dmx\":%d,\"artnet\":%d,\"sacn\":%d,\"nextIp\":\"%d.%d.%d.%d\"}", net->unsaved(), net->needs_restart(), s[pan_cal] >= 0, s[tilt_cal] >= 0, (int)s[dmx_mode], (int)s[dmx_address], (int)s[artnet_universe], (int)s[sacn_universe], net->ip_of(0), net->ip_of(1), net->ip_of(2), net->ip_of(3));
    }
    void list(Text& t) { t.add("{"); for (int k = 0; k < settings::COUNT; k++) { const auto& i = settings::info(k); t.add("%s\"%s\":[%.9g,%.9g,%.9g,%.9g]", k ? "," : "", i.name, net->cfg.v[k], i.def, i.lo, i.hi); } t.add("}"); }
    void heads(Text& t, int64_t now) {
        net->scan(now); t.add("[{\"addr\":\"\",\"unit\":%d}", (int)net->cfg[settings::unit]);
        for (auto& p : net->nearby) if (p.seen && now - p.seen < 10000000) t.add(",{\"addr\":\"%d.%d.%d.%d%s\",\"unit\":%d}", p.ip[0], p.ip[1], p.ip[2], p.ip[3], p.port, p.unit);
        t.add("]");
    }
    void set(Conn& c, int64_t, const char* o, size_t on, char* b, const rt::View& v) {      // name=value&name=value: all or nothing
        if (v.armed) return reply(c, 409, o, on, "The laser interlock is closed. Stop the head first.");
        settings::Settings t = net->cfg; bool ch[settings::COUNT] = {};
        for (char* p = strtok(b, "&"); p; p = strtok(nullptr, "&")) {
            char* q = strchr(p, '='); if (!q) return reply(c, 400, o, on, "bad request");
            *q++ = 0; char* end; double x = strtod(q, &end); int k = 0; while (k < settings::COUNT && strcmp(settings::info(k).name, p)) k++;
            if (k == settings::COUNT) return reply(c, 400, o, on, "Unknown setting");
            if (end == q || *end || !t.set(k, x)) return reply(c, 400, o, on, "Value out of range", settings::info(k).name);
            ch[k] = true;
        }
        for (int k = 0; k < settings::COUNT; k++) if (ch[k] && t.v[k] != net->cfg.v[k]) net->change(k, t.v[k]);
        reply(c, 200, o, on, "");
    }
    void act(Conn& c, int64_t now, const char* o, size_t on, char* b, const rt::View& v) {
        char op[16] = ""; double x = 0, y = 0; if (sscanf(b, "op=%15[a-z]&pan=%lf&tilt=%lf", op, &x, &y) < 1) return reply(c, 400, o, on, "bad request");
        if (!strcmp(op, "jog")) { const char* e = std::isfinite(x) && std::isfinite(y) && std::fabs(x) < 1e6 && std::fabs(y) < 1e6 ? net->jog(now, x, y, v) : "bad request"; return reply(c, e ? 409 : 200, o, on, e ? e : ""); }
        static const struct { const char* n; uint8_t op; bool open; } ops[] = {{"stop", lmp::OP_STOP, false}, {"identify", lmp::OP_IDENTIFY, false}, {"home", lmp::OP_HOME, true}, {"calpan", lmp::OP_CAL_PAN, true}, {"caltilt", lmp::OP_CAL_TILT, true}, {"save", lmp::OP_SAVE, true}, {"reboot", lmp::OP_REBOOT, true}, {"defaults", lmp::OP_DEFAULTS, true}};
        for (auto& k : ops) if (!strcmp(op, k.n)) {
            if (k.open && v.armed) return reply(c, 409, o, on, "The laser interlock is closed. Stop the head first.");
            if (k.op == lmp::OP_CAL_TILT && v.yoke_state != rt::RUN && v.yoke_state != rt::UNCALIBRATED) return reply(c, 409, o, on, "The yoke is not ready");
            net->ctrl(now, head::Peer(), 0, {0, k.op, 10}, v);
            if (k.op == lmp::OP_SAVE && net->unsaved()) return reply(c, 500, o, on, "Saving failed");
            return reply(c, 200, o, on, "");
        }
        reply(c, 400, o, on, "unknown action");
    }
};
}  // namespace web
