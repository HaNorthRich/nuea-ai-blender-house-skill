import bpy
NA42_UPTO = "na42_struct.py"
import os
exec(open(os.path.join(os.path.dirname(bpy.data.filepath), "scripts", "na42_load.py")).read())
print("GRID", build_grid(), "FOOTINGS", build_footings(), "STUBS", build_stubs(), "GB", build_ground_beams(),
      "SLAB", build_ground_slab())
for cn in (C_GB, C_SLAB):
    print(report(cn))
print(selfcheck())
again = build_ground_slab()   # re-run must replace, not duplicate
assert len(_coll(C_SLAB).objects) == again * 4 + sum(o.name.endswith("_Curb") for o in _coll(C_SLAB).objects), len(_coll(C_SLAB).objects)
assert not [d.name for d in (*bpy.data.meshes, *bpy.data.curves) if d.name.startswith("GS1_") and "." in d.name]
print({o.name: len(o.data.splines) for o in _coll(C_SLAB).objects if o.name.endswith("_Mesh")})
print(selfcheck())


def must_fail(what, obj, attr, delta):
    o = bpy.data.objects[obj]
    v = getattr(o.location, attr)
    setattr(o.location, attr, v + delta)
    bpy.context.view_layer.update()
    try:
        selfcheck()
        raise SystemExit(f"not caught: {what}")
    except AssertionError as e:
        print(f"caught {what}:", str(e)[:90])
    setattr(o.location, attr, v)
    bpy.context.view_layer.update()


must_fail("house slab lifted 1 cm", "GS1_House", "z", 0.01)
must_fail("porch slab slid 5 cm", "S1_Porch", "x", 0.05)
must_fail("bath slab lifted 1 cm off its ledges", "S1_Bath", "z", 0.01)
must_fail("beam slid 2 cm into a joint", "GB1_C1-C2", "x", 0.02)
must_fail("bath ledge dropped 2 cm", "D10_B1S", "z", -0.02)
must_fail("porch ledge slid 1 cm", "D8_PON", "y", 0.01)
o_ = bpy.data.objects["D10_B1S_Bars"]; o_.parent = None   # bars moved alone, off their ledge (the root stays)
must_fail("bath ledge bars 5 cm off", "D10_B1S_Bars", "y", 0.05)
o_.parent = bpy.data.objects["D10_B1S"]
build_ground_slab()
print(selfcheck())
print("NOT SAVED (test only)")
