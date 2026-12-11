# ST19 and up: the house's own outside stages

Read when the facade image or the plan shows anything outside the shell that no standard stage builds: a deck, a front
stair, a pergola, slat screens or boxes, timber or stone cladding, planters, canopies, fences.
Worked out on N02 (8 ธ.ค. 69), where the stage was added after ST18 and the model had already been sent on to the
drawings without its front.

## Plan it at the start

- **The outside list is the scope** (the nuea.ai workflow, step 1): every piece the image shows, marked `build` or
  `leave out` by the user. At this stage's spec, read the image again and compare piece by piece. A piece you can see
  that the list lacks is a question to the user, never a default "not built".
- **The stage is in the house's stage plan before ST00**: `<PROJ> ST19 Front`; a second group (a back terrace, a
  fence) is `ST20 …`. The model is not finished, and the gate is not run, before the plan's last stage.
- **Settle who builds what before ST04 and ST11.** The porch floor finish and the front stair belong either to ST11
  (tiles on a slab, an RC stair) or to this stage (a deck on joists, a stair of another material). Built in both, the
  BOQ counts them twice (N02 took out ST11's porch tiles and a 5.2 m stair).
- **What it stands on is structure.** Posts, planter walls and stair footings get their footings and cast-in plates
  in ST01–ST02: list them in the ใบสเปกบ้าน. A footing added at this stage is checked against the footings and stubs
  already there (N02's planter footing hit two stubs and moved 5 cm).

## Spec (one round of questions, then the user approves)

- Per piece: material and product, sections, spacing, fixing, finish, and what it is fixed to.
- A size read off an image is *assumed* until the user confirms it.
- ระแนง, แผงไม้, ฟิน mean different pieces to different people: point at the piece in the image you mean.

## Build

- Names `FR_<piece>_<part>` (`FR_Deck_Boards`, `FR_Deck_Trim`, `FR_Stair_Conc`, `FR_Perg_Posts`, `FR_Box_Frame`, `FR_Fin_Rails`,
  `FR_Plant_Walls`), with the spec words every stage writes: `element`, `type`, `th`, and `count` / `length` / `area`
  on what is bought. Give its pieces type codes of the stage's own: a contract stage's `element` / `type` pair on a
  piece here (deck tiles as `tile` / `FL<n>`) is reported by `model_names.py` as that stage's words outside its stage.
- Real fixings: composite and timber are not welded to steel (angle cleats, or screws into a steel frame); board gaps
  are re-spaced when the last board would be a sliver; a rail held at one end is a cantilever: say so for the engineer.
- Every mesh of a stage numbered after 18 is drawn in the elevations and sections as it stands. Keep helpers and
  hidden parts out of the collection.
- nuea-ai-draftcad's floor and site plans draw the outside pieces `house-spec.json` lists under `outside`, each as the
  user wants it seen from above: `outline` (the whole piece's box: a deck's edge, a slat box), `each` (one box per mesh
  island: posts, planter walls built as separate islands) or `treads` (a stair's treads). A piece built here and not
  listed is left off the plans: add it to the file at this stage's spec step. A porch or deck with no ceiling board of
  its own (`outdoor` ceiling `none`) names its floor piece exactly (`FR_Deck_Boards`), and its edge is listed here as
  an outline (its trim, or the floor piece itself): DraftCAD draws the area's label from the floor, its edge from this list.

## Check

- Each piece against the image once more: count, side, extent (which window a screen covers, which side the stair is).
- Exact overlap against every earlier stage: slab, columns, walls, paint, tiles, and the pipes and tanks outside.
- Quantities from geometry against the spec's counts, both ways: a piece wrong, and a piece missing.
