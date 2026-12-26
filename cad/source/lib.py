"""Shared builders, part registry, mass properties, checks and rendering."""
from dataclasses import dataclass, field
import itertools
from build123d import (Box, Cylinder, Circle, Pos, Rot, Location, Plane, Align, Compound,
                       make_hull, extrude, export_step, Color)
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
from OCP.gp import gp_Ax1, gp_Pnt, gp_Dir
import params as P

C = (Align.CENTER, Align.CENTER, Align.CENTER)
MIN_ = (Align.CENTER, Align.CENTER, Align.MIN)
MAX_ = (Align.CENTER, Align.CENTER, Align.MAX)

COLORS = dict(metal=(0.62, 0.70, 0.80), steel=(0.45, 0.47, 0.50), motor=(0.20, 0.20, 0.22),
              brg=(0.80, 0.45, 0.30), belt=(0.10, 0.10, 0.10), pcb=(0.10, 0.55, 0.35),
              glass=(0.75, 0.85, 0.95), print=(0.93, 0.92, 0.88), printdark=(0.55, 0.55, 0.52),
              shell=(0.17, 0.18, 0.19), accent=(0.46, 0.48, 0.50), tape=(0.80, 0.82, 0.84),
              elec=(0.30, 0.65, 0.55), keepout=(0.95, 0.35, 0.30))


@dataclass
class Part:
    name: str
    shape: object
    kind: str            # key of COLORS
    group: str           # 'tilt' (moves with mirror), 'yoke' (pans), 'base' (static), 'keepout'
    rho: float = None    # g/cm3, or give mass
    mass_g: float = None
    printed: bool = False
    opacity: float = 1.0


class Registry(list):
    def add(self, *a, **k):
        p = Part(*a, **k)
        self.append(p)
        return p

    def by(self, group):
        return [p for p in self if p.group == group]


# ------------------------------------------------------------------ primitives
def cyl_x(r, length, x0, y=0.0, z=0.0):
    """Cylinder along +X starting at x0."""
    return Pos(x0, y, z) * Rot(0, 90, 0) * Cylinder(r, length, align=MIN_)


def cyl_z(r, length, z_top, x=0.0, y=0.0):
    """Cylinder along Z, top face at z_top."""
    return Pos(x, y, z_top) * Cylinder(r, length, align=MAX_)


def tube_z(r_out, r_in, length, z_top, x=0.0, y=0.0):
    return cyl_z(r_out, length, z_top, x, y) - cyl_z(r_in, length + 2, z_top + 1, x, y)


def tube_x(r_out, r_in, length, x0, y=0.0, z=0.0):
    return cyl_x(r_out, length, x0, y, z) - cyl_x(r_in, length + 2, x0 - 1, y, z)


def nema17(dual=False):
    """Local frame: face at z=0, body toward -Z, shaft toward +Z, axis = Z."""
    w, L = P.NEMA_W, P.NEMA_L
    s = Box(w, w, L, align=MAX_) + Cylinder(P.NEMA_BOSS_D / 2, P.NEMA_BOSS_H, align=MIN_)
    s += Cylinder(P.NEMA_SHAFT_D / 2, P.NEMA_SHAFT_L, align=MIN_)
    if dual:
        s += Pos(0, 0, -L) * Cylinder(P.NEMA_SHAFT_D / 2, P.NEMA_REAR_L, align=MAX_)
    return s


def gt2_pulley(teeth, bore, hub_d, flanged):
    """Local frame: axis Z, teeth centred on z=0 spanning PULLEY_TEETH_W, hub toward +Z."""
    pd = P.pd(teeth)
    tw, hl = P.PULLEY_TEETH_W, P.PULLEY_HUB_L
    s = Cylinder(pd / 2 - 0.25, tw, align=C)
    if flanged:
        for z in (-tw / 2 - 0.5, tw / 2 + 0.5):      # flange inner faces at the band edges (11 mm gap = 10 mm belt + 1)
            s += Pos(0, 0, z) * Cylinder(pd / 2 + 2.0, 1.0, align=C)
    s += Pos(0, 0, tw / 2) * Cylinder(hub_d / 2, hl, align=MIN_)
    return s - Cylinder(bore / 2, 100, align=C)


def bearing(d, D, B):
    """Local frame: axis Z, centred."""
    return Cylinder(D / 2, B, align=C) - Cylinder(d / 2, B + 2, align=C)


def belt_loop(pd1, pd2, c):
    """Local frame: pulley 1 at origin, pulley 2 at (0, c); belt width along Z, centred."""
    def hull(off):
        e = (Circle(pd1 / 2 + off).edges() + (Pos(0, c) * Circle(pd2 / 2 + off)).edges())
        return make_hull(e)
    ring = hull(P.BELT_T) - hull(0.0)
    return Pos(0, 0, -P.BELT_W / 2) * extrude(ring, P.BELT_W)


def on_plane(shape, origin, x_dir, z_dir):
    return Location(Plane(origin=origin, x_dir=x_dir, z_dir=z_dir)) * shape


def hollow_box(sx, sy, sz, wall, center):
    outer = Pos(*center) * Box(sx, sy, sz)
    inner = Pos(*center) * Box(sx - 2 * wall, sy - 2 * wall, sz - 2 * wall)
    return outer - inner


# ------------------------------------------------------------------ mass properties
def _props(shape):
    g = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape.wrapped, g)
    return g


def mass_kg(p: Part):
    g = _props(p.shape)
    vol = g.Mass()                                  # mm^3
    if p.mass_g is not None:
        return p.mass_g / 1000.0
    return vol * (p.rho or 0) * 1e-6


def inertia(p: Part, axis_dir, axis_pt=(0, 0, 0)):
    """kg*m^2 about the given axis (OCC volume inertia scaled by effective density)."""
    g = _props(p.shape)
    vol = g.Mass()
    if vol <= 0:
        return 0.0
    rho_kg_mm3 = mass_kg(p) / vol
    I_mm5 = g.MomentOfInertia(gp_Ax1(gp_Pnt(*axis_pt), gp_Dir(*axis_dir)))
    return I_mm5 * rho_kg_mm3 * 1e-6


# ------------------------------------------------------------------ checks
def interference(parts, ignore_pairs=(), tol_mm3=1.0):
    hits = []
    for a, b in itertools.combinations(parts, 2):
        if {a.name, b.name} in [set(x) for x in ignore_pairs]:
            continue
        bb_a, bb_b = a.shape.bounding_box(), b.shape.bounding_box()
        if (bb_a.min.X > bb_b.max.X or bb_b.min.X > bb_a.max.X or bb_a.min.Y > bb_b.max.Y or
                bb_b.min.Y > bb_a.max.Y or bb_a.min.Z > bb_b.max.Z or bb_b.min.Z > bb_a.max.Z):
            continue
        common = a.shape & b.shape
        v = common.volume if common is not None else 0.0
        if v > tol_mm3:
            hits.append((a.name, b.name, round(v, 1)))
    return hits


def min_distance(a, b):
    return a.shape.distance_to(b.shape)


# ------------------------------------------------------------------ export
def export_assembly(parts, path):
    kids = []
    for p in parts:
        s = p.shape
        s.label = p.name
        s.color = Color(*COLORS[p.kind])
        kids.append(s)
    export_step(Compound(children=kids, label="v4_unit"), path)


def render(parts, path, view="iso", clip_x=None, size=(1400, 1100), printed_opacity=0.28,
           show_keepouts=False, zoom=1.0, cam=None, only=None, clip_normal=(-1, 0, 0)):
    import numpy as np
    import pyvista as pv
    pv.OFF_SCREEN = True
    pl = pv.Plotter(off_screen=True, window_size=size)
    pl.set_background("white")
    for p in parts:
        if p.group == "keepout" and not show_keepouts:
            continue
        if only is not None and p.name not in only:
            continue
        verts, tris = p.shape.tessellate(0.15, 0.3)
        if not tris:
            continue
        v = np.array([(q.X, q.Y, q.Z) for q in verts])
        f = np.hstack([[3, *t] for t in tris])
        mesh = pv.PolyData(v, f)
        if clip_x is not None:
            mesh = mesh.clip(normal=clip_normal, origin=(clip_x, 0, 0), invert=False)
            if mesh.n_points == 0:
                continue
        op = printed_opacity if p.printed else (0.18 if p.group == "keepout" else p.opacity)
        pl.add_mesh(mesh, color=COLORS[p.kind], opacity=op, smooth_shading=False,
                    specular=0.2, ambient=0.25)
        edges = mesh.extract_feature_edges(35, boundary_edges=False, non_manifold_edges=False)
        if edges.n_points:
            pl.add_mesh(edges, color=(0.15, 0.15, 0.15), line_width=1,
                        opacity=0.35 if p.printed else 0.8)
    if cam is not None:
        pl.camera_position = list(cam)
    elif view == "iso":
        pl.camera_position = [(-420, -560, 250), (0, 0, -110), (0, 0, 1)]
    elif view == "side":                     # from -X looking +X
        pl.camera_position = [(-700, 0, -110), (0, 0, -110), (0, 0, 1)]
    elif view == "front":
        pl.camera_position = [(0, -700, -110), (0, 0, -110), (0, 0, 1)]
    elif view == "top":
        pl.camera_position = [(0, 0, 600), (0, 0, -110), (0, 1, 0)]
    if view != "iso":
        pl.enable_parallel_projection()
    pl.camera.zoom(zoom)
    pl.screenshot(path)
    pl.close()
