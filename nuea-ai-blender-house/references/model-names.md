# Model names: what nuea-ai-draftcad reads from a construction model

The construction model that nuea-ai-blender-house builds stage by stage is read by nuea-ai-draftcad's export tools
by collection and piece name. This page is the contract between the two skills: a model whose names match it can be
drawn; a name missing here stops an export. The same copy ships with both skills (`references/model-names.md`), and
`scripts/model_names.py` checks a model against the tables below (it reads this page, so the page is the contract):

    Blender -b -Y <model>.blend -t 1 --factory-startup --python-exit-code 1 --python scripts/model_names.py

While the model is still being built, add ` -- --built` to check only the stages that exist (run it at every stage's
close; the command above, without it, after the last stage).

Build code writes these names; it never renames a piece the drawings already use. A house that needs a piece this page
lacks (a second storey, a C2 column) adds a row here and the tool that reads it in the same change.

Placeholders: `<PROJ>` the project code (the collection prefix) · `<grid>` a grid point (`B2`) · `<line>` a grid or
wall line (`A`, `LD`) · `<room>` a room code, the key of `rooms` in draw.json (`BED1`) · `<code>` an opening code and
its room (`D1_BED1`) · `<n>` a number or short tag · `<part>` any further name. Each stands for letters, digits and `_`.

Need: `always` = every house; `if carport` · `if wing` (a second roof wing with its own ridge) · `if valley` (two roofs
meet in a valley) · `if hip` (hip rafters) · `if ledge` (a ledge beam round a sunken bathroom slab) · `if ring` (a ring
bar round each footing mat) · `if short posts` (short posts on the rafters and the hips) · `if planks` (a precast plank floor on the
ground beams) · `if cast slab` (slabs cast on the beams with their own bars: bathrooms, a porch) · `if ground slab` (a slab cast on compacted fill) · `if wp sockets` (weatherproof
sockets) · `if outlets` (telephone or TV outlets) · `if hood` (a cooker hood point) · `if pump` (a water pump point) · `if tv` (a TV outlet with its own symbol) · `if ac` (an air-conditioner point)
= only a house that has one, and then
every row of that feature: once any of its rows is found the checker takes the house to have it. The floor is at
least one of `if planks` and `if ground slab` (both allowed): a house with neither stops. A piece is looked for in its stage's collection, and counts only for the most
specific row it matches (`AS_CW_Tube` is the carport plate, never an `AS_<line>_Tube`). One `<PROJ>` per `.blend`.
The export tools also read the spec on each piece's data (`element`, `type`, `th`): names find the piece, the spec says
what it is. Structure pieces (`struct_export`): the type drawn and scheduled (F1, P1, GB3 …) is the spec's `type`,
never read from the name; a rebar, tie or stirrup piece also carries `bar` (`DB12 SD40`), `dia_mm` and, when it repeats
along a length, `spacing` in metres; a concrete piece carries `grade`.

## Stage collections

All twenty, by these exact words; a stage with nothing in it (no exterior mouldings) keeps an empty collection.

| collection | read by |
|---|---|
| `<PROJ> ST00 Grid` | elev_export, elev_render (hidden) |
| `<PROJ> ST01 Footings` | elev_export, elev_render (hidden) |
| `<PROJ> ST02 Stubs` | elev_export, elev_render (hidden) |
| `<PROJ> ST03 Ground Beams` | elev_export, tidy |
| `<PROJ> ST04 Floors` | elev_export, elec_export, tidy |
| `<PROJ> ST05 Columns` | elev_export |
| `<PROJ> ST06 Walls` | elev_export, elev_render |
| `<PROJ> ST07 Roof` | elev_export |
| `<PROJ> ST08 Ceilings` | elev_export |
| `<PROJ> ST09 Primer` | elev_export (left out of the lines) |
| `<PROJ> ST10 Paint Coat 1` | elev_export (left out of the lines) |
| `<PROJ> ST11 Tiles Steps` | elev_export, elec_export, tidy |
| `<PROJ> ST12 Electrical` | elev_export, elev_render (hidden) |
| `<PROJ> ST12b Conduit` | elec_export |
| `<PROJ> ST13 Paint Coat 2` | elev_export (left out of the lines) |
| `<PROJ> ST14 Doors Windows` | elev_export |
| `<PROJ> ST15 Exterior Trim` | elev_export |
| `<PROJ> ST16 Sanitary` | sanitary_export |
| `<PROJ> ST17 Fixtures` | elev_export, elev_render (hidden) |
| `<PROJ> ST18 Extras` | elev_export, elev_render (hidden) |

## Pieces

| stage | name | need | what | read by |
|---|---|---|---|---|
| ST01 | `F<n>_<grid>_Conc` | always | footing concrete (`F0_CP<n>` under a carport post) | struct_export |
| ST01 | `F<n>_<grid>_Lean` | always | lean concrete under a footing | struct_export |
| ST01 | `F<n>_<grid>_Sand` | always | compacted sand under the lean concrete | struct_export |
| ST01 | `F<n>_<grid>_Rebar` | always | footing bar mat | struct_export |
| ST01 | `F<n>_<grid>_Ring` | if ring | ring bar round the mat | struct_export |
| ST02 | `P<n>_<grid>_Conc` | always | stub concrete (ตอม่อ) | struct_export |
| ST02 | `P<n>_<grid>_Bars` | always | main bars, each one line from the footing to the column head | struct_export |
| ST02 | `P<n>_<grid>_Ties` | always | stub ties | struct_export |
| ST03 | `GB<n>_<line>_Conc` | always | ground beam concrete | section_cut, struct_export |
| ST03 | `GB<n>_<line>_Bars` | always | ground beam main bars | struct_export |
| ST03 | `GB<n>_<line>_Stirrups` | always | ground beam stirrups | struct_export |
| ST03 | `J<n>_<part>_Conc` | always | beam joint over a stub, cast with the beams | struct_export |
| ST03 | `D<n>_<part>_Conc` | if ledge | ledge beam concrete | struct_export |
| ST03 | `D<n>_<part>_Bars` | if ledge | ledge bars | struct_export |
| ST03 | `D<n>_<part>_Long` | if ledge | ledge long bars | struct_export |
| ST04 | `FL_House_Planks` | if planks | precast floor planks | section_cut |
| ST04 | `FL_House_Topping` | if planks | topping on the planks | section_cut |
| ST04 | `FL_House_Mesh` | if planks | the mesh in the topping | struct_export |
| ST04 | `S1_<room>_Conc` | if cast slab | slab cast on the beams with its own bars (bathrooms, a porch) | section_cut, fixture_heights, struct_export |
| ST04 | `S1_<room>_Bars` | if cast slab | its bars | struct_export |
| ST04 | `GF<n>_<room>_Conc` | if ground slab | slab on compacted fill, one per area (house, bathroom, porch) | struct_export |
| ST04 | `GF<n>_<room>_Mesh` | if ground slab | its wire mesh | struct_export |
| ST04 | `GF<n>_<room>_Fill` | if ground slab | compacted fill under it | struct_export |
| ST04 | `GS_Conc` | if carport | carport slab on ground | elev_export, A-02, struct_export |
| ST04 | `GS_Bars` | if carport | its bars | struct_export |
| ST04 | `GS_Sand` | if carport | sand under it | struct_export |
| ST04 | `GS_Rib<part>` | if carport | its thickened edges | struct_export |
| ST05 | `C<n>_<grid>_Conc` | always | column concrete (type C0 or C1: the cuts read only these) | plan_cut, section_cut, struct_export |
| ST05 | `C<n>_<grid>_Ties` | always | column ties | struct_export |
| ST05 | `C<n>_<grid>_Plate` | always | steel plate on the column head | struct_export |
| ST05 | `C0_CP<n>` | if carport | carport column | elev_export |
| ST06 | `WL_<line>_Brick` | always | brick wall | plan_cut, section_cut, elev_export |
| ST06 | `WL_<line>_Conc` | always | wall posts, lintels and ties (one mesh per wall) | plan_cut, section_cut |
| ST06 | `WL_<line>_PlLow` | always | plaster, lower part | plan_cut, section_cut |
| ST06 | `WL_<line>_PlHigh` | always | plaster, upper part | plan_cut, section_cut |
| ST06 | `WL_<line>_Rev` | always | plaster return round an opening | section_cut, elev_export |
| ST06 | `CP_<part>_Plaster` | always | column plaster | plan_cut, section_cut |
| ST06 | `SM_<part>` | always | corner beads | section_cut, elev_export |
| ST06 | `AS_<line>_Tube` | always | wall plate | elev_export |
| ST06 | `CP_CP<n>` | if carport | carport column plaster | elev_export |
| ST06 | `AS_CS_Tube` | if carport | carport plate, side | elev_export |
| ST06 | `AS_CW_Tube` | if carport | carport plate, wall side | elev_export, A-17 |
| ST07 | `RF_Bed` | always | the tile underlay: roof planes | roof_export |
| ST07 | `RF_Tiles` | always | tile courses | elev_export, section_cut |
| ST07 | `RF_Cut` | always | the roof shape the tiles are laid on | retile |
| ST07 | `RF_P<n>` | always | posts | elev_export, A-07, struct_export |
| ST07 | `RF_RM` | always | ridge beam, main roof | elev_export, A-07, struct_export |
| ST07 | `RF_RW` | if wing | ridge beam, wing | elev_export, struct_export |
| ST07 | `RF_BT_<part>` | always | battens (one mesh per roof plane) | section_cut, struct_export |
| ST07 | `RF_R_<part>` | always | rafters, one mesh each | struct_export |
| ST07 | `RF_S_<part>` | if short posts | short posts on the rafters | struct_export |
| ST07 | `RF_H<n>` | if hip | hip rafters | struct_export |
| ST07 | `RF_HS_<part>` | if short posts | short posts on the hips | struct_export |
| ST07 | `RF_V` | if valley | valley rafter | struct_export |
| ST07 | `RF_<part>` | always | every other roof-frame piece | elev_export, section_cut |
| ST07 | `RC_RM_<part>` | always | ridge caps, main roof | elev_export |
| ST07 | `RC_RW_<part>` | if wing | ridge caps, wing | elev_export |
| ST07 | `RC_<part>` | always | hip caps and the rest of the caps | elev_export, roof_export, section_cut |
| ST07 | `FS_<part>` | always | fascia | elev_export, section_cut |
| ST07 | `FA_<part>` | always | fascia angles | elev_export, section_cut |
| ST07 | `RF_ValleySheet` | if valley | valley sheet | elev_export, roof_export |
| ST07 | `RF_Sheets` | if carport | metal sheet roof | elev_export, roof_export, A-17 |
| ST07 | `RF_Gutter` | if carport | gutter | elev_export, roof_export, A-17 |
| ST07 | `RF_Pipe` | if carport | downpipe | elev_export, specs_export |
| ST07 | `RF_Foam` | if carport | sheet insulation | elev_export |
| ST07 | `RF_CP_<n>` | if carport | carport purlins | elev_export, A-17 |
| ST07 | `RF_CR_<n>` | if carport | carport rafters | elev_export, A-17 |
| ST07 | `RF_CS_<n>` | if carport | carport short posts | elev_export, A-17 |
| ST07 | `RF_P_C<part>` | if carport | carport extra plates | elev_export, A-17 |
| ST08 | `CL_<room>_Board` | always | one ceiling per room: its material gives the ceiling type | ceiling_export, elev_export, fixture_heights |
| ST08 | `CL_CARPORT_Board` | if carport | carport ceiling | elev_export, A-17 |
| ST08 | `CL_CARPORT_Frame` | if carport | carport ceiling frame | A-17 |
| ST10 | `PC_Ceil` | always | ceiling paint | elev_export (room ceiling levels) |
| ST11 | `TL_FL<n>` | always | floor tiles by type (`TL_FL2` the bathroom's) | elev_export, fixture_heights |
| ST11 | `TL_P2` | always | bathroom wall tiles | plan_furniture, fixture_heights |
| ST11 | `TL_Steps` | always | steps | site_export, tidy |
| ST11 | `TL_Apron` | if carport | carport apron | elev_export, site_export |
| ST12 | `EL_Lights` | always | lamps (one mesh) | elec_export |
| ST12 | `EL_Switches` | always | switches | elec_export |
| ST12 | `EL_Sockets` | always | sockets | elec_export |
| ST12 | `EL_SocketsWP` | if wp sockets | weatherproof sockets | elec_export |
| ST12 | `EL_Outlets` | if outlets | telephone and TV outlets | elec_export |
| ST12 | `EL_LoadCentre` | always | load centre | elec_export |
| ST12 | `EL_Heaters` | always | water heater points | elec_export |
| ST12 | `EL_Hood` | if hood | cooker hood point | elec_export |
| ST12 | `EL_TV` | if tv | TV outlet points (type TV) | elec_export |
| ST12 | `EL_AC` | if ac | air-conditioner points: the blank plate on its 2×4 box (type AC; the units are not read) | elec_export |
| ST12 | `EL_Pump` | if pump | pump point | elec_export |
| ST12b | `CD_Boxes` | always | conduit boxes (one mesh) | elec_export |
| ST14 | `UN_<code>_Frame` | always | each door and window: its frame | openings_export, tidy |
| ST14 | `UN_<code>_Glass` | always | window glass | openings_export |
| ST14 | `UN_<code>_Leaf` | always | door leaf (a door also needs `_Hinges` and `_Stop`) | openings_export |
| ST14 | `UN_<code>_Hinges` | always | door hinges | openings_export |
| ST14 | `UN_<code>_Stop` | always | door stop | openings_export |
| ST15 | `TR_Arch` | if carport | carport arch | elev_export |
| ST15 | `TR_Cornice` | if carport | carport cornice | elev_export, A-17 |
| ST15 | `TR_Posts` | if carport | carport post caps and bases | elev_export |
| ST15 | `TR_Soffit` | if carport | carport soffit board | elev_export |
| ST16 | `SN_S_4` | always | soil pipe 4" | fixture_heights |
| ST16 | `SN_W_2` | always | waste pipe 2" | fixture_heights |
| ST16 | `SN_V_2` | always | vent pipe 2" (VTR on the septic tank) | SN-33 |
| ST16 | `SN_AC_8` | always | asbestos-cement line out 8" (MH1 → MH2 → public) | SN-34 |
| ST16 | `SN_CW_12` | always | cold water ½" | fixture_heights |
| ST16 | `SN_Fit_S_4_elbow` | always | soil elbow 4" | fixture_heights |
| ST16 | `SN_Fit_W_2_elbow` | always | waste elbow 2" | fixture_heights |
| ST16 | `SN_Dev_ptrap` | always | P-trap | fixture_heights |
| ST16 | `SN_Dev_aav` | always | air admittance valve | fixture_heights |
| ST16 | `SN_Septic` | always | septic tank | SN-33 |
| ST16 | `SN_GreaseTrap` | always | grease trap | SN-33 |
| ST16 | `SN_MH1` | always | manhole 1 | SN-33, SN-34 |
| ST16 | `SN_MH2` | always | manhole 2 | SN-34 |
| ST16 | `SN_WaterTank` | always | water tank | SN-31 |
| ST16 | `SN_Pump` | always | pump | SN-31 |
| ST16 | `SN_PadPump` | always | pump pad | SN-31 |
| ST17 | `FX_Wc` | always | WC | plan_furniture, fixture_heights |
| ST17 | `FX_Basin` | always | basin | plan_furniture |
| ST17 | `FX_Counter` | always | bathroom counter | plan_furniture, fixture_heights |
| ST17 | `FX_Faucet` | always | basin tap | plan_furniture |
| ST17 | `FX_Grate` | always | floor grate | plan_furniture |
| ST17 | `FX_Shower` | always | shower | plan_furniture |
| ST17 | `FX_Spray` | always | spray hose | fixture_heights |
| ST17 | `FX_Stop` | always | stop valve | fixture_heights |
| ST17 | `FX_KitchenTop` | always | kitchen counter | plan_furniture, SN-31 |
| ST17 | `FX_Sink` | always | kitchen sink | plan_furniture, SN-31 |
| material | `M_Roof_CPAC` | always | tile material | retile |

Opening codes (`UN_<code>_*`, the `<code>` before the first `_` of an opening's name): `D<n>` for every door,
a sliding glass door too, and `W<n>` for every window; one code per size and make (E42's kitchen door is a `D2`, as the
bedrooms'); the codes run D1, D2 … and W1, W2 … with no gap (the user, 28 Nov 2026; DraftCAD `openings_lib.check_codes`
stops the door sheet otherwise).

Not on this page: `FUR_*` furniture, read from the furnished copy when there is one; the names draw.json picks for
`views.levels[].top`, which name pieces of this house; the picture crops of the structure sheets (S-21, S-22), which
still name the training house's pieces.

## Specs

The words on each piece's data that the drawings select by. A piece with the right name but another `element` or
`type` is not found: the sheet that needs it stops or leaves it out. `<n>` is a number; `type` codes not listed here are
free (the build's own schedule codes).

| piece | `element` | `type` |
|---|---|---|
| footing / stub / column concrete (`F…`, `P…`, `C…_Conc`) | `concrete` | `F<n>` · `P<n>` · `C0` / `C1` |
| lean concrete · sand · compacted fill | `lean_concrete` · `sand` · `fill` | the footing's or slab's type |
| footing bars · ring | `rebar` | `F<n>` · `F<n>_ring` |
| stub, beam, slab main bars · ties · stirrups · mesh | `rebar` · `ties` · `stirrups` · `mesh` | the member's type |
| ground beam · beam joint · ledge · ledge long bars | `concrete` (bars as above) | `GB<n>` · `J<n>` · `D<n>` · `D<n>_long` |
| cast slab (`S1_…`) · plank topping · planks | `concrete` · `concrete` · `plank` | `S<n>` · `PS` · `PS` |
| slab on fill (`GF…`) | `concrete` | `GF<n>` |
| carport slab · its ribs | `concrete` | `GS` · `GS_rib` |
| column head plate | `plate` | the column's type |
| wall plate · ridge beam · hip · valley · rafter · post · short post | `steel` | `AS` · `RG` · `HP` · `VL` · `RT` · `PS` · `ST` |
| carport rafters · purlins | `steel` | `CR` · `CP` |
| battens | `batten` | `RB` |
| roof tiles (`RF_Bed`) · carport sheet | `roof_tile` · `sheet` | free |
| floor / wall tiles · their bed | `tile` · `bed` | `FL1`… per floor type · `P2` bathroom walls |
| brick · plaster | `masonry` · `plaster` | `WL` · `PL1` |
| paint | `paint` | primer `PR1` walls · `PR2` ceilings in · `PR3` ceilings out · `PC1` walls in · `PC2` walls out · `PC4` ceilings · `PC6` ceilings out, only when they take another paint than `PC4` |
| skirting · ceiling insulation | `skirt` · `wool` | `skirt` · `CW` |
| ceiling board · frame · rods | `board` · `cline` · `rod` | `gyp` · `mr` · `smart` (the board's material: `M_Gypsum`, `M_GypsumMR`, `M_Smartboard`; its `th` gives the sheet size `1.20`) |
| fixtures (`FX_…`) | `fixture` | `wc` `basin` `counter` `faucet` `shower` `shvalve` `tap` `mirror` `paper` `spray` `grate` `rail` `soap` `stop` |
| kitchen counter (`FX_KitchenTop`) | `counter` | `kitchen` |
| sanitary pipes · fittings · devices | `pipe` · `fitting` · `device` | fittings: `<system>_…` · devices `gv` `gvnc` `cv` `meter` `fco` `aav` `ptrap` `fj` |
| sanitary items | `tank` · `pump` · `manhole` · `concrete` | `water` `septic` `grease` · `pump` · `mh` · `pad` |
| electrical points (`EL_…`) | free | `DL` `SW` `SO` `WP` `TEL` `LP` `WH` `HOOD` `PUMP` |
| conduit · flexible conduit | `conduit` · `flex` | free |

A concrete piece also carries `grade` (`St.240 ksc`: a cylinder strength in ksc). A bar, tie, stirrup or mesh piece
carries `bar`, `dia_mm` and, when it repeats, `spacing` (m).

nuea-ai-boq-takeoff takes its quantities from these specs alone: every piece that is bought or paid for carries its
product in `th` and, where its stage counts it, `count`, `length` (m) or `area` (m2); concrete, sand and bars are
measured from the geometry.
