// Base <-> yoke RS-485 frames: COBS framing (0x00 ends a frame) + CRC-16/CCITT-FALSE.
#pragma once
#include <cstdint>
#include <cstddef>
#include <cstring>
namespace link485 {
constexpr size_t MAX_PAYLOAD = 48, MAX_WIRE = MAX_PAYLOAD + 6;
enum Type : uint8_t { SETPOINT = 1, STATUS = 2, CONFIG = 3, LEDS = 4 };

inline uint16_t crc16(const uint8_t* d, size_t n) {
    uint16_t c = 0xFFFF;
    while (n--) { c ^= (uint16_t)(*d++ << 8); for (int i = 0; i < 8; i++) c = c & 0x8000 ? (c << 1) ^ 0x1021 : c << 1; }
    return c;
}
// -> bytes on the wire (0 = payload too long)
inline size_t encode(uint8_t type, uint8_t seq, const void* pl, size_t n, uint8_t* w) {
    if (n > MAX_PAYLOAD) return 0;
    uint8_t r[MAX_PAYLOAD + 4]; r[0] = type; r[1] = seq; memcpy(r + 2, pl, n);
    uint16_t c = crc16(r, n + 2); r[n + 2] = c >> 8; r[n + 3] = c & 255;
    size_t o = 1, code = 0;
    for (size_t i = 0; i < n + 4; i++) if (r[i]) w[o++] = r[i]; else { w[code] = (uint8_t)(o - code); code = o++; }
    w[code] = (uint8_t)(o - code); w[o++] = 0;
    return o;
}
struct Decoder {
    uint8_t b[MAX_WIRE], type = 0, seq = 0, payload[MAX_PAYLOAD]; size_t n = 0, len = 0; bool over = false; uint32_t bad = 0;
    bool feed(uint8_t c) {                          // true = a valid frame is in type / seq / payload / len
        if (c) { if (n < MAX_WIRE) b[n++] = c; else over = true; return false; }
        size_t m = n; bool o = over; n = 0; over = false;
        if (!m) return false;
        uint8_t r[MAX_WIRE]; size_t k = 0, i = 0;
        while (!o && i < m) {
            size_t e = i + b[i];
            if (e > m) { o = true; break; }
            for (i++; i < e; i++) r[k++] = b[i];
            if (i < m) r[k++] = 0;
        }
        if (o || k < 4 || k - 4 > MAX_PAYLOAD || crc16(r, k - 2) != (uint16_t)(r[k - 2] << 8 | r[k - 1])) { bad++; return false; }
        type = r[0]; seq = r[1]; len = k - 4; memcpy(payload, r + 2, len);
        return true;
    }
};

// One exchange per millisecond at 1 Mbaud (SN65HVD12 limit): 26 bytes out + 100 us gap + 19 back = 550 us. Both fit the 32-byte UART FIFO.
constexpr uint32_t BAUD = 1000000;
constexpr int SETPOINT_WIRE_US = 260;
#pragma pack(push, 1)
struct Setpoint { uint32_t t_us; int32_t pos; float vel; uint8_t flags, speed, mux; float val; };   // pos: 2^24 per turn, wraps
struct Status { int32_t pos; int16_t err; uint8_t state, faults; uint16_t vbus_10mv; uint8_t bad, mux; };  // err: 0.001 deg
#pragma pack(pop)
static_assert(sizeof(Setpoint) + 6 <= 32 && sizeof(Status) + 6 <= 32, "must fit the UART FIFO");
enum SetFlags : uint8_t { MOTOR_ON = 1, REHOME = 2, HOLD = 4 };
enum Mux : uint8_t { M_HZ, M_ZETA, M_BOX, M_AMPS, M_CAL, M_VMAX, M_AMAX, M_SIGN, M_MATCH, M_LED_DRIVE, M_LED_PASSIVE, M_COUNT };
}  // namespace link485
