// W5500 with its hardware UDP sockets, polled. No lwIP: nothing here can interrupt the motion core.
#pragma once
#include <Arduino.h>
#include <hardware/spi.h>
#include <head.h>
#include <web.h>
namespace w5500 {
struct Chip {
    uint cs = 0, rst = 0; bool ok = false; static constexpr int MAX = 1472; uint8_t buf[MAX + 8];
    void xfer(uint16_t a, uint8_t bsb, bool wr, uint8_t* d, size_t n) {
        uint8_t h[3] = {(uint8_t)(a >> 8), (uint8_t)a, (uint8_t)(bsb << 3 | wr << 2)}; gpio_put(cs, false); spi_write_blocking(spi0, h, 3);
        if (wr) spi_write_blocking(spi0, d, n); else spi_read_blocking(spi0, 0, d, n);
        gpio_put(cs, true);
    }
    void w8(uint16_t a, uint8_t b, uint8_t v) { xfer(a, b, true, &v, 1); }
    void w16(uint16_t a, uint8_t b, uint16_t v) { uint8_t d[2] = {(uint8_t)(v >> 8), (uint8_t)v}; xfer(a, b, true, d, 2); }
    uint8_t r8(uint16_t a, uint8_t b) { uint8_t v; xfer(a, b, false, &v, 1); return v; }
    uint16_t r16(uint16_t a, uint8_t b) { uint8_t d[2]; xfer(a, b, false, d, 2); return d[0] << 8 | d[1]; }
    static uint8_t reg(int s) { return 4 * s + 1; }
    bool cmd(int s, uint8_t c) { w8(1, reg(s), c); for (int i = 0; i < 200; i++) if (!r8(1, reg(s))) return true; return false; }
    bool begin(uint sck, uint mosi, uint miso, uint cs_, uint rst_, const uint8_t mac[6], const uint8_t ip[4], int bits) {
        cs = cs_; rst = rst_; gpio_init(cs); gpio_put(cs, true); gpio_set_dir(cs, true); gpio_init(rst); gpio_put(rst, false); gpio_set_dir(rst, true);
        spi_init(spi0, 33000000); for (uint p : {sck, mosi, miso}) gpio_set_function(p, GPIO_FUNC_SPI);
        sleep_ms(2); gpio_put(rst, true); sleep_ms(60); if (r8(0x39, 0) != 4) return ok = false;
        uint32_t m = bits ? 0xFFFFFFFFu << (32 - bits) : 0; uint8_t mask[4] = {(uint8_t)(m >> 24), (uint8_t)(m >> 16), (uint8_t)(m >> 8), (uint8_t)m}, gw[4]; for (int i = 0; i < 4; i++) gw[i] = ip[i] & mask[i]; gw[3] |= 1;
        xfer(1, 0, true, gw, 4); xfer(5, 0, true, mask, 4); xfer(9, 0, true, (uint8_t*)mac, 6); xfer(15, 0, true, (uint8_t*)ip, 4);
        static const uint8_t rx[8] = {4, 4, 2, 2, 1, 1, 1, 1}, tx[8] = {2, 1, 1, 1, 2, 2, 2, 2}; for (int s = 0; s < 8; s++) { w8(0x1E, reg(s), rx[s]); w8(0x1F, reg(s), tx[s]); }
        return ok = true;
    }
    void udp(int s, uint16_t port, const uint8_t* group = nullptr) {
        cmd(s, 0x10); uint8_t mode = 2;
        if (group) { uint8_t m[6] = {1, 0, 0x5E, (uint8_t)(group[1] & 0x7F), group[2], group[3]}; xfer(6, reg(s), true, m, 6); xfer(12, reg(s), true, (uint8_t*)group, 4); w16(16, reg(s), port); mode |= 0x80; }
        w8(0, reg(s), mode); w16(4, reg(s), port); cmd(s, 1);
    }
    bool link() { return ok && (r8(0x2E, 0) & 1); }
    int recv(int s, head::Peer& from) {              // -> length, data in buf; 0 = nothing
        uint16_t n = r16(0x26, reg(s)); if (n < 8 || n != r16(0x26, reg(s))) return 0;      // changes while a packet arrives: look again next time
        uint16_t p = r16(0x28, reg(s)); uint8_t h[8]; xfer(p, reg(s) + 2, false, h, 8); int len = h[6] << 8 | h[7];
        if (len + 8 > n) { w8(2, reg(s), 0xFF); w16(0x28, reg(s), p + n); cmd(s, 0x40); return 0; }                 // out of step: drop everything
        int k = len > MAX ? 0 : len; if (k) xfer(p + 8, reg(s) + 2, false, buf, k);
        w16(0x28, reg(s), p + 8 + len); cmd(s, 0x40); memcpy(from.ip, h, 4); from.port = h[4] << 8 | h[5]; return k;
    }
    bool send(int s, const head::Peer& to, const void* d, size_t n) {      // never waits: a packet is dropped while the last one is still leaving
        if (!to.port) return false;
        if (r16(0x20, reg(s)) < n || busy[s]) { if (busy[s] && r8(2, reg(s)) & 0x18) { w8(2, reg(s), 0x18); busy[s] = false; } else return false; }
        uint16_t p = r16(0x24, reg(s)); xfer(12, reg(s), true, (uint8_t*)to.ip, 4); w16(16, reg(s), to.port); xfer(p, reg(s) + 1, true, (uint8_t*)d, n); w16(0x24, reg(s), p + n); busy[s] = true; return cmd(s, 0x20);
    }
    bool busy[8] = {};
};
// Web server on sockets 4-7. Each call does a little and never waits, so show packets keep flowing.
struct Http {
    Chip& c; web::Server srv; web::Conn conn[4]; uint32_t since[4] = {}; bool open[4] = {}; int turn = 0;
    explicit Http(Chip& chip) : c(chip) {}
    void poll(const rt::View& v, uint32_t tick_max) {
        int i = turn++ & 3, s = 4 + i, r = Chip::reg(s); web::Conn& k = conn[i]; uint8_t st = c.r8(3, r); uint32_t ms = millis();
        if (st == 0) { k.reset(); open[i] = c.busy[s] = false; c.w8(0, r, 1); c.w16(4, r, 80); c.cmd(s, 1); return; }      // closed: open again
        if (st == 0x13) { c.cmd(s, 2); return; }                                                                        // opened: listen
        if (st == 0x14) return;
        if (!open[i]) { open[i] = true; since[i] = ms; }
        if (ms - since[i] > 5000) { c.cmd(s, 0x10); return; }                                                             // idle or stuck: free the socket
        if (st != 0x17 && st != 0x1C) return;
        uint16_t n = c.r16(0x26, r);
        if (n && !k.ready && n == c.r16(0x26, r)) {
            size_t room = sizeof k.in - 1 - k.n; if (n > room) n = room;
            uint16_t p = c.r16(0x28, r); if (n) { c.xfer(p, r + 2, false, (uint8_t*)k.in + k.n, n); k.n += n; } c.w16(0x28, r, p + n); c.cmd(s, 0x40);
            srv.feed(k, time_us_64(), v, tick_max);
        }
        if (!k.ready) { if (st == 0x1C && !n) c.cmd(s, 0x10); return; }
        if (c.busy[s]) { uint8_t f = c.r8(2, r); if (f & 8) { c.cmd(s, 0x10); return; } if (!(f & 0x10)) return; c.w8(2, r, 0x10); c.busy[s] = false; }
        if (k.sent == k.total()) { c.cmd(s, 8); return; }                                                                 // all sent: close politely
        const uint8_t* d; size_t m = k.next(d), room = c.r16(0x20, r); if (m > room) m = room; if (m > 1024) m = 1024; if (!m) return;
        uint16_t p = c.r16(0x24, r); c.xfer(p, r + 1, true, (uint8_t*)d, m); c.w16(0x24, r, p + m); k.sent += m; c.busy[s] = true; c.cmd(s, 0x20);
    }
};
}  // namespace w5500
