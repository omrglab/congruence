// Mirror angles that send the laser to a 3D point. Millimetres and degrees.
// Head frame: pan about +Z, tilt about X, mirror faces -Y at pan 0 / tilt 0, positive tilt looks up. The pivot is the mirror surface.
#pragma once
#include <cmath>
namespace aim {
struct V { double x, y, z; };
inline V operator-(V a, V b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
inline V operator+(V a, V b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
inline V operator*(V a, double k) { return {a.x * k, a.y * k, a.z * k}; }
inline double dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
inline V unit(V a) { double n = std::sqrt(dot(a, a)); return n > 0 ? a * (1 / n) : V{0, 0, 0}; }
constexpr double RAD = 0.017453292519943295;
inline V normal(double pan, double tilt) {
    double p = pan * RAD, t = tilt * RAD; return {std::cos(t) * std::sin(p), -std::cos(t) * std::cos(p), std::sin(t)};
}
struct Pose {
    V pos{0, 0, 0}; double m[9] = {1, 0, 0, 0, 1, 0, 0, 0, 1};      // rows of head -> world
    void set(V p, double yaw, double pitch, double roll) {          // Rz(yaw) Ry(pitch) Rx(roll)
        double a = yaw * RAD, b = pitch * RAD, c = roll * RAD, ca = cos(a), sa = sin(a), cb = cos(b), sb = sin(b), cc = cos(c), sc = sin(c);
        double r[9] = {ca * cb, ca * sb * sc - sa * cc, ca * sb * cc + sa * sc, sa * cb, sa * sb * sc + ca * cc, sa * sb * cc - ca * sc, -sb, cb * sc, cb * cc};
        pos = p; for (int i = 0; i < 9; i++) m[i] = r[i];
    }
    V to_world(V a) const { return {m[0] * a.x + m[1] * a.y + m[2] * a.z, m[3] * a.x + m[4] * a.y + m[5] * a.z, m[6] * a.x + m[7] * a.y + m[8] * a.z}; }
    V to_head(V a) const { return {m[0] * a.x + m[3] * a.y + m[6] * a.z, m[1] * a.x + m[4] * a.y + m[7] * a.z, m[2] * a.x + m[5] * a.y + m[8] * a.z}; }
};
// pan / tilt come in as the present angles and leave as the nearest of the two solutions. false = no such mirror angle
inline bool solve(const Pose& h, V laser, V target, double& pan, double& tilt) {
    V in = unit(h.pos - laser), out = unit(target - h.pos), s = out - in;
    if (dot(in, in) < .5 || dot(out, out) < .5 || dot(s, s) < 1e-6) return false;      // on the pivot, or straight through the mirror
    V n = h.to_head(unit(s)); double c = std::hypot(n.x, n.y);
    double t = std::atan2(n.z, c) / RAD, p = c > 1e-6 ? std::atan2(n.x, -n.y) / RAD : pan;
    double p1 = pan + std::remainder(p - pan, 360.0), t1 = tilt + std::remainder(t - tilt, 360.0);
    double p2 = pan + std::remainder(p + 180 - pan, 360.0), t2 = tilt + std::remainder(180 - t - tilt, 360.0);
    bool two = std::fmax(std::fabs(p2 - pan), std::fabs(t2 - tilt)) < std::fmax(std::fabs(p1 - pan), std::fabs(t1 - tilt)) - 1e-9;
    pan = two ? p2 : p1; tilt = two ? t2 : t1;
    return true;
}
}  // namespace aim
