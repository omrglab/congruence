"""Fit-test coupons cut from the real parts, in the real print orientation (2026-12-15).
Print these BEFORE the 600 g yoke and the carrier: they test the fits that decide mirror accuracy.
 - coupon_626_seat_passive: passive 626 seat (crush ribs, lip, circlip groove). Press a 626 in from the
   groove side on its outer ring; it should need firm hand/vice pressure, not a hammer, and the DIN 472 19
   circlip must snap fully home. A loose 626 = ribs too small for this printer: fix in yoke_module (rib r 0.5).
 - coupon_626_seat_drive: same seat without the groove.
 - coupon_carrier_hub: drive-side carrier hub (stub bore, set-screw insert, block). The 6 mm D-shaft stub must slide
   in by hand with no wobble; set the insert; tighten the set screw onto the flat and check the stub cannot turn.
Same printer, filament (ASA) and slicer profile as the real part, or the test means nothing."""
import os
from build123d import Box, Pos, export_stl
import yoke_module as Y
import mirror_module as MM
from lib import cyl_x
from print_audit import _rot_to_up

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "stl")


def main():
    os.makedirs(OUT, exist_ok=True)
    body = Y.body()
    for sx, nm in ((-1, "passive"), (1, "drive")):
        x0, x1 = 54.0, 68.0
        keep = Pos(sx * (x0 + x1) / 2, 0, 0) * Box(x1 - x0, 34.0, 34.0)     # square: the arm wall gives a flat base
        c = body & keep
        c = max(c.solids(), key=lambda s: s.volume)
        s = _rot_to_up((0, 1, 0)) * c
        bb = s.bounding_box()                          # 2 mm foot: the coupon is a 34 mm tall plate on an 8 mm strip
        s = s + Pos(bb.center().X, bb.center().Y, bb.min.Z + 1.0) * Box(bb.size.X + 12, bb.size.Y, 2.0)
        export_stl(s, os.path.join(OUT, f"coupon_626_seat_{nm}.stl"))
        print(nm, "seat coupon", round(c.volume), "mm3, valid", c.is_valid)
    car = MM.carrier()
    c = car & Pos(51.0, 2.0, 0) * Box(12.0, 32.0, 28.0)
    c = max(c.solids(), key=lambda s: s.volume)
    export_stl(_rot_to_up((0, -1, 0)) * c, os.path.join(OUT, "coupon_carrier_hub.stl"))
    print("carrier hub coupon", round(c.volume), "mm3, valid", c.is_valid)


if __name__ == "__main__":
    main()
