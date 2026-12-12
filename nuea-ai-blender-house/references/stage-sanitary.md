# ST03b, ST03c, ST16–ST18: termite pipes, rough-in before the floor, sanitary pipes, sanitary ware, counters, and the BOQ leftovers

*SS-02's code is not in this repo; its file names (`ss02_*.py`) are from that job.*

Read when you model water supply, soil, waste and vent pipes, septic tanks, grease traps, manholes, water tanks, pumps, sanitary ware, counters, termite pipes, skirting, flashing or ceiling hatches.
Worked out on SS-02 (4 พ.ย. 69). Code lives in `scripts/ss02_sanitary*.py`, `ss02_fixtures*.py` and `ss02_extras*.py`, with suites in `test_st16/17/18.py`.

## Read the drawings first

- **Plumbing sheets**
  - SN-27 gives the pipe classes: water PVC 13.5, soil/waste/vent PVC 8.5.
  - SN-28 is the water plan, SN-29 the drainage plan.
  - SN-30/31 give tank and pit details. They are NTS: take sizes from the maker or the 1:20 details.
- **Bath sheets**
  - A-12 lists the fittings in 13 items and says "Stop Valve ทุกจุด".
  - A-13 gives the real x of every fixture along the wall, and the heights. Prefer A-13 over the plumbing plan's vector points: it is dimensioned.
- **Read pipe lines from vectors.** A plumbing sheet shares the architectural plan's scale.
  - The pipes are the segments that are in SN-28/29 but not in the base plan (E-25).
  - Calibrate each sheet's origin on the grid lines.
  - Dash-dot lines (sw 9) are water. Dashed lines are waste. Solid lines are soil.
- **The schematic plan conflicts with itself and with the structure.** Expect it, and list every move in the spec. On SS-02:
  - The drawn drain lines pass through the septic tank.
  - The grease trap sits on the effluent line, but it has 2" nozzles on a 4" line.
  - Floor drains land on the bath slab's ledge beams.
  - The 1" main runs 7–12 cm outside the plot.
  - The kitchen branch runs through a stub.
  - The two WC outlets are drawn at different distances from the wall.
- **Check the template.** The BOQ template lists: soil 4" + fittings + flexible joint + FCO · waste 2" + P-trap · vent 2" + AAV · water 1", 3/4", 1/2" + gate valves · kitchen waste 2" · septic · water tank · pump · asbestos-cement pipe · garden tap. Each must come from the model or go to the owner as a question.

## Route and level

- **Bury horizontal runs, even under a suspended floor.** Ground beams often sit on a brick plinth (SS-02 PB_Brick, 0–0.20), so a pipe hung under the slab (A-12's hanger detail) would have to cut a beam or the brick.
  - Buried runs pass under the plinth.
  - Risers come up through the crawl space and the floor.
  - Water: centre at −0.30. Every buried pipe has ≥ 0.10 cover.
- **Design drain levels from the outlet upstream.** Fix the public outlet's level, then manhole floors at their outlet's invert, then each run's z from where it joins (`_sn_graded(plan, z_end, slope)`).
  - A long kitchen line (SS-02: 20.8 m at 1:100) sets how deep the grease trap must sit. Grade it before you choose tank levels.
  - Slopes: 4" and 8" at 1:200 (SN-31); 2" at 1:100 (assumed).
- **Size every cold-water piece by มยผ. 3501-51** (the fixtures it feeds, velocity ≤ 3.0 m/s): the drawing skill sizes the
  model's network on its own and stops its water sheets where a piece is smaller. A bath of five points (with a floor tap) wants
  3/4" up to its first branch, not 1/2" all the way (the class house N-02, 12 Dec 2026).
- **Keep a buried supply main close to the house.** About 0.6 m off the wall face, not out in the yard: on NA-42 a trunk 2.6 m behind the house lay under the water plan's top dimension rows, and the user had the pipe moved, not the dimensions (28 Nov 2026). It is shorter pipe too. Then the water tank and the pump stand on that line (the user, same day): the tank's pad
  about 15 cm off the wall, the bypass round the tank's far side with its valves low by the pump.
- **Use the drawing set's standard products (the user, 28 Nov).** nuea-ai-draftcad's detail sheets SN-33 / SN-34 are fixed forms:
  model the grease trap DOS GT-05 (buried, in at one end, out at the other), the septic tank PP EC-07 (in and out on opposite
  sides, out straight into MH1 on its axis, a 2" VTR on its top on the axis or to the left of the inlet-to-outlet flow, up over the eave), manholes 0.40 inside on a 0.80 base (floor
  2 cm under the outlet), and the line out MH1 → MH2 → public in 8" asbestos-cement at 1:200. NA-42 shows the layout. They may
  face any way: the drawing skill turns them into its forms' frame (since 12 Dec 2026; a manhole's inlets on any wall but the
  outlet's).
- **The grease trap too (the user, 28 Nov, SN-32).** Keep it and its outlet line close behind the kitchen (NA-42: 1.3 m off the
  wall, between the water trunk and the drawing's dimension rows), not out in the yard where the line lies under them.
- **Taps and valves (the user, 28 Nov).** An outside garden tap is fed from the house trunk after the pump, not off the mains ahead of
  the tank. No valve or meter sits on another one or on a tee in plan (`[sn-valve]`: valve to valve ≥ 0.13 m, valve to tee
  ≥ 0.10 m): put each valve on its own straight between joints, e.g. the tank's inlet valve on the level leg into the tank,
  not on the riser rising from the bypass's tee.
- **A tee is a vertex of the run it joins.** Split the main at every branch point, or the read-back sees a pipe end on another pipe's middle.
- **Ask the cold-water route, never pick it (ใบสเปกบ้าน):** over the ceiling with drops in the walls (the next
  bullet), or under the floor: a buried run inside the house footprint with a riser at each fixture, up through the
  floor on the chase line of its wall. Either way the pipes that pass under or through concrete are laid at ST03c.
- **Bath supply over the ceiling, drops in the wall.**
  - Run a header in the void above the bath ceilings, over the ceiling insulation, which reaches 3.306 on SS-02.
  - Keep the header and its drops off the downlights and their flexes: at the ceiling they share one height. On NA-42 (28 Nov) the riser stays north of window W4, and the pipe runs south under the eave to the line mirrored about W4 (y 3.207) before it goes in. On the window's north side, the header and the shower's branch crossed bath lamp 1 and its flex.
  - From each fixture x, a short jog into a chase in the shared wall, down to the fixture height, then a stub out through the tile, 2 cm proud of it.
  - Wall plaster is 17.5 mm and a 1/2" pipe is 18 mm. Centre the chase in the plaster: the pipe then just touches the brick (and its concrete bands) and the ceiling's edge.
  - A 0.5 mm-short tube in the check treats that contact as contact, not a clash.
- **WC outlet = finished wall + rough-in.** SS-02 uses 305 mm. With that, lay the bath waste line clear of the WC riser and of the ledge beam under the slab edge.
- **Measure wall faces from the model, never from the bbox printout.** Faces sit at .x175 (6.2175 / 6.3175). A 0.5 mm rounding error put a chase into a wall's tie band.
- **The vent:**
  - It stands just outside the eave, 0.15 off it.
  - Its top clears every roof point within 0.5 m by 0.15. Ray-cast a 5 cm grid on the roof; vertex maxima under-read.
  - Nothing may be above it.
- **Valves and parts:** gate valves and check valves where the water plan draws them, a P-trap at each basin/sink riser top, an AAV over it under the counter, an FCO at the soil corner up to grade, a flexible joint where each soil line leaves the house line.

## Rough-in before the floor (ST03c)

On site the pipes that end up under or inside concrete are laid after the ground beams and before the floor, and wait
there capped; the sanitary stage only connects to them (the user, 8 Dec 69). The model does the same in
`<PROJ> ST03c Rough-in`, after ST03 (and ST03b) and before ST04.

- **Needs first (ใบสเปกบ้าน):** the cold-water route, where every fixture and outlet stands, the bath floor and shower
  levels, the side the tanks and the public drain are on. A fixture that moves after this stage moves its riser: say
  so when the user changes one.
- **The route table comes first, at ST03's spec step.** Drain levels run from the public outlet upstream ("Route
  and level"), so draft the whole network then, graded at least to every beam crossing: the tank, trap and manhole
  levels are settled there though ST16 builds them. Write the table in `FACTS.md` (`## Route table`): ST03 (the
  sleeves), ST03c and ST16 build from it, and the checks compare the model with it as the written spec, not with a
  builder's own list.
- **Beams first.** A buried run passes under the ground beams ("Route and level"). Where the levels force a pipe
  through a ground beam, that is a sleeve one size up, cast with the beam: so the beam crossings of the route table
  (the termite leads' too) are settled at ST03's spec step, ST03 builds each sleeve as a mesh piece of its own
  collection (never a curve: a curve in ST01–ST05 is read as a bar), checks it against the beam's bars and stirrups and writes it in its spec for the engineer. Never
  through a stub or a footing. ST03c only checks that each crossing pipe runs in its sleeve.
- **What it builds:**
  - the soil and waste runs inside the house footprint, graded, with a riser under each WC, floor drain, basin, sink
    and washing machine;
  - with the under-floor water route, the cold-water runs and a riser at every fixture and outlet; with the
    over-ceiling route, only the entry from the main and its riser;
  - each riser ends as a capped stub at its fixture: a drain at the level of the slab top ST04 will build, water
    0.30 over the finished floor on the chase line of its wall.
- **Record each stub** on the collection's pipe meshes as `stubs`, a JSON string of `[code, system, x, y, z]`, with
  the terminal codes of "Build" below plus `FD` floor drain, `WM` washing machine, `WH` water heater. ST04 (each
  riser's hole) and ST06 (its chase) read the stubs from the route table, the one source; the `stubs` on the meshes
  are the read-back the checks compare with it.
- **Check:** no pipe inside a stub or a footing, and none inside a beam except in ST03's sleeve; no drain running uphill; every fixture
  of the ใบสเปกบ้าน has its stubs (a WC: soil and water; a basin: waste and water) and no stub is without a fixture;
  risers clear of the bath ledges and of the termite rings (pipe to pipe ≥ 1.5 cm).
- **ST16 takes the pieces over.** The drawings and the BOQ read pipes from `<PROJ> ST16 Sanitary` only, one mesh per
  system and size. In this order ST16: builds the complete networks there from the same route table, the
  rough-in's segments included; proves the join against the route table's stubs (each is a node of ST16's network
  at the same point, ≤ 1 mm, and size; none is left capped; every fixture's pipe starts at a stub or at the ceiling
  header); writes `stubs` on its own meshes; then removes the `ST03c Rough-in` collection and its objects when the
  file has them. The finished model carries each pipe once, under the contract's names.
- **After ST16** ST03c's selfcheck and mutations have nothing to read and are skipped: move every rule of "Check"
  above into ST16's check and suite, each with its mutation, in the same change. A rebuild from the first stage
  builds ST03c in its place and ST16 removes it again; a stage rebuilt alone reads the route table, never the
  collection.
- The collection is the house's own: it is not in `model-names.md`, and `model_names.py` does not read it. Until ST16,
  the probes and rays of the stages between must not stop on its risers: they name the collections they may hit.

## Structures

- **Tanks and pits:**
  - Place each at its symbol centre, ±1 cm.
  - Take sizes from the drawing symbol, or from the maker when the symbol is a block.
  - Septic: tank top below grade, lid riser to grade.
  - Manholes: base, four walls, cover at grade.
  - Grease trap: buried deep enough for the kitchen line's fall.
- **Pads must not cut the house.** A square 1.10 pad under a Ø0.99 tank cut the NW wall corner by 2 cm. A round pad cleared it. Only an exact overlap check found it.
- **Keep effluent and grey water separate into the manhole.** A 2" grease trap can't sit on a 4" line. SS-02 moved the trap 0.27 m west so the effluent passes beside it, and each enters MH1 on its own.

## Build

- One mesh per (system, size). Each straight segment is a closed 12-sided tube: 24 vertices, 14 faces.
  - Assert every segment is longer than its OD, so the read-back finds the axis from the longest extent.
- Fittings are boxes at the nodes, by degree and turn:
  - 2 and turning: an elbow. 3: a tee.
  - 2, straight, two sizes: a reducer. 2, straight, one size: refused.
  - A node with two sizes is keyed by both, e.g. `CW_34x12_elbow`, "ข้อโค้ง 90° ลด 3/4 × 1/2".
- Devices are boxes centred on their pipe point, with names and counts in mesh props.
- The 1/2" cold-water mesh carries `terminals` (a JSON string): `[code, x, y, z]` for every pipe end that feeds a fixture, at
  the end's centre. Codes: `LAV` basin · `WC` · `SRH` spray hose · `SH` shower · `SV` the bath's floor tap · `SINK` kitchen sink ·
  `HB` outside tap. The drawing skill sizes the water pipes from them (it never guesses a fixture from a position), and the check
  proves each fixture end is named once, with the fixture it really feeds.

## Check (read back, never trust the tables)

- **Read the pipes back.** Rings are 12 + 12 vertices; their means are the ends and the radius gives the bore. Merge ends within 1 mm into nodes. Refuse any end lying on another pipe's middle.
- **Free ends:**
  - The set and count per system must equal the drawings' (`DIM_SN_END_COUNT`).
  - An end on a structure must sit on its surface (BVH `find_nearest` ≤ 2 mm). A bbox label accepts ends that stop in the soil.
  - A manhole end must also open into the pit's inner plan.
- **Grading:**
  - Walk each drain network from its outlet (a priority list per system: downstream structure first).
  - No segment runs uphill. Level segments meet the size's minimum slope.
  - Return in/out roles per structure for the nozzle checks: septic in on the inflow side and higher than out; trap heights by role; manhole outlet invert on the floor, no inlet below it.
- **Clashes by exact BVH overlap, not point sampling.**
  - Build slim tubes (r − 0.5 mm) from the read-back segments.
  - Overlap them with three solid groups:
    - hard: structure, carport slab, units, trim, roof, ceilings, devices, steps, plinth, wall concrete;
    - walls: brick, plaster, wall tile, paint. Allowed only for a riser in the chase window, or a level segment ≤ 0.25 m (a sleeve);
    - floors: allowed for risers only.
  - Point sampling at 3 cm on the skin missed thin crossings and let a corner sink 2 cm into an 8" pipe.
- **Into a structure:** a pipe may only enter at its own free end labelled with it, no deeper than the wall (manhole 0.10). An exemption measured from both ends of every segment silently exempted every short segment.
- **Pipe to pipe:** surface gap ≥ 1.5 cm, except segments sharing a node. A short jog between two parallel runs can make neighbours 1.2 cm apart; lengthen the jog.
- **Structures:**
  - Site boundary first. The boundary, the public drain's side and its level are the user's answers in the
    ใบสเปกบ้าน; with none, stop and ask. Another house's plot line and drain level are not a default (N02 borrowed
    them and laid the main 1.34 m off the wall).
  - Then the mesh-tree overlap with the house, and no two overlapping (except each on its pad).
  - Then symbols and sizes, on both axes for pits.
- **Devices:** one per drawn place, ±1 cm, on its system's pipe (`DIM_SN_DEV_AT`).
- **Give every assert message a unique `[tag]`.** Let `must_fail` match the tag. Duplicate messages made the named-reason count and the coverage count lie.

## Sanitary ware and counters (ST17)

- Plain boxes are enough: the BOQ counts sets. Place bath pieces by (x along the wall, out from the tile face, height over the floor).
- **Bathroom layout (the user, 27 Nov 69):** from the door you meet the basin first, then the WC, then the shower at the far
  end. The shower's wet zone is the end strip of the floor 2–3 cm under the dry part (NA-42: 3 cm, 0.90 m wide, the drain
  0.10–0.20 off a wall and clear of the slab's ledges). Fixture centres on round 5 cm spacings from the grid line (a column
  on that wall) or the plaster face (a bare wall), as the drawings dimension them; the basin set clear of the door's swing.
  The shower's valve and head take their heights from the wet floor. If the floor build-up over the beams cannot take the
  drop, raise the dry floor rather than notch the beams (NA-42: dry +0.41 on a 3 cm screed, wet +0.38, the bath ceiling kept
  under the services: 2.57 over the dry floor).
- **Check each piece against what it serves:**
  - the WC outlet on its soil riser;
  - the basin on its counter, with exactly one waste riser under it;
  - each CW stub held by exactly one piece of A-12's kind (back face on the stub end);
  - grates on floor-drain risers.
- Kitchen counter:
  - Snap it to the tile faces: E-25's walls are drawn 2 cm off the model's.
  - Notch it round a corner column.
  - Keep the top under the window sill.
- **Clearance by exact overlap** of each box shrunk 0.5 mm. A 3×3×3 point grid missed a towel rail pushed into a door frame.
- **BOQ lines the template lacks** (floor tap, soap dish, sink) go to the owner, with counts.

## The leftovers (ST18)

- **Insulation:** check ST08 before calling it a gap. SS-02's ceilings already carried wool. "Foil under the battens" is a template line the drawings didn't ask for.
- **Termite (A-02 piped system, no layout):**
  - The system is the user's answer in the ใบสเปกบ้าน, asked before ST03: none, piped, soil treatment only, or
    another, with its product. A piped system puts ST03b in the stage plan straight after ST03: ST03's session ends
    by naming ST03b as the next stage, never ST04. A sleeve for a lead pipe through a beam is cast with the beam
    at ST03.
  - Lay a ring in each crawl-space cell, from the cells' clear plans between beam faces. A slab outline includes the beam, and a ring there cuts the plinth.
  - The BOQ line is the area: the beam outline plus the porch.
  - Site order: the pipes go in after the ground beams and before the ground floor; the injection heads go on after the base plaster. So build the rings, their lead pipes and the area piece as their own stage `<PROJ> ST03b Termite Pipes`, after ST03 and before ST04. ST18 keeps the injection heads and reads each lead pipe's end from the pipes already laid.
  - At ST03b the fill, the sanitary pipes and the door aprons are not built yet. Take the ring level from the fill level ST04 will build, and let ST18's checks measure the rings against the finished house (the fill, the pipes of ST16, the aprons).
- **Skirting** (a piece of ST11, the contract's `skirt` row, built there after the floor finish; its rule is kept
  on this page, and ST18 only checks that the BOQ has its line):
  - Lay a strip on every bottom edge, at the house floor, of the last interior paint film built so far (coat 1 at
    ST11), standing off it by coat 2's film step so ST13's film does not sink into it. It then stops by itself at doors, tile and counters.
  - Check every painted foot along its length, and every strip on paint. A room-rect ray sweep false-alarmed through a protruding column.
  - Corners and ends (N02, after the user's picture): an inside corner butts one strip against the other's face; an
    outside corner (a column proud of the wall) runs one strip past to cover the other's end, so a column's short
    returns get their strips too (never drop a piece for being short: the 5 cm sides are exactly those); a strip
    stops flush at a door frame and at a counter's end, and never crosses an open side between two rooms.
  - The check reads the wall feet from the model (the paint or plaster faces at floor level), not from the list of
    room sides the builder laid along: built on that list, it passed five wrong runs.
- **Flashing where a lean-to roof meets a wall:**
  - Use straight L pieces. Lift the lap over every crest under its whole footprint, and compare the lap to the crest at the same point.
  - The upstand goes on the outermost finish found by ray: no paint above the carport ceiling, so plaster there.
  - Its top stays under the wall band.
- **Ceiling hatch:** under a board, with a box-to-box gap ≥ 0.40 to every light. The first spot by LP1 was 6 cm from a light.
