"""The lumen check of a house's downlights (pure Python: the electrical stage calls it, nothing here needs bpy).

The lamps are placed by room pattern first (the user, 28 Nov 2026: a bedroom 4 corners, a long living-kitchen hall in
pairs like the porch); this only checks them, room by room, and reports any room below its target before the model is
built further. The record goes into the .blend (text block RECORD) so the drawing skill draws the table from the model.

    E = N x lm x UF x MF / A          K = L x W / (Hm x (L + W))          Hm = ceiling height - working plane

Sources: lux targets TIEA / CIBSE / Thammasat 2021, the UF table (white ceiling, LED downlight) and MF from the
lighting research of 22 Nov 2026 (nuea.ai EP10 research/2026-11-22-lighting-lux-downlight.md); the lamp's lumen from
its datasheet (the house's lamp spec carries the URL).
"""
import json

RECORD = "NUEA_LIGHTING"   # the .blend text block nuea-ai-draftcad reads (tools/lighting_export.py)
UF_TABLE = ((0.6, 0.40), (0.75, 0.42), (1.0, 0.50), (1.5, 0.59))
RULE = "lamps by room pattern; lumen check E = N x lm x UF x MF / A"


def uf(k):
    """Utilisation factor by room index K, linear between the table's points, held at its ends."""
    if k <= UF_TABLE[0][0]:
        return UF_TABLE[0][1]
    for (a, ua), (b, ub) in zip(UF_TABLE, UF_TABLE[1:]):
        if k <= b:
            return ua + (ub - ua) * (k - a) / (b - a)
    return UF_TABLE[-1][1]


def zone_row(zone, lamps, lamp):
    """One zone's row. zone: dict(key, th, rect (x0, y0, x1, y1), h ceiling above its floor, plane, lux, mf,
    pattern); lamps: [(x, y)] of the model's lamps inside it; lamp: dict(lm, ...)."""
    x0, y0, x1, y1 = zone["rect"]
    L, W = x1 - x0, y1 - y0
    if L <= 0 or W <= 0 or zone["plane"] >= zone["h"]:
        raise ValueError(f"lighting zone {zone['key']}: rect {zone['rect']} / plane {zone['plane']} under a {zone['h']} m ceiling")
    A, hm = L * W, zone["h"] - zone["plane"]
    k = A / (hm * (L + W))
    u = uf(k)
    n = len(lamps)
    e = n * lamp["lm"] * u * zone["mf"] / A
    return dict(room=zone["key"], th=zone["th"], target=zone["lux"], area=round(A, 2), hm=round(hm, 2), k=round(k, 2),
                uf=round(u, 2), mf=zone["mf"], n_calc=round(zone["lux"] * A / (lamp["lm"] * u * zone["mf"]), 2), n=n,
                grid=zone["pattern"], lux=round(e), ratio=round(e / zone["lux"], 2), ok=e >= zone["lux"],
                rect=[round(v, 3) for v in zone["rect"]], lamps=[[round(x, 3), round(y, 3)] for x, y in lamps])


def check(zones, lamps, lamp, extras=()):
    """The record: every model lamp in exactly one zone or listed as an extra (lamp id, name, why), each zone's row.
    lamps: {name: (x, y)}. Raises when a lamp is in no zone / two zones or a zone has none."""
    inside = lambda z, p: z["rect"][0] < p[0] < z["rect"][2] and z["rect"][1] < p[1] < z["rect"][3]   # noqa: E731
    ext = {e["lamp"] for e in extras}
    where = {}
    for name, p in lamps.items():
        if name in ext:
            continue
        zs = [z["key"] for z in zones if inside(z, p)]
        if len(zs) != 1:
            raise ValueError(f"lamp {name} at {p} is in zones {zs}: each lamp in one zone (or a listed extra)")
        where.setdefault(zs[0], []).append(p)
    rows = []
    for z in zones:
        if z["key"] not in where:
            raise ValueError(f"lighting zone {z['key']} ({z['th']}) has no lamp")
        rows.append(zone_row(z, sorted(where[z["key"]], key=lambda q: (q[1], q[0])), lamp))
    ex = [dict(name=e["name"], at=[round(v, 3) for v in lamps[e["lamp"]]], why=e["why"]) for e in extras]
    n = sum(r["n"] for r in rows) + len(ex)
    return dict(lamp=dict(lamp), rule=RULE, rooms=rows, extras=ex, total=n, watts=n * lamp["w"],
                below=[r["room"] for r in rows if not r["ok"]])


def report(rec):
    """The table as text lines (the electrical stage's check prints it)."""
    out = [f"{r['room']:8s} {r['target']:4d} lx  A {r['area']:5.2f}  UF {r['uf']:.2f}  MF {r['mf']:.2f}  "
           f"{r['n']} ({r['grid']})  {r['lux']} lx  {r['ratio']:.0%}{'' if r['ok'] else '  BELOW TARGET'}" for r in rec["rooms"]]
    out += [f"extra    {e['name']} at {e['at']}" for e in rec["extras"]]
    return out + [f"total {rec['total']} lamps {rec['watts']} W ({rec['lamp']['name']} {rec['lamp']['lm']} lm)"]


def dumps(rec):
    return json.dumps(rec, ensure_ascii=False, indent=1)


if __name__ == "__main__":   # self-check: a 3 x 3 m room, 4 lamps of 1,000 lm, MF 0.8, Hm 2.05
    z = dict(key="T", th="test", rect=(0, 0, 3, 3), h=2.8, plane=0.75, lux=100, mf=0.8, pattern="2x2")
    r = check([z], {f"L{i}": p for i, p in enumerate(((0.75, 0.75), (2.25, 0.75), (0.75, 2.25), (2.25, 2.25)))},
              dict(name="t", lm=1000, w=10))
    k = 9 / (2.05 * 6)
    assert abs(r["rooms"][0]["k"] - round(k, 2)) < 1e-9 and r["rooms"][0]["lux"] == round(4 * 1000 * uf(k) * 0.8 / 9), r
    assert r["total"] == 4 and r["below"] == []
    r2 = check([z], {"a": (1, 1), "eave": (5, 5)}, dict(name="t", lm=1000, w=10), [dict(lamp="eave", name="eave light", why="outside")])
    assert r2["total"] == 2 and r2["extras"][0]["at"] == [5, 5], r2
    try:
        check([z], {"far": (5, 5)}, dict(name="t", lm=1000, w=10))
        raise SystemExit("a lamp outside every zone was not caught")
    except ValueError:
        pass
    print("lighting_check ok")
