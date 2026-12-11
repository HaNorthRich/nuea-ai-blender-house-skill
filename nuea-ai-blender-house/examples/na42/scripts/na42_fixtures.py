"""NA42 ST17 sanitary ware and the kitchen counter (spec 26 พ.ย.: the products the user approved). Plain boxes (the BOQ counts
sets), each placed by the ST16 point it serves and checked against it: the WC's pan over its soil riser, the basin over its
waste riser, a stop valve on every water stub, the grate on the floor drain's riser, the sink over the kitchen's riser;
then the ST16 read-back runs again with the fixtures as hard pieces (a stub or riser may only end in its own piece).

    exec(<na42_load>) … build_sanitary(); build_fixtures(); print(selfcheck_fixtures())
"""
import re

C_FIX = "NA42 ST17 Fixtures"
FX_WC = dict(size=(0.375, 0.780, 0.785), tank_d=0.20, pan_h=0.40, th="ชักโครก 2 ชิ้น COTTO C13440 375 × 780 × 785 มม. rough-in 305 มม.")
# 27 Nov (A-16, the reference section): a vessel basin on a cast RC counter with a tall faucet and a framed mirror
# over it, the original set's heights over the bath's dry floor (counter 0.54-0.64, basin rim 0.82, mirror 0.89-1.79)
FX_BCOUNTER = dict(x=(1.75, 2.45), d=0.50, bottom=0.54, top=0.64,
                   th="เคาน์เตอร์ห้องน้ำ ค.ส.ล. หนา 10 ซม. 70 × 50 ซม. ยื่นจากผนัง")
FX_BASIN = dict(w=0.45, d=0.35, h=0.18, off=0.07, faucet_h=0.25)
FX_MIRROR = dict(w=0.60, bottom=0.89, top=1.79, t=0.006)
FX_KIT = dict(x=(3.115, 5.20), d=0.60, top=0.85, slab=0.10, legs=((3.115, 3.215), (4.00, 4.10), (5.10, 5.20)),
              sink=(4.10, 4.90, 0.45, 0.20), th="เคาน์เตอร์ครัว ค.ส.ล. หนา 10 ซม. ขาก่ออิฐ ยาว 2.08 ลึก 0.60 สูง 0.85 ม.")
FX_TH = dict(basin="อ่างล้างหน้าแบบวางบนเคาน์เตอร์ 45 × 35 ซม. (สมมติรุ่น)", faucet="ก๊อกอ่างล้างหน้าแบบสูง (สมมติรุ่น)",
             mirror="กระจกเงามีกรอบ 60 × 90 ซม. (สมมติรุ่น)",
             spray="ชุดสายฉีดชำระ COTTO CT9914SA", stop="สต๊อปวาล์ว 1/2 นิ้ว", kstop="สต๊อปวาล์ว 1/2 นิ้ว ซิงก์",
             shvalve="สต๊อปวาล์ว 1/2 นิ้ว จ่ายเครื่องทำน้ำอุ่น (วาล์วฝักบัว)",
             shower="ฝักบัวสายอ่อนที่มากับเครื่องทำน้ำอุ่น STIEBEL ELTRON DE 35", grate="ตะแกรงกันกลิ่น KAWA EASY DRAIN-100 100 × 100 มม.",
             sink="ซิงก์ฝังเคาน์เตอร์ 1 หลุม 80 × 45 ซม. (สมมติรุ่น)", kfaucet="ก๊อกซิงก์ (สมมติรุ่น)", leg="ขาเคาน์เตอร์ครัว ก่ออิฐฉาบ")


def _fx_stub(code):
    """The water stub's end (x, y, z) for a terminal code (ST16 terminals)."""
    return next((x, y, z) for c, x, y, z in _sn_terminals() if c == code)


def build_fixtures():
    """ST17 pieces, one object per kind (names, counts and the drawings' types on the mesh). → {kind: count}."""
    c = _clear(C_FIX)
    white = mat("M_Porcelain", (0.95, 0.95, 0.93), 0.25)
    chrome = mat("M_Chrome", (0.80, 0.80, 0.82), 0.15, metal=1.0)
    glass = mat("M_Mirror", (0.85, 0.88, 0.90), 0.05, metal=1.0)
    conc = mat("M_CounterTop", (0.70, 0.70, 0.68), 0.5)
    fl, tile_n, tile_s = SN_FLOOR["wet"], SN_BATH["N"]["tile"], SN_BATH["S"]["tile"]
    wx, _wy = SN_DRAIN["wc"]
    a, d, h = FX_WC["size"]
    pan = (wx - a / 2, tile_n - d, fl, wx + a / 2, tile_n, fl + FX_WC["pan_h"])     # the bowl and its back deck
    tank = (wx - a / 2 + 0.02, tile_n - FX_WC["tank_d"], fl + FX_WC["pan_h"], wx + a / 2 - 0.02, tile_n, fl + h)   # on the deck
    put = lambda name, boxes, m, kind, el="fixture", **kw: _put(c, name, boxes, m, element=el, type=kind, count=len(boxes), **kw)  # noqa: E731
    put("FX_Wc", [pan, tank], white, "wc", th=FX_WC["th"], names=["WC_Pan", "WC_Tank"])
    V, B, M = FX_BCOUNTER, FX_BASIN, FX_MIRROR
    (v0, v1) = V["x"]
    put("FX_Counter", [(v0, tile_n - V["d"], fl + V["bottom"], v1, tile_n, fl + V["top"])], conc, "counter", th=V["th"],
        names=["BathCounter"])
    lx, _ly = SN_DRAIN["lav"]
    bz = fl + V["top"]
    put("FX_Basin", [(lx - B["w"] / 2, tile_n - B["off"] - B["d"], bz, lx + B["w"] / 2, tile_n - B["off"], bz + B["h"])], white,
        "basin", th=FX_TH["basin"], names=["Basin"])
    put("FX_Faucet", [(lx - 0.025, tile_n - B["off"], bz, lx + 0.025, tile_n - B["off"] + 0.05, bz + B["faucet_h"])], chrome,
        "faucet", th=FX_TH["faucet"], names=["Faucet"])
    put("FX_Mirror", [(lx - M["w"] / 2, tile_n - M["t"], fl + M["bottom"], lx + M["w"] / 2, tile_n, fl + M["top"])], glass,
        "mirror", th=FX_TH["mirror"], names=["Mirror"])
    sx, sy, sz = _fx_stub("SRH")
    # 27 Nov (A-16): fixture centres on round 5 cm spacings: the holder's centre 0.35 west of the WC's (0.95)
    put("FX_Spray", [(sx + 0.08, tile_n - 0.04, sz + 0.15, sx + 0.12, tile_n, sz + 0.25)], chrome, "spray", th=FX_TH["spray"],
        names=["Spray"])
    valve = lambda x, y, z: (x - 0.025, y - 0.05 if y > 4 else y, z - 0.025, x + 0.025, y if y > 4 else y + 0.05, z + 0.025)   # noqa: E731
    stops = [(code, _fx_stub(code)) for code in ("WC", "SRH", "LAV")]
    put("FX_Stop", [valve(*p) for _c, p in stops], chrome, "stop", th=FX_TH["stop"], names=[f"SV_{code}" for code, _p in stops])
    put("FX_Shvalve", [valve(*_fx_stub("SH"))], chrome, "shvalve", th=FX_TH["shvalve"], names=["SV_SH"])   # the heater's (shower's) valve
    hx, hy, hz = _fx_stub("SH")
    # the heater's hose down the wall from its outlet (the drawings take it as the shower's bar) and the hand shower in its holder
    # the hand shower's centre 0.20 west of the heater's valve (0.525 = 0.55 off the west wall face -0.025: round 5 cm spacings, 27 Nov)
    sf = SN_FLOOR["shower"]                  # its heights from the wet zone's floor (27 Nov: round figures there)
    put("FX_Shower", [(hx - 0.21, tile_s, sf + 1.15, hx - 0.19, tile_s + 0.015, sf + 1.75),
                      (hx - 0.24, tile_s + 0.015, sf + 1.55, hx - 0.16, tile_s + 0.075, sf + 1.75)], chrome, "shower", th=FX_TH["shower"],
        names=["ShowerHose", "ShowerHead"])
    gx, gy = SN_DRAIN["fd"]
    put("FX_Grate", [(gx - 0.05, gy - 0.05, sf - 0.002, gx + 0.05, gy + 0.05, sf + 0.002)], chrome, "grate", th=FX_TH["grate"],
        names=["Grate"])
    K = FX_KIT
    (k0, k1), wall, kz = K["x"], SN_SINK_FEED[1] + 0.02, SN_FLOOR["dry"] + K["top"]
    s0, s1, sd, sdep = K["sink"]
    y0, ys0, ys1 = wall - K["d"], wall - K["d"] + 0.075, wall - K["d"] + 0.075 + sd
    top = [(k0, y0, kz - K["slab"], s0, wall, kz), (s1, y0, kz - K["slab"], k1, wall, kz),
           (s0, y0, kz - K["slab"], s1, ys0, kz), (s0, ys1, kz - K["slab"], s1, wall, kz)]
    put("FX_KitchenTop", top, conc, "kitchen", el="counter", th=K["th"], names=[f"KitTop{i}" for i in range(len(top))])
    put("FX_KitchenLegs", [(a0, y0, SN_FLOOR["dry"], a1, wall, kz - K["slab"]) for a0, a1 in K["legs"]], conc, "kitchen_leg",
        el="counter", th=FX_TH["leg"], names=[f"KitLeg{i}" for i in range(len(K["legs"]))])
    put("FX_Sink", [(s0, ys0, kz - sdep, s1, ys1, kz)], chrome, "sink", th=FX_TH["sink"], names=["Sink"])
    fx_ = (s0 + s1) / 2
    put("FX_Kfaucet", [(fx_ - 0.025, ys1 + 0.01, kz, fx_ + 0.025, ys1 + 0.05, kz + 0.20)], chrome, "kfaucet", th=FX_TH["kfaucet"],
        names=["SinkFaucet"])
    kx, ky, kz2 = SN_SINK_FEED
    put("FX_Kstop", [(kx - 0.025, ky - 0.05, kz2 - 0.025, kx + 0.025, ky, kz2 + 0.025)], chrome, "kstop", th=FX_TH["kstop"],
        names=["SV_SINK"])
    return {o.data["type"]: int(o.data["count"]) for o in c.objects}


def selfcheck_fixtures():
    """Each piece against what it serves (ST16 read from the model), and no two pieces, nor a piece and the house's
    walls, columns, doors or windows, overlapping (boxes shrunk 0.5 mm); then no pipe through a fixture (ST16's read-back)."""
    selfcheck_sanitary()   # first the ST16 read-back with the fixtures in place: no pipe through a fixture
    O = bpy.data.objects
    boxes = {n: _obj_boxes(_world_bm(O[n]), n) for n in [o.name for o in bpy.data.collections[C_FIX].objects]}
    inside = lambda b, x, y: b[0] <= x <= b[3] and b[1] <= y <= b[4]   # noqa: E731
    wx, wy = SN_DRAIN["wc"]
    assert inside(boxes["FX_Wc"][0], wx, wy), "[fx-wc] the WC pan is not over its soil riser"
    lx, ly = SN_DRAIN["lav"]
    assert inside(boxes["FX_Basin"][0], lx, ly) and inside(boxes["FX_Counter"][0], lx, ly), "[fx-basin] the basin is not over its riser"
    gx, gy = SN_DRAIN["fd"]
    assert inside(boxes["FX_Grate"][0], gx, gy), "[fx-grate] the grate is not on the floor drain"
    sx, sy = SN_DRAIN["sink"]
    assert inside(boxes["FX_Sink"][0], sx, sy), "[fx-sink] the sink is not over the kitchen riser"
    for name, codes in (("FX_Stop", ("WC", "SRH", "LAV")), ("FX_Shvalve", ("SH",)), ("FX_Kstop", ("SINK",))):
        for b, code in zip(boxes[name], codes):
            x, y, z = _fx_stub(code) if code != "SINK" else SN_SINK_FEED
            assert b[0] <= x <= b[3] and min(abs(b[1] - y), abs(b[4] - y)) < 1e-6 and b[2] <= z <= b[5], f"[fx-stop] {code}: no stop on its stub"
    shrink = lambda b: (b[0] + 5e-4, b[1] + 5e-4, b[2] + 5e-4, b[3] - 5e-4, b[4] - 5e-4, b[5] - 5e-4)   # noqa: E731
    hit = lambda p, q: all(p[i] < q[i + 3] and q[i] < p[i + 3] for i in range(3))   # noqa: E731
    flat = [(n, b) for n, bs in boxes.items() for b in bs]
    for i, (n1, b1) in enumerate(flat):
        for n2, b2 in flat[i + 1:]:
            if n1 != n2 and {n1, n2} not in ({"FX_Basin", "FX_Counter"}, {"FX_Sink", "FX_KitchenTop"}, {"FX_Stop", "FX_Counter"}):   # the basin's stop: in its cabinet
                assert not hit(shrink(b1), shrink(b2)), f"[fx-clash] {n1} and {n2} overlap"
    house = [o for o in O if o.type == "MESH" and o.data.vertices and re.match(r"^(WL_|C1_|CP_|[DW]\d_)", o.name)]
    for o in house:
        vs = [o.matrix_world @ v.co for v in o.data.vertices]
        hb = tuple(min(v[i] for v in vs) for i in range(3)) + tuple(max(v[i] for v in vs) for i in range(3))
        for n, b in flat:
            if hit(shrink(b), hb):
                raise AssertionError(f"[fx-house] {n} cuts {o.name}")
    return f"fixtures ok: {sum(len(b) for b in boxes.values())} pieces in {len(boxes)} kinds, clear of the pipes"
