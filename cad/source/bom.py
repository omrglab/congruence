"""Per-unit BOM with costs at an 8-unit and a 20-unit batch -> ../BOM.md and ../bom.csv.
Prices are USD per piece including typical shipping share, from list prices known up to mid-2026
(StepperOnline, Waveshare, JLCPCB/LCSC, AliExpress). They are ESTIMATES: verify before ordering.
Boards are bare JLCPCB boards, hand-soldered with through-hole parts (no JLC assembly)."""
import csv, os

FIL_KG = 1.35          # printed parts 1.12 kg + ~20 % supports/purge (174 tapered base: -0.25 kg)
# (group, item, spec / source, qty per unit, $ each at 8 units, $ each at 20 units)
ROWS = [
    ("Motion", "Pan motor", "17HS8401B dual shaft, 48 mm, 1.8 A, shafts 22 / 11 (Amazon, $17)", 1, 17.0, 17.0),
    ("Motion", "Tilt motor", "StepperOnline 17HS16-2004S1, 40 mm", 1, 10.0, 9.0),
    ("Motion", "Pulley 120T", "2GT 120T bore 12, 10 mm belt, Al", 1, 14.0, 12.0),
    ("Motion", "Pulley 80T", "2GT 80T bore 6, 10 mm belt, Al", 1, 7.0, 6.0),
    ("Motion", "Pulley 16T", "2GT 16T bore 5, Al", 2, 1.3, 1.1),
    ("Motion", "Belt pan", "generic 2GT closed 264 mm, 10 mm, glass-fibre cords (AliExpress 3256806868608169: $3.33, 10+ -10 %)", 1, 3.33, 3.0),
    ("Motion", "Belt tilt", "generic 2GT closed 264 mm, 10 mm, glass-fibre cords (same SKU as pan)", 1, 3.33, 3.0),
    ("Motion", "Bearing 6201-2RS", "generic brand P0 (ZWZ / HRB / LYC / C&U)", 2, 1.3, 1.1),
    ("Motion", "Bearing 626-2RS", "6x19x6, generic brand P0 (ZWZ / HRB / LYC / C&U)", 2, 0.6, 0.5),
    ("Motion", "Pan shaft", "hollow hardened 12x6 g6, cut 141.5 (AliExpress custom cut)", 1, 10.0, 8.0),
    ("Motion", "Tilt stub shafts", "6 mm D-shaft (robotics, 0.5 flat), drive + passive (cut lengths)", 2, 1.0, 0.8),
    ("Motion", "Flange coupling", "rigid 12 mm, flange 32, hub 20", 1, 3.5, 3.0),
    ("Motion", "Clamp collar 12 one-piece", "safety + lower collar (Ruland MSP-12 class)", 2, 2.5, 2.2),
    ("Motion", "Clamp collar 12 two-piece", "top collar (Ruland SP-12 class)", 1, 4.0, 3.5),
    ("Motion", "Spacer sleeve", "Al 12x18x16", 1, 1.0, 0.8),
    ("Motion", "Shims, wave washers", "DIN 988 12x18 x2; DIN 137B M6; 32 mm wave spring", 1, 2.0, 1.6),
    ("Motion", "626 circlip (passive)", "DIN 472 19 x 1.0 internal circlip, spring steel", 1, 0.15, 0.12),
    ("Motion", "DIN 440 R M20 washer", "22x72x6 steel", 1, 1.2, 1.0),
    ("Electrical", "Slip ring", "generic 22 mm capsule, 6 wire, 2 A (AliExpress, SNM022A pattern)", 1, 9.0, 8.0),
    ("Electrical", "Base board, bare", "laser-mirror-v4-base-R4 (green W5500), 150x60, 2 layer, hand-soldered. JLCPCB quote 2026-12-24: 10 = $12.70, 25 = $25.70, + half the freight", 1, 3.2, 1.9),
    ("Electrical", "Base board parts", "all through-hole: K7805-2000R3, MAX3485 / SN65HVD12 DIP-8, 74HCT125 DIP-14, HFD27/005-S relay, S8050, 3144 hall, diodes, 1.5KE33A, PTC, R/C, XH + XT30UPB headers, sockets", 1, 9.0, 7.0),
    ("Electrical", "Yoke board, bare", "laser-mirror-v4-yoke-R2, 73x40, 2 layer, hand-soldered. JLCPCB quote 2026-12-24: 10 = $5.00, + half the freight", 1, 2.2, 1.4),
    ("Electrical", "Yoke board parts", "all through-hole: K7805-2000R3, MAX3485 / SN65HVD12 DIP-8, 74HCT125 DIP-14, 1N5817, PTC, R/C (C4 = 10 uF 25 V ceramic, max 7 mm tall), XH headers, sockets", 1, 5.5, 4.3),
    ("Electrical", "Panel LED strips", "3535 RGB addressable (WS2812B/SK6812-3535 class) 5 V on 7 mm FPC, non-waterproof, ~60/m (check listing), adhesive back; 2x ~0.33 m per unit + leads to one shared JST-XH 5p", 1, 1.8, 1.5),
    ("Electrical", "Encoder module", "ready-made MT6835 board, 4 corner holes (SZHJW, $6.36 on 2026-12-24; mount drawn from photos, measure on arrival)", 2, 11.0, 8.5),
    ("Electrical", "RP2350 board", "generic Pico 2 footprint", 2, 4.5, 4.0),
    ("Electrical", "W5500 module", "GREEN, USR-ES1 type (\"W5500 Lite\"), 2 rows of 6 pins, 23 x 25 mm. 1 per unit, 16 for the medium version. The blue 55x28 one does not fit", 1, 4.5, 4.0),
    ("Electrical", "TMC2209 StepStick", "with heatsink", 2, 3.5, 3.0),
    ("Electrical", "PoE splitter", "PoE Texas GAT-24v25w, 24 V 1 A, isolated (maker's price 2026-12-24, no volume price known)", 1, 32.0, 32.0),
    ("Electrical", "Status LED", "5 mm RGB THT diffused, COMMON CATHODE", 1, 0.3, 0.2),
    ("Electrical", "LED strip (accent ring)", "WS2812B 5 V 72/m IP65 (silicone-coated), 10 mm, white PCB; 0.62 m = 45 px, 8 per 5 m reel (72/m is less common than 60 or 74/m: price is the 60/m listing, check stock)", 1, 2.6, 2.4),
    ("Electrical", "Index slot sensor", "Vishay TCST2103 (WITH mounting flange; 2x DIN 7984 M3x8 + inserts)", 1, 0.9, 0.8),
    ("Electrical", "Encoder magnets", "diametric NdFeB 6x2.5", 2, 0.6, 0.5),
    ("Electrical", "Cables + crimps", "JST XH housings + crimps (2, 3, 4, 5, 6 and 7 pin)", 1, 3.0, 2.5),
    ("Electrical", "Laser interlock connectors", "M12 A-coded 4-pin panel receptacles, PG9 front mount, IP67: 1 male (IN) + 1 female (OUT), pre-wired", 1, 7.0, 5.5),
    ("Enclosure", "etherCON panel", "Neutrik NE8FDX-P6-W CAT6A feedthrough, IP65 (mated / cap closed), 4x ISO 14581 M3x10 T10", 1, 16.0, 14.0),
    ("Enclosure", "Vent plug", "M12x1.5 ePTFE", 1, 1.5, 1.2),
    ("Enclosure", "Seal cords", "2 mm closed-cell silicone FOAM cord (crossbar cap + 2 arm panels, ~1.2 m) + 3 mm solid silicone cord (lid)", 1, 1.0, 0.8),
    ("Enclosure", "Aluminium tape + vent patch", "laser faces", 1, 0.6, 0.5),
    ("Optics", "Mirror", "first-surface glass 100x100x3", 1, 18.0, 14.0),
    ("Optics", "Mirror pads", "silicone sponge", 1, 0.3, 0.3),
    ("Hardware", "Threadlocker + 2-part epoxy", "medium blue (metal-metal only) + slow epoxy for the magnet cap, share", 1, 0.3, 0.25),
    ("Hardware", "M10 column set", "3x DIN 976 M10x100, 3x DIN 6334, nuts, thin nuts, DIN 9021, DIN 6796, bonded seals", 1, 7.0, 6.0),
    ("Hardware", "Levelling feet", "M8 swivel, 30 mm base + nuts", 4, 1.5, 1.3),
    ("Hardware", "Hardpoints", "4x DIN 6330 M8 tall nut + 4x DIN 7991 M8x10 (feet, platform bolts, omega brackets)", 1, 3.0, 2.5),
    ("Hardware", "Safety eye bolt", "DIN 580 M10", 1, 2.0, 1.8),
    ("Hardware", "Small screws", "DIN 7984 / DIN 912 M2-M4 socket caps (no raised heads: counterbored), ISO 10642 bezel, set screws, DIN 125/562/6796/439, M4 nylon washers (see fastener table)", 1, 4.0, 3.2),
    ("Hardware", "Light ring fixings", "8x DIN 7984 M3x6 (counterbored) + 8x M3 heat-set inserts", 1, 0.6, 0.5),
    ("Enclosure", "Light ring foam seal", "closed-cell EPDM foam tape 3 x 2 mm, self-adhesive, ~0.75 m", 1, 0.25, 0.2),
    ("Hardware", "Heat-set inserts", "M3 x 48, M4 x 18 (10 of them for the pan stop points), brass", 1, 2.9, 2.4),
    ("Print", "Light ring + arm panel filament", "translucent PETG (Bambu PETG Translucent class) ~42 g ring + 2x 8 g panel windows; black PETG 2x 17 g panels (AMS, + purge)", 1, 2.4, 2.2),
    ("Hardware", "Pan and tilt stops", "in every unit. Printed lug, 2 blocks, 2 arms, size chosen per setup; 8x DIN 7984 M4x12 (10 with pan 30), 4x ISO 10642 M3x8, 2 TPU pads", 1, 1.5, 1.2),
    ("Print", "Filament", f"plain ASA (generic, Polymaker/eSun class), {FIL_KG} kg incl. supports + TPU boot", 1, FIL_KG * 20 + 0.5, FIL_KG * 18 + 0.5),
]
CONTINGENCY = 0.06     # freight/duty/minimum-order leftovers not in the piece prices


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    t8 = sum(q * a for (_, _, _, q, a, _) in ROWS)
    t20 = sum(q * b for (_, _, _, q, _, b) in ROWS)
    with open(os.path.join(root, "bom.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["group", "item", "spec", "qty/unit", "each @8", "each @20", "per unit @8", "per unit @20"])
        for g, it, sp, q, a, b in ROWS:
            w.writerow([g, it, sp, q, f"{a:.2f}", f"{b:.2f}", f"{q * a:.2f}", f"{q * b:.2f}"])
        w.writerow(["", "contingency", f"{CONTINGENCY:.0%}", "", "", "", f"{t8 * CONTINGENCY:.2f}", f"{t20 * CONTINGENCY:.2f}"])
        w.writerow(["", "TOTAL", "", "", "", "", f"{t8 * (1 + CONTINGENCY):.2f}", f"{t20 * (1 + CONTINGENCY):.2f}"])
    groups = {}
    for g, it, sp, q, a, b in ROWS:
        groups.setdefault(g, [0, 0])
        groups[g][0] += q * a
        groups[g][1] += q * b
    L = ["# V4 head: parts list and cost per unit (estimates)", "",
         "Prices are USD per piece. They include a typical share of shipping and come from 2025–26 list prices",
         "at StepperOnline, Waveshare, JLCPCB/LCSC and AliExpress. **They are estimates: verify before ordering.**",
         "Boards are bare JLCPCB boards, hand-soldered with through-hole parts (no JLC assembly).",
         "Labour is not included. Generated by `cad/bom.py` (same data in `bom.csv`).", "",
         "| Group | Item | Spec | Qty | Each @8 | Each @20 | Unit @8 | Unit @20 |", "|---|---|---|--:|--:|--:|--:|--:|"]
    for g, it, sp, q, a, b in ROWS:
        L.append(f"| {g} | {it} | {sp} | {q} | {a:.2f} | {b:.2f} | {q * a:.2f} | {q * b:.2f} |")
    L.append(f"| | Contingency {CONTINGENCY:.0%} | freight, duty, MOQ leftovers | | | | {t8 * CONTINGENCY:.2f} | {t20 * CONTINGENCY:.2f} |")
    L.append(f"| | **Total per unit** | | | | | **{t8 * (1 + CONTINGENCY):.0f}** | **{t20 * (1 + CONTINGENCY):.0f}** |")
    L += ["", "## By group (per unit, before contingency)", "", "| Group | @8 | @20 |", "|---|--:|--:|"]
    for g, (a, b) in groups.items():
        L.append(f"| {g} | {a:.0f} | {b:.0f} |")
    L += ["", f"Batch totals: 8 units ≈ ${8 * t8 * (1 + CONTINGENCY):,.0f}, 20 units ≈ ${20 * t20 * (1 + CONTINGENCY):,.0f}.",
          "Not included: truss clamps and safety cable (rigging), PoE+ switch, patch cables, tools."]
    from fasteners import SCHEDULE
    L += ["", "## Fastener table (per unit, from `cad/fasteners.py`)", "",
          "Qty 0 = supplied with its part, or a consumable.", "", "| Part | Qty | Where |", "|---|--:|---|"]
    L += [f"| {sp} | {q if q else '-'} | {wh} |" for sp, q, wh in SCHEDULE]
    with open(os.path.join(root, "BOM.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print(f"per unit @8 {t8 * (1 + CONTINGENCY):.0f}  @20 {t20 * (1 + CONTINGENCY):.0f}")
    for g, (a, b) in sorted(groups.items(), key=lambda kv: -kv[1][1]):
        print(f"  {g:11s} {a:6.0f} {b:6.0f}")


if __name__ == "__main__":
    main()
