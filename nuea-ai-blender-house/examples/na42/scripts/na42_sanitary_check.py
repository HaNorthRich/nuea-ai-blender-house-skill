"""NA42 ST16 read-back checks: the pipes as the drawings read them (two end rings per tube), never the build tables.

[sn-ring] every tube reads back as a segment of its size · [sn-sys] a node joins one system · [sn-mid] no pipe end on
another pipe's middle · [sn-end] every free end is a fixture's stub (the 1/2" pipe's `terminals`), the top of a vertical
riser (under its trap or the FCO, or a floor outlet inside the bathroom's floor), a structure's declared nozzle or the
front line · [sn-term] each terminal is one free end of the 1/2" pipe · [sn-flow] at a nozzle the pipe falls into an
"in" and away from an "out"; in each structure every inlet is at or above every outlet; a drain's front end is the lower
end of its pipe · [sn-fall] every drain segment falls by its size's slope or is a riser, and every drain node but a
nozzle drains somewhere lower · [sn-dev] every valve on its pipe's axis, every trap / AAV straight over a riser top ·
[sn-clash] exact overlap of slim tubes (r − 0.5 mm): a tank or pit only by a segment ending on its nozzle; hard pieces
never; walls only where a pipe rises in a chase or crosses the wall (the wall thin along the pipe; a skin, tile,
membrane or paint, is only ever crossed: a pipe in a wall also cuts its brick or plaster); floors only for risers; every
mesh or curve of the house is in one of these groups or SN_IGNORE (an unknown piece stops the check) · [sn-gap] 1.5 cm
between pipes not sharing a node · [sn-house] the tanks, pits and pads clear of the house (hard, walls, floors).
"""
import json
import re

import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

SN_HARD = re.compile(r"^(F\d+_\w+_Conc|P\d+_\w+_Conc|GB\d+_[\w-]+_Conc|J\d+_\w+_Conc|C\d+_\w+_(Conc|Plate)|WL_[\w-]+_Ties|AS_[\w-]+|"
                     r"CL_\w+|EL_[\w.-]+|D\d_\w+|W\d_\w+|DR_\w+|RF_[\w.]+|RC_\w+|RD_\w+|FA_\w+|WD_[\w.]+|ST_\w+_Conc|"
                     r"FX_\w+|D\d+_[A-Z]\w*_Conc)$")   # builder names carry "-" and "."; fixtures are hard too (stub ends into them: see below)
SN_WALL = re.compile(r"^(WL_[\w-]+_(Brick|PlasterA|PlasterB|Reveals)|CP_\w+_Plaster|FT_wall_\w+|FT_Bath_\w+|SM_\w+|P[RFC]\w*_\w+)$")
SN_SKIN = re.compile(r"^(FT_wall_\w+|FT_Bath_\w+|SM_\w+|P[RFC]\w*_\w+)$")   # tile, membrane, beads, paint: crossed, never run in
SN_FLOORS = re.compile(r"^(GS\d+_\w+_(Conc|Curb)|S\d+_\w+_Conc|FT_\w+_(Tiles|Bed|Grout|Steps)|FT_Screed|FT_Skirting|FT_Nosing\w*)$")
# what a buried pipe may pass through (soil, fill, sand, lean concrete, excavations) and bars, by their spec; drawing aids
SN_IGNORE_EL = {"excavation", "fill", "sand", "lean_concrete", "rebar", "ties", "stirrups", "mesh", "ladder", "weld"}
SN_IGNORE = re.compile(r"^(Grid_\w+)$")
SN_FIT_OK = ("FX_Counter", "FX_Grate", "FX_Stop", "FX_Shvalve", "FX_Kstop")   # pieces a stub or riser may end in
SN_GAP = 0.015
SN_MIN_FALL = {"8": 1 / 200, "4": 1 / 200, "2": 1 / 100}
SN_VTR_MIN_Z = 3.10   # a vent stack's open top over the eave soffit (3.069): a short one vents gas at the windows   # the check's own copy (a flattened build table must still be caught)


def _sn_readback():
    """[(object, system, size, od, a, b)] from the pipes' end rings (as tools/sanitary_export.py reads them)."""
    out = []
    for o in bpy.data.collections[C_SAN].objects:
        d = o.data
        if o.type != "MESH" or d.get("element") != "pipe":
            continue
        od = float(d["od_m"])
        for pts, _f in _islands(o):
            c = sum(pts, Vector()) / len(pts)
            axis = (max(pts, key=lambda p: (p - c).length) - c).normalized()
            lo_, hi_ = [p for p in pts if (p - c).dot(axis) < 0], [p for p in pts if (p - c).dot(axis) >= 0]
            assert len(lo_) == len(hi_) == 12, f"[sn-ring] {o.name}: a part of {len(pts)} vertices"
            a, b = sum(lo_, Vector()) / 12, sum(hi_, Vector()) / 12
            assert abs(sum((p - a).length for p in lo_) / 12 - od / 2) < 0.002, f"[sn-ring] {o.name}: a ring off its bore"
            out.append((o.name, str(d["system"]), str(d["size"]), od, a, b))
    return out


def _sn_seg_dist(a, b, c, d):
    """Shortest distance between segments ab and cd."""
    from mathutils.geometry import intersect_line_line
    best = min((p - q).length for p, q in ((a, c), (a, d), (b, c), (b, d)))
    for p in (a, b):
        t = max(0.0, min(1.0, (p - c).dot(d - c) / max((d - c).length_squared, 1e-12)))
        best = min(best, (p - (c + (d - c) * t)).length)
    for p in (c, d):
        t = max(0.0, min(1.0, (p - a).dot(b - a) / max((b - a).length_squared, 1e-12)))
        best = min(best, (p - (a + (b - a) * t)).length)
    ll = intersect_line_line(a, b, c, d)
    if ll:
        p, q = ll
        on = lambda x, s, e: (x - s).dot(e - s) >= 0 and (x - e).dot(s - e) >= 0   # noqa: E731
        if on(p, a, b) and on(q, c, d):
            best = min(best, (p - q).length)
    return best


def _sn_bvh_world(o, dg):
    """An object's evaluated mesh as a world-space BVH (curves too: conduit, rebar) and its world box."""
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    vs = [o.matrix_world @ v.co for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons]
    lo = Vector([min(v[i] for v in vs) for i in range(3)]) if vs else None
    hi = Vector([max(v[i] for v in vs) for i in range(3)]) if vs else None
    ev.to_mesh_clear()
    return (BVHTree.FromPolygons(vs, polys), lo, hi) if polys else (None, lo, hi)


def _sn_tube(a, b, od):
    """A slim closed tube (r − 0.5 mm, 0.5 mm short at each end) on segment ab as a BVH."""
    d = b - a
    bm = bmesh.new()
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=od / 2 - 5e-4, radius2=od / 2 - 5e-4,
                                depth=max(d.length - 1e-3, 1e-3))
    bmesh.ops.transform(bm, matrix=Matrix.Translation((a + b) / 2) @ Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4(),
                        verts=res["verts"])
    t = BVHTree.FromBMesh(bm)
    bm.free()
    return t


def selfcheck_sanitary():
    segs = _sn_readback()
    reps = []

    def key(p):
        """The node a point belongs to: ends within 1 mm are one node (never a rounding boundary between them)."""
        p = Vector(p)
        r = next((r for r in reps if (Vector(r) - p).length < 1e-3), None)
        if r is None:
            r = tuple(round(v, 4) for v in p)
            reps.append(r)
        return r
    nodes = {}
    for i, (_o, _s, _z, _od, a, b) in enumerate(segs):
        for p in (a, b):
            nodes.setdefault(key(p), []).append(i)
    for k, idx in nodes.items():   # [sn-sys]
        assert len({segs[i][1] for i in idx}) == 1, f"[sn-sys] systems {sorted({segs[i][1] for i in idx})} meet at {k}"
    for i, (o, _s, _z, _od, a, b) in enumerate(segs):   # [sn-mid]
        for k in nodes:
            p = Vector(k)
            t = (p - a).dot(b - a) / (b - a).length_squared
            if 0.01 < t < 0.99 and (p - (a + (b - a) * t)).length < 0.001:
                raise AssertionError(f"[sn-mid] a pipe end {k} on the middle of {o}")
    O = bpy.data.objects
    dg = bpy.context.evaluated_depsgraph_get()
    other = lambda k, i: segs[i][4] if key(segs[i][5]) == k else segs[i][5]   # noqa: E731   the far end of seg i from node k
    vertical = lambda i: abs((segs[i][5] - segs[i][4]).z) > (segs[i][5] - segs[i][4]).length * 0.99   # noqa: E731
    # the declared nozzles (ST16 writes them on each structure) and the terminals as the drawings read them
    noz = {}
    for n in SN_STRUCTS:
        for x, y, z, role, od in json.loads(str(O[n].data["nozzles"])):
            noz.setdefault(key((x, y, z)), []).append((n, role, od))
    terms = [(str(c), key((x, y, z))) for c, x, y, z in json.loads(str(O["SN_CW_12"].data["terminals"]))]
    devs, kinds = {}, {}
    for o in bpy.data.collections[C_SAN].objects:
        if o.data.get("element") == "device":
            for n, (x0, y0, z0, x1, y1, z1) in zip(o.data["names"], _obj_boxes(_world_bm(o), o.name)):
                devs[str(n)] = (str(o.data["type"]), Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)))
    (bx0, by0, _), (bx1, by1, _) = _sn_bbox("FT_bath_Tiles")
    for k, idx in nodes.items():   # [sn-end]
        if len(idx) != 1:
            continue
        i, p = idx[0], Vector(k)
        sys = segs[i][1]
        top = vertical(i) and other(k, i).z < p.z   # the upper end of a vertical segment
        if any(t == k for _c, t in terms):
            kinds[k] = "stub"
        elif sys == "V" and top and p.z >= SN_VTR_MIN_Z:
            kinds[k] = "vent"                          # the VTR's open top (SN-33's septic tank vent), over the eave
        elif abs(p.y - SN_MAIN["front"]) < 1e-3:
            kinds[k] = "front"
        elif k in noz:
            kinds[k] = noz[k][0][0]
        elif top and sys != "CW" and (any(t in ("ptrap", "fco") and abs(c.x - p.x) < 1e-3 and abs(c.y - p.y) < 1e-3 and 0 <= c.z - p.z < 0.11
                                          for t, c in devs.values())
                                      or (min(abs(p.z - SN_FLOOR["wet"]), abs(p.z - SN_FLOOR["shower"])) < 1e-3 and bx0 < p.x < bx1 and by0 < p.y < by1)):
            kinds[k] = "riser"
        else:
            raise AssertionError(f"[sn-end] a free {sys} end at {k} is no stub, riser top, declared nozzle or front-line end")
    for c, t in terms:   # [sn-term]
        assert len(nodes.get(t, [])) == 1 and segs[nodes[t][0]][2] == "1/2", f"[sn-term] {c}: no free 1/2\" end at {t}"
    # [sn-valve] (the user 28 Nov, SN-31: "ตำแหน่งของวาล์วน้ำ ... ต้องไม่ทับกัน หรืออยู่ตำแหน่งเดียวกับข้อต่อ 3 ทาง"): in plan,
    # every valve and meter clear of every other one (its symbol on the drawing) and of every tee of the water supply
    valves = [(n, c) for n, (t, c) in devs.items() if t in ("gv", "gvnc", "cv", "meter")]
    tees = [Vector(k) for k, idx in nodes.items() if len(idx) >= 3 and segs[idx[0]][1] == "CW"]
    plan = lambda a, b: (a - b).xy.length   # noqa: E731
    for i, (n, c) in enumerate(valves):
        for m, d in valves[i + 1:]:
            assert plan(c, d) >= SN_VALVE_GAP[0], f"[sn-valve] {n} and {m} {plan(c, d):.3f} apart in plan: their symbols overlap"
        for t in tees:
            assert plan(c, t) >= SN_VALVE_GAP[1], f"[sn-valve] {n} {plan(c, t):.3f} from the tee at {tuple(round(v, 3) for v in t)} in plan"
    for k, rows in noz.items():   # [sn-flow]
        assert len(nodes.get(k, [])) == 1, f"[sn-flow] {rows[0][0]}'s {rows[0][1]} nozzle at {k}: no pipe ends there"
        n, role, _od = rows[0]
        i = nodes[k][0]
        if segs[i][1] == "V":                          # a vent rises from its tank: it carries gas up, never water
            assert other(k, i).z > k[2] + 1e-5, f"[sn-flow] {n}: its vent at {k} does not rise"
        elif segs[i][1] != "CW":
            far = other(k, i)
            assert (far.z > k[2] + 1e-5) == (role == "in"), f"[sn-flow] {n}: the pipe at its {role} nozzle {k} runs the wrong way"
    for k, rows in noz.items():
        n = rows[0][0]
        if n[3:] in ("MH1", "MH2"):
            (cx, cy), h = SN_MH[n[3:]], SN_MH["inner"] / 2 + 1e-3
            assert abs(k[0] - cx) <= h and abs(k[1] - cy) <= h, f"[sn-flow] {n}: a pipe stops at {k}, not in the pit's inner plan"
    for n in SN_STRUCTS:
        rows = [(k, role) for k, rs in noz.items() for s, role, _od in rs if s == n and segs[nodes[k][0]][1] != "V"]
        assert rows, f"[sn-flow] {n}: no nozzle (no pipe meets it)"
        if segs[nodes[rows[0][0]][0]][1] == "CW":
            continue
        ins, outs = [k[2] for k, r in rows if r == "in"], [k[2] for k, r in rows if r == "out"]
        assert not outs or not ins or min(ins) >= max(outs) - 1e-4, f"[sn-flow] {n}: an inlet below its outlet ({min(ins):.3f} < {max(outs):.3f})"
    for k, kind in kinds.items():
        if kind == "front" and segs[nodes[k][0]][1] != "CW":
            assert other(k, nodes[k][0]).z > k[2], f"[sn-flow] the drain at the front line {k} rises to it"
    for o, s, z, _od, a, b in segs:   # [sn-fall]
        if s == "CW":
            continue
        d = b - a
        if abs(d.z) < d.length * 0.99:
            assert abs(d.z) >= SN_MIN_FALL[z] * d.xy.length * 0.98, f"[sn-fall] {o}: {abs(d.z) / d.xy.length:.4f} fall on a {z}\" run at {key(a)}"
    for k, idx in nodes.items():
        if segs[idx[0]][1] == "CW" or k in noz or kinds.get(k) == "front":
            continue
        assert any(other(k, i).z < k[2] - 1e-4 for i in idx), f"[sn-fall] water stands at {k}: no lower pipe from it"
    for name, (typ, c) in devs.items():   # [sn-dev]
        if typ in ("ptrap", "aav"):
            assert any(kind == "riser" and abs(c.x - k[0]) < 1e-3 and abs(c.y - k[1]) < 1e-3 and 0 < c.z - k[2] < 0.2
                       for k, kind in kinds.items()), f"[sn-dev] {name} is over no riser top"
            continue
        on = any(_sn_seg_dist(c, c, a, b) < 1e-3 for _o, _s, _z, _od, a, b in segs)
        assert on, f"[sn-dev] {name} ({typ}) at {tuple(round(v, 3) for v in c)} is on no pipe"
    for i, (o1, _s1, _z1, d1, a1, b1) in enumerate(segs):   # [sn-gap]
        for o2, _s2, _z2, d2, a2, b2 in segs[i + 1:]:
            if {key(a1), key(b1)} & {key(a2), key(b2)}:
                continue
            g = _sn_seg_dist(a1, b1, a2, b2) - (d1 + d2) / 2
            assert g >= SN_GAP - 1e-4, f"[sn-gap] {o1} and {o2} {g * 100:.1f} cm apart near {key(a1)}"
    # [sn-clash]
    structs = {n: _sn_bvh_world(O[n], dg)[0] for n in SN_STRUCTS + ("SN_PadTank", "SN_PadPump")}
    cands, unknown = [], []
    for o in O:
        if (o.type not in ("MESH", "CURVE") or o.name.startswith("SN_") or SN_IGNORE.match(o.name)
                or (o.data is not None and o.data.get("element") in SN_IGNORE_EL)):
            continue
        bvh, lo, hi = _sn_bvh_world(o, dg)
        if bvh is None:
            continue   # no faces (a take-off row, a bare curve): nothing to cut
        group = "hard" if SN_HARD.match(o.name) else "wall" if SN_WALL.match(o.name) else "floor" if SN_FLOORS.match(o.name) else None
        if group is None:
            unknown.append(o.name)
            continue
        cands.append((o.name, group, bvh, lo, hi))
    assert not unknown, f"[sn-clash] pieces in no clash group (add them to SN_HARD / SN_WALL / SN_FLOORS / SN_IGNORE): {sorted(unknown)[:12]}"
    # [sn-house] structures clear of the house (hard pieces, walls, floors)
    house = [(n, lo, hi) for n, g, _b, lo, hi in cands if not n.startswith("FX_") and not SN_SKIN.match(n)]
    for o in bpy.data.collections[C_SAN].objects:
        if o.data.get("element") not in ("tank", "pump", "manhole", "concrete"):
            continue
        vs = [o.matrix_world @ v.co for v in o.data.vertices]
        lo = Vector([min(v[i] for v in vs) for i in range(3)])
        hi = Vector([max(v[i] for v in vs) for i in range(3)])
        for n, l2, h2 in house:
            assert any(lo[i] >= h2[i] or hi[i] <= l2[i] for i in range(3)), f"[sn-house] {o.name} cuts {n}"
    for i, (o, s, z, od, a, b) in enumerate(segs):
        d = b - a
        riser = vertical(i)
        tube = _sn_tube(a, b, od)
        tlo = Vector([min(a[j], b[j]) - od for j in range(3)])
        thi = Vector([max(a[j], b[j]) + od for j in range(3)])
        ends = {key(a), key(b)}
        for n, bvh in structs.items():   # a tank or pit: only by a segment ending on a nozzle of its own, no deeper than 12 cm
            if not bvh or not tube.overlap(bvh):
                continue
            at = [Vector(e) for e in ends if any(r[0] == n for r in noz.get(e, []))]
            # the part of the segment more than 12 cm from its nozzle must not touch the structure (an exact trimmed tube)
            deep = [(q, (Vector(key(b)) if (Vector(key(a)) - q).length < 1e-3 else Vector(key(a)))) for q in at]
            if not at or any((far - q).length > 0.12 + 0.002 and _sn_tube(far, q + (far - q).normalized() * 0.12, od).overlap(bvh)
                             for q, far in deep):
                raise AssertionError(f"[sn-clash] {o} ({s} {z}\") runs into {n} near {key(a)} → {key(b)}")
        for n, group, bvh, lo, hi in cands:
            if any(lo[j] > thi[j] or hi[j] < tlo[j] for j in range(3)) or not tube.overlap(bvh):
                continue
            if group == "floor" and riser:
                continue
            if n in SN_FIT_OK and any(kinds.get(e) in ("stub", "riser") and all(lo[j] - 1e-3 <= e[j] <= hi[j] + 1e-3 for j in range(3))
                                       for e in ends):
                continue   # a stub ending in its stop valve / cabinet, a riser top in the vanity or under the grate
            if group == "wall":
                along = [(hi - lo)[j] for j in range(2) if abs(d[j]) > 0.5 * d.length]
                if riser or SN_SKIN.match(n) or (along and min(along) <= 0.25):
                    continue
            raise AssertionError(f"[sn-clash] {o} ({s} {z}\") cuts {n} near {key(a)} → {key(b)}")
    counts = {}
    for v in kinds.values():
        counts[v] = counts.get(v, 0) + 1
    # [sn-lamp] no pipe over a downlight in the void above its ceiling (28 Nov, E-28: the bath supply had run over lamp 1 at
    # the flex's height): plan distance ≥ the lamp body's radius (its cut-out: the trim is under the board) + the pipe's + 1 cm
    for pid, q in _points().items():
        if q["kind"] != "dl":
            continue
        c, z = q["p"].xy, q["p"].z
        for o, _s, _z, od, a, b in segs:
            if max(a.z, b.z) < z or min(a.z, b.z) > z + 0.30:
                continue   # not in the void just over the ceiling
            ab = (b - a).xy
            t = 0.0 if ab.length_squared < 1e-12 else max(0.0, min(1.0, (c - a.xy).dot(ab) / ab.length_squared))
            d = (c - (a.xy + ab * t)).length
            assert d >= EL["dl"]["cut"] / 2 + od / 2 + 0.01, f"[sn-lamp] {o} passes {d * 100:.1f} cm from {pid} over its ceiling"
    return (f"sanitary ok: {len(segs)} pipe segments, {len(nodes)} nodes · free ends {dict(sorted(counts.items()))} · "
            f"{len(devs)} devices · {len(noz)} nozzles · checked against {len(cands)} house pieces")
