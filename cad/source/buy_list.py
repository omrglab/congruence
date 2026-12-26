"""Unit-1 purchase list -> buy_list_unit1.csv (import into Google Sheets: File > Import > Upload, 'convert formulas' on).
Links are AliExpress SEARCH links built from the exact spec (listings change daily; pick a seller with the spec in the
title, good rating, and check the 'what to check' column). Est. $ is the BOM estimate for the pack/qty bought."""
import csv, os

def ali(q):
    return "https://www.aliexpress.us/w/wholesale-" + "-".join(q.replace("/", " ").split()) + ".html"

# group, item, spec to match, qty needed (unit 1), buy (pack), est $ for that buy, where, link, what to check
R = [
 ("Motion", "Pan motor", "NEMA17 17HS8401B DUAL shaft, 48 mm, 1.8 A", 1, "1", 17.0, "Amazon", "https://www.amazon.com/s?k=17HS8401B+dual+shaft", "Must be DUAL shaft (rear shaft for the encoder magnet): front 22, rear 11. On arrival measure both shafts, the flat and the body length."),
 ("Motion", "Tilt motor", "NEMA17 17HS16-2004S1, 40 mm, 2.0 A", 1, "1", 11.0, "AliExpress (StepperOnline store)", ali("17HS16-2004S1 nema17 stepper"), "40 mm body length, 5 mm shaft with flat."),
 ("Motion", "Pulley 120T", "GT2 120 tooth, bore 12 mm, for 10 mm belt, aluminium", 1, "1", 14.0, "AliExpress", ali("GT2 120 teeth pulley 12mm bore 10mm width"), "10 mm belt width (not 6). Bore 12. Comes with 2x M4 set screws."),
 ("Motion", "Pulley 80T", "GT2 80 tooth, bore 6 mm, for 10 mm belt, aluminium", 1, "1", 7.0, "AliExpress", ali("GT2 80 teeth pulley 6mm bore 10mm width"), "10 mm belt width, bore 6, hub with 2 set screws."),
 ("Motion", "Pulley 16T", "GT2 16 tooth, bore 5 mm, for 10 mm belt", 2, "pack of 2-5", 3.0, "AliExpress", ali("GT2 16 teeth pulley 5mm bore 10mm width"), "10 mm belt width."),
 ("Motion", "Belts (pan + tilt)", "GT2 closed loop 264 mm, 10 mm wide, glass-fibre", 2, "2 (same SKU)", 6.7, "AliExpress item", "https://www.aliexpress.us/item/3256806868608169.html", "The listing the BOM priced. Pick 264 mm, 10 mm width."),
 ("Motion", "Bearings 6201-2RS", "6201-2RS 12x32x10, brand P0 (ZWZ/HRB/LYC/C&U)", 2, "pack of 4-10", 4.0, "AliExpress", ali("6201-2RS bearing ZWZ"), "Branded (not no-name) for smooth pan."),
 ("Motion", "Bearings 626-2RS", "626-2RS 6x19x6, brand P0 (ZWZ/HRB/LYC/C&U)", 2, "pack of 10", 4.0, "AliExpress", ali("626-2RS bearing ZWZ"), "Extras for the seat coupons."),
 ("Motion", "Pan shaft", "Hollow hardened shaft 12 OD x 6 ID, g6, cut to 141.5 mm", 1, "1", 10.0, "AliExpress", ali("hollow linear shaft 12mm 6mm inner cut to length"), "Order length 141.5 (or 142 and face). Hollow = slip-ring wires."),
 ("Motion", "Tilt stub shafts", "6 mm D-shaft, 0.5 flat (5.5 across flat), robotics competition stock", 2, "10-pack, Length 40mm (cut both)", 5.0, "AliExpress item", "https://www.aliexpress.us/item/3256812214991614.html", "Cut lengths from CAD: drive 31.2 mm, passive 16.2 mm. Measure dia on arrival: want 5.99-6.00 for the 626 fit."),
 ("Motion", "Flange coupling", "Rigid flange coupling 12 mm bore, flange ~32", 1, "1", 3.5, "AliExpress", ali("12mm rigid flange coupling shaft"), "4 holes in the flange, set screw hub."),
 ("Motion", "Clamp collars one-piece 12", "Shaft collar 12 mm, one-piece clamp (Ruland MSP-12 class)", 2, "2", 5.0, "AliExpress", ali("12mm clamp shaft collar one piece"), "CLAMP type (not set-screw type)."),
 ("Motion", "Clamp collar two-piece 12", "Shaft collar 12 mm, two-piece clamp (Ruland SP-12 class)", 1, "1", 4.0, "AliExpress", ali("12mm two piece clamp shaft collar"), "Two-piece."),
 ("Motion", "Spacer sleeve", "Aluminium spacer 12 ID x 18 OD x 16 long", 1, "1-pack", 1.0, "AliExpress", ali("aluminum spacer 12mm inner 18mm outer"), "Or cut from 18x12 tube."),
 ("Motion", "Shim washers 12x18", "DIN 988 12x18 shim, 0.5 / 1.0", 2, "assortment", 2.0, "AliExpress", ali("DIN988 12x18 shim washer"), ""),
 ("Motion", "Wave washer M6", "DIN 137 B M6 wave washer 6.4 x 11", 1, "pack", 1.0, "AliExpress", ali("DIN137 M6 wave spring washer"), "TEST FORCE: press to 2.0 mm, want 2-4 kg on a scale. Too stiff = thinner one, same size."),
 ("Motion", "Wave spring 32", "Wave spring washer for 32 mm bearing bore (6201 preload)", 1, "pack", 1.0, "AliExpress", ali("wave spring washer 32mm bearing preload"), "Fits 32 bore, ~22-24 ID."),
 ("Motion", "Circlip 19 internal", "DIN 472 19 x 1.0 internal circlip", 1, "pack/assortment", 1.0, "AliExpress", ali("DIN472 19mm internal circlip"), "Need internal circlip pliers."),
 ("Motion", "Big washer M20", "DIN 440 R M20 washer 22x72x6 steel", 1, "1", 1.5, "AliExpress", ali("DIN440 M20 large washer 72mm"), ""),
 ("Electrical", "Slip ring", "22 mm capsule slip ring, 6 wire, 2 A (SNM022A style)", 1, "1", 9.0, "AliExpress", ali("22mm capsule slip ring 6 wire 2A"), "Flange holes at 120 deg (one is the anti-rotation pin)."),
 ("Electrical", "RP2350 boards", "Raspberry Pi Pico 2 (or Pico-2 footprint clone)", 2, "2 + spare", 13.5, "AliExpress", ali("raspberry pi pico 2 rp2350"), "Pico 2 footprint, headers unsoldered OK."),
 ("Electrical", "W5500 module", "GREEN W5500 module, USR-ES1 type (W5500 Lite), 2 rows of 6 pins, 23 x 25 mm", 1, "0: already owned (at least 3)", 0.0, "AliExpress", ali("USR-ES1 W5500 lite module"), "OWNED. Never the blue 55x28 one: it does not fit board R4."),
 ("Electrical", "TMC2209 drivers", "TMC2209 StepStick with heatsink", 2, "2 + spare", 10.5, "AliExpress", ali("TMC2209 stepstick heatsink"), "UART-capable version."),
 ("Electrical", "PoE splitter", "PoE Texas GAT-24v25w, 24 V 1 A, 802.3at, isolated", 1, "1", 32.0, "PoE Texas", "https://shop.poetexas.com/products/gat-24v25w", "NOT a 5 V one. Measure before printing the tub."),
 ("Electrical", "Panel LED strip", "3535 RGB addressable 5 V, 7 mm FPC, ~60/m, non-waterproof", 1, "0.5 m min", 2.0, "AliExpress", ali("SK6812 3535 7mm addressable strip 5V"), "7 mm wide, 3535 size. 2x 0.33 m per unit."),
 ("Electrical", "Accent ring strip", "WS2812B 5 V 72/m IP65 silicone coated, 10 mm, white PCB", 1, "1 m", 3.0, "AliExpress", ali("WS2812B 72 leds IP65 10mm white pcb"), "72/m is rare; 74/m or 60/m changes the pixel count (tell me)."),
 ("Electrical", "Index slot sensor", "Vishay TCST2103 (with mounting flange)", 1, "2-5 pack", 2.0, "AliExpress", ali("TCST2103"), "Must be TCST2103 (flanged). TCST2103 without flange won't mount."),
 ("Electrical", "Encoder magnets", "Diametric NdFeB disc 6 x 2.5 mm", 2, "pack of 10", 2.0, "AliExpress", ali("diametrically magnetized magnet 6x2.5mm"), "DIAMETRIC, not axial."),
 ("Electrical", "Connectors", "JST XH housings + crimps, 2 / 3 / 4 / 5 / 6 / 7 pin", 1, "kit", 5.0, "AliExpress", ali("JST XH connector kit crimp 2.54"), "XH (2.5 mm pitch) only; no SH or GH any more. Kits often stop at 5 or 6 pin: buy the 7 pin (1 per unit) and 6 pin (2 per unit) housings separately if so."),
 ("Electrical", "Interlock receptacles", "M12 A-coded 4-pin panel receptacle, PG9, IP67, pre-wired (tails 350 mm or longer): 1 MALE + 1 FEMALE", 1, "1 male + 1 female", 7.0, "AliExpress", ali("M12 4 pin panel mount connector PG9 front mount"), "One male (IN), one female (OUT). PG9 thread. Also buy 1 male M12 plug as the terminator."),
 ("Electrical", "Interlock relay", "HFD27/005-S 5 VDC DPDT, through-hole", 1, "2", 2.0, "LCSC", "https://www.lcsc.com/search?q=HFD27%2F005-S", "Solders on the base board."),
 ("Electrical", "Through-hole parts, base + yoke", "2x K7805-2000R3, 2x MAX3485 or SN65HVD12 DIP-8, 2x 74HCT125 DIP-14, S8050, 3144 hall, 3x 1N5817, 2x BAT85, 1.5KE33A, PTC 1.1 A + 0.5 A, resistors, capacitors, XH 2/3/4/5/6/7 pin headers, XT30UPB-M, 2.54 sockets", 1, "1 set", 16.0, "LCSC", "https://www.lcsc.com/", "Full list: electronics/parts_through_hole.csv. Yoke C4 must be a 10 uF 25 V CERAMIC, max 7 mm tall. Base C10 is 1 uF 50 V (5 mm round, 2 mm legs); buy 5x 1 uF and 5x 10 uF 50 V so both can be tried."),
 ("Electrical", "Status LED", "5 mm RGB diffused, COMMON CATHODE, through-hole", 1, "pack", 1.0, "AliExpress", ali("5mm RGB LED diffused common cathode"), "Common CATHODE only."),
 ("Electrical", "PCBs (base + yoke, bare)", "Gerbers: base R4 in electronics/r4/fab/, yoke R2 in electronics/fab/. 2 layer, 1.6 mm, 1 oz, green, HASL. No assembly", 1, "10 of each (covers 8 units)", 31.0, "JLCPCB", "https://cart.jlcpcb.com/quote", "HOLD until the paper check (electronics/r4/fab/paper_template_R4.pdf) is done. Never order base R2: wrong W5500 socket."),
 ("Enclosure", "etherCON panel", "NE8FDX-P6 style CAT6 feedthrough, IP65 (knockoff OK)", 1, "1", 8.0, "AliExpress", ali("ethercon panel connector NE8FDX feedthrough"), "Check 24 mm D-size flange, holes 19x24, IP65 cap."),
 ("Enclosure", "Vent plug", "M12x1.5 ePTFE breather vent plug", 1, "1-2", 1.5, "AliExpress", ali("M12x1.5 waterproof breathable vent plug"), ""),
 ("Enclosure", "Seal cord", "2 mm silicone FOAM cord (cap, arm panels) + 3 mm solid silicone cord (lid)", 1, "~2 m each", 2.0, "AliExpress", ali("silicone O ring cord 2mm"), "2 mm must be foam/sponge: a solid cord bows the cap and arm panels open between their screws. 3 mm solid, ~50-60 Shore A."),
 ("Enclosure", "Foam seal tape", "Closed-cell EPDM foam tape 3 x 2 mm, self-adhesive", 1, "1 roll", 1.0, "AliExpress", ali("EPDM foam tape 3mm 2mm self adhesive"), "Closed cell."),
 ("Enclosure", "ePTFE vent patch", "Adhesive ePTFE vent membrane ~10 mm", 1, "pack", 1.0, "AliExpress", ali("adhesive vent membrane ePTFE"), ""),
 ("Enclosure", "Aluminium tape", "50 um aluminium foil tape", 1, "1 roll", 1.5, "AliExpress", ali("aluminum foil tape 50mm"), ""),
 ("Optics", "Mirror", "First-surface mirror glass 100 x 100 x 3 mm", 1, "1 + spare", 30.0, "AliExpress", ali("first surface mirror 100x100mm 3mm"), "FIRST-surface (front coated), 3 mm. Rated for laser use if listed; check flatness spec."),
 ("Optics", "Mirror pads", "Silicone sponge sheet 1.5 mm", 1, "1 sheet", 1.0, "AliExpress", ali("silicone sponge sheet 1.5mm"), "Cut 4x 10x10."),
]
F = [  # fasteners (unit-1 qty from fasteners.SCHEDULE; packs of 50/100 are cheapest)
 ("DIN 7984 M3x6 A2", 36, "DIN7984 M3x6 stainless"), ("DIN 7984 M3x8 A2", 2, "DIN7984 M3x8 stainless"),
 ("DIN 7984 M4x12 A2", 15, "DIN7984 M4x12 stainless"), ("DIN 7984 M4x16 A2", 4, "DIN7984 M4x16 stainless"),
 ("DIN 912 M2x5 A2 (no longer used)", 0, "DIN912 M2x5 stainless"), ("DIN 912 M3x6 A2", 4, "DIN912 M3x6 stainless"),
 ("DIN 912 M3x12 A2", 4, "DIN912 M3x12 stainless"), ("ISO 10642 M3x12 countersunk A2", 4, "ISO10642 M3x12 countersunk hex socket"),
 ("ISO 14581 M3x10 Torx countersunk A4", 4, "ISO14581 M3x10 torx countersunk"), ("ISO 4026 M3x6 set screw", 5, "ISO4026 M3x6 cup point set screw"),
 ("ISO 4026 M3x12 set screw", 2, "ISO4026 M3x12 cup point set screw"), ("DIN 562 M3 square nut", 1, "DIN562 M3 thin square nut"),
 ("DIN 439 M4 thin nut", 1, "DIN439 M4 thin nut"), ("DIN 125 M3 washer A2", 8, "DIN125 M3 washer stainless"),
 ("DIN 6796 M4 conical spring washer", 4, "DIN6796 M4 conical spring washer"), ("Nylon washer M4 4.3x9x1", 4, "nylon flat washer M4 9mm"),
 ("Heat-set insert M3 x 5.7 brass", 48, "M3 heat set insert 5.7mm brass"), ("Heat-set insert M4 x 5.7 brass", 18, "M4 heat set insert brass"),
 ("DIN 976 M10x100 stud", 3, "DIN976 M10x100 threaded rod stud"), ("DIN 6334 M10x30 coupling nut", 3, "DIN6334 M10 coupling nut 30mm"),
 ("ISO 4032 M10 nut", 3, "M10 hex nut stainless"), ("DIN 439 M10 thin nut", 6, "DIN439 M10 thin nut"),
 ("DIN 9021 M10 washer", 3, "DIN9021 M10 large washer"), ("DIN 6796 M10 conical washer", 3, "DIN6796 M10 conical spring washer"),
 ("M10 bonded seal (Dowty)", 3, "M10 bonded seal washer"), ("M8 swivel levelling foot 30 mm", 4, "M8 swivel leveling foot 30mm base"),
 ("ISO 4032 M8 nut", 4, "M8 hex nut stainless"), ("DIN 580 M10 eye bolt", 1, "DIN580 M10 eye bolt"),
]
C = [
 ("Consumable", "Filament ASA", "Plain ASA (Polymaker/eSun class) black", 1, "1.5 kg", 28.0, "Bambu / Amazon / AliExpress", ali("ASA filament 1.75 black"), "~1.35 kg incl. supports."),
 ("Consumable", "Filament PETG", "Translucent PETG + black PETG (arm panels, light ring)", 1, "1 kg each", 3.0, "Bambu / AliExpress", ali("PETG translucent filament 1.75"), "Same PETG brand both colours (they fuse)."),
 ("Consumable", "Epoxy", "Slow 2-part epoxy", 1, "1", 3.0, "local", "", "Magnet cap. No Loctite on printed parts."),
 ("Consumable", "Threadlocker", "Medium blue (metal-metal only)", 1, "1", 3.0, "local", "", ""),
 ("Hardware", "ISO 10642 M3x8 countersunk A2", "ISO 10642 M3x8 countersunk A2", 4, "pack (10-20)", 1.5, "AliExpress", ali("ISO10642 M3x8 countersunk hex socket"), "For the tilt stops (in every unit)."),
 ("Hardware", "DIN 6330 M8 tall hex nut, 12 mm", "Hex nut 1.5d, 13 mm across flats, 12 mm high", 4, "pack", 3.0, "AliExpress", ali("DIN6330 M8 hex nut 12mm height"), "Hardpoints. A plain 6.5 mm M8 nut is too short."),
 ("Hardware", "DIN 7991 M8x10 countersunk", "M8x10 countersunk hex socket, stainless", 4, "pack (10)", 2.0, "AliExpress", ali("DIN7991 M8x10 countersunk hex socket"), "Hardpoints, from inside. Exactly 10 mm long: 12 leaves only 5 mm for the feet."),
]
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "buy_list_unit1.csv")
with open(out, "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["#", "Group", "Item", "Spec to match", "Qty needed (unit 1)", "Buy", "Est. $ (buy)", "Where", "Link", "What to check", "Ordered?"])
    n = 0
    for (g, it, sp, q, buy, est, wh, url, chk) in R + [("Hardware", f, f, q, "pack (50/100)" if q > 10 else "pack (10-20)", 1.5 if "M10" not in f else 2.0,
                                                         "AliExpress", ali(qq), "Socket heads: A2 stainless. Counterbored everywhere." if "DIN 7984" in f else "") for f, q, qq in F] + C:
        n += 1
        link = f'=HYPERLINK("{url}","open")' if url else ""
        w.writerow([n, g, it, sp, q, buy, est, wh, link, chk, ""])
    w.writerow([]); w.writerow(["", "", "TOTAL (est.)", "", "", "", f"=SUM(G2:G{n + 1})", "", "", "Estimates for packs bought, not the per-unit BOM cost", ""])
print(out, n, "rows")
