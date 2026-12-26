// Virtual heads on this PC, in real time, speaking the real protocols on 127.0.0.1. Usage: virtual_head [units=16] [seconds=0 (forever)] [listen address=127.0.0.1] [fresh]
// Web page of head 1: http://127.0.0.1:8001 (head 2: 8002 ...). "fresh" = heads that were never set up.
#include <winsock2.h>
#include <ws2tcpip.h>
#include <mmsystem.h>
#include "plant.h"
#include "../core/web.h"
#include <cstdio>
#include <memory>
static SOCKET sock[3];
struct Hw : sim::NullHw {
    settings::Settings flash; bool save(const settings::Settings& s) override { flash = s; return true; }
    void send(const head::Peer& to, const void* d, size_t n) override { sockaddr_in a{}; a.sin_family = AF_INET; a.sin_port = htons(to.port); memcpy(&a.sin_addr, to.ip, 4); sendto(sock[to.port == dmx::ARTNET_PORT ? 1 : 0], (const char*)d, (int)n, 0, (sockaddr*)&a, sizeof a); }
    void identify(int s) override { printf("identify for %d s\n", s); }
};
struct Web {                                         // plain blocking-free sockets, one listener per head
    SOCKET ls = INVALID_SOCKET; web::Server srv; struct K { SOCKET s; web::Conn c; int64_t t; }; std::vector<std::unique_ptr<K>> k;
    void begin(int port, const char* addr) { ls = socket(AF_INET, SOCK_STREAM, 0); sockaddr_in a{}; a.sin_family = AF_INET; a.sin_port = htons(port); inet_pton(AF_INET, addr, &a.sin_addr); u_long nb = 1; ioctlsocket(ls, FIONBIO, &nb); if (bind(ls, (sockaddr*)&a, sizeof a) || listen(ls, 8)) printf("web port %d is in use\n", port); srv.local = true; }
    void poll(int64_t now, head::Net& net, const rt::View& v) {
        srv.net = &net; SOCKET s; while (k.size() < 4 && (s = accept(ls, nullptr, nullptr)) != INVALID_SOCKET) { u_long nb = 1; ioctlsocket(s, FIONBIO, &nb); k.emplace_back(new K{s, {}, now}); }      // 4 at once, like the W5500
        for (size_t i = 0; i < k.size();) { K& x = *k[i]; bool end = now - x.t > 5000000;
            if (!x.c.ready) { int n = recv(x.s, x.c.in + x.c.n, (int)(sizeof x.c.in - 1 - x.c.n), 0); if (n > 0) { x.c.n += n; srv.feed(x.c, now, v, 0); } else if (!n) end = true; }
            if (x.c.ready) { const uint8_t* d; size_t m = x.c.next(d); int n = m ? ::send(x.s, (const char*)d, (int)m, 0) : 0; if (n > 0) x.c.sent += n; if (x.c.sent == x.c.total()) { shutdown(x.s, SD_SEND); end = true; } }
            if (end) { closesocket(x.s); k.erase(k.begin() + i); } else i++; }
    }
};
int main(int c, char** v) {
    int units = c > 1 ? atoi(v[1]) : 16, secs = c > 2 ? atoi(v[2]) : 0; const char* addr = c > 3 ? v[3] : "127.0.0.1"; WSADATA w; WSAStartup(0x202, &w); timeBeginPeriod(1); setvbuf(stdout, nullptr, _IONBF, 0);
    const int ports[3] = {lmp::PORT, dmx::ARTNET_PORT, dmx::SACN_PORT};
    for (int i = 0; i < 3; i++) { sock[i] = socket(AF_INET, SOCK_DGRAM, 0); sockaddr_in a{}; a.sin_family = AF_INET; a.sin_port = htons(ports[i]); inet_pton(AF_INET, addr, &a.sin_addr); u_long nb = 1; ioctlsocket(sock[i], FIONBIO, &nb); int big = 1 << 20; setsockopt(sock[i], SOL_SOCKET, SO_RCVBUF, (char*)&big, sizeof big); if (bind(sock[i], (sockaddr*)&a, sizeof a)) { printf("port %d is in use (error %d)\n", ports[i], WSAGetLastError()); if (!i) return 1; } }
    bool fresh = c > 4; std::vector<std::unique_ptr<Web>> web; std::vector<std::unique_ptr<Hw>> hw; std::vector<std::unique_ptr<sim::Head>> h;
    for (int i = 0; i < units; i++) { hw.emplace_back(new Hw); h.emplace_back(new sim::Head(i + 1, 30.0 * i + 200, 10.0 * i - 40, !fresh, hw.back().get())); auto& n = h[i]->net; n.cfg.v[settings::dmx_address] = 1 + 18 * i; if (fresh) { n.cfg.v[settings::unit] = 1; n.cfg.v[settings::dmx_address] = 1; n.ip[3] = 101; } n.saved = n.boot = hw[i]->flash = n.cfg; n.uid[6] = 0xA0; n.uid[7] = i + 1; n.mac[0] = 2; n.mac[5] = i + 1; h[i]->run(9.5); web.emplace_back(new Web); web[i]->begin(8001 + i, addr); }      // start already homed
    LARGE_INTEGER f, q0, q; QueryPerformanceFrequency(&f); QueryPerformanceCounter(&q0); int64_t base = h[0]->now, shown = 0, met = -2000000; printf("%d virtual heads ready on %s, DMX addresses 1, 19, 37 ...   web page http://%s:8001\n", units, addr, addr);
    for (;;) {
        QueryPerformanceCounter(&q); int64_t us = (int64_t)((q.QuadPart - q0.QuadPart) * 1e6 / f.QuadPart); if (secs && us > secs * 1000000LL) return 0;
        bool idle = true; for (auto& x : h) for (int k = 0; x->now + 250 <= base + us && k < 40; k++) { x->tick(); idle = false; }
        for (int i = 0; i < units; i++) {
            web[i]->poll(base + us, h[i]->net, h[i]->base.view);
            if (hw[i]->restart) { hw[i]->restart = false; auto o = std::move(h[i]); h[i].reset(new sim::Head(1, o->pan(), o->tilt(), false, hw[i].get(), &hw[i]->flash)); h[i]->now = o->now; memcpy(h[i]->net.uid, o->net.uid, 8); memcpy(h[i]->net.mac, o->net.mac, 6); }      // restart: only what was saved survives
        }
        if (us - met > 1000000) { met = us; const uint8_t me[4] = {127, 0, 0, 1}; for (int i = 0; i < units; i++) for (int j = 0; j < units; j++) if (i != j) { char q[8]; snprintf(q, sizeof q, ":%d", 8001 + j); h[i]->net.meet(base + us, h[j]->net.uid, me, (uint8_t)h[j]->net.cfg[settings::unit], q); } }
        char b[2048]; sockaddr_in a; int l;
        for (int i = 0; i < 3; i++) for (int k = 0; k < 16; k++) { l = sizeof a; int n = recvfrom(sock[i], b, sizeof b, 0, (sockaddr*)&a, &l); if (n <= 0) break; idle = false; head::Peer p; memcpy(p.ip, &a.sin_addr, 4); p.port = ntohs(a.sin_port);
            for (auto& x : h) { const uint8_t* d = (const uint8_t*)b; if (i == 0) x->net.native(base + us, p, d, n, x->base.view); else if (i == 1) x->net.artnet(base + us, p, d, n, x->base.view); else x->net.sacn(base + us, d, n); } }
        if (us - shown > 1000000) { shown = us; auto& x = *h[0]; static const char* src[] = {"none", "web", "Art-Net", "sACN", "native"}; int armed = 0; for (auto& y : h) armed += y->pump; printf("%4llds  source %-7s %4d Hz  buffer %5.1f ms  lost %u  head 1 pan %8.3f tilt %8.3f  interlocks closed %d/%d\n", (long long)(us / 1000000), src[x.net.src], x.net.rate, x.base.view.delay / 1000.0, x.net.lost, x.pan(), x.tilt(), armed, units); }
        if (idle) Sleep(0);
    }
}
