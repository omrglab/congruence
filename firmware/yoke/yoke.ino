// Yoke board: core 1 = 4000 Hz tilt motion and the link to the base. Core 0 = driver, arm lights, supply voltage.
#include <rt.h>
#include <leds.h>
#include <pins_yoke.h>
#include <lmhw.h>
#include <hardware/adc.h>
#include <hardware/watchdog.h>
using namespace pins_yoke;
static rt::Yoke y; static hw::Stepper stepper; static hw::Mt6835 enc; static hw::Rs485 bus; static hw::Tmc tmc; static hw::Leds drive, passive;
static std::atomic<bool> go{false}, motor{false}; static std::atomic<uint32_t> ticks{0}; static constexpr int PANEL_LEDS = 24;      // send more than the strip has (17): extra data is ignored
void setup1() { while (!go) tight_loop_contents(); }
void loop1() {
    static int64_t next = 0, reply = 0; int64_t now = time_us_64(); if (!next) next = now;
    if (now < next) {
        if (bus.poll() && bus.dec.type == link485::SETPOINT && bus.dec.len == sizeof(link485::Setpoint)) { link485::Setpoint s; memcpy(&s, bus.dec.payload, sizeof s); now = time_us_64(); y.setpoint(now, s); reply = now + 100; }      // the base needs a moment to stop driving the pair
        if (reply && now >= reply) { reply = 0; link485::Status s = y.status(now, (uint8_t)bus.dec.bad); bus.send(link485::STATUS, &s, sizeof s); }
        return;
    }
    if (now - next > 2000) next = now;
    double deg = 0; bool ok = enc.read(deg), m; stepper.run(y.tick(now, ok, deg, m)); motor = m; ticks++; next += 250;
}
void setup() {
    Serial.begin(115200); y.init(); tmc.begin(TMC_UART_TX, TMC_UART_RX, TMC_EN, &y.driver_fault); adc_init(); adc_gpio_init(VBUS_SENSE); drive.begin(PANEL_LED_DRIVE); passive.begin(PANEL_LED_PASSIVE);
    stepper.begin(TMC_STEP, TMC_DIR); enc.begin(ENC_SCK, ENC_MOSI, ENC_MISO, ENC_CS); bus.begin(RS485_TX, RS485_RX, RS485_DE); go = true; watchdog_enable(500, true);
}
void loop() {
    static uint32_t slow = 0, seen = 0, fed = 0, cd = 1, cp = 1; uint32_t ms = millis(); if (ticks != seen) { seen = ticks; fed = ms; } if (ms - fed < 100) watchdog_update();
    uint32_t d = (uint32_t)y.val[link485::M_LED_DRIVE], p = (uint32_t)y.val[link485::M_LED_PASSIVE]; if (d != cd) drive.fill(leds::limit(cd = d, leds::ARM_LEDS, leds::ARM_W), PANEL_LEDS); if (p != cp) passive.fill(leds::limit(cp = p, leds::ARM_LEDS, leds::ARM_W), PANEL_LEDS);
    if (ms - slow < 100) { delay(2); return; }
    slow = ms; if (y.val[link485::M_AMPS] > 0) { tmc.want = y.val[link485::M_AMPS]; tmc.service(motor); }
    adc_select_input(0); y.vbus = (uint16_t)(adc_read() * (330.0f * 11 / 4096));
    if (Serial.available()) { while (Serial.available()) Serial.read(); Serial.printf("state %d enc %.4f pos %.4f link-bad %lu tmc %d 0x%08lx vbus %.2f\n", y.state, y.enc.last, y.pos(), (unsigned long)bus.dec.bad, tmc.configured, (unsigned long)tmc.status, y.vbus / 100.0); }
}
