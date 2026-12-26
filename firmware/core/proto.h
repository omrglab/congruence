// Laser Mirror Protocol (LMP) v1 over UDP. Little-endian, packed. Described in ../PROTOCOL.md.
#pragma once
#include <cstdint>
#include <cstddef>
#include <cstring>
namespace lmp {
constexpr uint16_t PORT = 7447; constexpr uint8_t VERSION = 1, ALL = 255;
constexpr double PER_TURN = 16777216.0, DEG = 360.0 / PER_TURN, POINT_MM = 0.01;      // angles: 2^24 per turn, int32, wraps after 256 turns
enum Type : uint8_t { MOTION = 1, CUE = 2, SPIN = 3, LED = 4, CTRL = 5, SET = 6, DISCOVER = 7, KEEP = 8, GET = 9, TELEM = 0x81, VALUE = 0x86, INFO = 0x87 };
enum Flags : uint8_t { ENABLE = 1 };                                                     // laser may be on (the head still decides)
enum Space : uint8_t { ANGLE = 0, POINT = 1 };
enum Zone : uint8_t { RING = 0, DRIVE = 1, PASSIVE = 2, ZONE_ALL = 3 };
enum Op : uint8_t { OP_HOME = 1, OP_STOP = 2, OP_IDENTIFY = 3, OP_SAVE = 4, OP_REBOOT = 5, OP_TELEM_HZ = 6, OP_CAL_PAN = 7, OP_CAL_TILT = 8, OP_DEFAULTS = 9 };
#pragma pack(push, 1)
struct Header { char m[2]; uint8_t ver, type; uint16_t session, seq; uint64_t t_us; uint16_t delay_us; uint8_t count, samples; };      // delay 0 = head decides
struct MotionHead { uint16_t dt_us; uint8_t space, rsv; };                              // then count x { UnitHead, samples x int32[2 or 3] }
struct UnitHead { uint8_t unit, flags; };
struct CueRec { uint8_t unit, flags, space, rsv; int32_t a, b, c; uint64_t t_end; };
struct SpinRec { uint8_t unit, flags; uint16_t rsv; int32_t pan, tilt; };               // 0.001 deg/s
struct LedRec { uint8_t unit, zone, r, g, b; };
struct CtrlRec { uint8_t unit, op; uint16_t arg; };
struct SetRec { uint8_t unit, key; double value; };
struct GetRec { uint8_t unit, key; };
struct Telem { Header h; uint8_t unit, state, source, armed; uint32_t why; int32_t pan_cmd, tilt_cmd, pan, tilt; uint16_t delay_us, need_us, rate_hz, vbus_10mv; uint32_t rx, lost, late; uint8_t link_bad, drv; uint16_t tick_max_us; };
struct InfoPkt { Header h; uint8_t unit, fw_major, fw_minor, hw; uint8_t uid[8], ip[4], mac[6]; uint16_t artnet, sacn, dmx; };
struct ValuePkt { Header h; uint8_t unit, key; double value; char name[20]; };
#pragma pack(pop)
static_assert(sizeof(Header) == 20 && sizeof(CueRec) == 24 && sizeof(SpinRec) == 12 && sizeof(SetRec) == 10 && sizeof(Telem) == 68 && sizeof(InfoPkt) == 48 && sizeof(ValuePkt) == 50, "wire layout");
template <class T> inline T get(const uint8_t* p) { T x; memcpy(&x, p, sizeof x); return x; }
inline bool header(const uint8_t* d, size_t n, Header& h) {
    if (n < sizeof(Header)) return false;
    h = get<Header>(d); return h.m[0] == 'L' && h.m[1] == 'M' && h.ver == VERSION;
}
inline Header make(uint8_t type, uint16_t session, uint16_t seq, uint64_t t) { return {{'L', 'M'}, VERSION, type, session, seq, t, 0, 1, 1}; }
}  // namespace lmp
