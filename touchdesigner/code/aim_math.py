# Mirror maths for all heads at once (numpy, no per-head loop). Same conventions as core/aim.h: head frame Z up, pan about Z, mirror faces -Y at 0 / 0.
# Metres, degrees, float64. Arrays are 3 x heads.
import numpy as np


def layout(count, radius, height, projector):
    """Ring of heads: unit 1 at the front (-Y), anticlockwise from above, each head's back (+Y) facing out. Only changes with the parameters."""
    phi = np.radians(-90 + 360 * np.arange(count) / count)
    pos = np.array([radius * np.cos(phi), radius * np.sin(phi), np.full(count, float(height))])
    a = pos - np.array(projector, float)[:, None]
    dist = np.maximum(np.sqrt((a * a).sum(0)), 1e-9)
    return pos, np.degrees(phi) - 90, a / dist, dist


def _wrap(d):
    return d - 360 * np.round(d / 360)


def solve(pos, yaw, a, target, pan, tilt):
    """Nearest mirror angles that send each beam through its target. ok = False where no angle exists (those keep the old one)."""
    b = target - pos
    lb = np.sqrt((b * b).sum(0))
    s = b / np.maximum(lb, 1e-9) - a
    ls = np.sqrt((s * s).sum(0))
    ok = (lb > 1e-6) & (ls > 1e-3)
    y = np.radians(yaw)
    nx, ny = np.cos(y) * s[0] + np.sin(y) * s[1], np.cos(y) * s[1] - np.sin(y) * s[0]
    c = np.hypot(nx, ny)
    t = np.degrees(np.arctan2(s[2], c))
    p = np.where(c > 1e-6, np.degrees(np.arctan2(nx, -ny)), pan)
    dp1, dt1, dp2, dt2 = _wrap(p - pan), _wrap(t - tilt), _wrap(p + 180 - pan), _wrap(180 - t - tilt)
    two = np.maximum(abs(dp2), abs(dt2)) < np.maximum(abs(dp1), abs(dt1)) - 1e-9
    return pan + np.where(ok, np.where(two, dp2, dp1), 0), tilt + np.where(ok, np.where(two, dt2, dt1), 0), ok


def beam(yaw, a, pan, tilt):
    """Outgoing beam directions for given mirror angles."""
    p, t = np.radians(pan + yaw), np.radians(tilt)
    n = np.array([np.cos(t) * np.sin(p), -np.cos(t) * np.cos(p), np.sin(t)])
    return a - 2 * (a * n).sum(0) * n


def write(chop, names, rows):
    """Fill a Script CHOP, one channel per row."""
    rows = rows.astype(np.float32)
    chop.isTimeSlice = False
    chop.clear()
    chop.numSamples = rows.shape[1]
    for k, row in zip(names, rows):
        chop.appendChan(k).copyNumpyArray(row)
