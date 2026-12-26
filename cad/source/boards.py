"""Milestone 6: PCB outlines (single source for CAD placement, DXF for EasyEDA and the drawing sheet).
Each board in its own local frame, origin at the board centre, viewed from the COMPONENT side.
DXF layers: OUTLINE (board edge -> EasyEDA BoardOutLine), HOLES (NPTH/PTH mounting holes),
KEEPOUT (component zones with max height, for placement only).
Run: python boards.py -> out/pcb_<name>.dxf + out/m6_boards.png"""
import os
from build123d import (ExportDXF, RectangleRounded, Circle, Rectangle, Pos, extrude, Unit, Plane, Location)

OUT = os.path.join(os.path.dirname(__file__), "out")

# zone = (label, x, y, w, h, max_height_mm). Modules are listed here; every soldered part comes from the EasyEDA 3D export.
_E = os.path.join(os.path.dirname(__file__), "..", "electronics")
ELEC = {"base": _E + "/r4", "yoke": _E + "/easyeda"}      # base R4 (green W5500), yoke R2


def _parts(name):
    """Soldered parts as zones, from board_parts_<name>.json (electronics/easyeda/step_parts.py). Connectors get their mated height."""
    import json
    net = json.load(open(os.path.join(ELEC[name], name + ".json"), encoding="utf-8")); out = []
    for ref, x0, y0, z0, x1, y1, z1 in json.load(open(os.path.join(ELEC[name], f"board_parts_{name}.json"))):
        if ref == "Board" or net[ref]["lib"] in ("SOCK20", "SOCK8", "SOCK5", "SOCK6"):      # module sockets belong to the module models
            continue
        lib = net[ref]["lib"]; h = max(z1 - 1.6, 12.0 if lib.startswith("XH") else 32.0 if lib == "XT30" else 0)
        out.append((f"{ref} {net[ref]['value']}", round((x0 + x1) / 2, 2), round((y0 + y1) / 2, 2), round(x1 - x0, 2), round(y1 - y0, 2), round(h, 2)))
    return out


import parts_db as DB
EB = DB.ENC_BOARD
ENC_SCREWS, ENC_PEGS = slice(0, 2), slice(2, 4)     # which encoder holes
ENC_PILOT_D, ENC_FLOOR = 2.5, 5.0                   # M3 thread-forming pilot, material behind the board


def encoder_peg(h=0.8):
    """Peg through an encoder hole, base at z 0 (board back), 0.8 past the board with a lead-in."""
    from build123d import Cone, Cylinder, Align
    m = (Align.CENTER, Align.CENTER, Align.MIN)
    r = (EB["hole_d"] - 0.25) / 2
    return Pos(0, 0, -0.5) * Cylinder(r, EB["t"] + 0.5, align=m) + Pos(0, 0, EB["t"]) * Cone(r, r - 0.5, h, align=m)


BOARDS = {
    "base": dict(
        size=(150.0, 60.0), r=3.0, t=1.6,
        note="front (-Y) wall of the tub, 4x M3 into heat-set inserts (bosses 6 long); local x = global -X, y = +Z. All through-hole. "
             "Status LED (J13) and hall (U3) are soldered on the BACK",
        holes=[(sx * 70.0, sy * 25.0, 3.2) for sx in (1, -1) for sy in (1, -1)],
        tie=[(-66.0, 17.0, 3.2), (-37.9, 17.0, 3.2)],       # cable tie over the network module's jack
        zones=[("W5500 module, green (USR-ES1 type) on 2x 1x6 sockets 20.32 apart, RJ45 UP (overhangs top edge)", -52.0, 19.2, 23.4, 29.4, 26.5),
               ("RP2350 board, Pico 2 footprint, on 2x 1x20 sockets", -5.0, 12.0, 51.0, 21.0, 13.0),
               ("TMC2209 StepStick pan + heatsink", 50.0, -8.0, 15.5, 20.5, 27.0)] + _parts("base")),
    "yoke": dict(
        size=(73.0, 40.0), r=3.0, t=1.6,
        note="on the crossbar cap (comes off with it), 4x M3 into inserts in cap bosses, passes inside the cap lip; components face the pan "
             "axis; local x = global +X, y = +Z. All through-hole. Same RP2350 Pico-2-footprint board as the base (flash before "
             "fitting, or SWD / bootloader over RS-485: USB is not reachable in place)",
        holes=[(sx * 32.0, sy * 16.0, 3.2) for sx in (1, -1) for sy in (1, -1)],
        zones=[("RP2350 board, Pico 2 footprint, on 2x 1x20 sockets (USB +x, unused)", 9.5, 0.0, 51.0, 21.0, 13.0),
               ("TMC2209 StepStick tilt + heatsink", -28.2, 0.0, 15.5, 20.5, 27.0)] + _parts("yoke")),
    "encoder": dict(                             # bought module, sizes in parts_db.ENC_BOARD
        size=(EB["size"], EB["size"]), r=1.0, t=EB["t"], qty_per_unit=2,
        note="Ready-made MT6835 module, chip on the magnet axis (origin). Same mount pan + tilt: pegs in one diagonal "
             "hole pair, DIN 7984 M3x6 (thread-forming) in the other",
        holes=[(a * EB["pitch"] / 2, b * EB["pitch"] / 2, EB["hole_d"]) for a, b in ((1, 1), (-1, -1), (1, -1), (-1, 1))],
        zones=[("MT6835 (centre on axis)", 0.0, 0.0, 6.4, 5.0, EB["chip_h"])]),
}


def pico2(cx, cy, usb_sign=1, z0=1.6, sock_h=8.5):
    """Generic RP2350 Pico-2-footprint board on 2x 1x20 sockets, board-local coords."""
    from build123d import Box
    l, w, t, row = 51.0, 21.0, 1.0, 17.78
    s = Pos(cx, cy, z0 + sock_h + t / 2) * Box(l, w, t)
    for k in (1, -1):
        s += Pos(cx, cy + k * row / 2, z0 + sock_h / 2) * Box(l, 2.54, sock_h)
    s += Pos(cx + usb_sign * (l / 2 - 4.5 + 1.0), cy, z0 + sock_h + t + 1.6) * Box(9.0, 8.0, 3.2)
    return s


def outline(b):
    return RectangleRounded(*b["size"], b["r"])


def solid(name):
    """Board solid in local coords, component side +Z, bottom at z=0."""
    b = BOARDS[name]
    f = outline(b)
    for (x, y, d) in b["holes"] + b.get("tie", []):
        f -= Pos(x, y) * Circle(d / 2)
    return extrude(f, b["t"])


def placed(name, origin, x_dir, z_dir):
    """Board solid with its back face on the plane (origin, x_dir, z_dir = component-side normal)."""
    return Location(Plane(origin=origin, x_dir=x_dir, z_dir=z_dir)) * solid(name)


HEAD_KEEP_R = 3.5          # no components inside r 3.5 of a mounting hole (M3 button head 5.7 + margin)


def zones_placed(name, origin, x_dir, z_dir, skip=()):
    """Component keep-out blocks (max heights) on the component side, for clash checks."""
    b = BOARDS[name]
    z = None
    for i, (_, x, y, w, h, mh) in enumerate(b["zones"]):
        if i + 1 in skip:
            continue
        k = Pos(x, y, b["t"]) * extrude(Rectangle(w, h), mh)
        z = k if z is None else z + k
    for (x, y, d) in b["holes"]:                 # screw-head keep-clear round every mounting hole
        z -= Pos(x, y, 0) * extrude(Circle(HEAD_KEEP_R), 50)
    return Location(Plane(origin=origin, x_dir=x_dir, z_dir=z_dir)) * z


def export_dxf(name):
    b = BOARDS[name]
    e = ExportDXF(version="R12", unit=Unit.MM)   # R12: widest importer support
    e.add_layer("OUTLINE"); e.add_layer("HOLES"); e.add_layer("KEEPOUT")
    e.add_shape(outline(b).edges(), layer="OUTLINE")
    e.add_layer("SCREW_HEAD")
    for (x, y, d) in b["holes"]:
        e.add_shape((Pos(x, y) * Circle(d / 2)).edges(), layer="HOLES")
        e.add_shape((Pos(x, y) * Circle(HEAD_KEEP_R)).edges(), layer="SCREW_HEAD")
    for (lab, x, y, w, h, _) in b["zones"]:
        e.add_shape((Pos(x, y) * Rectangle(w, h)).edges(), layer="KEEPOUT")
    p = os.path.join(OUT, f"pcb_{name}.dxf")
    e.write(p)
    return p


def sheet(path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch, Circle as C, Rectangle as Rr
    fig, axs = plt.subplots(3, 1, figsize=(15, 14), gridspec_kw=dict(height_ratios=[1.2, 1.0, 0.8]))
    for ax, (name, b) in zip(axs, BOARDS.items()):
        W, H = b["size"]
        ax.add_patch(FancyBboxPatch((-W / 2 + b["r"], -H / 2 + b["r"]), W - 2 * b["r"], H - 2 * b["r"],
                                    boxstyle=f"round,pad={b['r']}", fc="#2f6b3a", ec="k", lw=1.2, alpha=0.9))
        for (lab, x, y, w, h, mh) in b["zones"]:
            ax.add_patch(Rr((x - w / 2, y - h / 2), w, h, fc="#f2e6a0", ec="#5a4a00", lw=0.8))
            k = b["zones"].index((lab, x, y, w, h, mh)) + 1
            inner = any(z is not None and (z[1] - z[3] / 2 < x - w / 2 and x + w / 2 < z[1] + z[3] / 2 and
                                           z[2] - z[4] / 2 < y - h / 2 and y + h / 2 < z[2] + z[4] / 2)
                        for z in b["zones"])
            tx, ty = (x - w / 2 + 2, y + h / 2 - 2) if inner else (x, y)
            ax.text(tx, ty, str(k), ha="left" if inner else "center", va="top" if inner else "center",
                    fontsize=8, weight="bold")
        for (x, y, d) in b["holes"]:
            ax.add_patch(C((x, y), d / 2, fc="white", ec="k", lw=0.8))
            ax.annotate(f"({x:g},{y:g}) d{d:g}", (x, y), xytext=(0, -9 if y > 0 else 5), textcoords="offset points",
                        fontsize=6, color="white", ha="center")
        ax.annotate("", xy=(W / 2, -H / 2 - 4), xytext=(-W / 2, -H / 2 - 4),
                    arrowprops=dict(arrowstyle="<->", lw=0.8))
        ax.text(0, -H / 2 - 6, f"{W:g}", ha="center", va="top", fontsize=8)
        ax.annotate("", xy=(W / 2 + 4, H / 2), xytext=(W / 2 + 4, -H / 2), arrowprops=dict(arrowstyle="<->", lw=0.8))
        ax.text(W / 2 + 6, 0, f"{H:g}", ha="left", va="center", fontsize=8, rotation=90)
        import textwrap
        leg = "\n".join(textwrap.fill(f"{i + 1}  {z[0]}  (h <= {z[5]:g})", 58, subsequent_indent="    ")
                        for i, z in enumerate(b["zones"]))
        ax.text(1.02, 1.0, leg, transform=ax.transAxes, va="top", ha="left", fontsize=7, family="monospace")
        q = b.get("qty_per_unit", 1)
        ax.set_title(f"{name} board {W:g} x {H:g} x {b['t']:g}, R{b['r']:g}, qty/unit {q}  (component side)\n"
                     + textwrap.fill(b['note'], 120), fontsize=8)
        ytop = max([H / 2] + [z[2] + z[4] / 2 for z in b["zones"]])
        ax.set_xlim(-W / 2 - 10, W / 2 + 14); ax.set_ylim(-H / 2 - 12, ytop + 4)
        ax.set_aspect("equal"); ax.grid(alpha=0.25); ax.tick_params(labelsize=7)
        ax.plot(0, 0, "+", color="red", ms=10)
    fig.tight_layout()
    fig.savefig(path, dpi=160)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for n in BOARDS:
        print(export_dxf(n))
    sheet(os.path.join(OUT, "m6_boards.png"))
    print("sheet ok")
