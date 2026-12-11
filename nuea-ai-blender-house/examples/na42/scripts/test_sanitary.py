import bpy
import json
import os
# run on na42_house_build.blend: each case breaks one thing in ST16 / ST17, rebuilds, and must print "caught"
exec(open(os.path.join(os.path.dirname(bpy.data.filepath), "scripts", "na42_load.py")).read())
G = globals()


def expect(name, after=None, fixtures=False, **patch):
    saved = {k: G[k] for k in patch}
    G.update(patch)
    try:
        build_sanitary()
        build_fixtures()
        if after:
            after()
        (selfcheck_fixtures if fixtures else selfcheck_sanitary)()
        print("MISSED", name)
    except AssertionError as e:
        print("caught", name, "|", str(e)[:110])
    finally:
        G.update(saved)


build_sanitary(); print("ok", selfcheck_sanitary()[:90])
build_fixtures(); print("ok", selfcheck_fixtures())
expect("waste lines laid flat (1:400)", SN_SLOPE={**SN_SLOPE, "2": 1 / 400})
expect("waste lines falling the wrong way", SN_SLOPE={**SN_SLOPE, "2": -1 / 100})
expect("the shower's drop through the heater's flush box (x 0.30)", SN_STUBS={**SN_STUBS, "SH": (0.30, "S", 1.30)})
expect("the bath supply through column D1", SN_HEAD_Y=4.40)   # (the header's line into the bath, 28 Nov)
expect("the septic tank's vent cut short (top +0.50)", SN_TANK={**SN_TANK, "vent": (0.30, 0.50)})   # [sn-end] VTR height
expect("the grease trap on the water trunk", SN_GT={**SN_GT, "c": (-0.45, 6.20)})   # (the trunk's leg down the west side)
expect("the pump's gate valve on the bypass's tee", SN_MAIN={**SN_MAIN, "bypass_x": 6.69})   # [sn-valve] (the user 28 Nov)
expect("the septic tank under the house", SN_TANK={**SN_TANK, "c": (0.40, 3.20)},   # (its MH1 and MH2 kept on its axis)
       SN_MH={**SN_MH, "MH1": (0.40, 1.20), "MH2": (0.40, -2.60)})
expect("the sink off its riser", fixtures=True, FX_KIT={**FX_KIT, "sink": (3.25, 4.00, 0.45, 0.20)})
expect("the grate off the floor drain", fixtures=True, after=lambda: bpy.data.objects["FX_Grate"].location.__setitem__(0, 0.30))
expect("MH2's inlet below its outlet (a drop of -5 cm)", SN_MH={**SN_MH, "drop": -0.05})
expect("a terminal with no stub of its own", after=lambda: bpy.data.objects["SN_CW_12"].data.__setitem__(
    "terminals", json.dumps(json.loads(bpy.data.objects["SN_CW_12"].data["terminals"]) + [["HB", 9.0, 9.0, 0.6]])))
_runs = _sn_runs


def _kit_on_mh1_outer_wall():
    """The grease trap's line stopping on MH1's outer wall (its last point 10 cm short of the inner face)."""
    out = []
    for sys, size, pts in _runs():
        kx = SN_MH["MH1"][0] - 0.15                   # (the trap's line ends 15 cm west of the effluent, 28 Nov)
        iy = SN_MH["MH1"][1] + SN_MH["inner"] / 2            # its north wall's inside face
        if pts and abs(pts[-1][0] - kx) < 1e-6 and abs(pts[-1][1] - iy) < 1e-6:
            pts = pts[:-1] + [(pts[-1][0], iy + SN_MH["wall"], pts[-1][2])]
        out.append((sys, size, pts))
    return out


expect("the kitchen line stopping on MH1's outer wall", _sn_runs=_kit_on_mh1_outer_wall)


def _basin_on_main_middle():
    """The basin's branch ending 5 cm further down the waste main: on its middle, not at a vertex of it."""
    out, lx, ly = [], *SN_DRAIN["lav"]
    for sys, size, pts in _runs():
        if sys == "W" and abs(pts[0][0] - lx) < 1e-6 and abs(pts[0][1] - ly) < 1e-6:
            x, y, z = pts[-1]
            pts = pts[:-1] + [(x - 0.05, y, z - 0.05 * SN_SLOPE["2"])]
        out.append((sys, size, pts))
    return out


expect("a basin branch ending on the waste main's middle", _sn_runs=_basin_on_main_middle)
expect("a kitchen-counter leg over the sink's water stub", fixtures=True, FX_KIT={**FX_KIT, "legs": ((3.115, 3.215), (4.00, 4.10), (4.75, 4.85))})
# (28 Nov: with the form's layout, a tank moved east toward footing D1 meets the bath's grey main at x -0.75 first)
expect("the septic tank moved onto the bath's grey main (with its manholes)", SN_TANK={**SN_TANK, "c": (-0.75, 3.20), "vent": (-0.30, 4.25)},
       SN_MH={**SN_MH, "MH1": (-0.75, 1.20), "MH2": (-0.75, -2.60)})
expect("the bath header across both lamps", SN_HEAD_Y=3.75)
build_sanitary(); build_fixtures()
print("TESTS DONE")
