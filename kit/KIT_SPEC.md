# House shell kit: shared numbers

Every kit generator (`generators/kit_*.py`) builds to these numbers, so the pieces snap together.
They match the Suburban House (`reference/suburban-house/HOUSE_SPEC.md`, `reference/suburban-house/HouseShell.py`).

## Grid and storeys
- 1 unit = 1 stud. Plan grid: **2 studs**. Wall module lengths: **2, 4, 8, 12, 16** (centre-line to centre-line).
- Wall base z = 0 is the top of the floor structure (slab / upper floor structure). The floor finish sits on top, 0.2 thick.
- Storey wall heights (base to the next floor structure / wall top):
  - **Ground: 15.2** (old house: slab top 1.0 → upper structure top 16.2; ceiling at 14.2 above base, 14 clear over the finish)
  - **Upper: 13.8** (16.2 → wall top 30.0; ceiling at 13.2 above base)
  - Single-storey garage: 13.0 (floor 0.6 → 13.6 ceiling); make height a parameter.
- Exterior walls **1.0 thick**, interior walls **0.6 thick**, centred on the wall line (y = 0 in the piece).
- Exterior face = **-Y** (siding), interior face = **+Y** (plaster). Interior walls: plaster both sides.

## Openings (cut in the wall pieces, filled by the opening pieces)
- Window opening: **sill 3.0 above the wall base, 7.0 tall**. Widths **4, 6, 8**; picture window = two 8 units.
- Interior door opening: **6 wide × 9 tall** from the wall base (the finish floor is 0.2 up, so 8.8 clear).
- Front door opening: **7 × 10**. Front door with sidelights: **12 × 10** (in a 16 wall).
- Garage window opening: **5 × 4**, sill 4.4 above the garage wall base (in an 8 garage wall).
- Over-counter kitchen window opening: **6 wide × 5.6 tall, sill 4.4** above the wall base (head 10.0 like the others;
  0.6 above the 3.6 counter surface, i.e. 3.8 above the wall base). Wall `ExtWallWin6CounterG` (8 long, ground storey),
  unit `WindowOverCounter6` (double-hung, no interior apron, same casings and stool as WindowDH6).
- Sliding patio / balcony door opening: **12 wide × 9 tall**.
- Garage door opening: **26 wide × 11 tall** (garage wall height param).
- Openings are centred along the wall piece. Standard pairings: window 4/6 in an 8 wall, window 8 in a 12 wall,
  door 6 in an 8 wall, front door 7 in a 12 wall, slider 12 in a 16 wall, garage door 26 in a 30 wall.
- Window / door units fill the opening exactly in plan (frame depth = wall thickness) and their casing trim laps
  0.35 onto each wall face, so the cut edge of the wall is never visible.

## Pivots and facing
- Every piece: bottom centre (library default), front (exterior / street side) = -Y.
- Wall pieces: the bbox is centred on the wall line (siding lies within the 1.0 thickness), so pivot = wall line at base.
- Window / door units: pivot = bottom centre of the **opening** (place at the wall line, z = sill or base).
  If the bbox centre differs from the opening centre, give the offset in the notes.

## Looks (style A, no Roblox texture materials)
- Lap siding: real board courses ~0.8 exposure with a shadow butt edge (`siding` / `siding_sh`), white corner boards.
- Plaster interior (`plaster`, recoloured per room in Studio), white baseboard 0.6 tall (`trim`) on interior faces.
- Brick foundation band as geometry courses (`brick` + `mortar`), roof shingles as course geometry (`roof`, `ridge`).
- Shell swatches are in `_core/palette.py` under "house shell kit".

## Cleaning parts
- Window panes: one `<Asset>_CleanGlass` per pane (windows are wiped from both sides).
- Floors: the walkable top of each floor tile is `<Asset>_CleanFloor` (vacuum areas).
- Porch, garage floor, balcony deck: `<Asset>_CleanSurface` (pressure washing).

## Collision
- Plain walls, floors, ceilings: Box.
- Pieces with a walk-through opening (door walls, garage door wall, porch with steps): **PreciseConvexDecomposition**.
- Window glass, trim, gutters, small detail: non-colliding where thin (see `no_collide` in gen_bath.py).

## Placing in Studio
- Notes give offsets in Blender space. Roblox model-local: X = −(Blender x), Y = Blender z, Z = Blender y; local −Z (LookVector) is the exterior side.
- Opening units are re-pivoted to their bbox bottom centre by the installer. Opening pivot = asset pivot + offset, so **place the asset at opening − offset** (in the unit's own rotated frame: `CFrame.new(opening) * CFrame.Angles(0, yaw, 0) * CFrame.new(-offset)`). Offsets:
  windows, WindowOverCounter6 included (0, +0.70, 0); shutters (0, −0.10, +0.59); interior doors (0, 0, +0.04); front doors (0, 0, +0.14);
  exterior door (0, 0, +0.07); cased opening and slider (0, 0, 0).
- Chaining walls: pivots are bbox centres, so the next pivot = previous + (L1 + L2) / 2.
- Ceiling tiles: bottom at 14.1 (ground) / 13.1 (upper) above the wall base, so the top touches the upper slab.

## Lobby-height interior walls and tile wainscot (Big Boy Movies)
- `IntWall4L`, `IntWall8L`, `IntWall16L`: interior walls **18 tall** (theater lobby / concessions / box office ceiling 18),
  same build as `IntWall*G` (0.6 thick, plaster `_PlasterFront` / `_PlasterBack`, baseboards). `IntWallDoorL`: 8 long
  with a centred **4.5 wide × 9 tall** door opening (3 ft door) from the base; baseboards stop 0.35 from the opening.
  Back-of-house and restroom walls (15 tall) use the ground-storey `IntWall*G` pieces.
- `TileWainscot4`, `TileWainscot8`, `TileWainscot16`: restroom tile lining for an interior wall face. **Wall pivot**
  (centre of the back face): put the back face on the plaster face (0.3 off an interior wall line), bottom at the wall
  base, i.e. pivot 3.1 above the wall base. 6.2 tall (6 above the 0.2 floor finish), 0.15 deep (the cove toe reaches
  0.32 but only below the floor finish). White 0.8 tiles, 0.04 grout joints, grey sanitary cove (to 0.6) and bullnose
  cap (5.4 to 6.2). It hides the wall's baseboard. Chain on the length like walls; joints sit on a 0.8 grid from each
  piece end, so runs line up. Free ends show the grout bed: end runs at a corner or a door casing.

## Balcony rails
- `BalconyRail7p5`, `BalconyRail8`, `BalconyRail12`, `BalconyRail15`: length = post centre to post centre, a post on
  each end (0.5 square, cap to 3.82), top rail 3.6, stand on the deck top. Chain them on the post centres: the end posts
  of neighbouring runs coincide (identical geometry, so no visible z-fight). `BalconyA` (30 × 7.5): 15 + 15 along the
  front edge, 7.5 on each end.

## Office kit (`kit_office.py`, category `OfficeKit`)
For the Office Tower floor. Same approach as the house kit (wall line y = 0, exterior / front = -Y, pivot = bottom
centre on the wall line), but **ceiling 14** above the base (z = 0 = walkable floor top) and a **4-stud grid**.
- `CurtainWallBayA` 4 x 14 x 0.6: mullion on the -X edge only; chain every 4 along +X. Sill 0-0.6, vision glass
  0.6-12.1 (`_CleanGlass`, both sides), head transom 12.1-12.9, spandrel, top rail to 14.
  `CurtainWallBayCornerA` 0.7 x 0.7 post on the corner point. `CurtainWallGateA` replaces 3 bays (12 wide): van
  opening 10.5 x 10.6, short glass above. `CurtainWallPanelLooseA` 4 x 11.5 removed pane (lean it ~6 deg).
- `CurtainWallBayTallA` 4 x 18 x 0.6 (theater lobby storefront, ceiling 18): same bay and chaining, with a door-head
  transom 9.9-10.5 splitting the glass (lower 0.6-9.9, upper 10.5-16.1, both `_CleanGlass`), head transom 16.1-16.9,
  spandrel, top rail to 18. `CurtainWallBayCornerTallA` 0.7 x 0.7 x 18 corner post.
- `PartitionWallA` 4 x 14 x 1.0 (paint `_PaintFront` / `_PaintBack`, 0.5 dark cove base). `PartitionDoorwayA` 6 wide
  with a 4 x 9 opening and hollow-metal frame (clear 3.8 x 8.9): put `OfficeDoorA` / `StairDoorA` at doorway-local
  Blender (0, -0.325, 0) (StairDoorA: see its notes for the exact y), hinge on -X, swings to -Y.
- `GlassPartitionA` 4 x 14 (glass `_CleanGlass`, frosted band 3.5-4.6); `GlassDoorA` 3.8 x 9 in a 4-wide gap.
- `CeilingGridTileA` 4 x 4 x 0.3, pivot at the ceiling height (14); walls and curtain wall stop at 14 under it.
- `ElevatorDoorsA` (9 x 12 surround, place in front of the core wall, offset in notes), `ElevatorCallPanelA` and
  `ExitSignA` (wall pivot).

## Cinema kit (`kit_cinema.py`, category `ShellCinema`)
For the Big Boy Movies theater. Wall line y = 0, exterior / front = -Y, pivot = bottom centre on the wall line, 2-stud
grid, lengths 4 / 8 / 16.
- **Brick walls** `CinemaBrickWallLobby4/8/16` (15.4 tall) and `CinemaBrickWallAud4/8/16` (25.4 tall), 1.0 thick.
  Brick module 2.0 × 1.0 (face 1.86 × 0.90, relief 0.06 proud), running bond anchored at each piece's -X end, a 0.4
  plinth then 15 courses (lobby) / 25 (auditorium), so both heights line up. Inside face is dark plaster. Exterior
  parts `_CleanBrick`, `_CleanMortar`, `_CleanPlinth`, `_CleanQuoin` (pressure wash).
- **Corners** `CinemaBrickCornerLobby/Aud` (2 × 2): corner point = pivot + (+0.4, -0.4) in Blender x/y; turn -90°
  for the left-hand corner.
- **Broken wall** `CinemaBrickWallBroken` 24 wide (auditorium height): hole centred, ~20 wide at the floor, top at 17.4.
  Fill the rest of an 80-long back wall with 16 + 16 + 16 + 8. `CinemaLooseBrick` 1.86 × 1 × 0.92 for scattering.
- **Dividing wall** (black, 25.4 tall): `CinemaDivWall8/16`, `CinemaDivWallDoor12` (8.0 × 8.4 clear opening).
- **Ceilings** `CinemaCeilingLobby8`, `CinemaCeilingAud8` and `CinemaRoofSlab8`: pivot at ceiling height (lobby 15.8,
  auditorium 25.8).
- **Floors** `CinemaFloorMarble8` (8 × 8 panel of 2 × 2 tiles, cream / dark-green checker that carries across panels;
  `_CleanFloor` + `_CleanFloorDark`), `CinemaMarbleTile` 3 × 2.9 for patching, `CinemaFloorCarpet8/4`,
  `CinemaCarpetBorder8` + `CinemaCarpetBorderCorner`.
- **Stepped floor:** `CinemaRiserRow{A-H}{8,16}`, tread 3.8 deep, rise 0.7 per row. Tread tops A 0.2, B 0.9, C 1.6,
  D 2.3, E 3.0, F 3.7, G 4.4, H 5.1; row k sits 3.8·k behind row A; each piece runs from z 0 up to its tread. Across
  the 78-wide room: aisle 3 + rows 72 (16 × 4 + 8) + aisle 3. `CinemaAisleStep{A-H}`: two 0.35 steps per row, each
  1.9 deep, gold nosings and an amber neon slot. Seats (`gen_cinema_seats`) sit 2.76 apart (2.10 seat + 0.66 armrest).
- **Stage** 9 × `CinemaStage8` (8 × 14 × 3); `CinemaStageLip8` pivot 0.2 in front of the stage face.
- `CinemaAcousticPanel` 8 × 17 (wall pivot), `CinemaAisleLight8` (end to end).

### Cinema v2: single-screen theater (2026-12-14)
Lobby / concessions / back of house walls **18** tall, auditorium **42**. Same wall line, pivots, brick module and course
grid as above, so v2 pieces chain with each other at (L1 + L2) / 2.
- **Brick walls** `CinemaBrickWall18x4/8/16`, `CinemaBrickWall42x4/8/16`: 0.4 plinth, 17 / 41 courses, then a 0.6
  stone coping band to the wall top. **Corners** `CinemaBrickCorner18/42`: placed exactly like `CinemaBrickCornerLobby`
  (corner point = pivot + Blender (+0.4, -0.4)).
- **Door walls** `CinemaBrickWall42Door12` (9 × 9 opening) for `CinemaExitDoors9`, `CinemaBrickWall18Door8` (4.5 × 9)
  for `CinemaExitDoor`. Bricks are cut clean at the opening; the door casing laps 0.35 over the cut.
- **Screen wall** `CinemaBrickWallBroken42` 24 long: van hole centred, 20 between joints at the floor (~16-17 clear past
  the broken bricks), top 13.4. Rest of the screen wall: `CinemaBrickWall42x16 / x8`.
- **Dividing walls** (42, plaster both faces as `_PaintFront` / `_PaintBack`): `CinemaDivWall42x8/16`,
  `CinemaDivWall42Door12` (bare 9 × 9 opening for `CinemaAudDoors9`), `CinemaDivWall42Port8` (2.5 × 1.5 port opening,
  sill 4.0, for `CinemaProjectionPort`; booth = +Y).
- **Door units** fill their opening in plan (frame depth = the 1.0 wall, casings lap 0.35 on both faces). Put the unit
  at the door wall's pivot, then shift it along its own local Z by the offset in its notes (the bbox is not centred on
  the wall line because of the pulls / threshold): `CinemaAudDoors9` local Z −0.064, `CinemaExitDoor` and
  `CinemaExitDoors9` local Z −0.095. Leaves swing to Blender −Y (LookVector side): face −Y toward the corridor for
  the auditorium doors (push bars face the seats) and toward the outside for the exits. Leaves are separate parts
  (`_LeafL*`, `_LeafR*` or `_Leaf*`, plus `_CleanGlassL/R` on the auditorium doors); hinge axes are in the notes.
- **Projection port** `CinemaProjectionPort`: wall pivot (back face = booth side). In `CinemaDivWall42Port8` put its
  pivot at wall-local Blender (0, +0.76, +5.62) = Roblox local (0, 5.62, +0.76).
- **Stadium seating** (tread 11, rise 1.6, row k sits 11·k behind row A): the floor in front of row A is
  `CinemaFloorCarpet8/4` (top 0.2). `CinemaRiser11{A-F}{8,16}` tread tops A 1.8, B 3.4, C 5.0, D 6.6, E 8.2, F 9.8
  (1.6 per row above the carpet, so the top seat row is 9.8). Top walkway behind row F: `CinemaRiser11Walk8/16`
  (9.8, no nosing). Every piece runs from z 0 to its tread.
- **Aisle** `CinemaAisleFlight11{A-F}` 3 wide × 11 deep: four 2.75 × 0.4 steps from the row in front (floor 0.2 for A)
  up to its own row; the last step lands level with the row. Place each flight at the **same y as its row**, beside it;
  flights chain every 11 in y. Wider aisle: flights side by side every 3 in x.
- **Handrail** `CinemaAisleRail11`: one per flight, pivot at the flight's x (± offset, e.g. ±1.1 for a side rail) and y,
  z = the flight's base level (0.2 for A, +1.6 per row). Six chain seamlessly (+11 y, +1.6 z); posts every 5.5.
- **Stage** `CinemaStage10x8` 8 × 10.5 × 3 (front lip: `CinemaStageLip8` unchanged, pivot 0.2 in front of the stage
  face). Beside the van hole: `CinemaStageBroken` (smashed +X end) and `CinemaStageBrokenMirror` (smashed −X end); they
  include their own torn lip, so their 8 × 10.5 cell centre = pivot + Blender (+0.03 resp. −0.03, +0.20).
