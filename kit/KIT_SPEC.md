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
