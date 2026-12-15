# Suburban House — shared build spec (v1, 2026-12-13)

Replaces `Workspace.Map.SampleHouse`. Three Blender scripts build it in parallel, then it is
assembled and tagged in Studio. **Every worker must follow this file exactly** so the parts line up.

## Units, axes, origin (all three scripts)
- 1 Blender unit = 1 stud (avatar ~5 studs tall, 1 stud ≈ 0.28 m). Z up.
- **Front of the house (street side) = −Y.** +X = right when standing in the street looking at the house.
- Origin (0,0,0) = lot origin on the ground (top of the baseplate). Model everything in place at
  these world coordinates. **Never recentre** objects or the export.
- Each script: `D:/blender.exe --background --factory-startup --python <Script>.py`, writes
  `<Name>.blend`, `<Name>.glb` (meshes only, +Y up export default is fine), `<Name>_parts.json`
  (object name → world bbox min/max + tri count), one palette PNG, and review renders.
- Colours: **one palette texture per script**, every face UV'd to a palette cell (copy the pattern
  from `Assets/Van/Van.py`: `PAL` dict of role → (hex, Roblox material hint)). Put the material hint
  in `_parts.json` too.
- Every object is a separate mesh with a unique, meaningful name. Apply all transforms before
  export. No object over 10,000 triangles (split if needed). Closed solids, no inside-out faces.
- **Collision-critical pieces are simple boxes**: every wall segment, floor slab, ceiling, stair
  step, slab and lawn is its own axis-aligned box object (no boolean holes; build openings by
  leaving gaps between segments + separate lintels/sills).

## Heights
| Thing | Z |
|---|---|
| Ground (baseplate top) | 0 |
| House foundation / slab | 0 → 1.0 |
| Ground-floor finish top (floors, carpets) | **1.2** (finish objects 1.0 → 1.2) |
| Ground-floor ceiling | 15.2 (14 clear) |
| Upper floor structure | 15.2 → 16.2 |
| Upper-floor finish top | **16.4** (finish objects 16.2 → 16.4) |
| Upper ceiling | 29.4 (13 clear) |
| Roof | above 29.4 (eaves overhang 2) |
| Garage floor top (concrete) | 0.6 (single storey, ceiling 13.6, gable roof above) |
| Doorways | 6 wide × 9 tall (front door 7 × 10). Interior doors: frames + leaf swung open flat to a wall |
| Ground windows | sill Z 4, top Z 11 (7 tall) |
| Upper windows | sill Z 19, top Z 26 |
| Walls | exterior 1.0 thick, interior 0.6 thick, centred on the grid lines below |

## Footprint (X range, Y range)
- **Main house (2 storeys):** X −36 → +44, Y −10 → +46 (80 × 56).
- **Garage (1 storey, attached left):** X −70 → −36, Y −10 → +30. Front sectional door X −66 → −40 (26 wide, 11 tall), drawn **open** (rolled up inside, so cars/players walk in). Door to the laundry/mudroom in the shared wall at X −36, Y +14 → +20.
- **Front porch (shell):** X −10 → +18, Y −20 → −10, concrete slab top Z 1.0, 2 steps down to the walkway at Y −20, roof on 2 posts.
- **Rear balcony (shell):** off the master bedroom, X +6 → +36, Y +46 → +54, deck top Z 16.4, railing 3.5 tall, on posts.

## Ground floor rooms (finish top Z 1.2)
| Room | X | Y | Floor | Notes |
|---|---|---|---|---|
| Office / den | −36 → −8 | −10 → +12 | Wood | door to foyer; front + side windows |
| Foyer / entry | −8 → +12 | −10 → +12 | Slate tile | front door centred X +2 on the Y −10 wall |
| Living room | +12 → +44 | −10 → +14 | Wood | front picture window (2 panes) + side window |
| Laundry / mudroom | −36 → −22 | +12 → +24 | Tile | door to garage (X −36), washer/dryer/sink |
| Half bath | −22 → −12 | +12 → +24 | Tile | toilet, vanity + mirror |
| Pantry | −12 → −4 | +12 → +24 | Wood | shelving |
| Hall | −4 → +12 | +12 → +24 | Wood | links foyer to great room |
| Stair hall | +12 → +44 | +12 → +24 | Wood | **stairs** along the wall at Y +12.3 → +17.0, X +12 → +33, rising toward +X (living room is Y −10 → +12) |
| Kitchen | −36 → −2 | +24 → +46 | Tile | L-counter on back + left walls, island, fridge, range + hood, sink under back window |
| Dining | −2 → +18 | +24 → +46 | Wood | open to kitchen + family; **sliding patio door** X +2 → +14 on the back wall |
| Family room | +18 → +44 | +24 → +46 | Wood | sectional + TV; back + side windows |
Open plan: kitchen / dining / family share one space (no walls between them, just a ceiling beam).

**Stairs** (v2, 2026-12-14: open gallery): 16 risers of 0.95, tread 1.3, 4.7 wide (Y +12.3 → +17.0), bottom step at X +12, top at X +33,
arriving on the upper landing. Separate box per step (top face carpet colour). Handrail on the open side.

## Upper floor rooms (finish top Z 16.4)
| Room | X | Y | Floor | Notes |
|---|---|---|---|---|
| Bedroom 2 | −36 → −4 | −10 → +12 | Carpet | 2 front windows + side window |
| Bathroom 2 | −4 → +12 | −10 → +12 | Tile | tub/shower, double vanity + mirror, toilet; 1 front window |
| Bedroom 3 | +12 → +44 | −10 → +12 | Carpet | 2 front windows + side window |
| Upper hall / landing | −36 → +44 | +12 → +24 | Wood | **open gallery**: stair opening X +12 → +33, Y +12.3 → +17.3 runs to the bedroom wall; one railing on the hall side, walkway 6.1 wide |
| Master bath | −36 → −14 | +24 → +46 | Tile | tub, shower, double vanity + mirror, toilet; back window |
| Walk-in closet | −14 → −2 | +24 → +46 | Carpet | rails + shelves |
| Master bedroom | −2 → +44 | +24 → +46 | Carpet | **sliding door to balcony** X +14 → +26 on the back wall, 2 back windows, side window |

## Windows (shell)
Every pane of glass is its **own box object** named `Glass_<Room>_<N>` (thickness 0.2, centred in the
wall). Frames/mullions/sills are separate objects. Ground windows: sill Z 4 → top Z 11. Upper: Z 19 → 26.
Widths 6–8 (living picture window 2 × 8). Patio door + balcony door: two sliding glass panels each
(`Glass_PatioDoor_1/2`, `Glass_BalconyDoor_1/2`), overlapped like real sliders, frame 9 tall.
Put a window in every exterior wall stretch of every room listed above (bathrooms frosted colour).
Garage: 2 small windows on its left wall.

## Exterior style
Two-storey suburban colonial-ish: horizontal lap siding (light sage `B8C4B0` or warm white), white trim,
dark grey asphalt roof (hip roof on the main house, gable on the garage), gutters + downspouts,
black shutters on front windows, front door navy, brick-faced foundation band 0 → 1.0 + chimney
on the right gable optional. Interior walls warm white, ceilings white, baseboards white.
Openings must read clearly from first person (no tiny windows, no cramped halls; halls ≥ 8 wide).

## Yard / site (yard script)
| Piece | X | Y | Notes |
|---|---|---|---|
| Street (asphalt) | −110 → +90 | −92 → −70 | yellow centre dashes, top Z 0.15 |
| Curb | −110 → +90 | −70 → −68 | top Z 0.45 |
| Sidewalk (concrete) | −110 → +90 | −68 → −62 | top Z 0.3 |
| Driveway (concrete) | −68 → −38 | −62 → −10 | top Z 0.3, ramps up to garage floor 0.6 in the last 2 studs; apron cut in the curb |
| Walkway (concrete) | 0 → +6 | −62 → −20 | to the porch steps, plus a branch to the driveway at Y −30 |
| Front lawn left | −38 → 0 | −62 → −20 | grass, top Z 0.2 |
| Front lawn right | +6 → +60 | −62 → −20 | grass, big shade tree at (+34, −40) |
| Front flower beds | −38 → −10 and +18 → +60 | −20 → −10 | mulch beds + shrubs + flowers along the house (the porch fills X −10 → +18) |
| Right side yard | +44 → +60 | −10 → +46 | grass + stepping stones |
| Left side strip | −80 → −70 | −62 → +80 (whole left edge) | gravel/grass beside the garage; trash + recycle bins at (−75, +10) and (−75, +16) |
| Back patio (pavers/concrete) | −20 → +30 | +46 → +64 | top Z 0.3; table + 4 chairs + umbrella, grill |
| Backyard lawn | −70 → +60 | +46 → +80, plus X −70 → −36, Y +30 → +46 behind the garage | grass (patio cut out), shed (−66, +68) 10 × 8, garden beds along the back fence, 2 trees |
| Fence | perimeter X −80 / +60, Y +80, back to the house corners; 6 tall wood privacy fence, gate on the right side yard |
Nothing overlaps the porch (X −10 → +18, Y −20 → −10) or the house/garage footprints. Mailbox at (+10, −64).
Lawns and slabs are flat boxes (top faces at the Z above) — they are cleaning surfaces.

## Cleaning surfaces — naming contract (Studio tags these by name)
Objects whose name starts with `CA_` become cleaning areas. Format `CA_<Type>_<Name>`:
- Dust only on carpets (user, 2026-12-14): `CA_Vacuum_<Room>` only for carpeted room floors (box 1.0 → 1.2 or 16.2 → 16.4); hard floors are `Floor_<Room>` (no cleaning area).
  Every rug: `CA_Vacuum_<Room>Rug` (box 0.15 thick, sitting on the floor). Big area rugs may go under sofas, beds, chairs and tables; storage pieces and fixtures stay off them.
- Walls (`Wall_*`, `Stair_Skirt`) use `HouseWallAtlas.png` (per-room paint, wallpaper, subway tile), not the palette. Ceiling lights: `Light_Ceiling_<Room>` + `_Glow` (Neon + PointLight in Studio).
- `CA_Window_<…>` — not used; windows are the `Glass_*` objects above (Studio tags them).
- `CA_PressureWash_<Name>` — Driveway, Walkway, Sidewalk, Patio, Porch (shell), GarageFloor (shell).
- `CA_Leaves_<Name>` — FrontLawnL, FrontLawnR, SideYard, Backyard.
- `CA_Steam_<Name>` — every sofa/armchair **seat cushion and back cushion as its own box-ish object**,
  bed **top blanket** and pillows, dining chair seats, office chair seat. Seat tops flat.
- Trash spawn zones are added in Studio (invisible), not modelled.
- Bins to empty into (furniture script): `Bin_<Room>` pedal bins in kitchen, office, both bathrooms,
  half bath, laundry, and bedroom 2/3 — about 2.5 tall, 1.7 wide, pivot at the bottom centre.

## Who builds what
- **Shell** (`reference/suburban-house/HouseShell.py` → `HouseShell.*`): foundation, all floors (`CA_Vacuum_*`
  room floors), walls, ceilings, upper floor slab, stairs + railings, doors/frames, windows + glass,
  roof, gutters, porch (+`CA_PressureWash_Porch`), balcony, garage (+`CA_PressureWash_GarageFloor`, open door),
  baseboards, interior trim, chimney, exterior lights.
- **Furniture** (`reference/suburban-house/HouseFurniture.py` → `HouseFurniture.*`): everything inside rooms
  (incl. rugs `CA_Vacuum_*Rug`, steam cushions, bins, kitchen cabinets/counters/appliances, bathroom
  fixtures, beds, shelves, lamps, plants, TV, washer/dryer, garage workbench + shelves). Keep ≥ 1.5
  studs from walls/windows where furniture would block a window's inside face; nothing on rugs;
  leave a clear 6-wide path through every room; nothing inside the stair footprint.
- **Yard** (`reference/suburban-house/HouseYard.py` → `HouseYard.*`): everything outside the house footprint
  (street, curb, sidewalk, driveway, walkway, lawns, patio, beds, trees, shrubs, fence, shed,
  mailbox, outdoor bins, patio furniture, grill, street lamp).
Nobody models inside another script's area. If something is unclear, follow the spirit of a real,
roomy 4-bed suburban home and note the choice in the report.
