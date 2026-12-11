"""Check a construction model's collection and piece names against model-names.md (the contract between
nuea-ai-blender-house, which builds the model, and nuea-ai-draftcad, which draws it). Read only: never saves.

    Blender -b -Y <model>.blend -t 1 --factory-startup --python-exit-code 1 --python scripts/model_names.py
    Blender -b -Y <model>.blend -t 1 --factory-startup --python-exit-code 1 --python scripts/model_names.py -- --built
    python3 model_names.py --selftest

`--built` is the check for a model still being built: only the stage collections that exist are checked (their piece
names, and the floor once ST04 exists), so a stage's wrong name stops at that stage's close, not when the drawings start.

Every nuea.ai skill that ships this file also ships references/model-names.md, which this script reads: the page's
tables are the contract. Exit 1 (and a list) when a stage collection or a needed name is missing; an `if ...` name
of a feature the house does not have is only reported. The page's "Checked spec words" are checked the same way: a
piece with the right name and another `element`, `type` or a missing key is a piece the drawings do not find.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PAGES = (os.path.join(HERE, "..", "references", "model-names.md"), os.path.join(HERE, "model-names.md"))
NEEDS = ("always", "if carport", "if wing", "if valley", "if hip", "if ledge", "if ring", "if short posts", "if planks", "if cast slab",
         "if ground slab", "if wp sockets", "if outlets", "if hood", "if pump", "if tv", "if ac", "if door apron")   # the page's "Need" paragraph
FLOORS = ("if planks", "if ground slab")   # a house has one floor system (or both): neither stops
NAME = re.compile(r"`((?:[A-Za-z0-9_]|<\w+>)+)`")
BAR_STAGES = ("ST01", "ST02", "ST03", "ST04", "ST05")   # the structure export reads every curve of these stages as bars
BAR_WORDS = {"rebar", "ties", "stirrups", "mesh",       # ... each spline one bar or loop on the S sheets
             "anchor_bolt", "dowel"}                    # ... or carried and not drawn (a steel post's bolts, wall dowels)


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


def check(stages, pieces, members, materials, built=False, declared=None):
    """(prefix, problems, absent). members = {collection: [object names in it]}. A piece is looked for in its stage's
    collection and counts only for the most specific row it matches (AS_CW_Tube never stands in for AS_<line>_Tube).
    declared: the needs house-spec.json declares (contract 2): each declared feature needs all of its rows, and a
    row found of a feature not declared stops (built but not declared). None (a house with no spec, before 11 Dec
    2026): a feature is the house's once any of its rows is found, then all of its rows are needed.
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
    seen = {need for (_, _, need, _), h in zip(pieces, hit) if h and need != "always"}
    has = seen if declared is None else set(declared)
    for (code, name, need, _), h in zip(pieces, hit):
        if not h:
            (problems if need == "always" or need in has else absent).append(f"{code} {name} ({need})")
    for need in sorted(seen - has):   # only with a spec: seen ⊆ has otherwise
        rows = [f"{c} {n}" for (c, n, nd, _), h in zip(pieces, hit) if h and nd == need]
        problems.append(f"{need}: built ({', '.join(rows)}) but not declared in house-spec.json features")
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


def spec_words(text, stages):
    """Rows of the page's "Checked spec words" table: (code, name or None for `any` or "" for `each`, element or None
    for `free`, [type templates] or None, [keys], need). Every row must parse: a row skipped is a word never checked."""
    codes, rows, on = {s.split()[0] for s in stages}, [], False
    tick = lambda cell: re.findall(r"`([^`]+)`", cell)   # noqa: E731
    for line in text.splitlines():
        if line.startswith("## "):
            on = line[3:].strip() == "Checked spec words"
            continue
        if not on or not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells[0] == "stage" or re.fullmatch(r"\|[-:| ]+\|", line.strip()):
            continue
        if not (len(cells) == 6 and cells[0] in codes and cells[5] in ("always", "optional")
                and (NAME.fullmatch(cells[1]) or (cells[1] in ("any", "each") and cells[2] != "free"))
                and (cells[2] == "free" or len(tick(cells[2])) == 1) and (cells[3] == "free" or tick(cells[3]))
                and (cells[4] == "-" or tick(cells[4]))):
            raise ValueError(f"model-names.md, Checked spec words: cannot read the row {line!r}")
        rows.append((cells[0], {"any": None, "each": ""}.get(cells[1]) if cells[1] in ("any", "each") else tick(cells[1])[0],
                     None if cells[2] == "free" else tick(cells[2])[0],
                     None if cells[3] == "free" else tick(cells[3]), tick(cells[4]), cells[5]))
    if not rows:
        raise ValueError("model-names.md: no 'Checked spec words' table")
    return rows


def _fit(template, value, got=None):
    """Does `value` fit `FL<n>`? A placeholder the piece's name filled (got = {"n": "1"}) must repeat it: FL1."""
    return re.fullmatch("".join((re.escape(got[p[1:-1]]) if got and p[1:-1] in got else r"\w+") if p.startswith("<")
                                else re.escape(p) for p in re.split(r"(<\w+>)", template) if p), value) is not None


def _held(name, obj):
    """{"n": "1"} when obj fits the row's name TL_FL<n>, else None (a placeholder used twice keeps its first value)."""
    parts = [p for p in re.split(r"(<\w+>)", name) if p]
    m = re.fullmatch("".join(r"(\w+)" if p.startswith("<") else re.escape(p) for p in parts), obj)
    return dict(reversed(list(zip((p[1:-1] for p in parts if p.startswith("<")), m.groups())))) if m else None


def check_words(stages, pieces, rows, members, words, prefix, curves=()):
    """Problems with the spec words on the pieces' data. words = {object name: (element, type, {its keys}, room)};
    members as check(). A stage not built yet is skipped, but its words on another stage's piece are a problem already.
    curves = the names of the curve objects: in the structure stages each is a bar under one of BAR_WORDS."""
    colls = {s.split()[0]: f"{prefix} {s}" for s in stages}
    stage_of = {}     # object -> its stage's code; the house's own stages (ST19 ...) count too
    for c in sorted(members):
        m = re.fullmatch(re.escape(prefix) + r" (ST\d\db?)(?: .*)?", c)
        for o in members[c] if m else ():
            stage_of.setdefault(o, m.group(1))
    problems = []
    odd = sorted(o for o in curves if stage_of.get(o) in BAR_STAGES and words[o][0] and words[o][0] not in BAR_WORDS)
    for word in sorted({words[o][0] for o in odd}):
        named = [f"{stage_of[o]} {o}" for o in odd if words[o][0] == word]
        problems.append(f"{len(named)} curve(s) with element {word!r} ({', '.join(named[:4])}{' ...' if len(named) > 4 else ''}): "
                        f"a structure stage's curve is one of {' '.join(sorted(BAR_WORDS))}")
    for code, name, element, types, keys, need in rows:
        def typed(o, got=None):
            return (element is None or words[o][0] == element) and \
                (types is None or any(_fit(t, words[o][1], got) for t in types))

        want = " + ".join(([f"{element} / {' or '.join(types) if types else 'any type'}"] if element else []) + keys)
        if element and types:     # these words are this stage's: on another stage's piece the drawings read two specs
            away = sorted(o for o in words if stage_of.get(o, code) != code and typed(o))
            if away:
                some = ", ".join(f"{stage_of[o]} {o}" for o in away[:4]) + (" ..." if len(away) > 4 else "")
                problems.append(f"{len(away)} piece(s) outside {code} carry {element} / {words[away[0]][1]}, {code}'s spec "
                                f"words ({some}): a piece of another stage takes a type code of its own, a second "
                                f"coat's piece carries no element, a {code} piece goes in {code}'s collection")
        if colls[code] not in members:
            continue
        pool = [o for o in members[colls[code]] if o in words]
        if name is None:
            if need == "always" and not any(typed(o) and set(keys) <= words[o][2] for o in pool):
                problems.append(f"{code}: no piece carries {want}")
            continue
        if name == "":      # each piece of the stage under these words carries the keys its export reads
            if need == "always" and not any(typed(o) for o in pool):     # none at all: the word is spelt another way
                problems.append(f"{code}: no {element} piece ({' or '.join(types) if types else 'any type'}): its export "
                                f"finds its pieces by this element")
            bad = sorted(o for o in pool if typed(o) and not set(keys) <= words[o][2])
            if bad:
                lacks = sorted(set(keys) - words[bad[0]][2])
                problems.append(f"{code}: {len(bad)} {element} piece(s) without {' + '.join(keys)} "
                                f"(first: {bad[0]} lacks {' + '.join(lacks)})")
            continue
        rivals = [r for c, n, _, r in pieces if c == code and literal(n) > literal(name)]
        def right(o):
            got = _held(name, o)
            return typed(o, got) and set(keys) <= words[o][2] and ("room" not in keys or words[o][3] == got.get("room"))

        bad = sorted(o for o in pool if _held(name, o) is not None and not any(r.fullmatch(o) for r in rivals)
                     and not right(o))
        if bad:
            el, ty, ks, room = words[bad[0]]
            has = [f"{el or '-'} / {ty or '-'}"] + [f"room {room!r}" if k == "room" else k for k in keys if k in ks]
            lacks = [k for k in keys if k not in ks]
            problems.append(f"{code} {name}: {len(bad)} piece(s) without {want} (first: {bad[0]} carries "
                            f"{' + '.join(has)}{'; lacks ' + ' + '.join(lacks) if lacks else ''})")
    return problems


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
    rows = len(re.findall(r"^\| (?:ST\d\db?|material) \|", text.split("\n## Specs")[0], re.M))   # the Pieces table's
    ok(rows == len(pieces), f"{rows} piece rows on the page, {len(pieces)} read")
    words = words_of = {s.split()[0]: s for s in stages}
    fill = lambda name: re.sub(r"<\w+>", "X1", name)   # noqa: E731

    def house(drop=(), move=None):
        m = {f"P-1 {s}": [] for s in stages}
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
    gone = {k: v for k, v in house().items() if k != f"P-1 {stages[-1]}"}   # the last stage has a piece row (ST18's apron)
    ok(f"collection 'P-1 {stages[-1]}' missing" in check(stages, pieces, gone, mats)[1], "a missing collection")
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
    # house-spec.json (contract 2): features declared, checked both ways
    no_wing = house(wing)
    every = {n for n in NEEDS if n != "always"}
    ok(check(stages, pieces, no_wing, mats, declared=every - {"if wing"}) == ("P-1", [], [f"ST07 {n} (if wing)"
       for c, n, need, _ in pieces if need == "if wing"]), "a spec without the wing and a model without it: passes")
    ok(check(stages, pieces, no_wing, mats, declared=every)[1] ==
       [f"{c} {n} (if wing)" for c, n, need, _ in pieces if need == "if wing"],
       "declared but not built: every row of the wing stops")
    got = check(stages, pieces, house(), mats, declared=every - {"if hood"})[1]
    ok(got == ["if hood: built (ST12 EL_Hood) but not declared in house-spec.json features"], "built but not declared")
    early = {c: v for c, v in house().items() if c[len("P-1 "):] in upto}
    ok(check(stages, pieces, early, [], built=True, declared=every)[1] == [],
       "--built with a spec: a declared feature whose stages are not built yet waits for them")
    ok(spec_mismatch({"code": "P-1"}, "P-1") == [] and spec_mismatch(None, "P-1") == [], "a spec of this model")
    ok(spec_mismatch({"code": "P1"}, "P-1") == ["code in house-spec.json (P1) is not this model's prefix (P-1): "
                                                 "correct the code, or --spec the right house's file"], "another code stops")
    ledge = [n for c, n, need, _ in pieces if need == "if ledge"]
    early_no = {c: v for c, v in house({fill(n) for n in ledge}).items() if c[len("P-1 "):] in upto}
    ok(check(stages, pieces, early_no, [], built=True, declared=every)[1] == [f"ST03 {n} (if ledge)" for n in ledge],
       "--built with a spec: a declared feature missing from a built stage stops")
    ok(check(stages, pieces, early, [], built=True, declared=every - {"if ledge"})[1] ==
       [f"if ledge: built ({', '.join(f'ST03 {n}' for n in ledge)}) but not declared in house-spec.json features"],
       "--built with a spec: built but not declared stops")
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
    # the spec words: a house whose pieces carry every row's words passes; each kind of wrong word is named
    rows = spec_words(text, stages)
    ok(len(rows) == len(re.findall(r"^\| ST\d\db? \| (?:any|each|`[^`]+`) \| (?:free|`)", text, re.M)) and len(rows) > 10,
       f"{len(rows)} spec-word rows read")
    mem, words = house(), {}
    for i, (code, name, element, types, keys, need) in enumerate(rows):
        o = fill(name) if name else f"W{i}"
        if not name:
            mem[f"P-1 {words_of[code]}"].append(o)
        words[o] = (element or "x", fill(types[0]) if types else "x", set(keys), "X1")
    cw = lambda w, m=mem: check_words(stages, pieces, rows, m, w, "P-1")   # noqa: E731
    ok(cw(words) == [], f"a house with every spec word passes: {cw(words)}")
    board = fill("CL_<room>_Board")
    ok(cw({**words, board: ("board", "gyp", {"th"}, "")}) ==
       ["ST08 CL_<room>_Board: 1 piece(s) without board / gyp or mr or smart + th + room (first: CL_X1_Board carries "
        "board / gyp + th; lacks room)"], "a ceiling board with no room")
    ok(cw({**words, board: ("board", "gyp", {"th", "room"}, "BED9")})[0].endswith("carries board / gyp + th + room 'BED9')"),
       "a ceiling board whose room is not its name's")
    ok(cw({**words, "CL_EAVE_Board": ("soffit", "smart", {"th"}, "")})[0].startswith(
        "ST08 CL_EAVE_Board: 1 piece(s) without board / gyp or mr or smart + th"),
       "the eave soffit has its own row in Pieces, so its words have a row of their own here")
    ok(cw({**words, "CL_CARPORT_Board": ("board", "smart", {"th"}, "")}) == [],
       "the carport's board has its own row in Pieces: it is not a room's board")
    ok(cw({**words, "TL_FLX1": ("tile", "FL2", {"th"}, "")})[0].startswith("ST11 TL_FL<n>: 1 piece(s) without tile / FL<n> + th"),
       "TL_FL1 typed FL2: the type repeats the name's number")
    ok(cw({**words, "TL_FLX1": ("floor_tile", "TL_floor", {"th"}, "")})[0].endswith("(first: TL_FLX1 carries floor_tile / TL_floor + th)"),
       "another word for a tile")
    skirt = next(o for o, w in words.items() if w[:2] == ("skirt", "skirt"))
    ok(cw({o: w for o, w in words.items() if o != skirt}) == ["ST11: no piece carries skirt / skirt + th"], "no skirting spec")
    pc6 = next(o for o, w in words.items() if w[:2] == ("paint", "PC6"))
    ok(cw({o: w for o, w in words.items() if o != pc6}) == [], "an optional word may be absent")
    moved = {c: [o for o in v if o != pc6] + ([pc6] if c == "P-1 ST18 Extras" else []) for c, v in mem.items()}
    ok("P-1 ST18 Extras" in mem and cw(words, moved)[0].startswith(
        f"1 piece(s) outside ST10 carry paint / PC6, ST10's spec words (ST18 {pc6}): a piece of another stage takes"),
       "a later stage reusing a paint code")
    own = dict(mem, **{"P-1 ST19 Front": ["FR_Paint"]})
    ok(cw({**words, "FR_Paint": ("paint", "PC1", {"th"}, "")}, own)[0].startswith(
        "1 piece(s) outside ST10 carry paint / PC1, ST10's spec words (ST19 FR_Paint)"), "a stage of the house's own counts too")
    coat2 = {c: v + (["PC_Walls_2"] if c == "P-1 ST13 Paint Coat 2" else []) for c, v in mem.items()}
    ok("P-1 ST13 Paint Coat 2" in mem and "a second coat's piece carries no element" in
       cw({**words, "PC_Walls_2": ("paint", "PC1", {"th"}, "")}, coat2)[0], "a second coat that kept its element")
    ok(cw({**words, "PC_Walls_2": ("", "", {"th"}, "")}, coat2) == [], "a second coat with no element is not counted")
    ok(cw({**words, "SN_Dev_ptrap": ("device", "ptrap", {"th", "type"}, "")}) ==
       ["ST16: 1 device piece(s) without names + type + th (first: SN_Dev_ptrap lacks names)"],
       "a device the Pieces table names is checked like every device of its stage")
    pipe = next(o for o, w in words.items() if w[0] == "pipe")
    ok(cw({**words, pipe: ("pipe", "x", {"th", "size"}, "")}) ==
       [f"ST16: 1 pipe piece(s) without th + od_m + system + size (first: {pipe} lacks od_m + system)"],
       "a pipe without the keys the sanitary export reads")
    flex = [o for o, w in words.items() if w[0] == "flex"]
    ok(flex and cw({o: (("conduit", "flex") + w[2:] if o in flex else w) for o, w in words.items()}) ==
       ["ST12b: no flex piece (any type): its export finds its pieces by this element"],
       "flexible conduit kept under another element: an each row marked always needs one piece")
    bars = dict(words, C1_A1_Bars=("rebar", "C1", {"th"}, ""), C1_A1_Hooks=("hook", "C1", {"th"}, ""), RF_Weld=("weld", "RW1", set(), ""))
    held = {c: v + (["C1_A1_Bars", "C1_A1_Hooks"] if c == "P-1 ST05 Columns" else ["RF_Weld"] if c == "P-1 ST07 Roof" else [])
            for c, v in mem.items()}
    ok("P-1 ST05 Columns" in mem and "P-1 ST07 Roof" in mem and
       check_words(stages, pieces, rows, held, bars, "P-1", ["C1_A1_Bars", "C1_A1_Hooks", "RF_Weld"]) ==
       [f"1 curve(s) with element 'hook' (ST05 C1_A1_Hooks): a structure stage's curve is one of {' '.join(sorted(BAR_WORDS))}"],
       "a structure curve under a word the S sheets do not know; a roof weld is not a bar")
    try:
        spec_words(text.replace("## Checked spec words", "## Checked words"), stages)
        ok(False, "a page without the table was read as nothing to check")
    except ValueError:
        pass
    early = {c: v for c, v in mem.items() if c[len("P-1 "):].split()[0] <= "ST06"}
    ok(cw(words, early) == [], "stages not built yet are not asked for their words")
    for bad in ("| ST11 | any | free | `x` | - | always |", "| ST11 | any | `a` | `x` | - | sometimes |",
                "| ST99 | any | `a` | `x` | - | always |", "| ST11 | TL_X | `a` | `x` | - | always |"):
        try:
            spec_words(text.replace("## Checked spec words", "## Checked spec words\n\n" + bad, 1), stages)
            ok(False, f"read a bad spec-word row: {bad}")
        except ValueError:
            pass
    print(f"selftest ok: {len(stages)} stages, {len(pieces)} names, {len(rows)} spec-word rows")


CONTRACT = 2   # the contract's version: house-spec.json and capabilities.json name it too


def spec_mismatch(spec, prefix):
    """[] when the spec is this model's: its code is the collection prefix <PROJ>, character for character."""
    if spec is None or not prefix or spec["code"] == prefix:
        return []
    return [f"code in house-spec.json ({spec['code']}) is not this model's prefix ({prefix}): correct the code, "
            f"or --spec the right house's file"]


def house_spec_of(blend, argv):
    """The house's checked spec: `--spec <file>`, else house-spec.json in the .blend's folder or up to three folders
    above it (the house folder holds the model in Blender/<name>/); None when there is none. A broken spec stops."""
    sys.path.insert(0, HERE)
    import house_spec
    if "--spec" in argv:
        i = argv.index("--spec") + 1
        if i >= len(argv) or not os.path.isfile(argv[i]):
            sys.exit(f"model-names: --spec needs an existing file ({argv[i] if i < len(argv) else 'none given'})")
        path = argv[i]
    else:
        folder = os.path.dirname(os.path.abspath(blend)) if blend else os.getcwd()
        for _ in range(4):
            if os.path.exists(os.path.join(folder, house_spec.FILE)):
                break
            folder = os.path.dirname(folder)
        else:
            return None
        path = os.path.join(folder, house_spec.FILE)
    try:
        return house_spec.load_file(path)
    except house_spec.SpecError as e:
        sys.exit(f"model-names: {e}")


def main():
    try:
        import bpy
    except ImportError:
        sys.exit("run inside Blender: Blender -b -Y <model>.blend -t 1 --factory-startup --python-exit-code 1 "
                 "--python scripts/model_names.py [-- --built]   (python3 model_names.py --selftest needs no Blender)")
    stages, pieces = contract(page())
    members = {c.name: [o.name for o in c.all_objects] for c in bpy.data.collections}
    built = "--built" in sys.argv
    spec = house_spec_of(bpy.data.filepath, sys.argv)
    declared = None if spec is None else {f"if {f}" for f in spec["features"]}
    if spec is None:
        print("  note: no house-spec.json beside the model: features are taken from the pieces found (contract 1). "
              "A house begun after 11 Dec 2026 writes it with the house spec sheet, before ST00")
    elif spec["contract"] != CONTRACT:
        print(f"  note: house-spec.json was written for contract {spec['contract']}, this page is contract {CONTRACT}")
    prefix, problems, absent = check(stages, pieces, members, [m.name for m in bpy.data.materials], built, declared)
    problems += spec_mismatch(spec, prefix)
    words = {}
    for o in bpy.data.objects:      # the spec is read on the piece's data (mesh, curve), where the export tools read it
        d = o.data if o.data is not None and hasattr(o.data, "keys") else {}
        words[o.name] = (str(d.get("element", "")), str(d.get("type", "")), set(d.keys()), str(d.get("room", "")))
    curves = [o.name for o in bpy.data.objects if o.type == "CURVE"]
    wrong = check_words(stages, pieces, spec_words(page(), stages), members, words, prefix, curves) if prefix else []
    for a in absent:
        print(f"  absent (the house has no such feature): {a}")
    for p in problems:
        print(f"  MISSING: {p}")
    for p in wrong:
        print(f"  SPEC: {p}")
    if problems or wrong:
        sys.exit(f"model-names: {len(problems)} missing, {len(wrong)} wrong spec words in {prefix or 'the model'}: "
                 f"the drawings cannot be exported" + ("\n  SPEC = element / type + keys on the piece's data (mesh or "
                 "curve, not the object); the rows: references/model-names.md, Checked spec words" if wrong else ""))
    if built:
        done = [s.split()[0] for s in stages if f"{prefix} {s}" in members]
        print(f"model-names ok so far: {prefix}, {len(done)} of {len(stages)} stages built ({' '.join(done)}); "
              f"run again without --built after the last stage")
    else:
        print(f"model-names ok: {prefix}, {len(stages)} stages, {len(pieces) - len(absent)} of {len(pieces)} names")


if __name__ == "__main__":
    selftest() if "--selftest" in sys.argv else main()
