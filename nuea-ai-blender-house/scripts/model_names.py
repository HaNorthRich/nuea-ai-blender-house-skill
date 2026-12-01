"""Check a construction model's collection and piece names against model-names.md (the contract between
nuea-ai-blender-house, which builds the model, and nuea-ai-draftcad, which draws it). Read only: never saves.

    Blender -b -Y <model>.blend -t 1 --factory-startup --python-exit-code 1 --python scripts/model_names.py
    Blender -b -Y <model>.blend -t 1 --factory-startup --python-exit-code 1 --python scripts/model_names.py -- --built
    python3 model_names.py --selftest

`--built` is the check for a model still being built: only the stage collections that exist are checked (their piece
names, and the floor once ST04 exists), so a stage's wrong name stops at that stage's close, not when the drawings start.

Every nuea.ai skill that ships this file also ships references/model-names.md, which this script reads: the page's
tables are the contract. Exit 1 (and a list) when a stage collection or a needed name is missing; an `if ...` name
of a feature the house does not have is only reported.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PAGES = (os.path.join(HERE, "..", "references", "model-names.md"), os.path.join(HERE, "model-names.md"))
NEEDS = ("always", "if carport", "if wing", "if valley", "if hip", "if ledge", "if ring", "if short posts", "if planks", "if cast slab",
         "if ground slab", "if wp sockets", "if outlets", "if hood", "if pump", "if tv", "if ac")   # the page's "Need" paragraph
FLOORS = ("if planks", "if ground slab")   # a house has one floor system (or both): neither stops
NAME = re.compile(r"`((?:[A-Za-z0-9_]|<\w+>)+)`")


def contract(text):
    """(stages, pieces) from the page's two tables: stages = ["ST00 Grid", ...]; pieces = [(code, name, need, regex)]
    with code "ST07" or "material". Every row of those tables must parse: a row skipped is a name never checked."""
    stages, pieces, section = [], [], None
    for line in text.splitlines():
        if line.startswith("## "):
            section = line[3:].strip()
            continue
        if section not in ("Stage collections", "Pieces") or not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells[0] in ("collection", "stage") or re.fullmatch(r"\|[-:| ]+\|", line.strip()):
            continue   # the header and the rule under it
        bad = ValueError(f"model-names.md, {section}: cannot read the row {line!r}")
        if section == "Stage collections":
            m = re.fullmatch(r"`<PROJ> (ST\d\db? \S.*)`", cells[0])
            if len(cells) != 2 or not m:
                raise bad
            stages.append(m.group(1))
            continue
        codes = {s.split()[0] for s in stages}
        m = NAME.fullmatch(cells[1]) if len(cells) == 5 else None
        if not m or cells[2] not in NEEDS or cells[0] not in codes | {"material"}:
            raise bad
        name = m.group(1)
        rx = re.compile("".join(r"\w+" if p.startswith("<") else re.escape(p) for p in re.split(r"(<\w+>)", name) if p))
        pieces.append((cells[0], name, cells[2], rx))
    if len(set(stages)) != len(stages) or len({s.split()[0] for s in stages}) != len(stages) or not stages or not pieces:
        raise ValueError("model-names.md: no tables, or a stage listed twice")
    return stages, pieces


def literal(name):
    return len(re.sub(r"<\w+>", "", name))


def check(stages, pieces, members, materials, built=False):
    """(prefix, problems, absent). members = {collection: [object names in it]}. A piece is looked for in its stage's
    collection and counts only for the most specific row it matches (AS_CW_Tube never stands in for AS_<line>_Tube).
    A feature (if carport ...) is the house's once any of its rows is found: then all of its rows are needed.
    built: a model part-way through its stages. Only the stages whose collection exists are checked; materials and
    the stages not built yet wait for the full check."""
    roots = [c[: -len(" ST00 Grid")] for c in members if c.endswith(" ST00 Grid")]
    if len(roots) != 1:
        return None, [f"need one '<PROJ> ST00 Grid' collection per .blend, found {len(roots)}: {sorted(roots)}"], []
    prefix, problems, absent = roots[0], [], []
    words = {s.split()[0]: s for s in stages}
    here = {c for c, s in words.items() if f"{prefix} {s}" in members}
    if built:
        for c in sorted(members):   # a stage built under another word is a wrong name, not a stage still to build
            m = re.fullmatch(re.escape(prefix) + r" (ST\d\db?)(?: .*)?", c)
            if m and m.group(1) in words and m.group(1) not in here:
                problems.append(f"collection '{c}': the contract's name is '{prefix} {words[m.group(1)]}'")
        pieces = [p for p in pieces if p[0] in here]
    else:
        problems += [f"collection '{prefix} {s}' missing" for s in stages if f"{prefix} {s}" not in members]

    def found(code, name, rx):
        pool = materials if code == "material" else members.get(f"{prefix} {words[code]}", [])
        rivals = [r for c, n, _, r in pieces if c == code and literal(n) > literal(name)]
        return any(rx.fullmatch(o) and not any(r.fullmatch(o) for r in rivals) for o in pool)

    hit = [found(code, name, rx) for code, name, _, rx in pieces]
    has = {need for (_, _, need, _), h in zip(pieces, hit) if h and need != "always"}
    for (code, name, need, _), h in zip(pieces, hit):
        if not h:
            (problems if need == "always" or need in has else absent).append(f"{code} {name} ({need})")
    # a name shaped like a row but for a hyphen or a space in a placeholder (GB1_A1-C1_Conc) is that row misnamed:
    # without this an `if ...` row so named reads as a feature the house does not have. Both modes judge alike.
    odd = {}   # (code, row) -> names; a name counts once, under the most specific row it nearly fits (as found() does)
    for code in sorted({c for c, _, _, _ in pieces} - {"material"}):
        rows = [(n, r, re.compile("".join(r"[\w\- ]+" if p.startswith("<") else re.escape(p)
                                          for p in re.split(r"(<\w+>)", n) if p)))
                for c, n, _, r in pieces if c == code]
        for o in members.get(f"{prefix} {words[code]}", []):
            near = [n for n, _, loose in rows if loose.fullmatch(o)]
            if near and not any(r.fullmatch(o) for _, r, _ in rows):
                odd.setdefault((code, max(near, key=literal)), []).append(o)
    for (code, name), names in sorted(odd.items()):
        problems.append(f"{code} {name}: {len(names)} names fit but for a character a placeholder cannot hold "
                        f"(first: {min(names)})")
    if not has & set(FLOORS) and ("ST04" in here or not built):
        problems.append(f"ST04 floor: no row of {' or '.join(FLOORS)} found")
    return prefix, problems, absent


def page():
    for p in PAGES:
        if os.path.exists(p):
            with open(p, encoding="utf-8") as fh:
                return fh.read()
    sys.exit(f"model-names.md not found beside this script or in ../references ({HERE})")


def selftest():
    def ok(cond, what):   # not assert: python -O would drop the checks and still print "ok"
        if not cond:
            raise AssertionError(what)

    text = page()
    stages, pieces = contract(text)
    rows = len(re.findall(r"^\| (?:ST\d\db?|material) \|", text, re.M))
    ok(rows == len(pieces), f"{rows} piece rows on the page, {len(pieces)} read")
    words = {s.split()[0]: s for s in stages}
    fill = lambda name: re.sub(r"<\w+>", "X1", name)   # noqa: E731

    def house(drop=(), move=None, colls=None):
        m = {f"P-1 {s}": [] for s in (stages if colls is None else colls)}
        for code, name, _, _ in pieces:
            if code != "material" and fill(name) not in drop:
                m.setdefault(f"P-1 {words[move if fill(name) == 'RF_Bed' and move else code]}", []).append(fill(name))
        return m

    mats = [fill(n) for c, n, _, _ in pieces if c == "material"]
    ok(check(stages, pieces, house(), mats) == ("P-1", [], []), "a full house passes")
    ok(check(stages, pieces, house({"RF_Bed"}), mats)[1] == ["ST07 RF_Bed (always)"], "a missing name stops")
    ok(check(stages, pieces, house(move="ST06"), mats)[1] == ["ST07 RF_Bed (always)"], "a piece in another stage")
    ok(check(stages, pieces, house({"AS_X1_Tube"}), mats)[1] == ["ST06 AS_<line>_Tube (always)"],
       "AS_CW_Tube does not stand in for a wall plate")
    wing = {fill(n) for c, n, need, _ in pieces if need == "if wing"}
    ok(check(stages, pieces, house(wing), mats)[1:] == ([], [f"ST07 {n} (if wing)" for c, n, need, _ in pieces
                                                             if need == "if wing"]), "no wing: only reported")
    ok(check(stages, pieces, house({"RF_RW"}), mats)[1] == ["ST07 RF_RW (if wing)"], "a wing with no ridge beam")
    # RF_HS_X1 also fits RF_H<n>, but counts only for the longer RF_HS_<part>: it never stands in for a hip rafter
    ok(check(stages, pieces, house({"RF_HX1"}), mats)[1:] == ([], ["ST07 RF_H<n> (if hip)"]), "no hips: only reported")
    ok(check(stages, pieces, house({"RF_HX1", "RF_HS_X1"}), mats)[1:] == (["ST07 RF_HS_<part> (if short posts)"],
                                                                         ["ST07 RF_H<n> (if hip)"]),
       "short posts on the rafters, none on the hips")
    ok(check(stages, pieces, house({"EL_Hood"}), mats)[1:] == ([], ["ST12 EL_Hood (if hood)"]), "no hood: only reported")
    ok(check(stages, pieces, house({"DX1_X1_Conc"}), mats)[1] == ["ST03 D<n>_<part>_Conc (if ledge)"],
       "a ledge with bars and no concrete")
    floor = {f: {fill(n) for c, n, need, _ in pieces if need == f} for f in FLOORS}
    ok(check(stages, pieces, house(floor["if ground slab"]), mats)[1] == [], "a plank floor alone passes")
    ok(check(stages, pieces, house(floor["if planks"]), mats)[1] == [], "a slab on fill alone passes")
    ok(check(stages, pieces, house(floor["if planks"] | floor["if ground slab"]), mats)[1] ==
       ["ST04 floor: no row of if planks or if ground slab found"], "a house with no floor stops")
    ok(f"collection 'P-1 {stages[-1]}' missing" in check(stages, pieces, house(colls=stages[:-1]), mats)[1],
       "a missing collection")
    # a model still being built: only the stages that exist are checked, and a wrong name in one of them stops
    upto = [s for s in stages if s.split()[0] <= "ST03"]
    part = {c: v for c, v in house().items() if c[len("P-1 "):] in upto}
    ok(check(stages, pieces, part, [], built=True) == ("P-1", [], []) and len(check(stages, pieces, part, [])[1]) > 5,
       "four stages built: --built passes, the full check lists what is still missing")
    hyphen = {c: [n.replace("GBX1_X1_", "GB1_A1-C1_") for n in v] for c, v in part.items()}
    ok(check(stages, pieces, hyphen, [], built=True)[1] ==
       [f"ST03 GB<n>_<line>_{w} (always)" for w in ("Conc", "Bars", "Stirrups")] +
       [f"ST03 GB<n>_<line>_{w}: 1 names fit but for a character a placeholder cannot hold (first: GB1_A1-C1_{w})"
        for w in ("Bars", "Conc", "Stirrups")],   # these lines come sorted by row
       "a hyphen in a beam's line is not a name the drawings read")
    twice = {c: v + (["RF_BT_N-1"] if c == "P-1 ST07 Roof" else []) for c, v in house().items()}
    ok(check(stages, pieces, twice, mats)[1] ==
       ["ST07 RF_BT_<part>: 1 names fit but for a character a placeholder cannot hold (first: RF_BT_N-1)"],
       "a wrong name is listed once, under its most specific row (not under RF_<part> too)")
    ledge = {c: [n.replace("DX1_X1_", "D1_A1-B1_") for n in v] for c, v in house().items()}
    got = check(stages, pieces, ledge, mats)
    ok(len(got[1]) == 3 and all("fit but for a character" in p and "D<n>_<part>_" in p for p in got[1]),
       "the full check too: a ledge named with a hyphen is a wrong name, not a house without a ledge")
    reworded = {("P-1 ST03 GroundBeams" if c == "P-1 ST03 Ground Beams" else c): v for c, v in part.items()}
    ok(check(stages, pieces, reworded, [], built=True)[1] ==
       ["collection 'P-1 ST03 GroundBeams': the contract's name is 'P-1 ST03 Ground Beams'"],
       "a stage built under another word does not count as not built")
    nested = dict(part, **{"P-1 ST03 Beam Joints": ["J1_A1"]})   # an extra collection beside the contract's one is fine
    ok(check(stages, pieces, nested, [], built=True)[1] == [], "an extra collection of a stage that has its own")
    free = {c: v + (["PB1-P2P plate", "EL_Wire_2.5"] if c == "P-1 ST03 Ground Beams" else []) for c, v in part.items()}
    ok(check(stages, pieces, free, [], built=True)[1] == [], "a piece of the house's own, shaped like no row, is left alone")
    floorless = {c: v for c, v in house(floor["if planks"] | floor["if ground slab"]).items()
                 if c[len("P-1 "):] in [s for s in stages if s.split()[0] <= "ST04"]}
    ok(check(stages, pieces, floorless, [], built=True)[1] == ["ST04 floor: no row of if planks or if ground slab found"],
       "--built still needs a floor once ST04 exists")
    two = house()
    two["Q ST00 Grid"] = []
    ok(check(stages, pieces, two, mats)[0] is None, "two projects in one file")
    ok(check(stages, pieces, house(), [])[1] == ["material M_Roof_CPAC (always)"], "a missing material")
    frame = next(r for c, n, _, r in pieces if n == "UN_<code>_Frame")
    ok(frame.fullmatch("UN_D1_BED1_Frame") and not frame.fullmatch("UN__Frame"), "a placeholder is never empty")
    for bad in ("| ST07 | `RF_X` | sometimes | a | b |", "| ST07 | RF_X | always | a | b |",
                "| ST07 | `RF_X` | always | a | b | c |", "| ST99 | `RF_X` | always | a | b |"):
        try:
            contract(text.replace("| ST07 | `RF_Bed` |", bad + "\n| ST07 | `RF_Bed` |", 1))
            ok(False, f"read a bad row: {bad}")
        except ValueError:
            pass
    print(f"selftest ok: {len(stages)} stages, {len(pieces)} names")


def main():
    try:
        import bpy
    except ImportError:
        sys.exit("run inside Blender: Blender -b -Y <model>.blend -t 1 --factory-startup --python-exit-code 1 "
                 "--python scripts/model_names.py [-- --built]   (python3 model_names.py --selftest needs no Blender)")
    stages, pieces = contract(page())
    members = {c.name: [o.name for o in c.all_objects] for c in bpy.data.collections}
    built = "--built" in sys.argv
    prefix, problems, absent = check(stages, pieces, members, [m.name for m in bpy.data.materials], built)
    for a in absent:
        print(f"  absent (the house has no such feature): {a}")
    for p in problems:
        print(f"  MISSING: {p}")
    if problems:
        sys.exit(f"model-names: {len(problems)} missing in {prefix or 'the model'}: the drawings cannot be exported")
    if built:
        done = [s.split()[0] for s in stages if f"{prefix} {s}" in members]
        print(f"model-names ok so far: {prefix}, {len(done)} of {len(stages)} stages built ({' '.join(done)}); "
              f"run again without --built after the last stage")
    else:
        print(f"model-names ok: {prefix}, {len(stages)} stages, {len(pieces) - len(absent)} of {len(pieces)} names")


if __name__ == "__main__":
    selftest() if "--selftest" in sys.argv else main()
