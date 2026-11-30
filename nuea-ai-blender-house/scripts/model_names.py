"""Check a construction model's collection and piece names against model-names.md (the contract between
nuea-ai-blender-house, which builds the model, and nuea-ai-draftcad, which draws it). Read only: never saves.

    Blender -b -Y <model>.blend -t 1 --factory-startup --python-exit-code 1 --python scripts/model_names.py
    python3 model_names.py --selftest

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


def check(stages, pieces, members, materials):
    """(prefix, problems, absent). members = {collection: [object names in it]}. A piece is looked for in its stage's
    collection and counts only for the most specific row it matches (AS_CW_Tube never stands in for AS_<line>_Tube).
    A feature (if carport ...) is the house's once any of its rows is found: then all of its rows are needed."""
    roots = [c[: -len(" ST00 Grid")] for c in members if c.endswith(" ST00 Grid")]
    if len(roots) != 1:
        return None, [f"need one '<PROJ> ST00 Grid' collection per .blend, found {len(roots)}: {sorted(roots)}"], []
    prefix, problems, absent = roots[0], [], []
    words = {s.split()[0]: s for s in stages}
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
    if not has & set(FLOORS):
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
    import bpy
    stages, pieces = contract(page())
    members = {c.name: [o.name for o in c.all_objects] for c in bpy.data.collections}
    prefix, problems, absent = check(stages, pieces, members, [m.name for m in bpy.data.materials])
    for a in absent:
        print(f"  absent (the house has no such feature): {a}")
    for p in problems:
        print(f"  MISSING: {p}")
    if problems:
        sys.exit(f"model-names: {len(problems)} missing in {prefix or 'the model'}: the drawings cannot be exported")
    print(f"model-names ok: {prefix}, {len(stages)} stages, {len(pieces) - len(absent)} of {len(pieces)} names")


if __name__ == "__main__":
    selftest() if "--selftest" in sys.argv else main()
