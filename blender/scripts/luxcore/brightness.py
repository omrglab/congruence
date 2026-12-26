"""Every light in the picture from published figures. Watts are optical, per colour channel. python brightness.py prints the audit.
LEDs: WS2812B-V6 typical 310 / 780 / 215 mcd (R/G/B, 12 mA, 120 deg = Lambertian, so lm = pi x cd); SK6812 3535 minis are in the same range.
Laser: 20 W RGB projector, split 6 / 7 / 7 W R/G/B like one reseller's 40 W model. Scanning 16 points it is on each beam 1/16 of the time, less LIT for blanked moves (assumed)."""
import math
MCD, LM_PER_W = (310, 780, 215), (219, 485, 56)                            # at about 625 / 520 / 467 nm
LED_MW = [m / 1000 * math.pi / k * 1000 for m, k in zip(MCD, LM_PER_W)]     # full channel, one pixel
PIXEL_W = min(LED_MW) / 1000                                               # colour-true mixing: the weakest channel (red) sets full scale
DIE = PIXEL_W / (math.pi * 3.2e-3 ** 2)                                     # chip radiance, base ring, 45 px at 72/m
PANEL = PIXEL_W / (math.pi * 3.5e-3 ** 2)                                   # chip radiance, arm windows, 34 px at 60/m
N, LIT, LASER = 16, .67, (6, 7, 7)
BEAM_W = min(LASER) / N * LIT                                              # per beam, for a colour value of 1
if __name__ == "__main__":
    print("one LED, full channel, mW R/G/B:", [round(x, 1) for x in LED_MW], " used per colour value 1: %.1f" % (PIXEL_W * 1e3))
    for n, c in (("cyan", (0, .85, 1)), ("orange", (1, .22, 0))):
        ma = sum(x * PIXEL_W * 1e3 / m * 12 for x, m in zip(c, LED_MW)); print(f"base ring {n}: light {sum(c) * PIXEL_W * 45:.2f} W, electrical {ma * 45 * 5 / 1000:.1f} W (firmware cap 5 W still, 2 W moving)")
    print("radiance: ring chip %.0f (was 1360), arm chip %.0f (was 510); beam %.2f W per channel (was 1.74)" % (DIE, PANEL, BEAM_W))
