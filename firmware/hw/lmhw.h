// RP2350 drivers shared by both boards. The base and yoke use the same pins for these.
#pragma once
#include <Arduino.h>
#include <hardware/pio.h>
#include <hardware/spi.h>
#include <hardware/uart.h>
#include <hardware/clocks.h>
#include <atomic>
#include <initializer_list>
#include <link.h>
#include <safety.h>
#include "lm.pio.h"
namespace hw {
inline void out(uint pin, bool v) { gpio_init(pin); gpio_put(pin, v); gpio_set_dir(pin, true); }

struct Stepper {                                     // evenly spaced steps inside each 250 us tick
    PIO pio = pio0; uint sm = 0;
    void begin(uint step, uint dir) {
        uint off = pio_add_program(pio, &step_dir_program); sm = pio_claim_unused_sm(pio, true); pio_sm_config c = step_dir_program_get_default_config(off);
        sm_config_set_sideset_pins(&c, step); sm_config_set_out_pins(&c, dir, 1); sm_config_set_out_shift(&c, true, false, 32); sm_config_set_clkdiv(&c, clock_get_hz(clk_sys) / 37.5e6f);
        pio_gpio_init(pio, step); pio_gpio_init(pio, dir); pio_sm_set_consecutive_pindirs(pio, sm, step, 1, true); pio_sm_set_consecutive_pindirs(pio, sm, dir, 1, true); pio_sm_init(pio, sm, off, &c); pio_sm_set_enabled(pio, sm, true);
    }
    bool run(int32_t n) {                            // false = steps were lost (never expected; the encoder would catch it)
        if (!n) return true;
        uint32_t k = n < 0 ? -n : n; if (k > 400 || pio_sm_is_tx_fifo_full(pio, sm)) return false;
        pio_sm_put(pio, sm, (n > 0) | k << 1 | (9200 / k - 10) << 11); return true;
    }
};
struct Pump {
    PIO pio = pio0; uint sm = 0;
    void begin(uint pin) {
        uint off = pio_add_program(pio, &pump_program); sm = pio_claim_unused_sm(pio, true); pio_sm_config c = pump_program_get_default_config(off); sm_config_set_sideset_pins(&c, pin); sm_config_set_clkdiv(&c, clock_get_hz(clk_sys) / 1.28e6f);
        pio_gpio_init(pio, pin); pio_sm_set_consecutive_pindirs(pio, sm, pin, 1, true); pio_sm_init(pio, sm, off, &c); pio_sm_set_enabled(pio, sm, true);
    }
    void tick(bool on) { if (on && pio_sm_is_tx_fifo_empty(pio, sm)) pio_sm_put(pio, sm, 9); }      // at most one tick's worth ahead
};
struct Leds {
    PIO pio = pio1; uint sm = 0;
    void begin(uint pin) {
        static int off = -1; if (off < 0) off = pio_add_program(pio, &ws2812_program); sm = pio_claim_unused_sm(pio, true); pio_sm_config c = ws2812_program_get_default_config(off);
        sm_config_set_sideset_pins(&c, pin); sm_config_set_out_shift(&c, false, true, 24); sm_config_set_fifo_join(&c, PIO_FIFO_JOIN_TX); sm_config_set_clkdiv(&c, clock_get_hz(clk_sys) / 8e6f);
        pio_gpio_init(pio, pin); pio_sm_set_consecutive_pindirs(pio, sm, pin, 1, true); pio_sm_init(pio, sm, off, &c); pio_sm_set_enabled(pio, sm, true);
    }
    void fill(uint32_t rgb, int n) { uint32_t g = (rgb >> 8 & 255) << 24 | (rgb >> 16 & 255) << 16 | (rgb & 255) << 8; while (n--) pio_sm_put_blocking(pio, sm, g); }      // about 30 us per LED: slow core only
};
struct Mt6835 {
    uint cs = 0;
    void begin(uint sck, uint mosi, uint miso, uint cs_) { cs = cs_; out(cs, true); spi_init(spi1, 8000000); spi_set_format(spi1, 8, SPI_CPOL_1, SPI_CPHA_1, SPI_MSB_FIRST); for (uint p : {sck, mosi, miso}) gpio_set_function(p, GPIO_FUNC_SPI); }
    bool read(double& deg) {                         // about 7 us
        uint8_t t[6] = {0xA0, 0x03}, r[6]; gpio_put(cs, false); busy_wait_at_least_cycles(20); spi_write_read_blocking(spi1, t, r, 6); gpio_put(cs, true);
        return safety::mt6835(r + 2, deg);
    }
};
struct Rs485 {                                       // whole frames fit the 32-byte hardware FIFO, so sending never waits
    uint de = 0; bool tx = false; uint8_t seq = 0; link485::Decoder dec;
    void begin(uint tx_, uint rx_, uint de_) { de = de_; out(de, false); uart_init(uart0, link485::BAUD); uart_set_fifo_enabled(uart0, true); gpio_set_function(tx_, UART_FUNCSEL_NUM(uart0, tx_)); gpio_set_function(rx_, UART_FUNCSEL_NUM(uart0, rx_)); }
    void send(uint8_t type, const void* p, size_t n) {
        uint8_t w[link485::MAX_WIRE + 1]; w[0] = 0; size_t m = link485::encode(type, seq++, p, n, w + 1) + 1;      // the leading 0 clears any turn-around noise
        if (m > 32 || tx) return;
        gpio_put(de, true); tx = true; for (size_t i = 0; i < m; i++) uart_get_hw(uart0)->dr = w[i];
    }
    bool poll() {                                    // true = a good frame is in dec
        if (tx) { if (uart_get_hw(uart0)->fr & UART_UARTFR_BUSY_BITS) return false; gpio_put(de, false); tx = false; }
        while (uart_is_readable(uart0)) if (dec.feed((uint8_t)uart_get_hw(uart0)->dr)) return true;
        return false;
    }
};
// TMC2209 over its one-wire UART. Slow core only: a read takes about 2 ms.
struct Tmc {
    uint en = 0; float amps = -1, want = 1; bool configured = false; int silent = 0; uint32_t status = 0; std::atomic<bool>* fault = nullptr;
    void begin(uint tx, uint rx, uint en_, std::atomic<bool>* f) { en = en_; fault = f; out(en, true); uart_init(uart1, 115200); uart_set_fifo_enabled(uart1, true); gpio_set_function(tx, UART_FUNCSEL_NUM(uart1, tx)); gpio_set_function(rx, UART_FUNCSEL_NUM(uart1, rx)); }
    static uint8_t crc(const uint8_t* d, int n) { uint8_t c = 0; while (n--) { uint8_t b = *d++; for (int i = 0; i < 8; i++) { c = ((c >> 7) ^ (b & 1)) ? (c << 1) ^ 7 : c << 1; b >>= 1; } } return c; }
    static bool get(uint8_t* p, int n, uint32_t us) { uint32_t t = time_us_32(); while (n) { if (uart_is_readable(uart1)) { *p++ = uart_getc(uart1); n--; } else if (time_us_32() - t > us) return false; } return true; }
    static void put(uint8_t* d, int n) { while (uart_is_readable(uart1)) uart_getc(uart1); d[n - 1] = crc(d, n - 1); uart_write_blocking(uart1, d, n); uint8_t echo[8]; get(echo, n, 2000); }
    static bool read(uint8_t reg, uint32_t& v) { uint8_t q[4] = {5, 0, reg, 0}, r[8]; put(q, 4); if (!get(r, 8, 5000) || r[0] != 5 || r[1] != 0xFF || r[2] != reg || crc(r, 7) != r[7]) return false; v = (uint32_t)r[3] << 24 | r[4] << 16 | r[5] << 8 | r[6]; return true; }
    static bool write(uint8_t reg, uint32_t v) {
        uint32_t a, b; if (!read(2, a)) return false;
        uint8_t w[8] = {5, 0, (uint8_t)(reg | 0x80), (uint8_t)(v >> 24), (uint8_t)(v >> 16), (uint8_t)(v >> 8), (uint8_t)v, 0}; put(w, 8); return read(2, b) && (uint8_t)(b - a) == 1;      // the chip counts good writes
    }
    bool configure() {
        int cs = (int)(want * 1.41421f * 32 * 0.13f / 0.325f - 0.5f); if (cs > 24) cs = 24; if (cs < 0) cs = 0;                      // 0.11 ohm sense resistors + 0.02 internal; 24 = 1.38 A RMS, 1.95 A peak: the driver board is rated 2 A peak
        bool ok = write(0x00, 1 << 2 | 1 << 6 | 1 << 7 | 1 << 8)                                                                      // SpreadCycle, UART control, step filter
            && write(0x6C, 3 | 4 << 4 | 1 << 7 | 2 << 15 | 0 << 24)                                                                   // chopper: toff 3, hstrt 4, hend 1, tbl 2, 256 microsteps
            && write(0x10, (cs / 2) | cs << 8 | 6 << 16) && write(0x11, 20) && write(0x01, 7);                                         // half current at rest, clear the reset flag
        if (ok) amps = want; return ok;
    }
    void service(bool motor) {                       // call about 10 times a second
        uint32_t g, d; bool bad = false;
        if (!configured || amps != want) configured = configure();
        if (configured && read(1, g) && read(0x6F, d)) { silent = 0; status = d; if (g & 5) { bad = true; configured = false; } if (d & 0x3E) bad = true; }      // reset or undervoltage; overtemperature or short
        else if (++silent > 5) bad = true;
        fault->store(bad); gpio_put(en, !(motor && configured));
    }
};
}  // namespace hw
