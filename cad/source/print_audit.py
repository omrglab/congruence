"""Print-readiness audit of every printed part, in its print orientation (2026-12-15).
Per part: valid single solid, bed fit (Bambu P2S 256 cube), overhang area steeper than 45 deg (needs
support unless it is a short bridge), downward horizontal faces (bridges / ceilings: the widest one is listed
with its smaller span), and an STL in print orientation -> out/stl/<part>.stl.
Run: ~/.venvs/v4cad/Scripts/python.exe print_audit.py   (writes out/print_audit.txt)"""
import os, io, math, contextlib
import numpy as np
from build123d import Vector, Rot, export_stl

ORIENT = {                                   # part -> (print 'up' direction in model coords, how it sits)
    "mirror carrier": ((0, -1, 0), "back skin down"),
    "mirror bezel (printed)": ((0, 1, 0), "front face down"),
    "magnet cap (printed)": ((1, 0, 0), "magnet face down"),
    "yoke body (printed)": ((0, 1, 0), "front face down"),
    "cover drive arm": ((-1, 0, 0), "outside face down"),
    "cover passive arm": ((1, 0, 0), "outside face down"),
    "cover crossbar": ((0, -1, 0), "outside face down"),
    "cover drive arm window (clear PETG)": ((-1, 0, 0), "outside face down, fused with the drive panel (AMS)"),
    "cover passive arm window (clear PETG)": ((1, 0, 0), "outside face down, fused with the passive panel (AMS)"),
    "flange cup (printed)": ((0, 0, 1), "bottom down, pocket up"),
    "coupler cup + index fin": ((0, 0, 1), "web down"),
    "pan carrier (printed)": ((0, 0, -1), "plate top down"),
    "encoder cap": ((0, 0, 1), "floor down"),
    "base tub": ((0, 0, 1), "floor down"),
    "lid": ((0, 0, -1), "top down"),
    "lid rain ring (printed)": ((0, 0, 1), "flat down"),
    "light ring (PETG translucent)": ((0, 0, 1), "flange down"),
    "slip-ring lead clip (printed)": ((0, 0, 1), "flat down"),
}
ALT = {}
BED = 256.0


def _rot_to_up(up):
    """Rotation taking `up` to +Z (for the STL and the bed-frame bbox)."""
    u = {(0, 0, 1): Rot(0, 0, 0), (0, 0, -1): Rot(180, 0, 0), (0, 1, 0): Rot(90, 0, 0), (0, -1, 0): Rot(-90, 0, 0),
         (1, 0, 0): Rot(0, -90, 0), (-1, 0, 0): Rot(0, 90, 0)}
    return u[tuple(up)]


def analyse(shape, up):
    up = np.array(up, float)
    s = _rot_to_up(tuple(int(v) for v in up)) * shape
    bb = s.bounding_box()
    z0 = bb.min.Z
    steep = flat = 0.0
    flats = []
    for f in s.faces():
        verts, tris = f.tessellate(0.2, 0.3)
        if not tris:
            continue
        P = np.array([(v.X, v.Y, v.Z) for v in verts])
        fa = 0.0
        for t in tris:
            a, b, c = P[t[0]], P[t[1]], P[t[2]]
            n = np.cross(b - a, c - a)
            ar = np.linalg.norm(n) / 2
            if ar < 1e-9:
                continue
            n = n / (2 * ar)
            cen = (a + b + c) / 3
            nf = f.normal_at(Vector(*cen))
            if n @ np.array([nf.X, nf.Y, nf.Z]) < 0:
                n = -n
            if min(a[2], b[2], c[2]) < z0 + 0.25 and max(a[2], b[2], c[2]) < z0 + 0.25:
                continue                                  # on the bed
            if n[2] < -0.985:
                flat += ar; fa += ar
            elif n[2] < -math.cos(math.radians(45)) - 1e-3:
                steep += ar
        if fa > 1.0:
            fb = f.bounding_box()
            flats.append((fa, min(fb.size.X, fb.size.Y), round(fb.min.Z - z0, 1)))
    flats.sort(reverse=True)
    return dict(size=(bb.size.X, bb.size.Y, bb.size.Z), steep=steep, flat=flat, flats=flats[:3], solid=s)


def main():
    with contextlib.redirect_stdout(io.StringIO()):
        import assembly as A
    out = os.path.join(A.OUT, "stl")
    os.makedirs(out, exist_ok=True)
    L = ["== print audit (orientation, solids, bed fit, overhang > 45 deg, downward flats = bridges/ceilings)"]
    for p in A.R:
        if not p.printed:
            continue
        sh = p.shape
        nsol = len(sh.solids())
        for k, (up, how) in enumerate([ORIENT.get(p.name, ((0, 0, 1), "?"))] + ALT.get(p.name, [])):
            r = analyse(sh, up)
            sx, sy, sz = r["size"]
            fit = "OK" if max(sx, sy, sz) <= BED else "TOO BIG"
            tag = "" if k == 0 else "   alt: "
            L.append(f"{tag}{p.name} [{how}]: valid {sh.is_valid}, solids {nsol}, {sx:.0f} x {sy:.0f} x {sz:.0f} {fit}; "
                     f"overhang>45 {r['steep']:.0f} mm2; down-flats {r['flat']:.0f} mm2"
                     + (" (largest: " + ", ".join(f"{a:.0f} mm2 span {s_:.0f} at z{z}" for a, s_, z in r["flats"]) + ")"
                        if r["flats"] else ""))
            if k == 0:
                fn = "".join(ch if ch.isalnum() else "_" for ch in p.name).strip("_")
                export_stl(r["solid"], os.path.join(out, f"{fn}.stl"))
    txt = "\n".join(L)
    open(os.path.join(A.OUT, "print_audit.txt"), "w", encoding="utf-8").write(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()
