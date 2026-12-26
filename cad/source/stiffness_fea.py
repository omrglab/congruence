"""Structural stiffness of the printed load path (voxel FEA, numpy/scipy only) -> out/stiffness.txt

Why: assembly.py's drive modes treat the yoke and mirror carrier as rigid. Here the real CAD solids are
voxelised (h mm cubes, 8-node bricks with incompatible modes so thin walls bend correctly) and solved
for the two load cases that matter, at E = 1000 MPa (results scale linearly with E):

  PAN   yoke body clamped where the flange cup grips the floor; equal and opposite Y forces on the two
        608 seats (a couple about Z = the tilt group's pan inertia load). -> k_yoke [N.m/rad about Z]
  TILT  mirror carrier clamped at the drive-stub hub; tangential inertia load about X on every node
        (carrier + glass + clamps mass smeared over the carrier) -> Rayleigh mode of the cartridge
        on its own hub, turned into an equivalent spring k_cart = w^2 * J_cart.

Those springs are put in series with the existing motor + belt model (3-DOF chains) for each material.
Voxel FEA with ~2 elements through a 2.4 mm wall: expect +/-25 %; use it to compare options.
"""
import os, sys, math, time, copy
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl
from scipy import ndimage
from scipy.sparse.csgraph import connected_components
from build123d import Compound
from OCP.IntCurvesFace import IntCurvesFace_ShapeIntersector
from OCP.gp import gp_Lin, gp_Pnt, gp_Dir

OUT = os.path.join(os.path.dirname(__file__), "out")
NU = 0.35
E0 = 1000.0                                   # MPa, reference
MATS = {                                      # printed-part modulus used for design (conservative, see notes)
    "ASA-GF (current)": dict(E=3000.0, rho=1.20),
    "ASA (plain)": dict(E=2100.0, rho=1.07),
}


# ---------------------------------------------------------------- voxelise by Z rays
def grid_of(shape, h):
    bb = shape.bounding_box()
    return ((bb.min.X - h, bb.min.Y - h, bb.min.Z - h),
            tuple(int(math.ceil((s + 2 * h) / h)) for s in (bb.size.X, bb.size.Y, bb.size.Z)))


def voxelise(shape, h, grid=None):
    (x0, y0, z0), (nx, ny, nz) = grid or grid_of(shape, h)
    occ = np.zeros((nx, ny, nz), bool)
    it = IntCurvesFace_ShapeIntersector()
    it.Load(shape.wrapped, 1e-6)
    zc = z0 + (np.arange(nz) + 0.5) * h
    for i in range(nx):
        x = x0 + (i + 0.5) * h + 1.37e-4
        for j in range(ny):
            y = y0 + (j + 0.5) * h + 2.91e-4
            it.Perform(gp_Lin(gp_Pnt(x, y, z0 - 5), gp_Dir(0, 0, 1)), -1e9, 1e9)
            n = it.NbPnt()
            if n < 2:
                continue
            w = sorted(it.WParameter(k) + z0 - 5 for k in range(1, n + 1))
            w = [v for k, v in enumerate(w) if k == 0 or v - w[k - 1] > 1e-6]      # drop duplicate hits on edges
            for a, b in zip(w[0::2], w[1::2]):
                occ[i, j, (zc > a) & (zc < b)] = True
    lab, n = ndimage.label(occ)
    if n > 1:                                                                      # keep the main body only
        sizes = ndimage.sum(occ, lab, range(1, n + 1))
        occ = lab == (1 + int(np.argmax(sizes)))
    return occ, (x0, y0, z0)


def mesh_joined(occs, origin, h, ties):
    """occs[0] = body, occs[1:] = covers on the same grid. Cover nodes merge with body nodes only where
    ties(cover_index, xyz_of_interface_nodes) returns True (fastener points); elsewhere the seam is free."""
    _, corners = brick_ke(h, E0, NU)
    off = ((corners + 1) / 2).astype(int)
    sh = occs[0].shape
    allE, allK = [], []
    BIGK = (sh[0] + 2) * (sh[1] + 2) * (sh[2] + 2)
    body_keys = None
    for c, occ in enumerate(occs):
        E = np.argwhere(occ & ~np.logical_or.reduce(occs[:c])) if c else np.argwhere(occ)
        ijk = (E[:, None, :] + off[None, :, :]).reshape(-1, 3)
        key = (ijk[:, 0] * (sh[1] + 1) + ijk[:, 1]) * (sh[2] + 1) + ijk[:, 2]
        if c == 0:
            body_keys = np.unique(key)
        else:
            iface = np.isin(key, body_keys)
            tie = np.zeros(len(key), bool)
            tie[iface] = ties(c, ijk[iface] * h + np.array(origin))
            key = np.where(tie, key, key + c * BIGK)
        allE.append(ijk); allK.append(key)
    ijk = np.concatenate(allE); key = np.concatenate(allK)
    uk, idx, inv = np.unique(key, return_index=True, return_inverse=True)
    xyz = ijk[idx] * h + np.array(origin)
    return inv.reshape(-1, 8), xyz


def fps(pts, pitch):
    """Points spread along a seam at ~pitch spacing (farthest-point sampling)."""
    sel = [0]
    d = np.linalg.norm(pts - pts[0], axis=1)
    while d.max() > pitch:
        i = int(np.argmax(d)); sel.append(i)
        d = np.minimum(d, np.linalg.norm(pts - pts[i], axis=1))
    return pts[sel]


# ---------------------------------------------------------------- brick element with incompatible modes
def brick_ke(h, E, nu):
    lam, mu = E * nu / ((1 + nu) * (1 - 2 * nu)), E / (2 * (1 + nu))
    D = np.zeros((6, 6))
    D[:3, :3] = lam
    D[np.arange(3), np.arange(3)] += 2 * mu
    D[3:, 3:] = np.eye(3) * mu
    corners = np.array([[-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1],
                        [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]], float)
    g = 1 / math.sqrt(3)
    K = np.zeros((33, 33))
    for gx in (-g, g):
        for gy in (-g, g):
            for gz in (-g, g):
                xi = np.array([gx, gy, gz])
                dN = np.zeros((11, 3))                    # 8 nodal + 3 bubble functions, d/dxi
                for a, c in enumerate(corners):
                    f = 1 + c * xi
                    dN[a] = [c[0] * f[1] * f[2], c[1] * f[0] * f[2], c[2] * f[0] * f[1]]
                    dN[a] /= 8
                dN[8:] = np.diag(-2 * xi)
                dN *= 2 / h
                B = np.zeros((6, 33))
                for a in range(11):
                    bx, by, bz = dN[a]
                    B[:, 3 * a:3 * a + 3] = [[bx, 0, 0], [0, by, 0], [0, 0, bz],
                                             [by, bx, 0], [0, bz, by], [bz, 0, bx]]
                K += B.T @ D @ B * (h / 2) ** 3
    Kuu, Kua, Kaa = K[:24, :24], K[:24, 24:], K[24:, 24:]
    return Kuu - Kua @ np.linalg.solve(Kaa, Kua.T), corners


def mesh(occ, origin, h):
    E = np.argwhere(occ)
    _, corners = brick_ke(h, E0, NU)
    off = ((corners + 1) / 2).astype(int)
    nodes_ijk = (E[:, None, :] + off[None, :, :]).reshape(-1, 3)
    key = (nodes_ijk[:, 0] * (occ.shape[1] + 1) + nodes_ijk[:, 1]) * (occ.shape[2] + 1) + nodes_ijk[:, 2]
    uk, inv = np.unique(key, return_inverse=True)
    conn = inv.reshape(-1, 8)
    xyz = np.zeros((len(uk), 3))
    xyz[conn.ravel()] = nodes_ijk * h + np.array(origin)
    return conn, xyz


def solve(conn, xyz, h, fixed_nodes, F, direct=False):
    Ke, _ = brick_ke(h, E0, NU)
    dof = (3 * conn[:, :, None] + np.arange(3)).reshape(-1, 24)
    rows = np.repeat(dof, 24, axis=1).ravel()
    cols = np.tile(dof, (1, 24)).ravel()
    K = sp.coo_matrix((np.tile(Ke.ravel(), len(conn)), (rows, cols)), shape=(F.size, F.size)).tocsr()
    fixed = np.zeros(F.size, bool)
    fixed[(3 * fixed_nodes[:, None] + np.arange(3)).ravel()] = True
    free = ~fixed
    Kf = K[free][:, free]
    t = time.time()
    u = np.zeros(F.size)
    if direct:
        uf = spl.splu(Kf.tocsc(), permc_spec="MMD_AT_PLUS_A").solve(F[free])
    else:                                                              # 2026-12-23: the direct solve took > 10 min
        # CG, two-level: Jacobi + coarse correction on the rigid-body modes of ~6 mm blocks of nodes
        _, agg = np.unique(np.floor((xyz - xyz.min(0)) / 6.0).astype(int), axis=0, return_inverse=True)
        agg = agg.ravel()
        a, b = np.repeat(conn, 8, axis=1).ravel(), np.tile(conn, (1, 8)).ravel()      # split blocks across free seams
        same = agg[a] == agg[b]
        na, agg = connected_components(sp.coo_matrix((np.ones(same.sum()), (a[same], b[same])), shape=(len(xyz),) * 2), False)
        cen = np.stack([np.bincount(agg, xyz[:, k]) for k in range(3)], 1) / np.bincount(agg)[:, None]
        d = (xyz - cen[agg]) / 6.0
        n = np.arange(len(xyz)); one = np.ones(len(xyz))
        T = [(0, 0, one), (1, 1, one), (2, 2, one), (1, 3, -d[:, 2]), (2, 3, d[:, 1]),
             (0, 4, d[:, 2]), (2, 4, -d[:, 0]), (0, 5, -d[:, 1]), (1, 5, d[:, 0])]
        Z = sp.csr_matrix((np.concatenate([v for *_, v in T]),
                           (np.concatenate([3 * n + a for a, _, _ in T]), np.concatenate([6 * agg + b for _, b, _ in T]))),
                          shape=(F.size, 6 * na))[free]
        Kc = (Z.T @ Kf @ Z).tocsc()
        Kc = Kc + sp.identity(Kc.shape[0]) * 1e-8 * Kc.diagonal().max()
        lu, Dinv, ZT = spl.splu(Kc.tocsc(), permc_spec="MMD_AT_PLUS_A"), 1 / Kf.diagonal(), Z.T.tocsr()
        its = [0]
        def count(_): its[0] += 1
        M = spl.LinearOperator(Kf.shape, lambda v: Dinv * v + Z @ lu.solve(ZT @ v), dtype=float)
        uf, flag = spl.cg(Kf, F[free], rtol=1e-7, maxiter=20000, M=M, callback=count)
        print(f"      CG {its[0]} iterations, {6 * na} coarse dof")
        assert flag == 0, f"CG did not converge ({flag})"
    info = float(np.linalg.norm(Kf @ uf - F[free]) / np.linalg.norm(F[free]))
    u[free] = uf
    print(f"      {len(conn)} bricks, {free.sum()} dof, residual {info:.1e}, {time.time() - t:.0f} s")
    return u.reshape(-1, 3)


# ---------------------------------------------------------------- load cases
def pan_case(h=1.2, joint="bonded", pitch=None, r_patch=4.0):
    """joint: 'open' (covers absent), 'bonded' (seam fully bonded), 'designed' (tied at the cover screws
    in yoke_module), 'pitch' (tied at points spread ~pitch apart along each seam)."""
    import yoke_module as Y, params as P
    body = Y.body()
    covers = list(Y.covers())
    shapes = [body] if joint == "open" else [body] + covers
    grid = grid_of(Compound(children=[copy.copy(b) for b in [body] + covers]), h)   # box only: the boolean union hung
    occs = [voxelise(sh, h, grid)[0] for sh in shapes]
    org = grid[0]
    screws = {1: Y.DRIVE_SCREWS, 2: Y.PASSIVE_SCREWS, 3: Y.XBAR_SCREWS}
    pts_used = {}

    def ties(c, p):
        if joint == "bonded":
            return np.ones(len(p), bool)
        pts = np.array(screws[c]) if joint == "designed" else fps(p, pitch)
        pts_used[c] = len(pts)
        d = np.min(np.linalg.norm(p[:, None, :] - pts[None, :, :], axis=2), axis=1)
        return d < r_patch
    conn, xyz = mesh_joined(occs, org, h, ties)
    r_ax = np.hypot(xyz[:, 0], xyz[:, 1])
    fixed = np.where((xyz[:, 2] < P.CROSSBAR_BOT_Z + 2.5) & (r_ax < 25.0))[0]      # flange cup clamp
    r_t = np.hypot(xyz[:, 1], xyz[:, 2])
    seat = (r_t > 10.0) & (r_t < 13.5) & (np.abs(xyz[:, 2]) < 13.5)
    dn = np.where(seat & (xyz[:, 0] > 55) & (xyz[:, 0] < 66))[0]
    pn = np.where(seat & (xyz[:, 0] < -55) & (xyz[:, 0] > -66))[0]
    F = np.zeros_like(xyz)
    Fy = 10.0                                                                        # N per side
    F[dn, 1] = Fy / len(dn)
    F[pn, 1] = -Fy / len(pn)
    u = solve(conn, xyz, h, fixed, F.ravel())
    xd, xp = xyz[dn, 0].mean(), xyz[pn, 0].mean()
    theta = (u[dn, 1].mean() - u[pn, 1].mean()) / (xd - xp)
    T = Fy * (xd - xp) / 1000.0                                                      # N.m
    if pts_used:
        print(f"      fastener points per cover (drive, passive, crossbar): {[pts_used[c] for c in (1, 2, 3)]}")
    return T / theta                                                                 # N.m/rad at E0


def tilt_case(m_total_g, h=1.0):
    import mirror_module
    s = mirror_module.carrier()
    occ, org = voxelise(s, h)
    conn, xyz = mesh(occ, org, h)
    r = np.hypot(xyz[:, 1], xyz[:, 2])
    fixed = np.where((xyz[:, 0] > 42) & (r < 11.0))[0]                               # drive hub
    m = np.full(len(xyz), m_total_g / 1000.0 / len(xyz))                             # kg per node
    tang = np.stack([np.zeros(len(xyz)), -xyz[:, 2], xyz[:, 1]], 1) / 1000.0         # r x e_x  (m)
    F = (m[:, None] * tang * 1000.0)                                                 # alpha = 1000 rad/s2
    u = solve(conn, xyz, h, fixed, F.ravel()) / 1000.0                               # mm -> m
    w2 = (F * u).sum() / (m[:, None] * u * u).sum()
    J = (m * (tang ** 2).sum(1)).sum()                                               # kg.m2
    return w2 * J, J                                                                 # N.m/rad at E0, J


# ---------------------------------------------------------------- chains
def chain_modes(Js, ks, k_ground):
    """Masses J0..Jn in a line, springs ks between neighbours, k_ground on J0. -> Hz (sorted)."""
    n = len(Js)
    K = np.zeros((n, n))
    K[0, 0] += k_ground
    for i, k in enumerate(ks):
        K[i, i] += k; K[i + 1, i + 1] += k; K[i, i + 1] -= k; K[i + 1, i] -= k
    w2 = np.linalg.eigvals(np.linalg.solve(np.diag(Js), K)).real
    return sorted(math.sqrt(max(v, 0)) / (2 * math.pi) for v in w2)


def main():
    sys.path.insert(0, os.path.dirname(__file__))
    import assembly as A, params as P, parts_db as DB
    R = A.R
    lines = []
    pr = lambda s: (print(s), lines.append(s))
    pr("== structural stiffness (voxel FEA) in series with motor + belt")
    k_pan = {}
    JOINTS = (("designed", "caps tied only at their 4 cone-located screws (as built)"),
              ("open", "caps ignored"), ("bonded", "caps fully bonded"))
    tilt_names = [p.name for p in R.by("tilt")]
    cart = [p for p in R.by("tilt") if p.name.startswith("mirror")]
    hub = [p for p in R.by("tilt") if not p.name.startswith("mirror")]
    m_cart_g = sum(A.mass_kg(p) for p in cart) * 1000
    with ProcessPoolExecutor(4) as ex:                                  # 3 pan cases + tilt at the same time
        fp = {j: ex.submit(pan_case, joint=j) for j, _ in JOINTS}
        ft = ex.submit(tilt_case, m_cart_g)
        k_pan = {j: f.result() for j, f in fp.items()}
        k_cart0, J_rel = ft.result()

    def motor(N, pd_out, span, m, cur):
        k_m = 50 * m["torque_nm"] * cur * N ** 2
        J_r = m["rotor_gcm2"] * 1e-7 * N ** 2
        EA = 18000 * (P.BELT_W / 25.4) * 0.82 * 4.448
        k_b = 2 * EA / (span / 1000) * (pd_out / 2000) ** 2
        return k_m, J_r, k_b

    def J_of(parts, ax, rho_scale):
        return sum(A.inertia(p, ax) * (rho_scale if p.printed else 1.0) for p in parts)

    for j, d in JOINTS:
        pr(f"   pan  : yoke {k_pan[j]:.0f} N.m/rad per GPa - {d}")
    pr(f"   tilt : cartridge {k_cart0:.1f} N.m/rad per GPa (Rayleigh, drive hub fixed, {m_cart_g:.0f} g smeared)")
    for name, mat in MATS.items():
        s = mat["rho"] / P.RHO_ASA
        e = mat["E"] / E0
        # pan: rotor -kb- yoke(+hub parts) -k_yoke- tilt group about Z
        k_m, J_r, k_b = motor(7.5, P.PAN_PD_L, P.PAN_C, DB.NEMA17_48, P.PAN_RUN_CURRENT)
        Jy = J_of(R.by("yoke"), (0, 0, 1), s)
        Jtz = J_of(R.by("tilt"), (0, 0, 1), s)
        rigid = chain_modes([J_r, Jy + Jtz], [k_b], k_m)[0]
        f_pan = {j: chain_modes([J_r, Jy, Jtz], [k_b, k_pan[j] * e], k_m)[0] for j in k_pan}
        # tilt: rotor -kb- hub parts (stubs, 80T) -k_cart- cartridge about X
        k_m, J_r, k_b = motor(5.0, P.TILT_PD_L, P.TILT_C, DB.TILT_MOTOR, 0.75)
        Jh = J_of(hub, (1, 0, 0), s)
        Jc = J_of(cart, (1, 0, 0), s)
        rig_t = chain_modes([J_r, Jh + Jc], [k_b], k_m)[0]
        f_t = chain_modes([J_r, Jh, Jc], [k_b, k_cart0 * e], k_m)[0]
        f_cart = math.sqrt(k_cart0 * e / Jc) / (2 * math.pi)
        pr(f"   {name:17s} E {mat['E'] / 1000:.1f} GPa rho {mat['rho']:.2f}:")
        pr(f"      pan : drive-only {rigid:.0f} Hz -> WITH YOKE {f_pan['designed']:.0f} Hz "
           f"(caps ignored {f_pan['open']:.0f}, bonded {f_pan['bonded']:.0f})")
        pr(f"      tilt: drive-only {rig_t:.0f} Hz -> WITH CARTRIDGE {f_t:.0f} Hz; cartridge on its hub alone {f_cart:.0f} Hz")
    open(os.path.join(OUT, "stiffness.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
