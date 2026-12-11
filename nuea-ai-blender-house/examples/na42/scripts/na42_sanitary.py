"""NA42 ST16 sanitary (spec 26 พ.ย.): water supply, soil and waste, the septic tank, grease trap, manholes, water tank and
pump. NA42 had no plumbing drawings: the water points, the structures' places and the products were proposed and approved
one by one (the user, 26 พ.ย.); the levels and nozzle heights the products' pages do not print are marked "assumed".

The house stands on a slab on fill over ground beams (ST03/04): drains and the buried mains run under the beams' bottoms;
risers come up through the fill and the slab. Walls stand on the beams, so no riser can come up into a wall: the bath supply
rises outside the west wall to just under the eave soffit, crosses the wall into the void over the bath ceiling, runs a
header there and drops down chases in the bath walls to each fixture (references/stage-sanitary.md). The drain levels are
designed from the public outlet upstream. Pipes: one closed 12-sided tube per straight segment, one mesh per system and
size; fittings are boxes at the nodes; devices are boxes on their pipe points (names in the mesh, as the drawings read them).

    exec(<na42_load>) … build_units(); build_sanitary(); print(selfcheck_sanitary())
"""
import json
import math

import bmesh
from mathutils import Matrix, Vector

C_SAN = "NA42 ST16 Sanitary"
SN_OD = {"1/2": 0.022, "3/4": 0.026, "1": 0.034, "2": 0.060, "4": 0.114, "8": 0.23}   # PVC outside diameters (มอก. 17); 8": AC
SN_TH = {"CW": "ท่อ PVC ชั้น 13.5 (น้ำดี)", "S": "ท่อ PVC ชั้น 8.5 (โสโครก)", "W": "ท่อ PVC ชั้น 8.5 (น้ำทิ้ง)", "V": "ท่อ PVC ชั้น 8.5 (อากาศ)", "AC": "ท่อซีเมนต์ใยหิน"}
SN_SLOPE = {"8": 1 / 200, "4": 1 / 200, "2": 1 / 100}
SN_LINE_OUT = ("AC", "8")   # MH1 -> MH2 -> the public drain: the form's asbestos-cement 8" (SN-34; was PVC W 4"; the user 28 Nov)
SN_FLOOR = dict(dry=0.45, wet=0.41, shower=0.38)   # finished floors (ST11): house and kitchen, bathroom (S1 on ledges), its
                                                  # wet zone 3 cm lower (27 Nov); "wet" = the bath's dry floor
SN_CW_Z = -0.40                               # buried water mains: under the kitchen drain where they cross
SN_HEAD = 3.04                                # the bath supply over the bath ceiling (frame top 3.011), under the eave soffit (3.069)
SN_BATH = dict(N=dict(tile=4.443, face=4.455), S=dict(tile=3.057, face=3.045), head=0.15, proud=0.02)   # the bath's tile and plaster faces (ST06/11)
SN_ENTRY = (-0.45, 4.293)                     # the bath supply's riser outside the west wall: north of window W4, under the eave
SN_HEAD_Y = 3.207                             # then south under the eave, over W4, into the bath on this line (mirror of the
                                              # riser about W4): north of W4 the header and the shower's branch crossed bath
                                              # lamp 1 and its flex at their height (28 Nov, E-28's 2 bath lamps)
SN_OUT = -0.60                                # assumed: the public drain's connection at the front line, centre level (SN-34's)
# fixture points (approved 26 พ.ย.): water stubs (code: x, wall, height over the bath floor) and drain risers
# 27 Nov (A-16): from the door (east) the basin, the WC, then the shower in the wet zone at the west end; centres on
# round 5 cm spacings from grid 1 (north wall: spray 0.95, WC 1.30, basin 2.10) and from the west wall's plaster face
# -0.025 (south wall: drain 0.30, shower 0.55, its valve 0.75; the wet zone 0.90 wide); the basin's counter clears the door's swing;
# the WC's stub west of it: east (1.55) its drop ran through the north wall's tie post (x 1.45-1.55)
SN_STUBS = dict(WC=(1.05, "N", 0.20), SRH=(0.85, "N", 0.45), LAV=(2.10, "N", 0.45), SH=(0.725, "S", 1.30))   # SH: the heater's inlet
SN_HB = dict(y=1.80, riser_x=6.30, out=0.15, z=0.60)   # the user 28 Nov (SN-31): a garden tap at the front, on the
# east wall north of the porch; fed off the house trunk after the pump (the user: "ก๊อกน้ำภายนอกต้องต่อมาจากท่อหลังออกจาก
# ปั๊ม", not the mains) by a 1/2" branch teed off the trunk behind the house, buried at SN_CW_Z down the east side (riser_x:
# clear of ground beam B3-E3's outer face, 0.185 off the wall face so it reads apart from the wall), up to z over the ground,
# a level leg out to the tap
SN_SINK_FEED = (4.80, 7.489, SN_FLOOR["dry"] + 0.50)   # the kitchen sink's stub, 2 cm off the splash tile (7.509); under the sink
# (4.10-4.90; 28 Nov, SN-31: 4.95 stood past its edge), clear of the trap at 4.50 and the grease trap's edge (4.75) behind
# the floor drain 0.20 off the south wall's plaster face (3.045), under the shower (27 Nov: 10-20 cm off a wall;
# 0.15 put its riser through the bath's south ledge D13_B1S, y 3.10-3.20), 0.30 off the west face (clear of ledge B1W, x 0.10-0.20)
SN_DRAIN = dict(wc=(1.30, 4.138), lav=(2.10, 4.24), fd=(0.275, 3.245), sink=(4.50, 7.30), trap=0.40)   # WC 305 mm off the tile
SN_GREY_Y = 3.445   # the bath's grey main runs west 0.20 north of the floor drain, which joins it by a wye (≥ 0.17 of branch)
# structures: the products of nuea-ai-draftcad's fixed detail sheets SN-33 / SN-34 (the user 28 Nov: "โมเดลใช้สินค้าตามฟอร์ม
# ... แก้โมเดลตามฟอร์มทั้งระบบ"), laid out as those sheets draw them: the septic tank PP EC-07 (in north, out south straight into
# MH1 on its axis (its north face 1.343 off the tank, SN-33's), a VTR on its top east of the axis, its lid riser over the ground), the buried grease trap DOS GT-05 (long
# north-south, in at its north end, out at its south end into MH1's north wall), manholes on an 0.80 base. Was WAVE ZAD 1200 /
# G-TEK 40 / base 0.60. The kitchen line keeps its run behind the house on y SN_KIT_Y (clear of the water trunk and the
# drawing's dimension rows, the user 28 Nov SN-32), then down the west side to the trap.
SN_TANK = dict(c=(-1.45, 3.20), d=1.00, h=1.50, top=-0.25, inlet=-0.45, outlet=-0.50, lid_d=0.50, vent=(0.30, 4.25),
               th="ถังบำบัดน้ำเสียสำเร็จรูป PP EC-07 1000 ลิตร/วัน Ø1.00 × 1.50 ม. (สมมติ)")   # body size, levels assumed; vent (dx, top)
SN_GT = dict(c=(-2.10, 6.20), size=(0.37, 0.56, 0.39), top=-0.23, inlet=-0.355, outlet=-0.405,
             th="ถังดักไขมันฝังดิน DOS GT-05 560 × 370 × 390 มม.")   # inlet north end, outlet south end: levels assumed
SN_KIT_Y = 8.90
# the pit floor (its base's top) "sump" under the outlet's invert: the 0.80 base (SN-34's) reaches past the walls, under the outlet
SN_MH = dict(MH1=(-1.45, 1.157), MH2=(-1.45, -2.60), inner=0.40, wall=0.10, base=0.80, base_t=0.10, cover_t=0.07, drop=0.02, sump=0.02,
             th="บ่อพักน้ำทิ้ง คอนกรีตหล่อในที่ ภายใน 0.40 × 0.40 ม.")
SN_WTANK = dict(c=(8.25, 8.40), d=0.94, h=1.70, pad=(1.10, 0.10), inlet=1.62, outlet=0.20,
                th="ถังเก็บน้ำบนดิน DOS 1,000 ลิตร Ø0.94 × 1.70 ม.")   # inlet/outlet levels assumed
SN_PUMP = dict(c=(7.10, 8.40), size=(0.323, 0.306, 0.310), pad=(0.45, 0.30), nozzle=0.10,
               th="ปั๊มน้ำอัตโนมัติแรงดันคงที่ HITACHI WM-P200XX2 200 W")
SN_MAIN = dict(x=9.10, front=-3.515, set=(-3.45, -2.75), set_z=0.10, bypass_y=9.40, bypass_x=6.55, out_x=6.40, back_y=8.40)
# (28 Nov, SN-31: the trunk 0.8 m behind the north wall, not 2.6 m where it lay under the plan's top dimension rows (the
# user moved the pipe, not the dimensions); then the tank and the pump on the trunk's line (the user: "ขยับชุดปั๊มน้ำ
# กับแท็งค์น้ำลงมาให้ตรงกับแนวท่อแนวนอน"), the tank's pad 15 cm off the wall; the bypass round the tank's north side, its
# valves low on its leg by the pump: SN-31's pump callout leaves the pump north-west over them); then (the user: valves
# never on one another or on a tee) the set 15 cm west, each valve between its joints ([sn-valve], SN_VALVE_GAP)
SN_VALVE_GAP = (0.13, 0.10)   # plan distances: valve to valve (a symbol at SN-31's size is 0.12), valve to a tee
SN_SUCTION = 0.24             # the suction's drop, this far from the pump's inlet nozzle


def _sn_graded(plan, z_end, slope):
    """3D points of a run drawn upstream → downstream, ending at z_end: z rises upstream by the slope."""
    out, left = [], sum((Vector(b) - Vector(a)).length for a, b in zip(plan, plan[1:]))
    for i, p in enumerate(plan):
        out.append((p[0], p[1], z_end + slope * left))
        if i + 1 < len(plan):
            left -= (Vector(plan[i + 1]) - Vector(p)).length
    return out


def _sn_len(plan):
    return sum((Vector(b) - Vector(a)).length for a, b in zip(plan, plan[1:]))


def _sn_z_on(pts, x, y):
    """z of a graded run at a plan point on it."""
    for a, b in zip(pts, pts[1:]):
        A, B, P = Vector(a[:2]), Vector(b[:2]), Vector((x, y))
        if abs((P - A).length + (B - P).length - (B - A).length) < 1e-6:
            t = (P - A).length / (B - A).length
            return a[2] + (b[2] - a[2]) * t
    raise AssertionError(f"[sn-on-run] {x:.3f}, {y:.3f} not on the run")


def _sn_mh_floor(n):
    """A manhole's floor: its outlet's invert. MH2 drains to the public outlet, MH1 to MH2 (4" at 1:200), each inlet a drop
    above the outlet."""
    k = SN_LINE_OUT[1]
    (_, y1), (_, y2), half, r = SN_MH["MH1"], SN_MH["MH2"], SN_MH["inner"] / 2, SN_OD[k] / 2
    z2 = SN_OUT + SN_SLOPE[k] * ((y2 - half) - SN_MAIN["front"])
    z1 = z2 + SN_MH["drop"] + SN_SLOPE[k] * ((y1 - half) - (y2 + half))
    return (z1 if n == "MH1" else z2) - r


def _sn_runs():
    """[(system, size, points)]: drains upstream → downstream, water from its source; a tee point is a vertex of the run it
    joins."""
    T, G, M, half = SN_TANK, SN_GT, SN_MH, SN_MH["inner"] / 2
    (tx, ty), r = T["c"], T["d"] / 2
    (m1x, m1y), (m2x, m2y) = M["MH1"], M["MH2"]
    runs = []
    # soil: the WC west to the septic tank's axis, south into its north side; the FCO up to grade at that corner
    wx, wy = SN_DRAIN["wc"]
    assert abs(tx - M["MH1"][0]) < 1e-9, "SN-33: MH1 on the septic tank's axis"
    soil = _sn_graded([(wx, wy), (tx, wy), (tx, ty + r)], T["inlet"], SN_SLOPE["4"])
    runs.append(("S", "4", [(wx, wy, SN_FLOOR["wet"])] + soil))
    runs.append(("S", "4", [(tx, wy, 0.02), soil[1]]))
    # the tank's effluent out of its south side straight into MH1's north wall
    eff = [(tx, ty - r), (tx, m1y + half)]
    runs.append(("S", "4", _sn_graded(eff, T["outlet"] - SN_SLOPE["4"] * _sn_len(eff), SN_SLOPE["4"])))
    # the tank's vent (VTR) up from its top, east of the axis
    vdx, vtop = T["vent"]
    runs.append(("V", "2", [(tx + vdx, ty, T["top"]), (tx + vdx, ty, vtop)]))
    # grey water: the basin (east, by the door) heads the main, south then west under the floor drain's side and the
    # house into MH1 from the east; the floor grate (the shower's, west end) joins it from the south
    fx, fy = SN_DRAIN["fd"]
    lx, ly = SN_DRAIN["lav"]
    gy = SN_GREY_Y
    grey = _sn_graded([(lx, ly), (lx, gy), (fx, gy), (-0.75, gy), (-0.75, m1y), (m1x + half, m1y)], -0.40, SN_SLOPE["2"])   # (fx, gy): the wye's tee
    trap = SN_FLOOR["wet"] + SN_DRAIN["trap"]   # under the counter (its underside 0.54)
    runs.append(("W", "2", [(lx, ly, trap - 0.05)] + grey))
    runs.append(("W", "2", [(fx, fy, SN_FLOOR["shower"])] + _sn_graded([(fx, fy), (fx, gy)], _sn_z_on(grey, fx, gy), SN_SLOPE["2"])))
    # kitchen: the sink north under the north beam, west behind the house, down the west side into the grease trap's north
    # end; out of its south end, past the septic tank's west side, east into MH1's north wall beside the effluent
    sx, sy = SN_DRAIN["sink"]
    (gx, gy), (ga, gb, _gh) = G["c"], G["size"]
    ky = SN_KIT_Y
    runs.append(("W", "2", [(sx, sy, SN_FLOOR["dry"] + SN_DRAIN["trap"] - 0.05)]
                 + _sn_graded([(sx, sy), (sx, ky), (gx, ky), (gx, gy + gb / 2)], G["inlet"], SN_SLOPE["2"])))
    kx = m1x - 0.15                                     # its end in MH1's north wall, 15 cm west of the effluent
    kit = [(gx, gy - gb / 2), (gx, 1.75), (kx, 1.75), (kx, m1y + half)]
    runs.append(("W", "2", _sn_graded(kit, G["outlet"] - SN_SLOPE["2"] * _sn_len(kit), SN_SLOPE["2"])))
    # MH1 → MH2 → the public outlet at the front line (4")
    lo, lk = SN_LINE_OUT
    zc = lambda n: _sn_mh_floor(n) + SN_OD[lk] / 2   # noqa: E731
    runs.append((lo, lk, [(m1x, m1y - half, zc("MH1")), (m2x, m2y + half, zc("MH2") + SN_MH["drop"])]))
    runs.append((lo, lk, [(m2x, m2y - half, zc("MH2")), (m2x, SN_MAIN["front"], SN_OUT)]))
    # water: the meter set at the front, the 1" main up the east side into the tank's top; the tank to the pump
    A, cw, W, P = SN_MAIN, SN_CW_Z, SN_WTANK, SN_PUMP
    x, (s0, s1), sz = A["x"], A["set"], A["set_z"]
    (wx_, wy_), wr = W["c"], W["d"] / 2
    hb = SN_HB
    north = A["bypass_y"] > wy_                 # the bypass's tee past the tank's (the tank by the house: NA42)
    runs.append(("CW", "1", [(x, A["front"], cw), (x, s0, cw), (x, s0, sz), (x, s1, sz), (x, s1, cw)]
                 + ([] if north else [(x, A["bypass_y"], cw)]) + [(x, wy_, cw), (x, wy_, W["inlet"]), (wx_ + wr, wy_, W["inlet"])]))
    (px, py), (pa, _pb, _ph) = P["c"], P["size"]
    nz = P["pad"][1] + P["nozzle"]
    sx_ = px + pa / 2 + SN_SUCTION
    runs.append(("CW", "1", [(wx_ - wr, wy_, W["outlet"]), (sx_, wy_, W["outlet"]), (sx_, wy_, nz), (px + pa / 2, wy_, nz)]))
    # the bypass (a check valve, a gate kept closed): from the main round the tank and pump into the pump's discharge
    bx, by = A["bypass_x"], A["bypass_y"]
    # (28 Nov, SN-31: the house trunk and the bypass 3/4", as nuea-ai-draftcad's water_sizing gives them by มยผ. 3501-51
    # for the house's 6 fixtures (the garden tap off the trunk too), 10 FU, 2.7 m/s; they were 1")
    runs.append(("CW", "3/4", ([(x, wy_, cw)] if north else []) + [(x, by, cw), (bx, by, cw), (bx, by, nz), (bx, wy_, nz)]))
    # the pump's discharge: down, along the back, a 1/2" branch to the sink, 3/4" on to the bath
    ox, back = A["out_x"], A["back_y"]
    sfx, sfy, sfz = SN_SINK_FEED
    rx = hb["riser_x"]
    assert sfx < rx < ox, (sfx, rx, ox)                # the tap's tee between the sink's branch and the pump's drop
    runs.append(("CW", "3/4", [(px - pa / 2, wy_, nz), (bx, wy_, nz), (ox, wy_, nz), (ox, wy_, cw)]
                 + ([(ox, back, cw)] if abs(back - wy_) > 1e-6 else []) + [(rx, back, cw), (sfx, back, cw)]))
    # the garden tap off the trunk (its tee a vertex of the trunk above), down the east side, up to the tap
    runs.append(("CW", "1/2", [(rx, back, cw), (rx, hb["y"], cw), (rx, hb["y"], hb["z"]), (rx + hb["out"], hb["y"], hb["z"])]))
    runs.append(("CW", "1/2", [(sfx, back, cw), (sfx, 7.75, cw), (sfx, 7.75, sfz), (sfx, sfy, sfz)]))
    ex, ey = SN_ENTRY
    xs = sorted(x for x, _w, _ in SN_STUBS.values())   # every stub along the header, west to east (the shower's may be first)
    runs.append(("CW", "3/4", [(sfx, back, cw), (ex, back, cw), (ex, ey, cw), (ex, ey, SN_HEAD), (ex, SN_HEAD_Y, SN_HEAD), (xs[0], SN_HEAD_Y, SN_HEAD)]))
    runs += _sn_bath_supply(xs)
    return _sn_wyes(runs)


def _sn_bath_supply(xs):
    """The header over the bath ceiling (on SN_HEAD_Y, SN_BATH head off the north wall's tile) through every stub's
    x, west to east, with a drop down each stub's wall chase (the south wall's: across the void, the heater's inlet)."""
    ey = SN_HEAD_Y
    runs = [("CW", "1/2", [(x, ey, SN_HEAD) for x in xs])]
    for code, (x, wall, h) in SN_STUBS.items():
        f = SN_BATH[wall]
        way = 1 if wall == "N" else -1   # the wall's side away from the room
        chase = f["face"] + way * SN_OD["1/2"] / 2           # the pipe behind the plaster face: the ceiling board's edge only touches it
        out = f["tile"] - way * SN_BATH["proud"]
        z = _sn_floor(code) + h
        runs.append(("CW", "1/2", [(x, ey, SN_HEAD), (x, chase, SN_HEAD), (x, chase, z), (x, out, z)]))
    return runs


SN_WYE = 0.12   # a drain branch joins its main through a wye: its last SN_WYE in plan turns 45° downstream


def _sn_wyes(runs):
    """Each soil / waste branch that ends on a straight run of its system (a tee point inside that run) joins it by a wye
    (references/stage-sanitary.md): the branch stops short, a 45° piece runs to a point downstream on the main."""
    runs = [list(r) for r in runs]
    for b in runs:
        sys, _size, pts = b
        if sys not in ("S", "W") or len(pts) < 2:
            continue
        J, Q = Vector(pts[-1]), Vector(pts[-2])
        for m in runs:
            if m is b or m[0] != sys:
                continue
            k = next((i for i in range(1, len(m[2]) - 1) if math.dist(m[2][i], pts[-1]) < 1e-6), None)
            if k is None:
                continue
            down = k + 1 if m[2][k + 1][2] <= m[2][k - 1][2] else k - 1
            P, N = Vector(m[2][2 * k - down]), Vector(m[2][down])
            db, dm = (J - Q), (N - J)
            db2, dm2, dp2 = db.xy.normalized(), dm.xy.normalized(), (J - P).xy.normalized()
            w = max(SN_WYE, max(SN_OD[b[1]], SN_OD[m[1]]) + 0.03)
            if abs(db2.dot(dm2)) > 0.05 or dm2.dot(dp2) < 0.999 or db.xy.length < w + 0.05 or dm.xy.length < w + 0.05:
                continue
            j, q, n_ = pts[-1], pts[-2], m[2][down]
            fb, fm = w / db.xy.length, w / dm.xy.length
            B = tuple(j[i] + (q[i] - j[i]) * fb for i in range(3))
            J2 = tuple(j[i] + (n_[i] - j[i]) * fm for i in range(3))
            b[2] = pts[:-1] + [B, J2]
            m[2] = m[2][:k] + [J2] + m[2][k + 1:]
            break
    return [tuple(r) for r in runs]


def _sn_tubes(name, segs, od, m, **props):
    """One mesh, a closed 12-sided tube per straight segment (24 vertices: the reader takes its two end rings)."""
    _drop(bpy.data.meshes, name)
    bm = bmesh.new()
    for a, b in segs:
        A, B = Vector(a), Vector(b)
        d = B - A
        assert d.length > od + 0.002, f"[sn-short] {name}: a segment {d.length:.3f} long, not longer than its {od} bore"
        res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=od / 2, radius2=od / 2, depth=d.length)
        bmesh.ops.transform(bm, matrix=Matrix.Translation((A + B) / 2) @ Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4(),
                            verts=res["verts"])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m)
    for k, v in props.items():
        me[k] = v
    return me


def _sn_cylinder(bm, c, d, z0, z1, n=32):
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=n, radius1=d / 2, radius2=d / 2, depth=z1 - z0)
    bmesh.ops.translate(bm, vec=Vector((c[0], c[1], (z0 + z1) / 2)), verts=res["verts"])


def _sn_mesh(name, build, m, **props):
    _drop(bpy.data.meshes, name)
    bm = bmesh.new()
    build(bm)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m)
    for k, v in props.items():
        me[k] = v
    return me


def _sn_mh_boxes(n):
    """Base slab, four walls, cover slab of one manhole: boxes."""
    (x, y), M = SN_MH[n], SN_MH
    fl, i, o, B = _sn_mh_floor(n) - M["sump"], M["inner"] / 2, M["inner"] / 2 + M["wall"], M["base"] / 2
    top = -M["cover_t"]
    return ([(x - B, y - B, fl - M["base_t"], x + B, y + B, fl)],
            [(x - o, y - o, fl, x - i, y + o, top), (x + i, y - o, fl, x + o, y + o, top), (x - i, y - o, fl, x + i, y - i, top),
             (x - i, y + i, fl, x + i, y + o, top)],
            [(x - o, y - o, top, x + o, y + o, 0.0)])


def _sn_fittings(runs):
    """Nodes where runs meet or turn: {(system, size, kind): [points]}. Kinds: elbow, elbow45, tee, wye, cross, reducer,
    end. A node whose legs differ in size is keyed by both, e.g. "3/4x1/2"."""
    deg = {}
    for sys, size, pts in runs:
        for a, b in zip(pts, pts[1:]):
            for p in (a, b):
                k = (sys, tuple(round(v, 4) for v in p))
                deg.setdefault(k, []).append((size, (Vector(b) - Vector(a)).normalized()))
    out = {}
    for (sys, p), legs in deg.items():
        sizes = sorted({s for s, _ in legs}, key=lambda s: -SN_OD[s])
        size = "x".join(sizes)
        kind = {1: "end", 2: "elbow", 3: "tee", 4: "cross"}[len(legs)]
        if kind == "elbow" and abs(legs[0][1].dot(legs[1][1])) > 0.999:
            assert len(sizes) > 1, f"[sn-straight] {sys} {size}: a straight node of one size at {p}"
            kind = "reducer"
        dots = [abs(u.dot(v)) for i, (_s1, u) in enumerate(legs) for _s2, v in legs[i + 1:]]
        if kind == "elbow" and 0.6 < dots[0] < 0.8:
            kind = "elbow45"
        elif kind == "tee" and any(0.6 < x < 0.8 for x in dots):
            kind = "wye"
        out.setdefault((sys, size, kind), []).append(p)
    return out


SN_VALVE_TH = dict(gv="ประตูน้ำ (gate valve) ทองเหลือง", gvnc="ประตูน้ำบายพาส (gate valve) ทองเหลือง ปิดไว้ปกติ", cv="เช็ควาล์ว",
                   meter="มาตรวัดน้ำ (การประปา)", ptrap="P-trap", aav="วาล์วเติมอากาศ (AAV)", fco="ที่เปิดล้างท่อ FCO 4 นิ้ว",
                   fj="ข้อต่ออ่อน 4 นิ้ว (ผ่านแนวคานคอดิน)")
SN_FIT_TH = dict(elbow="ข้อโค้ง 90°", elbow45="ข้อโค้ง 45°", tee="ข้อต่อสามทาง", wye="ข้อต่อสามทาง Y (45°)", cross="ข้อต่อสี่ทาง",
                 reducer="ข้อต่อลด")
SN_DEV_SIZE = dict(gv=0.06, gvnc=0.06, cv=0.06, meter=0.12, ptrap=0.08, aav=0.07, fco=0.13, fj=0.13)


def _sn_devices(runs):
    """[(name, kind, x, y, z)]: the meter set, the tank's and pump's valves, the bypass's check valve and closed gate, a
    P-trap and an AAV over it on each basin / sink riser, the FCO at the soil corner, a flexible joint where the soil line
    leaves the house line."""
    A, W, P = SN_MAIN, SN_WTANK, SN_PUMP
    x, sz, wy = A["x"], A["set_z"], W["c"][1]
    nz = P["pad"][1] + P["nozzle"]
    by = A["bypass_y"]
    way = 1 if wy > by else -1                  # the bypass's leg from its main toward the pump's discharge (valves near its end)
    rows = [("GV1", "gv", x, -3.33, sz), ("M", "meter", x, -3.13, sz), ("CV1", "cv", x, -2.98, sz), ("GV2", "gv", x, -2.85, sz),   # ([sn-valve])
            ("GV3", "gv", (x + W["c"][0] + W["d"] / 2) / 2, wy, W["inlet"]),                 # on the tank's inlet leg, off the tee
            ("GV4", "gv", (P["c"][0] + P["size"][0] / 2 + SN_SUCTION + W["c"][0] - W["d"] / 2) / 2, wy, W["outlet"]),
            ("CV2", "cv", P["c"][0] - P["size"][0] / 2 - 0.10, wy, nz), ("GV5", "gv", P["c"][0] - P["size"][0] / 2 - 0.25, wy, nz),
            ("CV3", "cv", A["bypass_x"], wy - 0.30 * way, nz), ("GV6", "gvnc", A["bypass_x"], wy - 0.15 * way, nz)]
    for name, (dx, dy), floor, lift in (("B1", SN_DRAIN["lav"], SN_FLOOR["wet"], 0.0), ("KIT", SN_DRAIN["sink"], SN_FLOOR["dry"], 0.0)):
        t = floor + SN_DRAIN["trap"] + lift
        rows += [(f"PT_{name}", "ptrap", dx, dy, t), (f"AAV_{name}", "aav", dx, dy, t + 0.10)]
    wx, wy_ = SN_DRAIN["wc"]
    soil = next(p for s, _z, p in runs if s == "S" and p[0][:2] == (wx, wy_))
    rows += [("FCO", "fco", SN_TANK["c"][0], wy_, 0.02), ("FJ_B1", "fj", -0.25, wy_, _sn_z_on(soil[1:], -0.25, wy_))]
    return rows


def _sn_floor(code):
    """The floor a stub's height is taken from: the shower's (its valve) on the wet zone's, 3 cm lower (27 Nov)."""
    return SN_FLOOR["shower"] if code == "SH" else SN_FLOOR["wet"]


def _sn_terminals():
    """The fixture each cold-water end feeds, [(code, x, y, z)] at the end's centre (references/stage-sanitary.md)."""
    out = []
    for code, (x, wall, h) in SN_STUBS.items():
        f = SN_BATH[wall]
        out.append((code, x, f["tile"] - (1 if wall == "N" else -1) * SN_BATH["proud"], _sn_floor(code) + h))
    out.append(("SINK", *SN_SINK_FEED))
    out.append(("HB", SN_HB["riser_x"] + SN_HB["out"], SN_HB["y"], SN_HB["z"]))   # the garden tap (fed off the house trunk after the pump)
    return [(c, round(x, 4), round(y, 4), round(z, 4)) for c, x, y, z in out]


def _sn_bbox(name):
    o = bpy.data.objects[name]
    vs = [o.matrix_world @ v.co for v in o.data.vertices]
    return [min(v[i] for v in vs) for i in range(3)], [max(v[i] for v in vs) for i in range(3)]


def _sn_model_levels():
    """The faces and levels this stage copies from earlier stages, against the model (1 mm): the bath's tile and plaster
    faces, the finished floors, the header between the bath ceiling's frame and the eave soffit."""
    (_, y0, _), (_, y1, z1) = _sn_bbox("FT_bath_Tiles")
    assert abs(y0 - SN_BATH["S"]["tile"]) < 1e-3 and abs(y1 - SN_BATH["N"]["tile"]) < 1e-3, f"[sn-model] bath tile faces {y0:.4f}, {y1:.4f}"
    assert abs(z1 - SN_FLOOR["wet"]) < 1e-3 and abs(_sn_bbox("FT_floor_Tiles")[1][2] - SN_FLOOR["dry"]) < 1e-3, "[sn-model] floor levels"
    (_, b0, _), (_, b1, _) = _sn_bbox("CL_Bath_Boards")
    assert abs(b0 - SN_BATH["S"]["face"]) < 1e-3 and abs(b1 - SN_BATH["N"]["face"]) < 1e-3, f"[sn-model] bath plaster faces {b0:.4f}, {b1:.4f}"
    frame, soffit = _sn_bbox("CL_Bath_Runners")[1][2], _sn_bbox("CL_Soffit_Boards")[0][2]
    r = SN_OD["3/4"] / 2
    assert frame + r + 0.005 <= SN_HEAD <= soffit - r - 0.005, f"[sn-model] the header {SN_HEAD} not between {frame:.3f} and {soffit:.3f}"


def _sn_nozzles(runs):
    """Each structure's pipe ends with their role, from the runs' direction (drains upstream → downstream, water from its
    source): a run's first point leaves a structure ("out"), its last point enters one ("in"). {structure: [(x, y, z, role, od)]}."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    from mathutils.bvhtree import BVHTree
    trees = {n: BVHTree.FromObject(bpy.data.objects[n], dg) for n in SN_STRUCTS}
    out = {n: [] for n in SN_STRUCTS}
    for _sys, size, pts in runs:
        for p, role in ((pts[0], "out"), (pts[-1], "in")):
            hits = [n for n, t in trees.items() if (h := t.find_nearest(Vector(p)))[3] is not None and h[3] <= 0.002]
            if hits:
                out[hits[0]].append([round(v, 4) for v in p] + [role, SN_OD[size]])
    return out


SN_STRUCTS = ("SN_Septic", "SN_GreaseTrap", "SN_MH1", "SN_MH2", "SN_WaterTank", "SN_Pump")


def build_sanitary():
    """ST16: pipes per system and size, fittings, valves and drain parts, tanks, pump, grease trap, manholes. → {run: m}."""
    _sn_model_levels()
    c = _clear(C_SAN)
    mats = dict(CW=mat("M_PipeCW", (0.20, 0.35, 0.75), 0.4), S=mat("M_PipeS", (0.55, 0.55, 0.58), 0.5),
                W=mat("M_PipeW", (0.62, 0.62, 0.64), 0.5), V=mat("M_PipeW", (0.62, 0.62, 0.64), 0.5),
                AC=mat("M_PipeAC", (0.70, 0.70, 0.66), 0.7))
    runs = _sn_runs()
    metres = {}
    for sys in ("CW", "S", "W", "V", "AC"):
        for size in [s for s in SN_OD if any(r[0] == sys and r[1] == s for r in runs)]:
            segs = [(a, b) for s, z, pts in runs if s == sys and z == size for a, b in zip(pts, pts[1:])]
            key = f"{sys}_{size.replace('/', '')}"
            metres[f"{sys} {size}"] = round(sum((Vector(b) - Vector(a)).length for a, b in segs), 2)
            extra = dict(terminals=json.dumps(_sn_terminals())) if key == "CW_12" else {}
            me = _sn_tubes(f"SN_{key}", segs, SN_OD[size], mats[sys], element="pipe", type=key, th=f"{SN_TH[sys]} ขนาด {size} นิ้ว",
                           system=sys, size=size, od_m=SN_OD[size], **extra)
            c.objects.link(bpy.data.objects.new(f"SN_{key}", me))
    grey = mat("M_Fitting", (0.85, 0.85, 0.82), 0.5)
    for (sys, size, kind), pts in sorted(_sn_fittings(runs).items()):
        if kind == "end":
            continue
        s = SN_OD[size.split("x")[0]] * 1.3
        key = f"{sys}_{size.replace('/', '')}_{kind}"
        th = f"{SN_FIT_TH[kind]}{' ลด' if 'x' in size and kind != 'reducer' else ''} {size.replace('x', ' × ')} นิ้ว"
        _put(c, f"SN_Fit_{key}", [(x - s / 2, y - s / 2, z - s / 2, x + s / 2, y + s / 2, z + s / 2) for x, y, z in pts], grey,
             element="fitting", type=key, th=th, count=len(pts))
    brass = mat("M_Valve", (0.75, 0.60, 0.25), 0.3)
    devs = _sn_devices(runs)
    for kind, s in SN_DEV_SIZE.items():
        rows = [v for v in devs if v[1] == kind]
        if rows:
            _put(c, f"SN_Dev_{kind}", [(x - s / 2, y - s / 2, z - s / 2, x + s / 2, y + s / 2, z + s / 2) for _, _, x, y, z in rows], brass,
                 element="device", type=kind, th=SN_VALVE_TH[kind], count=len(rows), names=[r[0] for r in rows])
    _sn_structures(c)
    for n, rows in _sn_nozzles(runs).items():   # the structures' nozzles: where a pipe may meet one, and which way it flows
        bpy.data.objects[n].data["nozzles"] = json.dumps(rows)
    return metres


def _sn_structures(c):
    """The septic tank (body + lid riser), the water tank on its round pad, the pump on its pad, the grease trap, the
    manholes (base, walls, cover)."""
    conc, pp = mat("M_Concrete", (0.62, 0.62, 0.60), 0.8), mat("M_TankPP", (0.20, 0.45, 0.30), 0.6)
    blue = mat("M_TankWater", (0.25, 0.40, 0.70), 0.5)
    T, W, P, G = SN_TANK, SN_WTANK, SN_PUMP, SN_GT
    link = lambda name, me: c.objects.link(bpy.data.objects.new(name, me))   # noqa: E731
    link("SN_Septic", _sn_mesh("SN_Septic", lambda bm: (_sn_cylinder(bm, T["c"], T["d"], T["top"] - T["h"], T["top"]),
                                                       _sn_cylinder(bm, T["c"], T["lid_d"], T["top"], 0.02)), pp,
                               element="tank", type="septic", th=T["th"], count=1))
    link("SN_WaterTank", _sn_mesh("SN_WaterTank", lambda bm: _sn_cylinder(bm, W["c"], W["d"], W["pad"][1], W["pad"][1] + W["h"]), blue,
                                  element="tank", type="water", th=W["th"], count=1))
    link("SN_PadTank", _sn_mesh("SN_PadTank", lambda bm: _sn_cylinder(bm, W["c"], W["pad"][0], 0.0, W["pad"][1]), conc,
                                element="concrete", type="pad", th="ฐานคอนกรีตกลมรองถังน้ำ Ø1.10 หนา 0.10 ม. (สมมติ)", count=1))
    (x, y), (w, t) = P["c"], P["pad"]
    _put(c, "SN_PadPump", [(x - w / 2, y - w / 2, 0.0, x + w / 2, y + w / 2, t)], conc, element="concrete", type="pad",
         th="แท่นคอนกรีตรองปั๊ม 0.45 × 0.45 สูง 0.30 ม. (สมมติ)", count=1)
    (a, b, h) = P["size"]
    _put(c, "SN_Pump", [(x - a / 2, y - b / 2, t, x + a / 2, y + b / 2, t + h)], mat("M_Pump", (0.15, 0.30, 0.60), 0.4),
         element="pump", type="pump", th=P["th"], count=1)
    (x, y), (a, b, h) = G["c"], G["size"]
    _put(c, "SN_GreaseTrap", [(x - a / 2, y - b / 2, G["top"] - h, x + a / 2, y + b / 2, G["top"])], pp,
         element="tank", type="grease", th=G["th"], count=1)
    for n in ("MH1", "MH2"):
        base, walls, cover = _sn_mh_boxes(n)
        _put(c, f"SN_{n}", base + walls + cover, conc, element="manhole", type="mh", th=SN_MH["th"], count=1, mh=n)
