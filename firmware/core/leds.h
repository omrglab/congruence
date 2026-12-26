// How bright the LED strips may get. The 5 V supplies and the PoE budget leave 2 W for the base ring and 1 W for both arms together.
#pragma once
#include <stdint.h>
namespace leds {
constexpr double PER_CHANNEL = 0.06;                 // W: one colour of one WS2812B at full (12 mA at 5 V)
constexpr double RING_W = 2.0, ARM_W = 0.5;
constexpr int ARM_LEDS = 17;                         // on each arm
// The same colour, dimmed as a whole when n LEDs of it would need more than `watts`.
inline uint32_t limit(uint32_t rgb, int n, double watts) {
    uint32_t r = rgb >> 16 & 255, g = rgb >> 8 & 255, b = rgb & 255; double w = n * PER_CHANNEL * (r + g + b) / 255.0;
    if (w <= watts) return rgb & 0xFFFFFF;
    double k = watts / w; return (uint32_t)(r * k) << 16 | (uint32_t)(g * k) << 8 | (uint32_t)(b * k);
}
}
