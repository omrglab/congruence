"""Filleted printed envelopes. Each body = intersection of prisms extruded from three 2D profiles
(front XZ, side YZ, plan XY), so rounds are exact and the shell is the same profiles offset by the
wall. Rule: fillet vertical/overhead edges; CHAMFER edges that sit on the build plate."""
from build123d import (Polygon, Rectangle, RectangleRounded, Circle, Pos, Location, Plane, Axis,
                       extrude, offset, fillet, chamfer, Kind)
import params as P

PL_XZ = Plane(origin=(0, 0, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))   # local x->X, y->Z
PL_YZ = Plane(origin=(0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))    # local x->Y, y->Z


def _prism(face, plane, half=400.0):
    return extrude(Location(plane) * face, amount=half, both=True)


def _round_poly(pts, radii):
    """Polygon with per-vertex fillet radius (0 = sharp). radii maps vertex index -> r."""
    f = Polygon(*pts, align=None)
    for i, r in radii.items():
        if r <= 0:
            continue
        x, y = pts[i]
        v = [q for q in f.vertices() if abs(q.X - x) < 1e-6 and abs(q.Y - y) < 1e-6]
        f = fillet(v, r)
    return f


# ------------------------------------------------------------------ yoke U
# Styling (P.YOKE_STYLE; env YOKE_STYLE overrides for option studies). Arms are symmetric outside.
#   crest  - front-view arm tops as v2: short steep rise off the inner face, rounded apex, long gentle fall
#   facet  - Ayrton-like crisp version: flat arm tops with a 45 deg inner chamfer, octagonal side tips,
#            chamfered vertical and bottom edges
#   both   - BEVEL: 45 deg bevel frame round the mirror opening on the FRONT (arm inner-front edges +
#            crossbar top-front edge): opens grazing laser angles. FACET: front-bottom crossbar facets
#            between the pan-hub neck (|x| < FACET_X0, flange bolt pad) and the arm inner faces, so the
#            crossbar reads thinner and the arms read as running to the bottom. Back = service side (caps).
import math, os
YOKE_STYLES = {
    "plain": dict(top=None, tip="round", plan=("round", 8.0), bottom=("round", 10.0), side=("round", 8.0),
                  bevel=0.0, facet=0.0),
    # side-panel perimeter edges (outer top, outer vertical, outer bottom) R1.5 < the 1.8 panel thickness: the
    # panel seam sits on a flat, never part-way round a curve
    "crest": dict(top=(64.0, 15.0, 7.0, 3.0, 9.0, 1.5), tip="round", plan=("round", 1.5),
                  bottom=("chamfer", 6.0), side=("round", 8.0), bevel=6.0, facet=0.0),
    #   bottom outer corners C6: the side panel ends ON the chamfer crease (yoke_module.PANEL_Z0), so no sliver.
    #   C6 is the limit: a bigger chamfer lifts the drive-face seal land into the 2.5 key path of the lower
    #   tilt-motor screws (C8 0.1 mm, C10 blocked)
    # (front-bottom crossbar facets tried and dropped: styling only - no laser gain, -4% yoke stiffness),
    # facet = the print-clean style (2026-12-15): printed front face down, every OUTER face is vertical or 45 deg
    #   (oct tips + C6 side corners replace the crest's round tips / R8 side rounds that overhung the bed);
    #   plan R1.5 (R8 overhung the bed; a plan chamfer narrows the 80T entry at the drive-cap seam), outer-top
    #   R1.5 (panel seam on a flat), bottom C6 (C8 hits the tilt-motor lower-screw key path)
    "facet": dict(top=(45.0, 0.0, 10.0, 1.5, 1.5, 1.5), tip="oct", plan=("round", 1.5),
                  bottom=("chamfer", 6.0), side=("chamfer", 6.0), bevel=6.0, facet=18.0,
                  fade=(58.0, 75.0)),   # facets fade out before the arm-panel boss zone (x > 76): run through the
                                        # arm sides they cut away the front-bottom panel screw bosses
}
STYLE_NAME = os.environ.get("YOKE_STYLE", getattr(P, "YOKE_STYLE", "plain"))
STYLE = YOKE_STYLES[STYLE_NAME]
YOKE_R_INNER = 6.0        # arm/crossbar inside corner (limited by mirror sweep)
TIP_ZC = {None: 0.0}.get(STYLE["top"], 6.0 if STYLE["tip"] == "round" else 4.0)   # tips lifted so the top profile shows
TIP_OCT = 15.0            # octagonal tip chamfer (side view): 20 clips the drive-cap ledge the 80T passes
FACET_X0 = 26.0           # neck half-width (flange cup bolts inside), facet tapers in at 45 deg from here


def _offset_poly(pts, d):
    """Inward offset of a CCW polygon, d[k] = offset of edge k (pts[k] -> pts[k+1])."""
    n, L = len(pts), []
    for k in range(n):
        (x0, y0), (x1, y1) = pts[k], pts[(k + 1) % n]
        ln = math.hypot(x1 - x0, y1 - y0)
        nx, ny = -(y1 - y0) / ln, (x1 - x0) / ln
        L.append(((x0 + nx * d[k], y0 + ny * d[k]), ((x1 - x0) / ln, (y1 - y0) / ln)))
    out = []
    for k in range(n):
        (p, u), (q, v) = L[k - 1], L[k]
        det = u[0] * (-v[1]) - u[1] * (-v[0])
        t = ((q[0] - p[0]) * (-v[1]) - (q[1] - p[1]) * (-v[0])) / det
        out.append((p[0] + u[0] * t, p[1] + u[1] * t))
    return out


def _poly_face(pts, rad, inset, keep=()):
    """Offset CCW polygon (edges in keep not offset), then per-vertex rounds (r<0 = concave)."""
    q = _offset_poly(pts, [0.0 if k in keep else inset for k in range(len(pts))])
    f = Polygon(*q, align=None)
    for k, r in enumerate(rad):                   # deep insets can shorten an edge: shrink a round that no longer fits
        rr = (abs(r) + inset) if r < 0 else (r - inset)
        while rr > 0.3:
            v = [w for w in f.vertices() if abs(w.X - q[k][0]) < 1e-6 and abs(w.Y - q[k][1]) < 1e-6]
            try:
                f = fillet(v, rr); break
            except ValueError:
                rr *= 0.7
    return f


def _corner(p_prev, p, p_next, kind):
    """A convex corner as ([points], [radii]): round -> the vertex with r, chamfer -> two points c back."""
    k, v = kind
    if k == "round":
        return [p], [v]
    out = []
    for q in (p_prev, p_next):
        dx, dy = q[0] - p[0], q[1] - p[1]; ln = math.hypot(dx, dy)
        out.append((p[0] + dx / ln * v, p[1] + dy / ln * v))
    return out, [1.0, 1.0]


def _top(x_in, x_out, sgn, z_top, spec):
    """Arm top points from the outer face to the inner face (CCW order for sgn=+1)."""
    a_st, a_ge, dx, r_sh, r_ap, r_out = spec
    xa = x_in + dx
    za = z_top + r_ap * (1 / math.sin(math.radians(180 - a_st - a_ge) / 2) - 1) - 0.4
    z_sh = za - dx * math.tan(math.radians(a_st))
    z_out = za - (x_out - xa) * math.tan(math.radians(a_ge))
    return [(sgn * x_out, z_out), (sgn * xa, za), (sgn * x_in, z_sh)], [r_out, r_ap, r_sh]


def _xz_points():
    """Front (XZ) outline at inset 0, CCW, with per-vertex radii and the arm outer-face edge indices."""
    o, op, i = P.ARM_OUTER_X, P.ARM_OUTER_XP, P.ARM_INNER_X
    bot, top = P.CROSSBAR_BOT_Z, P.CROSSBAR_TOP_Z
    z_tip = TIP_ZC + P.ARM_DEPTH / 2
    pts, rad, outer = [], [], []
    c, r = _corner((-op, bot + 50), (-op, bot), (o, bot), STYLE["bottom"]); pts += c; rad += r
    c, r = _corner((-op, bot), (o, bot), (o, bot + 50), STYLE["bottom"]); pts += c; rad += r
    outer.append(len(pts) - 1)                    # drive outer face (last bottom point -> up)
    if STYLE["top"]:
        c, r = _top(i, o, 1, z_tip, STYLE["top"]); pts += c; rad += r
    else:
        pts += [(o, z_tip + 20), (i, z_tip + 20)]; rad += [0, 0]
    pts += [(i, top), (-i, top)]; rad += [-YOKE_R_INNER, -YOKE_R_INNER]
    if STYLE["top"]:
        c, r = _top(i, op, -1, z_tip, STYLE["top"]); pts += c[::-1]; rad += r[::-1]
    else:
        pts += [(-i, z_tip + 20), (-op, z_tip + 20)]; rad += [0, 0]
    outer.append(len(pts) - 1)                    # passive outer face (its top point -> down)
    return pts, rad, outer


def _xz_face(inset, keep_outer=False):
    pts, rad, outer = _xz_points()
    return _poly_face(pts, rad, inset, outer if keep_outer else ())


def _yz_face(inset):
    d2, bot = P.ARM_DEPTH / 2, P.CROSSBAR_BOT_Z
    pts, rad = [], []
    c, r = _corner((-d2, bot + 50), (-d2, bot), (d2, bot), STYLE["side"]); pts += c; rad += r
    c, r = _corner((-d2, bot), (d2, bot), (d2, bot + 50), STYLE["side"]); pts += c; rad += r
    if STYLE["tip"] == "oct":
        zt, ch = TIP_ZC + d2, TIP_OCT
        pts += [(d2, zt - ch), (d2 - ch, zt), (-d2 + ch, zt), (-d2, zt - ch)]; rad += [2.0] * 4
        return _poly_face(pts, rad, inset)
    pts += [(d2, TIP_ZC), (-d2, TIP_ZC)]; rad += [0, 0]
    return _poly_face(pts, rad, inset) + Pos(0, TIP_ZC) * Circle(d2 - inset)


def _xy_face(inset, keep_outer=False):
    o, op, d2 = P.ARM_OUTER_X, P.ARM_OUTER_XP, P.ARM_DEPTH / 2
    pts, rad = [], []
    corners = [(-op, -d2), (o, -d2), (o, d2), (-op, d2)]
    for k in range(4):
        c, r = _corner(corners[k - 1], corners[k], corners[(k + 1) % 4], STYLE["plan"]); pts += c; rad += r
    n = len(pts)
    keep = [k for k in range(n) if keep_outer and abs(pts[k][0] - pts[(k + 1) % n][0]) < 1e-6
            and abs(abs(pts[k][0]) - (o if pts[k][0] > 0 else op)) < 1e-6]
    return _poly_face(pts, rad, inset, keep)


def _yoke_profiles(inset):
    return _xz_face(inset), _yz_face(inset), _xy_face(inset)


def _halfspace(normal_deg_rot, pos):
    """Big box whose -Z face is the plane through pos, rotated by Rot(*normal_deg_rot): the box is the cut side."""
    from build123d import Box, Rot, Align
    return Pos(*pos) * Rot(*normal_deg_rot) * Box(800, 800, 800, align=(Align.CENTER, Align.CENTER, Align.MIN))


def bevel_cutter(c, t=0.0):
    """Front bevel frame round the mirror opening, for the solid inset by t (cuts t*sqrt2 further in)."""
    from build123d import loft
    i, top = P.ARM_INNER_X, P.CROSSBAR_TOP_Z

    def outline(g, y):
        pts = [(-i - g, top - g), (i + g, top - g), (i + g, 400), (-i - g, 400)]
        f = _round_poly(pts, {0: YOKE_R_INNER + g, 1: YOKE_R_INNER + g})
        return Location(Plane(origin=(0, y, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))) * f
    s = c + t * math.sqrt(2)
    y0 = -P.ARM_DEPTH / 2 - 1.0
    y1 = -P.ARM_DEPTH / 2 + s - t
    return loft([outline(s + 1.0, y0), outline(t, y1)])


def facet_cutter(c, t=0.0):
    """Front-bottom chamfer, leg c, fading in at 45 deg from the neck |x| < FACET_X0 that carries the flange-cup
    bolts. With STYLE fade=(xa, xb) it holds full depth to xa (arm inner face) then fades linearly to nothing at
    xb (short of the side-cap seam: the cap keeps its plain corner, mirroring the crest's long outward fall);
    without, it runs out through the arm sides."""
    from build123d import Box, Align, Vector
    bot, d2 = P.CROSSBAR_BOT_Z, P.ARM_DEPTH / 2
    k = c + t * math.sqrt(2)
    fade = STYLE.get("fade")
    xa = fade[0] if fade else 150.0
    # plane -y - (z - bot) = d2 - k  -> cut side is towards the front-bottom corner
    plane = _halfspace((135, 0, 0), (0, -(d2 - k), bot))
    out = None
    for sx in (1, -1):
        x0 = FACET_X0 - t * math.sqrt(2)
        span = Pos(sx * (x0 + xa) / 2, 0, 0) * Box(xa - x0, 800, 800)
        taper = _halfspace((0, 135 * sx, 0), (sx * x0, 0, bot))        # z - bot < sx*x - x0
        part = plane & span & taper
        if fade:
            xb = fade[1]
            n = Vector(-sx * c / (xb - xa), -1.0, -1.0)                 # leg c at |x| = xa, 0 at |x| = xb
            o = Vector(sx * xa, -(d2 - c), bot) - n.normalized() * t
            hs = Location(Plane(origin=o, z_dir=n)) * Box(800, 800, 800, align=(Align.CENTER, Align.CENTER, Align.MIN))
            part += hs & (Pos(sx * (xa + 150.0) / 2, 0, 0) * Box(150.0 - xa, 800, 800))
        out = part if out is None else out + part
    return out


def yoke_solid(inset=0.0):
    xz, yz, xy = _yoke_profiles(inset)
    s = _prism(xz, PL_XZ) & _prism(yz, PL_YZ) & _prism(xy, Plane.XY)
    if STYLE["bevel"]:
        s -= bevel_cutter(STYLE["bevel"], inset)
    if STYLE["facet"]:
        s -= facet_cutter(STYLE["facet"], inset)
    return s


def arm_section(inset):
    """Arm wall section for the cap lands/grooves: side profile + front-profile top/bottom inset, the
    outer faces NOT inset (the cap plane sits inside the outer wall)."""
    s = _prism(_yz_face(inset), PL_YZ) & _prism(_xz_face(inset, keep_outer=True), PL_XZ) & \
        _prism(_xy_face(inset, keep_outer=True), Plane.XY)
    if STYLE["facet"]:
        s -= facet_cutter(STYLE["facet"], inset)
    return s


def bottom_z_at(x):
    """Front-view bottom of the yoke at |x| (inset 0): for the lower arm-cap screws."""
    o, bot = P.ARM_OUTER_X, P.CROSSBAR_BOT_Z
    k, v = STYLE["bottom"]
    d = x - (o - v)
    if d <= 0:
        return bot
    return bot + (v - math.sqrt(max(v * v - (v - d) ** 2, 0.0)) if k == "round" else d)


def yoke_shell():
    return yoke_solid(0.0) - yoke_solid(P.WALL)


# ------------------------------------------------------------------ base tub + lid
BASE_R_CORNER = 20.0      # vertical corners (also fights warp on a 200 mm ASA-GF box)
BASE_CHAMFER = 1.5        # build-plate edge
LID_R_TOP = 3.0
LID_HOLE_D, LID_RIM_D = 24.0, 30.0   # hole clears 20 mm hub; rim overlaps hub by 1 mm (labyrinth)


def base_tub():
    h = (P.BASE_TOP_Z - P.LID_T) - P.BASE_BOT_Z
    outer = Pos(0, 0, P.BASE_BOT_Z) * extrude(RectangleRounded(P.BASE_W, P.BASE_W, BASE_R_CORNER), h)
    inner_f = RectangleRounded(P.BASE_W - 2 * P.BASE_WALL, P.BASE_W - 2 * P.BASE_WALL,
                               BASE_R_CORNER - P.BASE_WALL)
    inner = Pos(0, 0, P.BASE_BOT_Z + P.FLOOR_T) * extrude(inner_f, h)
    tub = outer - inner
    return chamfer(tub.edges().group_by(Axis.Z)[0], BASE_CHAMFER)


def lid():
    L = Pos(0, 0, P.BASE_TOP_Z - P.LID_T) * extrude(RectangleRounded(P.BASE_W, P.BASE_W, BASE_R_CORNER), P.LID_T)
    top = L.edges().group_by(Axis.Z)[-1]
    outer_top = [e for e in top if e.length > 100]
    L = fillet(outer_top, LID_R_TOP)
    # rain rim: rises 3 mm around the flange-coupling hub (hub bottom is 2 mm above the lid)
    L += Pos(0, 0, P.BASE_TOP_Z) * extrude(Circle(LID_RIM_D / 2) - Circle(LID_HOLE_D / 2), 3.0)
    L -= Pos(0, 0, P.BASE_TOP_Z - P.LID_T - 1) * extrude(Circle(LID_HOLE_D / 2), P.LID_T + 5)
    return L


# ------------------------------------------------------------------ mirror carrier
CARRIER_R_CORNER = 8.0


def carrier_plate():
    f = RectangleRounded(2 * P.CARRIER_HALF_X, P.MIRROR_H + 4, CARRIER_R_CORNER)
    y0 = P.MIRROR_T
    return extrude(Location(Plane(origin=(0, y0, 0), x_dir=(1, 0, 0), z_dir=(0, 1, 0))) * f, P.CARRIER_T)


# ------------------------------------------------------------------ metal plates (hand-cut, rounded corners)
def rounded_plate(sx, sy, t, r, z_top, cx=0.0, cy=0.0):
    return Pos(cx, cy, z_top - t) * extrude(RectangleRounded(sx, sy, r), t)
