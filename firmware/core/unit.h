// Drive constants. Ratios from cad/params.py; modes from cad/assembly.py (retune from the IMU on unit 1).
#pragma once
namespace unit {
constexpr int MICROSTEPS = 256;                   // native: at 1/64 one tilt step is 0.0056 deg, over the 0.005 spec
constexpr double PAN_RATIO = 7.5, TILT_RATIO = 5.0;
constexpr double PAN_SPD = 200.0 * MICROSTEPS * PAN_RATIO / 360.0, TILT_SPD = 200.0 * MICROSTEPS * TILT_RATIO / 360.0;
constexpr double PAN_HZ = 81.0, TILT_HZ = 137.0, ZETA = 0.02;
constexpr double PAN_BOX_MS = 12.0, TILT_BOX_MS = 8.0;   // ~1 belt-mode period each: keeps residual in spec with the mode 20 % off
}
