// Base board: core 1 = 4000 Hz pan motion, homing, interlock and the yoke link. Core 0 = network, settings, driver, LEDs, USB console.
#include <EEPROM.h>
#include <head.h>
#include <leds.h>
#include <pins_base.h>
#include <lmhw.h>
#include <w5500.h>
#include <hardware/watchdog.h>
#include <pico/unique_id.h>
using namespace pins_base;
static rt::Base rtb; static head::Net net; static w5500::Chip eth; static w5500::Http http(eth); static hw::Stepper stepper; static hw::Pump pump; static hw::Mt6835 enc; static hw::Rs485 bus; static hw::Tmc tmc; static hw::Leds ring;
static rt::Shared<rt::View> view; static std::atomic<bool> go{false}, motor{false}; static std::atomic<uint32_t> ticks{0}, tick_max{0}, overruns{0};
static uint32_t ring_rgb = 0, ring_shown = 1; static int identify_until = 0; static int reply_socket = 0;
struct Platform : head::Hw {
    void send(const head::Peer& to, const void* d, size_t n) override { eth.send(to.port == dmx::ARTNET_PORT ? 1 : 0, to, d, n); }
    void leds(int z, uint8_t r, uint8_t g, uint8_t b) override { uint32_t c = (uint32_t)r << 16 | g << 8 | b; if (z == 0) ring_rgb = c; else if (z == 1) rtb.led_drive = c; else rtb.led_passive = c; }
    void identify(int s) override { identify_until = millis() + s * 1000; }
    bool save(const settings::Settings& s) override { settings::Settings t = s; t.seal(); EEPROM.put(0, t); return EEPROM.commit(); }      // stops core 1 for a moment: only called with the interlock open
    void reboot() override { rp2040.reboot(); }
} platform;

void setup1() { while (!go) tight_loop_contents(); }
void loop1() {
    static int64_t next = 0; int64_t now = time_us_64();
    if (!next) next = now;
    if (now < next) { if (bus.poll() && bus.dec.type == link485::STATUS && bus.dec.len == sizeof(link485::Status)) { link485::Status s; memcpy(&s, bus.dec.payload, sizeof s); rtb.status(time_us_64(), s); } return; }
    if (now - next > 2000) { overruns++; next = now; }              // fell behind (settings were being saved): carry on from here, do not catch up in a burst
    double deg = 0; bool ok = enc.read(deg); rt::Out o = rtb.tick(now, ok, deg, gpio_get(PAN_INDEX));      // slot open = light on the sensor = low; the flag blocks it = high
    stepper.run(o.steps); pump.tick(o.pump); motor = o.motor; if (o.send) bus.send(link485::SETPOINT, &o.sp, sizeof o.sp);
    view.put(rtb.view); ticks++; uint32_t us = (uint32_t)(time_us_64() - now); if (us > tick_max) tick_max = us; next += 250;
}

static void console(const rt::View& v) {                             // USB, for the first setup: "set unit 3", "save", "get", "status", "home", "cal pan", "cal tilt", "reboot"
    static char l[64]; static int n = 0; while (Serial.available()) { char c = Serial.read(); if (c != '\n' && c != '\r') { if (n < 63) l[n++] = c; continue; } l[n] = 0; if (!n) continue; n = 0; char a[24] = "", b[24] = ""; double x = 0; int k = sscanf(l, "%23s %23s %lf", a, b, &x);
        auto ctl = [&](uint8_t op) { net.ctrl(time_us_64(), head::Peer(), 0, {0, op, 0}, v); Serial.println(v.armed ? "refused or done (interlock closed)" : "ok"); };
        if (!strcmp(a, "get")) for (int i = 0; i < settings::COUNT; i++) { if (k < 2 || !strcmp(b, settings::info(i).name)) Serial.printf("%s %.6g\n", settings::info(i).name, net.cfg.v[i]); }
        else if (!strcmp(a, "set") && k == 3) { bool ok = false; for (int i = 0; i < settings::COUNT; i++) if (!strcmp(b, settings::info(i).name) && !v.armed && net.cfg.set(i, x)) { net.load(); net.push({rt::CFG, false, i, 0, x, 0, 1}); ok = true; } Serial.println(ok ? "ok (address changes need save + reboot)" : "refused"); }
        else if (!strcmp(a, "save")) ctl(lmp::OP_SAVE); else if (!strcmp(a, "home")) ctl(lmp::OP_HOME); else if (!strcmp(a, "reboot")) ctl(lmp::OP_REBOOT); else if (!strcmp(a, "cal")) ctl(!strcmp(b, "tilt") ? lmp::OP_CAL_TILT : lmp::OP_CAL_PAN);
        else Serial.printf("state %d yoke %d armed %d why 0x%lx pan %.4f/%.4f tilt %.4f/%.4f vbus %.2f eth %d link %d source %d rate %u tmc %d 0x%08lx yoke-fault %d tick-max %lu us overruns %lu bus-bad %lu\n", v.state, v.yoke_state, v.armed, (unsigned long)v.why, v.pan, v.pan_cmd, v.tilt, v.tilt_cmd, v.vbus / 100.0, eth.ok, eth.link(), net.src, net.rate, tmc.configured, (unsigned long)tmc.status, v.yoke_faults, (unsigned long)tick_max.load(), (unsigned long)overruns.load(), (unsigned long)bus.dec.bad); }
}
void setup() {
    Serial.begin(115200); pump.begin(INTERLOCK_PUMP); tmc.begin(TMC_UART_TX, TMC_UART_RX, TMC_EN, &rtb.driver_fault);
    for (uint p : {STATUS_R, STATUS_G, STATUS_B}) { pinMode(p, OUTPUT); analogWrite(p, 0); } gpio_init(PAN_INDEX); gpio_init(HALL_RESET); ring.begin(RING_LED);
    EEPROM.begin(1024); static settings::Settings s, f; EEPROM.get(0, f); if (f.valid()) s = f;
    pico_unique_board_id_t id; pico_get_unique_board_id(&id); memcpy(net.uid, id.id, 8); net.mac[0] = 2; memcpy(net.mac + 1, id.id + 3, 5);
    net.init(s, &platform, &rtb.in); rtb.init(s); tmc.want = s[settings::pan_amps];
    stepper.begin(TMC_STEP, TMC_DIR); enc.begin(ENC_SCK, ENC_MOSI, ENC_MISO, ENC_CS); bus.begin(RS485_TX, RS485_RX, RS485_DE); go = true;
    if (eth.begin(ETH_SCK, ETH_MOSI, ETH_MISO, ETH_CS, ETH_RST, net.mac, net.ip, (int)s[settings::mask_bits])) {
        int u = (int)s[settings::sacn_universe]; uint8_t group[4] = {239, 255, (uint8_t)(u >> 8), (uint8_t)u};
        eth.udp(0, lmp::PORT); eth.udp(1, dmx::ARTNET_PORT); eth.udp(2, dmx::SACN_PORT, group); eth.udp(3, dmx::SACN_PORT);
    }
    http.srv.net = &net; http.srv.mask_bits = (uint8_t)s[settings::mask_bits]; watchdog_enable(500, true);
}
void loop() {
    static uint32_t slow = 0, lit = 0, seen = 0, fed = 0, magnet = 0; rt::View v = view.get(); head::Peer from; int n;
    if (eth.ok) for (int s = 0; s < 4; s++) for (int k = 0; k < 4 && (n = eth.recv(s, from)); k++) { int64_t t = time_us_64(); if (s == 0) net.native(t, from, eth.buf, n, v); else if (s == 1) net.artnet(t, from, eth.buf, n, v); else net.sacn(t, eth.buf, n); }
    if (eth.ok) http.poll(v, tick_max.load());
    net.poll(time_us_64(), v, (uint16_t)tick_max.load()); console(v);
    uint32_t ms = millis(); if (ticks != seen) { seen = ticks; fed = ms; } if (ms - fed < 100) watchdog_update();      // core 1 stopped = reset
    if (ms - lit >= 16) {                                            // 60 times a second at most; the strip takes 1.4 ms
        lit = ms; int n = (int)net.cfg[settings::ring_leds]; uint32_t c = leds::limit((int)(identify_until - ms) > 0 ? (ms / 250 & 1 ? 0xFFFFFF : 0) : ring_rgb, n, leds::RING_W);
        if (c != ring_shown) { ring_shown = c; ring.fill(c, n); }
    }
    if (ms - slow < 100) return;
    slow = ms; tmc.want = net.cfg[settings::pan_amps]; tmc.service(motor);
    bool bad = v.state == rt::FAULT || v.state == rt::UNCALIBRATED || !eth.ok; analogWrite(STATUS_R, bad ? 80 : 0); analogWrite(STATUS_G, v.armed ? 80 : 0); analogWrite(STATUS_B, !bad && !v.armed ? 80 : 0);
    if (gpio_get(HALL_RESET)) { if (magnet > 30 && magnet < 100) rp2040.reboot(); magnet = 0; } else if (++magnet == 100 && !v.armed) { settings::Settings d; platform.save(d); rp2040.reboot(); }      // magnet 3-10 s = restart, 10 s = factory settings
}
