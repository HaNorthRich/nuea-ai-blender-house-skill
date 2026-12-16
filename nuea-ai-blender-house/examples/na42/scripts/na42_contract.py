"""NA42 contract stage, the last of build_all.py: the finished house gets the names and spec words of the shared names
contract (references/model-names.md, checked by scripts/model_names.py), so nuea-ai-draftcad can draw it.

The builders keep their own names while they build and check (their self-checks and tests read them); this stage
renames once, at the end, by the tables below. It runs on a fresh build only (a second run finds the old names gone and
stops). What it does, in order:
  1. electrical: the device meshes become EL_Lights / EL_Switches / EL_Sockets / EL_LoadCentre / EL_Heaters in the
     format nuea-ai-draftcad's elec_export reads (one mesh per device type; its "names" in mesh order, "gangs",
     "type"); the flush boxes behind the plates go to EL_FlushBoxes (the plate must be the device: the reader finds the
     wall right behind it); the conduit and flexible conduit curves become one tube mesh per run in ST12b (CD_<n>,
     CD_Flex_<n>), the pull boxes one mesh CD_Boxes. The air conditioner's units (EL_ac, EL_ac_out) stay; its point is EL_AC;
  2. doors and windows: UN_<code>_<part> by the "opening" each piece carries; the house's hinge mesh is split per door;
     each door gets a floor stop (UN_<code>_Stop, assumed: the contract needs one to know the swing side);
  3. tiles: the tile meshes take over their quantity rows (FT_<area>_Qty) as TL_FL<n> / TL_P2; the step tiles TL_Steps;
     the adhesive beds TL_BedFL<n> get their spec, and P2's bed is a spec row TL_BedP2 (no mesh of its own);
  4. every other name by CT_RENAME, every spec by CT_SPEC; the vented smartboard material is renamed M_Smartboard and
     the bathroom ceiling gets a moisture-resistant copy of the gypsum, M_GypsumMR (the reader types ceilings by these);
  5. collections: NA42's nest under the contract's stage collections (readers walk all_objects); ST12b and the empty
     ST15 and ST18 are made (no mouldings, no extras); ST16/ST17 come from na42_sanitary.py / na42_fixtures.py.

    exec(<na42_load>) … build_units(); build_contract(); print(selfcheck_contract())
"""
import importlib.util
import math
import os
import re

import bmesh
import bpy
from mathutils import Vector

CT_PROJ = "NA42"
# contract stage collection: NA42's collections that nest under it (made when missing)
CT_NEST = {"ST04 Floors": ("ST04 Ground Slab",), "ST07 Roof": ("ST07 Roof Frame", "ST07 Roof CPAC"),
           "ST08 Ceilings": ("ST08 Ceiling",), "ST11 Tiles Steps": ("ST11 Steps", "ST11 Tiles"), "ST12b Conduit": (),
           "ST15 Exterior Trim": (), "ST16 Sanitary": (), "ST17 Fixtures": (), "ST18 Extras": ()}
# NA42 room words -> the contract's room codes (the keys a drawing set's draw.json uses)
CT_ROOM = {"Bed1": "BED1", "Bed2": "BED2", "Bath": "B1", "Living": "LIV", "Kitchen": "KIT", "Porch": "PORCH",
           "Soffit": "EAVE", "House": "HOUSE"}
CT_CEIL_PART = {"Boards": "Board", "Runners": "Frame", "Hangers": "Rods"}   # the other CL_<room>_<part> keep their word
# (pattern on the whole name, replacement), applied in order to every object name (a function gets the match)
CT_RENAME = (
    (r"^(GB\d+|WL|AS)_([A-Z]\d)-([A-Z]\d)", r"\1_\2\3"),        # line names: "-" is no name character (GB1_A1A2)
    (r"^(WL_\w+)_Ties$", r"\1_Conc"), (r"^(WL_\w+)_PlasterA$", r"\1_PlLow"), (r"^(WL_\w+)_PlasterB$", r"\1_PlHigh"),
    (r"^(WL_\w+)_Reveals$", r"\1_Rev"), (r"^(AS_\w+)_2C$", r"\1_Tube"),
    (r"^GS(\d+)_([A-Za-z]+)(_\w+)?$", lambda m: f"GF{m[1]}_{CT_ROOM[m[2]]}{m[3] or ''}"),   # slab on fill
    (r"^S1_([A-Z][a-z]+)(_\w+)?$", lambda m: f"S1_{CT_ROOM[m[1]]}{m[2] or ''}"),          # cast slab (bath, porch)
    (r"^RF_Bed_Hip$", "RF_Bed"), (r"^RF_Cut_Hip$", "RF_Cut"), (r"^RF_Cut_CPAC_Tiles$", "RF_Tiles"),
    (r"^RF_Ridge$", "RF_RM"), (r"^RF_Post(\d+)$", r"RF_P\1"), (r"^RF_Hip(\d+)$", r"RF_H\1"), (r"^RF_Rafter_", "RF_R_"),
    (r"^RF_Batten_([\w.]+)$", lambda m: "RF_BT_" + m[1].replace(".", "")),   # RF_Batten_1_0.34 -> RF_BT_1_034
    (r"^WD_", "RF_Weld_"),   # weld curves: the roof frame's "every other piece" (readers draw meshes only)
    (r"^RF_FasciaAngles$", "FA_Angles"), (r"^FA_BIRD_", "FS_Bird_"), (r"^FA_(B\d|Screws)", r"FS_\1"),   # FS = fascia
    (r"^RC_Ridge_([AB])_", r"RC_RM_\1_"), (r"^RC_Ridge_TwoWay$", "RC_RM_Two"),
    (r"^CL_([A-Z][a-z]+\d?)_(\w+)$", lambda m: f"CL_{CT_ROOM[m[1]]}_{CT_CEIL_PART.get(m[2], m[2])}"),
    (r"^PF_Ceilings$", "PC_Ceil"), (r"^FT_porch_Steps$", "TL_Steps"),
    (r"^FT_(floor|bath|porch)_Bed$", lambda m: "TL_BedFL" + {"floor": "1", "bath": "2", "porch": "3"}[m[1]]),   # the tiles' beds
)
# (element, type) as NA42 builds it -> as the contract's Specs table reads it; a pair not here is left as built
CT_SPEC = {
    ("masonry", "WL1"): ("masonry", "WL"), ("steel", "AS1"): ("steel", "AS"),
    ("steel", "RF1"): ("steel", "RG"), ("steel", "RF2"): ("steel", "PS"), ("steel", "RF3"): ("steel", "HP"),
    ("steel", "RF4"): ("steel", "RT"), ("batten", "RB1"): ("batten", "RB"), ("tile", "RT1"): ("roof_tile", "RT1"),
    ("concrete", "GS1"): ("concrete", "GF1"), ("concrete", "GS1C"): ("concrete", "GF1C"),
    ("fill", "GS1"): ("fill", "GF1"), ("mesh", "GS1"): ("mesh", "GF1"),
    ("ceiling", "CB1"): ("board", "gyp"), ("ceiling", "CB2"): ("board", "mr"), ("ceiling", "CB3"): ("board", "smart"),
    ("ceiling", "CB4"): ("board", "smart"), ("steel", "CF1"): ("cline", "CF1"), ("piece", "CF3"): ("rod", "CF3"),
    ("paint", "PR3"): ("paint", "PR2"), ("paint", "PR5"): ("paint", "PR3"),       # primer: ceilings in, out
    ("paint", "PF2"): ("paint", "PC1"), ("paint", "PF1"): ("paint", "PC2"), ("paint", "PF3"): ("paint", "PC4"),
    ("paint", "PF4"): ("paint", "PC6"),   # the outdoor ceilings (and fascia): their own paint
    ("floor_tile", "FT_floor"): ("tile", "FL1"), ("floor_tile", "FT_bath"): ("tile", "FL2"),
    ("floor_tile", "FT_porch"): ("tile", "FL3"), ("floor_tile", "FT_wall"): ("tile", "P2"),
    ("trim", "FS1"): ("skirt", "skirt"),
}
# the Specs table's words where a drawing selects by them, per NA42 collection: (collection, element) -> types allowed
# (read independently of CT_SPEC, so a pair the table above misses still stops the check)
CT_READS = {("ST06 Walls", "steel"): {"AS"}, ("ST06 Walls", "masonry"): {"WL"},
            ("ST07 Roof Frame", "steel"): {"RG", "HP", "VL", "RT", "PS", "ST"}, ("ST07 Roof CPAC", "batten"): {"RB"},
            ("ST07 Roof CPAC", "tile"): set(), ("ST08 Ceiling", "board"): {"gyp", "mr", "smart"},
            ("ST08 Ceiling", "ceiling"): set(), ("ST11 Tiles", "tile"): {"FL1", "FL2", "FL3", "P2"},
            ("ST11 Tiles", "bed"): {"FL1", "FL2", "FL3", "P2"},
            ("ST11 Tiles", "floor_tile"): set()}
CT_TILES = {"floor": "TL_FL1", "bath": "TL_FL2", "porch": "TL_FL3", "wall": "TL_P2"}   # FT_<area>_Tiles -> name
CT_PARTS = {"Frame": "Frame", "Glass": "Glass", "Leaf": "Leaf", "Sashes": "Sash", "Screens": "Screens",
            "Handle": "Lever"}   # door / window piece words -> the contract's
CT_STOP = dict(half=(0.015, 0.015, 0.0175), reach=0.90, th="กันชนประตูติดพื้น สแตนเลส (สมมติ: ยังไม่ได้เลือกรุ่น)")
CT_GROUP = 0.05     # m: islands closer than this (centre to centre) are one device: the reader's rule
CT_CONDUIT_SIZE = {"EC1/2": "1/2", "EC3/4": "3/4", "EC1": "1"}
CT_WAITING = set()   # contract stages model_names.py may still miss while a stage is being built (none now)
# names the builders gave that this stage must have replaced (a rename rule that misses leaves one: the check stops)
CT_GONE = re.compile(r"-|^(GS\d|WD_|DR_|FA_(B|Screws)|RC_Ridge|CL_[A-Z][a-z]|PF_Ceilings$|FT_porch_Steps$|[DW]\d_[A-Z][a-z]|EL_(Conduit_|box\d|Flex$|"
                     r"(dl|sw|so|cu|hood|tv|wp)$)|RF_(Batten|Rafter|Ridge|Post|Hip|FasciaAngles|Cut_|Bed_))|^FT_\w+_(Qty|Tiles|Bed)$|"
                     r"^WL_\w+_(Ties|PlasterA|PlasterB|Reveals)$|^AS_\w+_2C$")


def _ct_islands(o):
    """[(vertex indices, world lo, world hi)] of a mesh object's loose parts, in vertex order."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.verts.ensure_lookup_table()
    mw, seen, out = o.matrix_world, set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack, idx = [v], []
        seen.add(v.index)
        while stack:
            w = stack.pop()
            idx.append(w.index)
            for e in w.link_edges:
                u = e.other_vert(w)
                if u.index not in seen:
                    seen.add(u.index)
                    stack.append(u)
        pts = [mw @ bm.verts[i].co for i in idx]
        out.append((idx, Vector([min(p[k] for p in pts) for k in range(3)]),
                    Vector([max(p[k] for p in pts) for k in range(3)])))
    bm.free()
    return out


def _ct_groups(o):
    """Devices as the reader groups them: islands whose centres are within CT_GROUP, in first-island order."""
    devs = []
    for idx, lo, hi in _ct_islands(o):
        c = (lo + hi) / 2
        for d in devs:
            if (d["c"] - c).length < CT_GROUP:
                d["lo"], d["hi"] = Vector(map(min, d["lo"], lo)), Vector(map(max, d["hi"], hi))
                d["c"] = (d["lo"] + d["hi"]) / 2
                break
        else:
            devs.append(dict(lo=lo.copy(), hi=hi.copy(), c=c))
    return devs


def _ct_take(o, idx, into=None):
    """Vertices idx of o's mesh (and their faces), in world space, appended to bmesh `into` (a new one when None)."""
    keep, bm = set(idx), bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in keep], context="VERTS")
    bm.transform(o.matrix_world)
    if into is None:
        return bm
    me = bpy.data.meshes.new("_ct_tmp")
    bm.to_mesh(me)
    bm.free()
    into.from_mesh(me)
    bpy.data.meshes.remove(me)
    return into


def _ct_drop(o, idx):
    """Delete vertices idx from o's own mesh."""
    gone, bm = set(idx), bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index in gone], context="VERTS")
    bm.to_mesh(o.data)
    bm.free()


def _ct_obj(coll, name, bm, material, **props):
    """A new mesh object from a world-space bmesh, its props on the mesh (as the builders keep them)."""
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(material)
    for k, v in props.items():
        me[k] = v
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    assert o.name == name, f"{name} already taken"
    return o


def _ct_name(o, new):
    o.name = new
    assert o.name == new, f"{new} already taken"


def _ct_tube(pts, r, n=12):
    """A tube of n-sided rings along the points (world): ring 0 is the first n vertices (the reader takes the OD there)."""
    p = [pts[0]] + [q for a, q in zip(pts, pts[1:]) if (q - a).length > 1e-6]
    assert len(p) >= 2, "a run of one point"
    bm, rings, u = bmesh.new(), [], None
    for i, q in enumerate(p):
        d_in = (q - p[i - 1]).normalized() if i else None
        d_out = (p[i + 1] - q).normalized() if i < len(p) - 1 else None
        t = ((d_in or d_out) + (d_out or d_in)).normalized()   # a bend's ring lies in the plane halving it
        if u is None:   # ring 0's frame; every later ring carries it along (no twist where the run turns vertical)
            u = t.cross(Vector((0, 0, 1)))
            u = u if u.length > 1e-3 else t.cross(Vector((1, 0, 0)))
        u = (u - t * u.dot(t)).normalized()
        v = t.cross(u)
        bend = (d_out - d_in) - t * (d_out - d_in).dot(t) if d_in and d_out else Vector()
        bend, stretch = (bend.normalized(), 1 / t.dot(d_in) - 1) if bend.length > 1e-6 else (bend, 0.0)
        ring = []
        for k in range(n):
            w = r * (math.cos(2 * math.pi * k / n) * u + math.sin(2 * math.pi * k / n) * v)
            ring.append(bm.verts.new(q + w + bend * w.dot(bend) * stretch))   # mitred: full bore through the bend
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    return bm


def _ct_list(data, key):
    v = data[key]
    return list(v.to_list() if hasattr(v, "to_list") else v)


def _ct_electrical(st12, st12b):
    """NA42's devices, flush boxes, conduit and flex as nuea-ai-draftcad's elec_export reads them (module docstring)."""
    pts = _points()   # na42_elec: the device points as built (read before anything is renamed)
    O = bpy.data.objects
    white = O["EL_sw"].data.materials[0]
    flush = bmesh.new()   # the flush boxes in the walls, taken out of the device meshes

    def device(old, new, typ, kind, names=None):
        o = O[old]
        if kind in ("sw", "so", "hood", "tv"):   # plate (8 mm) on the wall face + its flush box in the wall: the plate is the device
            box = [k for idx, lo, hi in _ct_islands(o) if min((hi - lo)[:2]) > 0.01 for k in idx]
            _ct_take(o, box, flush)
            _ct_drop(o, box)
        ids = [p for p, v in pts.items() if v["kind"] == kind]
        order = []
        for d in _ct_groups(o):   # each device found at its point (plan distance)
            near = min(ids, key=lambda p: (pts[p]["p"].xy - d["c"].xy).length)
            assert (pts[near]["p"].xy - d["c"].xy).length < 0.12 and near not in order, f"{old}: device at {d['c']}"
            order.append(near)
        assert len(order) == len(ids), f"{old}: {len(order)} devices for {len(ids)} points"
        _ct_name(o, new)
        o.data.name = new
        o.data["type"] = typ
        o.data["names"] = names or order
        o.data["gangs"] = [pts[p]["gangs"] if kind == "sw" else 1 for p in order]   # a double socket is one point
        o.data["ids"] = order   # the build's point ids, same order
        return order

    n_dl = sum(1 for v in pts.values() if v["kind"] == "dl")
    dl = device("EL_dl", "EL_Lights", "DL", "dl", names=[f"DL{k + 1:02d}" for k in range(n_dl)])
    lamp_no = {p: k for k, p in enumerate(dl)}      # flex "light" = the lamp's place in EL_Lights' names
    device("EL_sw", "EL_Switches", "SW", "sw")
    device("EL_so", "EL_Sockets", "SO", "so")
    device("EL_hood", "EL_Hood", "HOOD", "hood")   # the user 28 Nov (E-29): the hood point over the hob
    device("EL_tv", "EL_TV", "TV", "tv")           # and the living room's TV outlet
    device("EL_wp", "EL_Pump", "PUMP", "wp")      # and the pump point: its weatherproof socket outside on a TOP box (no flush
                                                   # box), filed as the contract's pump point as N-02's (North 16 Dec)
    device("EL_cu", "EL_LoadCentre", "LP", "cu", names=["LP1"])
    # water heater: the appliance stays EL_heater; its point gets the blank plate the take-off already counts
    h = O["EL_heater"]
    box = [i for i in _ct_islands(h) if (i[2] - i[1]).z < 0.2]
    assert len(box) == 1, "EL_heater: expected the heater and one flush box"
    _ct_take(h, box[0][0], flush)
    _ct_drop(h, box[0][0])
    bm, wh, Z = bmesh.new(), [], Vector((0, 0, 1))
    for pid, v in pts.items():
        if v["kind"] == "heater":
            n = v["n"]
            _cuboid(bm, v["p"] + n * EL["plate"][2] / 2, [n.cross(Z), Z, n], [x / 2 for x in EL["plate"]])
            wh.append(pid)
    _ct_obj(st12, "EL_Heaters", bm, white, element="point", type="WH", count=len(wh), names=wh, gangs=[1] * len(wh),
            ids=wh, th="จุดต่อเครื่องทำน้ำอุ่น: บล็อกฝัง 2×4 + หน้ากากปิด (ปริมาณอยู่ที่ EL_Box2x4 / EL_PlateBlank)")
    # air conditioner (the user 28 Nov, E-29: its point on the power plan): the units stay EL_ac / EL_ac_out; the point
    # gets the blank plate EL_PlateBlank already counts, as the heater's
    a = O["EL_ac"]
    box = [i for i in _ct_islands(a) if (i[2] - i[1]).z < 0.2]
    assert len(box) == sum(1 for v in pts.values() if v["kind"] == "ac"), "EL_ac: expected the units and one flush box each"
    for b in box:
        _ct_take(a, b[0], flush)
    _ct_drop(a, [k for b in box for k in b[0]])
    bm, ac = bmesh.new(), []
    for pid, v in pts.items():
        if v["kind"] == "ac":
            n = v["n"]
            _cuboid(bm, v["p"] + n * EL["plate"][2] / 2, [n.cross(Z), Z, n], [x / 2 for x in EL["plate"]])
            ac.append(pid)
    _ct_obj(st12, "EL_AC", bm, white, element="point", type="AC", count=len(ac), names=ac, gangs=[1] * len(ac), ids=ac,
            th="จุดแอร์: บล็อกฝัง 2×4 + หน้ากากปิด (ปริมาณอยู่ที่ EL_Box2x4 / EL_PlateBlank)")
    _ct_obj(st12, "EL_FlushBoxes", flush, white)   # no take-off row: EL_Box2x4 counts them

    # pull boxes: the box bodies are CD_Boxes (one name each), the knock-outs a mesh of their own
    body, ko = bmesh.new(), bmesh.new()
    for old in ("EL_box24", "EL_box44"):
        isl = _ct_islands(O[old])
        _ct_take(O[old], [k for idx, lo, hi in isl if min(hi - lo) >= 0.005 for k in idx], body)
        _ct_take(O[old], [k for idx, lo, hi in isl if min(hi - lo) < 0.005 for k in idx], ko)
    yel = O["EL_box24"].data.materials[0]
    th = " · ".join(str(O[k].data["th"]) for k in ("EL_box24", "EL_box44"))
    n24, n44 = (int(O[k].data["count"]) for k in ("EL_box24", "EL_box44"))
    for k in ("EL_box24", "EL_box44"):
        bpy.data.objects.remove(O[k])
    names = [f"B{k + 1}" for k in range(n24 + n44)]
    boxes = _ct_obj(st12b, "CD_Boxes", body, yel, element="piece", type="EL9", th=th, count=n24 + n44, count24=n24,
                    count44=n44, names=names)
    _ct_obj(st12b, "CD_Boxes_KO", ko, yel)
    centres = [d["c"] for d in _ct_groups(boxes)]
    assert len(centres) == len(names), f"CD_Boxes: {len(centres)} boxes in the mesh, {len(names)} counted"

    # conduit: one tube mesh per run, its circuits and ends ("LP:<along>" where it meets the load centre)
    lp = O["EL_LoadCentre"]
    vs = [lp.matrix_world @ v.co for v in lp.data.vertices]
    lo, hi = (Vector([f(p[k] for p in vs) for k in range(3)]) for f in (min, max))
    along = 0 if hi.x - lo.x > hi.y - lo.y else 1
    gap = lambda q: max(max(lo[k] - q[k], q[k] - hi[k], 0.0) for k in range(3))   # noqa: E731  (0 inside the box)
    k = 0
    for old in sorted(o.name for o in st12.objects if o.name.startswith("EL_Conduit_")):
        c = O[old]
        d = c.data
        lens, circ, to = (_ct_list(d, x) for x in ("lens", "circ", "to"))
        assert len(lens) == len(circ) == len(to) == len(d.splines), f"{old}: per-run lists out of step"
        for i, s in enumerate(d.splines):
            run = [c.matrix_world @ Vector(q.co[:3]) for q in s.points]
            k += 1
            g = min(map(gap, (run[0], run[-1])))
            assert not 0.03 < g < 0.10, f"{old} run {i}: ends {g:.3f} m off the load centre (a home run stops at it)"
            end = next((f"LP:{round(q[along], 3)}" for q in (run[0], run[-1]) if gap(q) <= 0.03), "")
            _ct_obj(st12b, f"CD_{k:02d}", _ct_tube(run, d.bevel_depth), c.active_material or yel, element="conduit",
                    type=CT_CONDUIT_SIZE[str(d["type"])], th=str(d["th"]), a=end, b=str(to[i]), circuits=str(circ[i]),
                    length=float(lens[i]))
        bpy.data.objects.remove(c)
    # flexible conduit: a pull box to a downlight; the lamp it feeds and the switch gang that lights it (CTL)
    f = O["EL_Flex"]
    d = f.data
    lens, to = _ct_list(d, "lens"), _ct_list(d, "to")
    assert sorted(to) == sorted(dl), "EL_Flex: one run to every downlight"
    for i, s in enumerate(d.splines):
        run = [f.matrix_world @ Vector(q.co[:3]) for q in s.points]
        far = max((run[0], run[-1]), key=lambda q: (q - pts[to[i]]["p"]).length)
        b = min(range(len(centres)), key=lambda j: (centres[j] - far).length)
        assert (centres[b] - far).length < 0.15, f"flex to {to[i]}: no pull box at its end {far}"
        sw, g = CTL[to[i]]
        _ct_obj(st12b, f"CD_Flex_{i + 1:02d}", _ct_tube(run, d.bevel_depth), f.active_material or yel,
                element="flex", type=str(d["type"]), th=str(d["th"]), box=names[b], light=lamp_no[to[i]],
                length=float(lens[i]), switch=f"{sw}:{g}", to=str(to[i]))
    bpy.data.objects.remove(f)
    ribs = O["EL_Flex_Ribs"]
    st12.objects.unlink(ribs)
    st12b.objects.link(ribs)


def _ct_key(opening):
    """NA42's opening ("W1_Bed2_Front") -> the contract's code ("W1_BED2_FRONT"): its room in the contract's words."""
    return "_".join(CT_ROOM.get(w, w.upper()) for w in opening.split("_"))


def _ct_openings(c):
    """UN_<code>_<part> names; the house's hinges (DR_Hinges) split per door; a floor stop for every door."""
    O = bpy.data.objects
    doors = {}
    for o in list(c.objects):
        op = o.data.get("opening") if o.data else None
        if not op:
            continue
        part = o.name[len(op) + 1:]
        assert o.name.startswith(op + "_") and part in CT_PARTS, f"{o.name}: no part word in CT_PARTS"
        key = _ct_key(op)
        _ct_name(o, f"UN_{key}_{CT_PARTS[part]}")
        if part == "Leaf":
            doors[key] = o
    dh = O["DR_Hinges"]
    by_door = {k: [] for k in doors}
    for idx, lo, hi in _ct_islands(dh):   # each hinge to the door frame it sits in
        p = (lo + hi) / 2
        hit = [k for k in doors if all(b[0][j] - 0.02 <= p[j] <= b[1][j] + 0.02 for j in range(3)
                                       for b in [_ct_box(O[f"UN_{k}_Frame"])])]
        assert len(hit) == 1, f"hinge at {p}: in {len(hit)} door frames"
        by_door[hit[0]].append((idx, p))
    steel = dh.data.materials[0]
    assert sum(map(len, by_door.values())) == dh.data["hinges"], "a hinge outside every door"
    for k, leaf in doors.items():
        hinges = by_door[k]
        assert hinges, f"{k}: a door with no hinges"
        _ct_obj(c, f"UN_{k}_Hinges", _ct_take(dh, [i for idx, _p in hinges for i in idx]), steel, element="piece",
                type=str(dh.data["type"]), th=str(dh.data["th"]), hinges=len(hinges),
                count=dh.data["count"] * len(hinges) / dh.data["hinges"])   # packs: the house's sum is bought
        # the stop: on the floor where the open leaf's free edge comes to rest, on the swing side
        lo, hi = _ct_box(leaf)
        a = 0 if hi.x - lo.x > hi.y - lo.y else 1    # the wall's direction
        fr_lo, fr_hi = _ct_box(O[f"UN_{k}_Frame"])
        hu = sum(p[a] for _i, p in hinges) / len(hinges)
        to_latch = 1 if (lo[a] + hi[a]) / 2 > hu else -1
        mid = (fr_lo[1 - a] + fr_hi[1 - a]) / 2
        swing = 1 if (lo[1 - a] + hi[1 - a]) / 2 > mid else -1   # the leaf sits on the side it swings to
        ctr = Vector((0, 0, 0))
        ctr[a] = hu + to_latch * (CT_STOP["half"][0] + (hi - lo)[1 - a] + 0.01)
        ctr[1 - a] = mid + swing * CT_STOP["reach"] * (hi[a] - lo[a])
        ctr.z = fr_lo.z + CT_STOP["half"][2]
        bm = bmesh.new()
        _cuboid(bm, ctr, [Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))], CT_STOP["half"])
        _ct_obj(c, f"UN_{k}_Stop", bm, steel, element="piece", type="DS1", th=CT_STOP["th"], count=1)
    bpy.data.objects.remove(dh)


def _ct_box(o):
    vs = [o.matrix_world @ v.co for v in o.data.vertices]
    return tuple(Vector([f(p[k] for p in vs) for k in range(3)]) for f in (min, max))


def build_contract():
    """Rename the built house to the contract (module docstring). → {what: count}."""
    P = lambda s: f"{CT_PROJ} {s}"   # noqa: E731
    C = bpy.data.collections
    for new, olds in CT_NEST.items():   # the contract's stage collections
        if P(new) not in C:
            bpy.context.scene.collection.children.link(bpy.data.collections.new(P(new)))
        for old in olds:
            for parent in [bpy.context.scene.collection] + list(C):
                if C[P(old)].name in parent.children and parent != C[P(new)]:
                    parent.children.unlink(C[P(old)])
            if C[P(old)].name not in C[P(new)].children:
                C[P(new)].children.link(C[P(old)])
    _ct_electrical(C[P("ST12 Electrical")], C[P("ST12b Conduit")])
    _ct_openings(C[P("ST14 Doors Windows")])
    O = bpy.data.objects
    for area, new in CT_TILES.items():   # the tile mesh carries its own quantity row
        q, t = O[f"FT_{area}_Qty"], O[f"FT_{area}_Tiles"]
        for key in q.data.keys():
            t.data[key] = q.data[key]
        bpy.data.objects.remove(q)
        _ct_name(t, new)
    renamed = 0
    for o in list(O):
        name = o.name
        for rx, rep in CT_RENAME:
            name = re.sub(rx, rep, name, count=1)
        if name != o.name:
            _ct_name(o, name)
            renamed += 1
    specs = 0
    for d in {o.data for o in O if o.data is not None and hasattr(o.data, "get")}:   # each data block once
        key = (d.get("element"), d.get("type"))
        if key in CT_SPEC:
            d["element"], d["type"] = CT_SPEC[key]
            specs += 1
    # the tiles' adhesive bed (na42_tiles ADH: one adhesive for floors and walls): a spec on each floor bed; the wall tiles
    # have no bed mesh of their own (their bags ride on TL_P2), so P2's bed is a spec row like NA42's take-off rows
    for t in ("FL1", "FL2", "FL3"):
        d = O[f"TL_Bed{t}"].data
        d["element"], d["type"], d["th"] = "bed", t, ADH["th"]
    _ct_obj(bpy.data.collections[f"{CT_PROJ} ST11 Tiles"], "TL_BedP2", bmesh.new(), O["TL_BedFL1"].data.materials[0],
            element="bed", type="P2", th=ADH["th"], adh_bags=float(O["TL_P2"].data["adh_bags"]))
    for o in O:   # each ceiling board names its room (the drawings list the rooms a board type covers)
        if o.name.startswith("CL_") and o.name.endswith("_Board"):
            o.data["room"] = o.name[3:-6]
    sb = bpy.data.materials["M_Smartboard_Vent"]
    assert "M_Smartboard" not in bpy.data.materials
    sb.name = "M_Smartboard"
    mr = bpy.data.materials["M_Gypsum"].copy()
    mr.name = "M_GypsumMR"
    O["CL_B1_Board"].data.materials[0] = mr
    return dict(renamed=renamed, specs=specs, objects=len(O))


def _ct_model_names():
    """scripts/model_names.py (it reads references/model-names.md beside it)."""
    path = os.path.join(SKILL_SCRIPTS, "model_names.py")
    spec = importlib.util.spec_from_file_location("model_names", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def selfcheck_contract():
    """The contract read back: model_names.py on the model (only CT_WAITING rows may be missing), and the readers'
    formats: every device type's mesh holds one device per name, the boxes one per name, every flex names a box, a lamp
    and a switch gang, the load centre has its home runs, every door its hinges and stop, every ceiling a known board."""
    mn = _ct_model_names()
    stages, pieces = mn.contract(mn.page())
    members = {c.name: [o.name for o in c.all_objects] for c in bpy.data.collections}
    prefix, problems, absent = mn.check(stages, pieces, members, [m.name for m in bpy.data.materials])
    waiting = [p for p in problems if p.split()[0] in CT_WAITING or p.split()[1] in CT_WAITING]
    bad = [p for p in problems if p not in waiting]
    assert prefix == CT_PROJ and not bad, f"contract: {len(bad)} missing: {bad}"
    assert all(any(p.split()[0] == s for p in waiting) for s in CT_WAITING), "CT_WAITING names a finished stage"
    O = bpy.data.objects
    old = sorted(o.name for o in O if CT_GONE.search(o.name))
    assert not old, f"builder names left: {old[:8]}"
    left = sorted({o.name for o in O if o.data is not None and hasattr(o.data, "get")
                   and (o.data.get("element"), o.data.get("type")) in set(CT_SPEC) - set(CT_SPEC.values())})
    assert not left, f"spec words not rewritten: {left[:8]}"
    off = [f"{o.name} {o.data.get('element')}/{o.data.get('type')}" for (cn, el), ok in CT_READS.items()
           for o in bpy.data.collections[f"{CT_PROJ} {cn}"].all_objects
           if o.data is not None and hasattr(o.data, "get") and o.data.get("element") == el and o.data.get("type") not in ok]
    assert not off, f"spec words the drawings do not read: {off[:6]}"
    for n in ("EL_Lights", "EL_Switches", "EL_Sockets", "EL_LoadCentre", "EL_Heaters", "EL_Hood", "EL_TV", "EL_AC", "EL_Pump"):
        d = O[n].data
        names, gangs = _ct_list(d, "names"), _ct_list(d, "gangs")
        assert len(_ct_groups(O[n])) == len(names) == len(gangs), f"{n}: devices, names and gangs differ"
    plates = dict(zip(_ct_list(O["EL_Switches"].data, "names"), _ct_list(O["EL_Switches"].data, "gangs")))
    boxes, lamps = _ct_list(O["CD_Boxes"].data, "names"), len(_ct_list(O["EL_Lights"].data, "names"))
    assert len(_ct_groups(O["CD_Boxes"])) == len(boxes), "CD_Boxes: boxes and names differ"
    c = bpy.data.collections[f"{CT_PROJ} ST12b Conduit"]
    flex = [o for o in c.all_objects if o.type == "MESH" and o.data.get("element") == "flex"]
    for o in flex:
        sw, g = str(o.data["switch"]).split(":")
        assert o.data["box"] in boxes and 0 <= o.data["light"] < lamps and 1 <= int(g) <= plates.get(sw, 0), o.name
    assert sorted(o.data["light"] for o in flex) == list(range(lamps)), "every lamp on one flex"
    runs = [o for o in c.all_objects if o.type == "MESH" and o.data.get("element") == "conduit"]
    home = {c for o in runs if str(o.data["a"]).startswith("LP:") for c in str(o.data["circuits"]).split("+")}
    assert {c["id"] for c in CIRCUITS} <= home, f"circuits with no home run at the load centre: {sorted({c['id'] for c in CIRCUITS} - home)}"
    leaves = [o.name[3:-5] for o in O if o.name.startswith("UN_") and o.name.endswith("_Leaf")]
    assert leaves and all(f"UN_{k}_Hinges" in O and f"UN_{k}_Stop" in O for k in leaves), "a door without hinges/stop"
    hinges = sum(O[f"UN_{k}_Hinges"].data["hinges"] for k in leaves)
    for o in O:
        if o.name.startswith("CL_") and o.name.endswith("_Board"):
            assert o.data.materials[0].name in ("M_Gypsum", "M_GypsumMR", "M_Smartboard"), f"{o.name}: board material"
    left = sorted({p.split()[1] for p in waiting})
    return (f"contract ok: {len(stages)} stages, {len(pieces) - len(absent) - len(waiting)} names · "
            f"{len(flex)} flex · {len(runs)} conduit runs · {len(boxes)} boxes · {len(leaves)} doors, {hinges} hinges · "
            f"waiting {len(waiting)}: {', '.join(left)}")
