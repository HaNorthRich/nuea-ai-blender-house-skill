import bpy
import os
# run on na42_house_build.blend (the model as built, before the contract stage): every case reopens it, breaks one thing,
# runs the contract stage and its check, and must print "caught"
BUILD = bpy.data.filepath
exec(open(os.path.join(os.path.dirname(BUILD), "scripts", "na42_load.py")).read())
G = globals()


def expect(name, before=None, after=None, **patch):
    bpy.ops.wm.open_mainfile(filepath=BUILD)
    saved = {k: G[k] for k in patch}
    G.update(patch)
    try:
        if before:
            before()
        build_contract()
        if after:
            after()
        selfcheck_contract()
        print("MISSED", name)
    except AssertionError as e:
        print("caught", name, "|", str(e)[:110])
    finally:
        G.update(saved)


bpy.ops.wm.open_mainfile(filepath=BUILD)
build_contract()
print("ok", selfcheck_contract()[:100])
expect("a rename rule left out (bird boards keep FA_BIRD_)", CT_RENAME=tuple(r for r in CT_RENAME if r[0] != r"^FA_BIRD_"))
expect("a spec pair left out (hips keep RF3)", CT_SPEC={k: v for k, v in CT_SPEC.items() if k != ("steel", "RF3")})
expect("the load centre 6 cm off its home runs",
       before=lambda: bpy.data.objects["EL_cu"].location.__setitem__(0, bpy.data.objects["EL_cu"].location.x - 0.06))
expect("a circuit with no home run (H1's run loses its LP end)",
       after=lambda: [o.data.__setitem__("a", "") for o in bpy.data.objects if o.name.startswith("CD_")
                      and "H1" in str(o.data.get("circuits", "")).split("+")])
expect("a door without its stop", after=lambda: bpy.data.objects.remove(bpy.data.objects["UN_D2_BED1_Stop"]))
expect("a flex naming no box", after=lambda: bpy.data.objects["CD_Flex_01"].data.__setitem__("box", "B99"))
expect("a lamp on no flex", after=lambda: bpy.data.objects["CD_Flex_01"].data.__setitem__("light", 0)
       if bpy.data.objects["CD_Flex_01"].data["light"] else bpy.data.objects["CD_Flex_01"].data.__setitem__("light", 1))
expect("a ceiling board in another material",
       after=lambda: bpy.data.objects["CL_B1_Board"].data.materials.__setitem__(0, bpy.data.materials["M_Concrete"]))
print("TESTS DONE")
