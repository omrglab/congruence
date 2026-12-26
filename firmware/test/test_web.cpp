// The configurator's web server on a simulated head: requests in pieces, access rules, locking, save / restart flags, damaged requests.
#include "../sim/plant.h"
#include "../core/web.h"
#include <cstdio>
#include <algorithm>
#include <random>
#include <string>
#include <memory>
static int fails = 0;
#define CHECK(c, ...) do { bool k_ = (c); printf(k_ ? "ok   " : "FAIL "); printf(__VA_ARGS__); printf("\n"); fails += !k_; } while (0)
using std::string; static sim::Head* h; static web::Server srv;
static string raw(const string& r, size_t piece = 4096) {
    auto c = std::make_unique<web::Conn>(); for (size_t i = 0; i < r.size() && !c->ready; i += piece) { size_t n = std::min({piece, r.size() - i, sizeof c->in - 1 - c->n}); memcpy(c->in + c->n, r.data() + i, n); c->n += n; srv.feed(*c, h->now, h->base.view, 40); }
    if (!c->ready) return "";
    string o; while (c->sent < c->total()) { const uint8_t* d; size_t m = c->next(d); if (m > 700) m = 700; o.append((const char*)d, m); c->sent += m; } return o;
}
static string req(const char* m, const string& path, const string& body = "", const string& extra = "", const string& host = "192.168.10.101") { return string(m) + " " + path + " HTTP/1.1\r\nHost: " + host + "\r\n" + extra + (body.size() ? "Content-Length: " + std::to_string(body.size()) + "\r\n" : "") + "\r\n" + body; }
static string post(const string& p, const string& b) { return raw(req("POST", p, b, "X-LM: 1\r\n")); }
static int code(const string& r) { return r.size() > 12 ? atoi(r.c_str() + 9) : 0; }
static bool has(const string& r, const char* s) { return r.find(s) != string::npos; }
int main() {
    setvbuf(stdout, nullptr, _IONBF, 0);
    auto hp = std::make_unique<sim::Head>(); h = hp.get(); srv.net = &h->net; h->run(9.5);
    string r = raw(req("GET", "/")); size_t b = r.find("\r\n\r\n") + 4; CHECK(code(r) == 200 && has(r, "Content-Encoding: gzip") && r.size() - b == sizeof web::PAGE && (uint8_t)r[b] == 0x1F, "page: %u bytes", (unsigned)sizeof web::PAGE);
    r = raw(req("GET", "/api/status"), 1); CHECK(code(r) == 200 && has(r, "\"state\":3") && r.size() - r.find("\r\n\r\n") - 4 == (size_t)atoi(r.c_str() + r.find("Content-Length: ") + 16), "status, request arriving one byte at a time, length right");
    r = raw(req("GET", "/api/settings")); CHECK(code(r) == 200 && has(r, "\"ring_leds\":[") && r.back() == '}', "all settings fit (%u bytes)", (unsigned)r.size());
    for (int i = 0; i < 40; i++) { uint8_t id[8] = {1, (uint8_t)i}, ip[4] = {192, 168, 10, (uint8_t)(200 + i)}; h->net.meet(h->now, id, ip, 250, ""); } r = raw(req("GET", "/api/heads")); CHECK(code(r) == 200 && has(r, "192.168.10.239"), "a list of 41 heads fits (%u bytes)", (unsigned)r.size());
    CHECK(code(raw(req("GET", "/api/status", "", "Origin: http://192.168.10.105\r\n"))) == 200 && has(raw(req("GET", "/api/status", "", "Origin: http://192.168.10.105\r\n")), "Access-Control-Allow-Origin: http://192.168.10.105"), "another head's page may ask");
    CHECK(code(raw(req("GET", "/api/status", "", "Origin: http://evil.example\r\n"))) == 403 && code(raw(req("GET", "/api/status", "", "Origin: http://8.8.8.8\r\n"))) == 403 && code(raw(req("GET", "/", "", "", "evil.example"))) == 403 && code(raw(req("GET", "/", "", "", "192.168.10.101.evil.example"))) == 403 && code(raw(req("POST", "/api/do", "op=stop"))) == 403, "other web sites, other names for this address and plain forms are refused");
    using namespace settings; CHECK(code(post("/api/set", "vmax=200&amax=5000")) == 200 && h->net.cfg[vmax] == 200 && has(raw(req("GET", "/api/status")), "\"unsaved\":1"), "set two values: reported as unsaved"); h->run(0.01); CHECK(h->base.cfg[vmax] == 200, "motion core got the value");
    CHECK(code(post("/api/set", "vmax=100&amax=1")) == 400 && code(post("/api/set", "vmax=nan")) == 400 && code(post("/api/set", "vmax=1x")) == 400 && code(post("/api/set", "nope=1")) == 400 && h->net.cfg[vmax] == 200, "one bad value: nothing changes");
    CHECK(code(post("/api/do", "op=save")) == 200 && has(raw(req("GET", "/api/status")), "\"unsaved\":0") && h->null.saves == 1, "save"); post("/api/set", "unit=7"); r = raw(req("GET", "/api/status")); CHECK(has(r, "\"restart\":1") && has(r, "\"ip\":\"192.168.10.101\"") && has(r, "\"nextIp\":\"192.168.10.107\""), "new unit number: restart needed, next address shown"); post("/api/set", "unit=1");
    CHECK(code(post("/api/do", "op=jog&pan=12&tilt=3")) == 200, "jog accepted"); h->run(3); CHECK(std::fabs(std::remainder(h->pan() - 12, 360)) < 0.01 && std::fabs(std::remainder(h->tilt() - 3, 360)) < 0.01 && !h->pump, "jog arrives, laser stays blocked"); CHECK(code(post("/api/do", "op=jog&pan=nan&tilt=3")) == 409, "jog to nowhere refused");
    head::Peer td{{10, 0, 0, 2}, 5000}; uint16_t q = 0; int64_t t = 0; auto show = [&](double s, bool en) { for (int i = 0; i < s * 240; i++, t += 4167) { uint8_t p[34]; auto H = lmp::make(lmp::MOTION, 5, ++q, t); memcpy(p, &H, 20); lmp::MotionHead m{0, 0, 0}; memcpy(p + 20, &m, 4); p[24] = 255; p[25] = en; memset(p + 26, 0, 8); h->net.native(h->now, td, p, 34, h->base.view); h->run(0.004167); } };
    show(2, true); CHECK(h->pump && code(post("/api/set", "vmax=300")) == 409 && code(post("/api/do", "op=save")) == 409 && code(post("/api/do", "op=reboot")) == 409 && code(post("/api/do", "op=calpan")) == 409 && code(post("/api/do", "op=jog&pan=1&tilt=1")) == 409, "show running: settings, save, restart, calibration and jog are locked");
    CHECK(code(post("/api/do", "op=stop")) == 200, "stop accepted"); show(1, true); CHECK(!h->pump, "stop holds against the running show");
    std::mt19937 rng(3); string ok[] = {req("GET", "/api/status"), req("POST", "/api/set", "vmax=200&amax=5000", "X-LM: 1\r\n"), req("POST", "/api/do", "op=jog&pan=1&tilt=2", "X-LM: 1\r\n"), req("OPTIONS", "/api/do", "", "Origin: http://192.168.10.9\r\n")}; int answered = 0;
    for (int i = 0; i < 200000; i++) { string s = ok[rng() % 4]; for (int k = rng() % 5; k--;) s[rng() % s.size()] = (char)rng(); if (rng() % 4 == 0) s.resize(1 + rng() % (s.size() - 1)); if (rng() % 200 == 0) s.insert(rng() % s.size(), 3000, 'x'); answered += !raw(s, 1 + rng() % 900).empty(); if (i % 64 == 0) h->tick(); h->null.sent.clear(); }
    CHECK(!h->pump && std::isfinite(h->pan()), "200000 damaged requests: no crash, laser still blocked (%d answered)", answered);
    printf("\n%s: %d failed\n", fails ? "FAIL" : "ALL PASS", fails); return fails;
}
