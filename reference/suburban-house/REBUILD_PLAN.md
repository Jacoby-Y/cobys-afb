# Suburban House rebuild plan (v1, 2026-12-14)

Plan only: nothing is built yet. Back to `reference/suburban-house/HOUSE_SPEC.md` (the current house) · kit numbers: `kit/KIT_SPEC.md` · library: `Cleaning Contracts/Systems/Asset Library.md` · process: `level-design` skill.

**Goal (user, 2026-12-14):** rebuild the Suburban House from the shell kit and the asset library on the same lot, keep the old house in ServerStorage as a backup, fix the layout problems from `README.md` ("no doors in front of the walk way", "no fainting picture frames", "no room layouts that make no sense"), re-create every cleaning area and playtest each cleaning type. No Roblox texture materials (only real ground slabs: concrete, grass, mulch, gravel, asphalt).

## 0. Coordinates, metrics, grid

**Plan coordinates** are the HOUSE_SPEC ones (Blender lot space): x to the right when you stand in the street looking at the house, y toward the back, z up. Ground = 0.

| Plan | Roblox |
|---|---|
| x | X = −180 + x |
| y | Z = −30 − y |
| z | Y = z |
| facing S (toward the street, −y) | LookVector +Z → `CFrame.Angles(0, math.pi, 0)` |
| facing N (toward the back, +y) | LookVector −Z → yaw 0 |
| facing E (+x) | LookVector +X → yaw −π/2 |
| facing W (−x) | LookVector −X → yaw +π/2 |

Library models: clone, `PivotTo(CFrame.new(X, Y, Z) * CFrame.Angles(0, yaw, 0))`. Pivot = bottom centre, LookVector = the asset's front. Wall items (frames, mirrors, hood, uppers, hooks, lanterns, vanity lights) have the **wall pivot** (centre of the back face): place it on the wall face at the stated centre height. Opening units (windows, doors, sliders): `CFrame.new(opening) * yaw * CFrame.new(-offset)` with the KIT_SPEC offsets (windows (0, 0.70, 0), shutters (0, −0.10, 0.59), interior doors (0, 0, 0.04), front doors (0, 0, 0.14), exterior door / cased / slider (0, 0, 0)). Model-local X = −(Blender x) when reading kit notes.

**Metrics (match the old house and the kit; player about 5 studs tall):**

| Thing | Value |
|---|---|
| Plan grid | 2 studs. **Room lines on a 4-stud grid** from x −36 / y −10 so wood, tile and slate floor tiles (4 and 8) fit with no slivers |
| Ground storey | slab 0 → 1.0, floor finish 1.0 → 1.2, wall base 1.0, wall top 16.2, ceiling (tile bottom) 15.1, upper slab 15.2 → 16.2 |
| Upper storey | floor finish 16.2 → 16.4, wall base 16.2, wall top 30.0, ceiling 29.3, roof pivot 30.0 |
| Garage | slab top 0.6, wall base 0.6, wall top 13.6, roof pivot 13.6 |
| Walls | exterior 1.0 thick (inside face = line ∓ 0.5), interior 0.6 (faces = line ± 0.3) |
| Doors | interior 6 × 9 (8.8 clear over the finish), front 12 × 10 with sidelights, slider 12 × 9, garage 26 × 11 |
| Windows | sill 3.0 above the wall base (ground 4.0, upper 19.2), 7 tall, widths 4 / 6 / 8 |
| Paths | ≥ 4 studs clear everywhere a player walks (halls 6+), ≥ 4 in front of every door |
| Counters | kitchen 3.6 (top at 4.8 abs), vanities 4.1 incl. splash, seats ~1.6–1.9 |
| Rugs | 0.2 thick; furniture on a rug stands on the rug top (raycast it, never guess) |

## 1. Problems found in the current house and how the plan fixes each

Found by reading `Workspace.Map.SuburbanHouse` (Shell 455, Furniture 236, Yard 71, Posters 8, GalleryRail, WorkVan, TrashZones 6) with bounding-box, raycast and face checks. Plan coords in brackets.

### 1a. "Fainting" (floating) picture frames
| # | Node | Problem | Fix |
|---|---|---|---|
| F1 | `Posters.Poster_Office` | Stands **edge-on**, at right angles to the office's left wall, half of it through the wall into the garage (X −217.4..−213.4 at Z −26) | Every frame is a library `ArtFrame*/Poster*` placed with its wall pivot on a solid wall face, facing the room |
| F2 | `Furniture.Family_Art_Node` | Hangs **in the empty Stair Hall → Family opening** (inside `Door_StairGreat_Frame` X −159.6..−148.4): nothing behind it | Frames only on wall stretches with no opening within 0.6 of the frame edge (check 5.2) |
| F3 | `Furniture.Hall_Art2_Node` | Hangs inside the Foyer → Hall opening (`Door_FoyerHall_Frame`) | same |
| F4 | `Furniture.UpperHall_Art2_Node` | Hangs in Bedroom 2's doorway (`Door_Bedroom2_Frame`), touching the open door leaf | same |
| F5 | `Furniture.Office_Art_Node` | Behind the open office door: `Door_Office_Leaf_Node` lies on top of it | Door leaves rest in the room against an empty wall; no frame where a leaf rests |
| F6 | 27 other frames, mirrors, towel rings, hooks | All float 0.03–0.05 off their wall (raycast) | Wall pivot placed exactly on the face; check ≤ 0.02 |

### 1b. Doors in front of the walkway (doors and posts in walking paths)
| # | Node | Problem | Fix |
|---|---|---|---|
| D1 | `Door_Bedroom2_Leaf`, `Door_Bathroom2_Leaf`, `Door_MasterBedroom_Leaf` | Swung 180° **out into the upstairs hall** (lying on the hall side of the wall) | Every leaf opens **into its room** and rests along the room's side wall (doors sit at a room corner, hinge on the corner side) |
| D2 | `Door_GarageMudroom_Leaf` | Stands open 90° in the garage, in the path from the driveway to the mudroom | Garage door to the house swings into the mudroom (as the kit unit is built) and rests on the mudroom's back wall |
| D3 | `Door_MasterBath_Leaf` | Stands open in the middle of the master bath (X −200..−194 at Z −62) | Bath door at the room corner, leaf rests on the wall |
| D4 | `Door_Laundry_Leaf` | Stands in the laundry 0.7 from the utility sink and over the laundry rug | Mudroom door leaf rests on the pantry wall, clear of the rug |
| D5 | `Stair_Step_01` + `Door_HallStair_Frame` | The stair's bottom step sits **in** the Hall → Stair Hall opening: you walk through the doorway straight onto the stair, no landing | Hall and stair hall become one hall; the stair starts 15 studs past the foyer opening with a clear landing (x −4..11) |
| D6 | `Balcony_Post_L_Node` | Stands on the patio **7 studs straight out from the patio slider** (post X −174, slider X −178.8..−165.3) | Balcony moved over the master bedroom (x 11..41); posts clear the slider path (x −4..8) |
| D7 | `Door_Front_*`, walkway, `PorchA` | Front door (x 2), walkway centre (x 3) and porch centre (x 4) don't line up | Porch, front door, walkway, foyer opening, dining table and patio slider all on the x 2 axis |

### 1c. Room layouts that make no sense
| # | Node | Problem | Fix |
|---|---|---|---|
| L1 | `Door_Laundry_Frame`, `Door_HalfBath_Frame`, `Door_Pantry_Frame` | Laundry, half bath and pantry all open off the kitchen through **three doors in a row**; the toilet opens 6 studs from the island stools | Half bath opens off the hall; mudroom and pantry (cased, no leaf) open to the kitchen, which is where they belong |
| L2 | `Floor_Hall_Node`, `Floor_StairHall_Node` | Stair hidden: foyer → a 16 × 12 hall → narrow 7-wide "stair hall" corridor; the hall is a box with four openings | One hall (x −4..44) seen straight from the front door; stair rises to the right of the landing |
| L3 | `Kitchen_CounterBack/Sink` vs `Glass_Kitchen_1/2` | Counter top (4.8) and sink (5.9) are **higher than the window sill (4.0)**: the counter cuts across the glass | Open question Q2 (short over-counter window in the kit) |
| L4 | `Living_Armchair2_Frame` + `Living_FloorLamp2` | Occupy the same corner (overlap) | Placement tables with sizes; overlap check 5.3 |
| L5 | `Dining_Sideboard` | Touches the patio door frame and straddles the dining/family line | Sideboard on the hall wall of the dining room |
| L6 | `Bedroom2_Plant` | Stands partly in Bedroom 2's doorway | Doorway check 5.4 (nothing within 1 of an opening) |
| L7 | `Family_Sectional_Frame` | Backs up 2 studs from the side window (`Glass_Family_5/6`): the window can't be reached to wipe | Sectional faces the TV with 6.5 free behind it; nothing but low items within 3 of a window's inside face |
| L8 | `Living_Plant1`, `Family_Plant`, `Family_SideTable2` | Poke into the exterior wall (their down-ray lands on the outside water-table trim) | Pivot positions from wall faces + footprint |
| L9 | 13 pieces (dining table + 6 chairs, family sectional / coffee / side table, living sofa / coffee / side / sofa table / armchair) | Feet sunk 0.15 into the rug (placed on the floor, rug on top) | Furniture on a rug stands on the rug top (check 5.1) |

### 1d. Cleaning-area bugs found (fixed by the re-tag in section 4)
| # | Areas | Problem |
|---|---|---|
| C1 | `Glass_Bedroom2_5/6`, `Glass_UpperHall_1/2` (upstairs, left wall, `TwoSided = false`) | `Face` points **outside**, so the only cleanable side is out of reach |
| C2 | 13 of 14 back cushions (`CA_Steam_*Back*`, all but `FamilySofaBack1`) | `Faces = Bottom`: the world normal points down, so back stains sit on the hidden underside |
| C3 | `Posters` folder | Flat Parts with decals (not library assets); one is F1 |

## 2. Floor plans

Same lot and footprint: main house x −36..44, y −10..46 (80 × 56), garage x −70..−36, y −10..30, porch on the front, balcony on the back. **What changes inside:** the two cross walls move from y 12 / 24 to **y 14 / 26** (4-stud grid, so floor tiles fit with no slivers and the hall/stair work), the middle row is re-ordered (mudroom, pantry, half bath, one long hall), the master suite is re-cut on the 4 grid, the balcony moves over the master bedroom.

Legend: `#` exterior wall · `-` `|` interior wall · `+` junction · `w` window · `W` picture window · `f` frosted window · `F` front door + sidelights · `S` sliding door · `G` garage door · `g` garage → mudroom door · `D` door with a leaf (opens into the room, rests on the side wall) · `C` cased opening (no leaf) · `>` stair (rises toward +x) · `:` stairwell void · `.` balcony deck. 1 character = 1 stud across, 1 row = 2 studs (back of the house at the top, street at the bottom).

### Ground floor (finish z 1.2) and garage (floor 0.6)
```
      -72     -64     -56     -48     -40     -32     -24     -16     -8      0       8       16      24      32      40     
      |       |       |       |       |       |       |       |       |       |       |       |       |       |       |      
  y48 
  y46                                     ##########wwwww##################SSSSSSSSSSS##############wwwww#######wwwww######
  y44                                     #                         open                    open                          #
  y42                                     #                               :                   :                           #
  y40                                     w                                                                               #
  y38                                     w     KITCHEN                       DINING                  FAMILY ROOM         w
  y36                                     w    tile 32x20                    wood 20x20               wood 28x20          w
  y34                                     #                                                                               w
  y32                                     #                                                                               #
  y30   ###################################                                                                               #
  y28   #                                 #                                                                               #
  y26   #                                 #---------DDDDD-+-CCCCC-+-------+---CCCCC-------------------------------CCCCC---#
  y24   #                                 g               |       |       |                                               #
  y22   #                                 g MUDROOM/      |PANTRY |HALF   |   HALL (wood 48x12)                           w
  y20   w                                 g LAUNDRY       |8x12   |BATH   D               * stair bottom x11              w
  y18   w                                 # tile 16x12    |       |8x12   D              >>>>>>>>>>>>>>>>>>>>>            w
  y16   w                                 #               |       |       D              >>>>>>>>>>>>>>>>>>>>> top x32    #
  y14   #                                 #---------------+-------+---+---+---CCCCC-------+-------------------------------#
  y12   #       GARAGE                    #                           D                   |                               #
  y10   #     concrete 34x40              #                           D                   |                               #
   y8   #     floor 0.6                   #                           D                   |                               #
   y6   #                                 #                           |  FOYER            |                               #
   y4   w                                 #                           | slate 20x24       C       LIVING ROOM             w
   y2   w                                 #     OFFICE                |                   C        wood 32x24             w
   y0   w                                 #    wood 28x24             |                   C                               w
  y-2   #                                 #                           |                   |                               #
  y-4   #                                 #                           |                   |                               #
  y-6   #                                 #                           |                   |                               #
  y-8   #                                 #                           |                   |                               #
 y-10   #####GGGGGGGGGGGGGGGGGGGGGGGGG##########wwwww#######wwwww##########FFFFFFFFFFF###########WWWWWWW#####WWWWWWW#######
 y-12 
 y-14       DRIVEWAY (x -68..-38)                                 PORCH x -12..16
 y-16 
 y-18 
 y-20                                                                        walk x -1..5
 y-22 
 y-24 
```

### Upper floor (finish z 16.4) and balcony
```
      -40     -32     -24     -16     -8      0       8       16      24      32      40     
      |       |       |       |       |       |       |       |       |       |       |      
  y54                                                    +-----------------------------+
  y52                                                    |.....BALCONY 30x7.5..........|
  y50                                                    |.............................|
  y48                                                    |.............................|
  y46     ########fffff############www##########wwwww##############SSSSSSSSSSS#############
  y44     #                   |           |                                               #
  y42     #                   |           |                                               #
  y40     #                   |           |                                               #
  y38     f  MASTER BATH      |WALK-IN    |           MASTER BEDROOM                      w
  y36     f  tile 20x20       |CLOSET     |           carpet 48x20                        w
  y34     f                   |carpet     |                                               w
  y32     #                   D           D                                               #
  y30     #                   D           D                                               #
  y28     #                   D           D                                               #
  y26     #-------------------+-----------+-----------------------------------------DDDDD-#
  y24     #                                                                               #
  y22     w                                                    rail y19.4 x16..32         w
  y20     w     UPSTAIRS HALL (carpet)                        |                           w
  y18     w                                                   |::::::::::::::: < stair topw
  y16     #                                                   |:::::::::::::::            #
  y14     #-------------------------DDDDD-+-DDDDD---------+---+---------------------DDDDD-#
  y12     #                               |               |                               #
  y10     #                               |               |                               #
   y8     #                               |               |                               #
   y6     #                               |               |                               #
   y4     #        BEDROOM 2              | BATH 2        |        BEDROOM 3              w
   y2     w      carpet 32x24             | tile          |       carpet 32x24            w
   y0     w                               | 16x24         |                               w
  y-2     w                               |               |                               #
  y-4     #                               |               |                               #
  y-6     #                               |               |                               #
  y-8     #                               |               |                               #
 y-10     ######wwwww#######wwwww##############fff################wwwww#######wwwww########
```

### Lot (1 character = 2 studs across, 1 row = 4 studs)
Legend: `h` house, `g` garage, `P` porch, `b` balcony (upstairs, posts on grade), `d` driveway, `k` walkway, `s` sidewalk, `a` apron, `_` curb, `~` street, `,` lawn, `m` mulch bed, `p` patio, `r` raised beds, `H` shed, `x` swing set, `o` gravel, `F` fence.
```
      -112      -92       -72       -52       -32       -12       8         28        48        68        88        
  y82 
  y78                 FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF
  y74                 F,,,,,,,,,,,,,,,,,,,,,,,,,,,,,rrrrrrrrrrrrrrrrrrrrrrrrr,,,,,xxxxxxxx,,F
  y70                 F,,,HSHED,,,,,,,,,,,,,,,,,,,,,rrrrrrrrrrrrrrrrrrrrrrrrr,,,,,xSWINGxx,,F
  y66                 F,,,HHHHH,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,F
  y62                 F,,,,,,,,,BACKYARD,,,,,,,,,,,,pppppppppppppppppppppp,,,,,,,,,,,,,,,,,,F
  y58                 F,,,,,,,,,,,,,,,,,,,,,,,,,,,,,pppppppppppppppppppppp,,,,,,,,,,,,,,,,,,F
  y54                 F,,,,,,,,,,,,,,,,,,,,,,,,,,,,,pppppppPATIOpppbbbbbbbbbbbbbbb,,,,,,,,,,F
  y50                 F,,,,,,,,,,,,,,,,,,,,,,,,,,,,,pppppppppppppppbbBALCONYbbbbbb,,,,,,,,,,F
  y46                 F,,,,,,,,,,,,,,,,,,,,,hhhhhhhhhhhhhhhhhhhhhhhbbbbbbbbbbbbbbbhhFFFFFFFFF
  y42                 F,,,,,,,,,,,,,,,,,,,,,hhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhh,,,,,,,,
  y38                 F,,,,,,,,,,,,,,,,,,,,,hhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhh,,,,,,,,
  y34                 F,,,,,,,,,,,,,,,,,,,,,hhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhh,,,,,,,,
  y30                 FFFFFggggggggggggggggghhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhh,,,,,,,,
  y26                 oooooggggggggggggggggghhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhh,,,,,,,,
  y22                 oooooggggggggggggggggghhhhhhhhhhhhhHOUSEhhhhhhhhhhhhhhhhhhhhhh,SIDE,,,
  y18                 oooooggggggggggggggggghhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhh,,,,,,,,
  y14                 oooooggggggggggggggggghhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhh,,,,,,,,
  y10                 ooooogggggGARAGEgggggghhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhh,,,,,,,,
   y6                 oooooggggggggggggggggghhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhh,,,,,,,,
   y2                 oooooggggggggggggggggghhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhh,,,,,,,,
  y-2                 oooooggggggggggggggggghhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhh,,,,,,,,
  y-6                 oooooggggggggggggggggghhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhh,,,,,,,,
 y-10                 oooooggggggggggggggggghhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhh,,,,,,,,
 y-14                 ooooo ddddddddddddddd mmmmmmmmmmmmPPPPPPPPPPPPPPmmmmmmmmmmmmmm
 y-18                 ooooo ddddddddddddddd mmmmmmmmmmmmPPPPPPPPPPPPPPmmmmmmmmmmmmmm
 y-22                 ooooo ddddddddddddddd,,,,,,,,,,,,,PPPPPPPPPPPPPP,,,,,,,,,,,,,,,,,,,,,,
 y-26                 ooooo ddddddddddddddd,,,,,,,,,,,,,,,,,,kkk,,,,,,,,,,,,,,,,,,,,,,,,,,,,
 y-30                 ooooo dddddddddddddddkkkkkkkkkkkkkkkkkkkkk,,,,,,,,,,,,,,,,,,,,,,,,,,,,
 y-34                 ooooo ddddddddddddddd,,,,,,,,,,,,,,,,,,kkk,,,,,,,,,,,,,,,,,,,,,,,,,,,,
 y-38                 ooooo dddDRIVEddddddd,,,,,,,,,,,,,,,,,,kkk,,,,,,,,,,,,,,,,,,,,,,,,,,,,
 y-42                 ooooo ddddddddddddddd,,,,,,,,,,,,,,,,,,kkk,,,,,,,,,,,,,,,,,,,,,,,,,,,,
 y-46                 ooooo ddddddddddddddd,,,,LAWN L,,,,,,,,kkk,,,,,,,,,,LAWN R,,,,,,,,,,,,
 y-50                 ooooo ddddddddddddddd,,,,,,,,,,,,,,,,,,kkk,,,,,,,,,,,,,,,,,,,,,,,,,,,,
 y-54                 ooooo ddddddddddddddd,,,,,,,,,,,,,,,,,,kkk,,,,,,,,,,,,,,,,,,,,,,,,,,,,
 y-58                 ooooo ddddddddddddddd,,,,,,,,,,,,,,,,,,kkk,,,,,,,,,,,,,,,,,,,,,,,,,,,,
 y-62  sssssssssssssssooooosddddddddddddddd,,,,,,,,,,,,,,,,,,kkk,,,,,,,,,,,,,,,,,,,,,,,,,,,,sssssssssssssss
 y-66  SIDEWALKssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssss
 y-70  ssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssss
 y-74  ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
 y-78  ~~~~~~~~~~~~~~~~~~~~~~~~~STREET~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
 y-82  ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
 y-86  ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
 y-90  ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
 y-94  ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
```

### 2a. Flow and rooms

- **Critical path:** street → sidewalk → walkway (x −1..5) → porch → front door (x 2) → foyer → cased opening (x 2) → hall landing, stair rising on the right → cased opening (x 2) → dining → patio slider (x 2) → patio and backyard. One straight sightline from the front door to the back yard; the stair is the landmark you see from the door.
- **Loop:** foyer → hall → dining → kitchen → mudroom → garage → driveway → walkway → porch; and hall → family room → dining → hall. Upstairs is one hall with every room off it; the stair top lands at the east end beside Bedroom 3 and the master bedroom doors.
- **Van:** stays on the driveway nose-in to the garage; the walkway branch (y −32..−28) links the van to the front walk.

| Room | Size (centre lines) | Floor | Purpose / what's in it | Doors | Windows |
|---|---|---|---|---|---|
| Office | x −36..−8, y −10..14 | wood | desk, chair, 2 bookshelves, reading chair, filing cabinet | 6-panel door from the foyer (x −8, y 7..13) | 2 front |
| Foyer | x −8..12, y −10..14 | slate | entry: bench + hooks, coat rack, console + mirror, rug | front door, office door, cased to living (x 12, y −1..5), cased to hall (y 14, x −1..5) | front door sidelights |
| Living room | x 12..44, y −10..14 | wood | sofa facing the TV, 2 armchairs, reading chair, bookshelf | cased from foyer | 2 picture (front), 1 side |
| Mudroom / laundry | x −36..−20, y 14..26 | tile | washer, dryer, utility sink, bench + hooks | from garage (x −36, y 19..25), shaker door to kitchen (y 26, x −27..−21) | none (garage on one side, office on the other) |
| Pantry | x −20..−12, y 14..26 | wood | 3 pantry shelves (U) | cased to kitchen (y 26, x −19..−13) | none |
| Half bath | x −12..−4, y 14..26 | tile | toilet, pedestal sink, mirror | shaker door from hall (x −4, y 15..21) | none (interior) |
| Hall | x −4..44, y 14..26 | wood | landing, stair, console, runner | cased from foyer, half bath door, cased to dining (x −1..5) and family (x 35..41) | 1 (x 44) |
| Kitchen | x −36..−4, y 26..46 | tile | back counter run, range + hood, sink, dishwasher, fridge, island + 3 stools, window bench | open to dining | over sink (Q2), side (x −36) |
| Dining | x −4..16, y 26..46 | wood | table for 6 on a rug, sideboard, chandelier | patio slider (x −4..8) | slider |
| Family room | x 16..44, y 26..46 | wood | sectional facing the TV, armchair, coffee table, rug | open to dining | 2 back, 1 side |
| Garage | x −70..−36, y −10..30 | concrete | workbench + pegboard, shelving, tubs; space to pressure wash | garage door (open), door to mudroom | 2 (x −70) |
| Bedroom 2 | x −36..−4, y −10..14 | carpet | single bed, desk, dresser, bookshelf, bean bag | from hall (y 14, x −11..−5) | 2 front, 1 side |
| Bath 2 | x −4..12, y −10..14 | tile | double vanity + mirror, tub + curtain, toilet, linen cabinet | from hall (y 14, x −3..3) | 1 front (frosted) |
| Bedroom 3 | x 12..44, y −10..14 | carpet | single bed, desk, dresser, bookshelf, bean bag | from hall (y 14, x 37..43) | 2 front, 1 side |
| Upstairs hall | x −36..44, y 14..26 | carpet | gallery over the stair, console, art | all upstairs doors | 2 (both ends) |
| Master bath | x −36..−16, y 26..46 | tile | shower stall, tub, double vanity, toilet | from closet (x −16, y 27..33) | back + side (frosted) |
| Walk-in closet | x −16..−4, y 26..46 | carpet | 4 closet rails, shoe rack | from master (x −4, y 27..33), to bath | 1 back |
| Master bedroom | x −4..44, y 26..46 | carpet | queen bed, loveseat facing the TV, dresser + mirror, window bench, reading chair | from hall (y 26, x 37..43) | 1 back, 1 side, balcony slider (x 20..32) |

### 2b. Stair and gallery
- `StairStraight16` (16 risers × 0.95, run 1.3125, 21.0 long, 5.1 wide incl. skirts), against the hall side of the y 14 wall (skirt on the 14.3 face), centre line y 16.85, **bottom riser x 11.0, top edge x 32.0**, rising toward +x (in Roblox the model rises toward local −X, so turn it 180°). Pivot from the notes: bottom riser at pivot −10.44 → pivot (21.44, 16.85, 1.2). Top tread is flush with the upper floor (16.4).
- `WallRail16` on the y 14 wall face (offsets in its note), `StairRail16` on the open side at stair pivot + 2.05 toward +y.
- Headroom check: at x 16 (stairwell west edge) the tread is at 4.8 and the upper structure at 15.2 → 10.4 clear.
- Upstairs **stairwell opening x 16..32, y 14.3..19.4** (flush with the stair's open side; no slot). Upper slab and ceiling are plain boxes, so the four pieces around the hole are resized kit boxes (`UpperSlab8`, `CeilingTile8`, no bevel). The upstairs hall is carpet (one resized carpet piece per strip), so the 19.4 edge needs no odd floor tiles.
- West end of the hole: a **pony wall** (`IntWall4U` + `IntWall2U`, x 16, y 14..20) instead of a rail (the kit has no 5-long gallery rail). It carries a frame on its west face.
- Open side: `GalleryRail16`, posts at x 16 and 32, on the carpet at y 19.65 (just past the edge).

### 2c. Wall chains (pieces in order, start → end; `c` = opening centre)

**Ground (G pieces, base z 1.0)**
- Front y −10 (exterior faces S): 4 · Win6 c −28 (DH6Grid + ShuttersW6) · 4 · Win6 c −16 (DH6Grid + ShuttersW6) · 4 · 2 · FrontDoorWide c 2 (`DoorFront7Sidelights`) · 2 · 4 · Win8 c 22 (`WindowPicture8`) · Win8 c 34 (`WindowPicture8`) · 4 = 80.
- Back y 46 (N): 8 · Win6 c −24 (kitchen, Q2) · 12 · 2 · SliderG c 2 (`DoorSlider12`, slide panel fully open) · 2 · 8 · Win6 c 24 · 4 · Win6 c 36 · 4 = 80.
- Left x −36 (W): y −10..30 house/garage wall: `GarageHouseWall16G` · 8G · 4G · `GarageHouseWallDoorG` c 22 (`DoorExterior6`, swings into the mudroom) · 4G; y 30..46 exterior: 4 · Win6 c 38 · 4.
- Right x 44 (E): 8 · Win6 c 2 · 8 · 2 · Win6 c 20 · 2 · 4 · 2 · Win6 c 36 · 4 · 2 = 56.
- Corners `ExtCornerG` at (−36, −10), (44, −10), (44, 46), (−36, 46).
- Interior y 14: 16 (−36..−20) · 8 · 8 · 2 · DoorG c 2 + `DoorCasedOpening6` · 4 · 2 · 16 · 16.
- Interior y 26: 8 · DoorG c −24 + `DoorInteriorShaker` · DoorG c −16 + cased · 8 · 2 · DoorG c 2 + cased · 16 · 12 · DoorG c 38 + cased · 2.
- x −8 (y −10..14): 16 · DoorG c 10 + `DoorInterior6Panel`. x 12: 8 · DoorG c 2 + cased · 8. x −20 and x −12 (y 14..26): 12. x −4 (y 14..26): DoorG c 18 + shaker · 4.

**Upper (U pieces, base z 16.2)**
- Front y −10: 4 · Win6 c −28 · 4 · Win6 c −16 · 8 · 2 · Win4 c 2 (DH4Frosted + ShuttersW4) · 4 · 2 · 4 · 2 · Win6 c 22 · 4 · Win6 c 34 · 4 · 2 (front Win6 = DH6Grid + ShuttersW6).
- Back y 46: 4 · 2 · Win6 c −26 (DH6Frosted) · 4 · 2 · 2 · Win4 c −10 · 2 · 4 · Win6 c 4 · 8 · 2 · SliderU c 26 (balcony, open) · 8 · 2.
- Left x −36: 4 · 2 · Win6 c 0 · 8 · 2 · 2 · Win6 c 20 · 2 · 4 · 2 · Win6 c 36 (DH6Frosted) · 4 · 2. Right x 44: as the ground right wall (c 2, 20, 36).
- Interior y 14: 16 · 8 · DoorU c −8 · DoorU c 0 · 8 · 16 · 8 · DoorU c 40 (all shaker). y 26: 16 · 4 · 12 · 16 · 16 · 8 · DoorU c 40.
- x −4 and x 12 (y −10..14): 16 · 8. x −16 and x −4 (y 26..46): DoorU c 30 · 12. Pony wall x 16 (y 14..20): 4 · 2.

**Garage (base z 0.6, 13.0 tall)**
- Front y −10: `GarageWall2` · `ExtWallGarageDoor` c −53 (`GarageDoorOpen`, `GarageThreshold26`, `GarageOpenerA`) · 2. Left x −70: 8 · `GarageWallWin5x4` c 2 · 8 · Win5x4 c 18 · 8 (`WindowFixed5x4`). Back y 30: 16 · 16 · 2. `GarageCorner` at (−70, −10) and (−70, 30).

**Door hands.** Each leaf must open into its room and rest along the named wall. The kit units swing toward local −Z with a fixed hinge side; where the hand is wrong, rotate the unit 180° (swings the other way) or move only the `_Leaf` + `_LeafKnob` to the other jamb (the tiny hinge brass stays). Leaves don't collide.

| Door | Hinge jamb | Leaf rests along |
|---|---|---|
| Front (sidelights unit) | as built: east jamb ≈ x 5.2 | inside, 90°, beside the east sidelight |
| Office (x −8, c 10) | y 13 | office back wall (y 14) |
| Mudroom → kitchen (y 26, c −24) | x −21 | mudroom side of the x −20 wall |
| Garage → mudroom (x −36, c 22) | y 25 | mudroom side of the y 26 wall |
| Half bath (x −4, c 18) | y 15 | half-bath side of the y 14 wall |
| Bedroom 2 (y 14, c −8) | x −5 | bedroom side of the x −4 wall |
| Bath 2 (y 14, c 0) | x −3 | bath side of the x −4 wall |
| Bedroom 3 (y 14, c 40) | x 43 | inside of the x 44 wall |
| Master (y 26, c 40) | x 43 | inside of the x 44 wall |
| Closet from master (x −4, c 30) | y 27 | closet side of the y 26 wall |
| Master bath from closet (x −16, c 30) | y 27 | bath side of the y 26 wall |

### 2d. Shell, roof, trim
- **Slabs:** ground slab = one resized `UpperSlab8` box 80 × 56 at z 0 → 1.0; foundation `FoundationBrickL16/L8` along the 4 main walls (80 = 5 × 16, 56 = 3 × 16 + 8). Upper structure: resized `UpperSlab8` boxes at z 15.2 → 16.2 around the stairwell hole. Ceilings: resized `CeilingTile8` boxes, bottom 15.1 (ground, holed at the stairwell) and 29.3 (upper); garage 13.5.
- **Floors:** `FloorWood8/4`, `FloorTile8/4`, `FloorBathTile8/4`, `FloorSlate8/4` tiled per room from the room's own corner (all rooms are multiples of 4). Carpeted rooms (Bedroom 2, Bedroom 3, master, closet, upstairs hall ×3 strips): one `FloorCarpet8` resized to the room (a flat box, so resizing is invisible) = one vacuum area per room. Garage: `GarageSlabA` (34 × 40) pivot (−53, 10, 0).
- **Main roof (hip, span 56, pitch 5/12, pivot z 30.0):** ridge along x at y 18 from x −8 to 16: `RoofGableS56P5L16` (x −8..8) + `RoofGableS56P5L8` (8..16); `RoofHipCornerS56P5L` + `R` at each end (west end ridge point (−8, 18), east end (16, 18), the east pair turned 180°). `GutterL16/L8` + `GutterCornerOut` all round (fascia 30.65 from the ridge line); `DownspoutH30` at the 4 corners.
- **Garage roof (gable, span 34, pitch 6/12, pivot z 13.6):** ridge along y at x −53: `RoofGableS34P6L16Abut` × 2 + `L8Abut` (y −10..30), abutting side toward the house (+x); `RoofGableEndS34P6AbutR` at the front (faces S), `AbutL` at the back (faces N). Its house-side slope meets the house wall at ≈ 16.1, below the upstairs sills (19.2). `DownspoutH14` at the two left corners.
- **Trim:** `TrimWaterTableL16/L8` on the foundation, `TrimBellyBandL16/L8` at the storey line (pivot z 15.6), `TrimFriezeL16/L8` under the soffit (z 28.8), `TrimGarageBandL16/L8` on the garage (z 12.6). Optional `ChimneyA` through the east hip.
- **Porch:** `PorchA` centred x 2 against the front siding: pivot (2, −16.46, 0) facing S (house face at pivot + 5.96). `PorchPendantA` under its ceiling, `WallLanternA` ×2 beside the door (x −7 and 11, centre z 8).
- **Balcony:** `BalconyA` centred x 26 on the back siding: pivot (26, 50.37, 0) facing N (its note: house face at pivot + 3.87 toward the house, so 46.5 + 3.87) → deck x 11..41, top 16.4, posts on grade at about x 11.3 / 26 / 40.7, y 53.9 (on the patio's east edge and the lawn, clear of the slider path). Rails: Q3.
- **Lights:** `CeilingLightA/B` in every room (+ PointLight as today), `PendantA` × 2 over the island, `ChandelierLinearA` over the dining table, `VanityLightA` in the 3 bathrooms, `GarageLightA` × 2, `CeilingLightB` over the stairwell, floor and table lamps as listed.

## 3. Placement tables

Positions are plan (x, y, z) of the pivot. z = floor finish (1.2 ground, 16.4 upper, 0.6 garage) unless a support is named ("on rug" = rug top, raycast it). Sizes are W × H × D from `GetExtentsSize`. Facing = where the asset's front looks. Wall items: (x, y) on the wall face, z = centre height.

### Office (x −36..−8, y −10..14)
| Asset | Pivot | Facing | Notes |
|---|---|---|---|
| DeskB 6 × 3.4 × 3 | (−22, 12.2, 1.2) | S | against the back wall (face 13.7) |
| OfficeChairA | (−22, 9.6, on rug) | N | steam seat |
| MonitorA, KeyboardA, MouseA, DeskLampA | on the desk top | S | |
| RugRect10x6p6 | (−22, 9.5, 1.2) | — | under the chair and the desk's front edge |
| BookshelfA ×2 + BookFillA | (−34.8, 2, 1.2), (−34.8, 9, 1.2) | E | on the garage wall (face −35.5); 1 apart |
| ArmchairA | (−31.5, −4.5, 1.2) | E | steam seat + back; 5 from the front window |
| SideTableA + TableLampB | (−33.8, −8.6, 1.2) | E | corner |
| FloorLampA | (−34.6, −3.5, 1.2) | — | |
| FilingCabinetA | (−11.5, 12.5, 1.2) | S | |
| BinOfficeA | (−16.8, 13.0, 1.2) | S | TrashBin |
| ArtFrameH | wall (−8.3, −2, 8.5) | W | x −8 wall, door is at y 7..13 |
| PlantFiddleLeafA | (−10, −8, 1.2) | — | front-right corner, clear of window c −16 |
| CeilingLightB | (−22, 2, 14.3) | — | |

### Foyer (x −8..12, y −10..14)
| Asset | Pivot | Facing | Notes |
|---|---|---|---|
| RugRect9x7 | (2, 2.5, 1.2) | — | clear of the open front-door leaf (y −9.5..−3.9) |
| FoyerBenchA | (−6.95, −2.5, 1.2) | E | x −8 wall |
| CoatHooksA | wall (−7.7, −2.5, 6.2) | E | above the bench |
| CoatRackA | (−6.9, −8.8, 1.2) | E | front-left corner |
| ArtFrameD | wall (−7.7, 3.5, 8.5) | E | between hooks and office door casing |
| ConsoleA + TableLampB + VaseA | (10.95, 9, 1.2) | W | x 12 wall, y 7..11 |
| WallMirrorTallA | wall (11.7, 9, 7.6) | W | mirror = window area |
| PlantPeaceLilyA | (10.2, 12.4, 1.2) | — | |
| CeilingLightB | (2, 2, 14.3) | — | |

### Living room (x 12..44, y −10..14)
| Asset | Pivot | Facing | Notes |
|---|---|---|---|
| TVConsoleA + TvC + SoundbarA | (28, 12.8, 1.2), TV on the console top | S | y 14 wall |
| ArtFrameG | wall (28, 13.7, 9.8) | S | above the TV |
| RugRect18x12 | (28, 3, 1.2) | — | x 19..37, y −3..9 |
| SofaA + ThrowPillowA | (28, −0.4, on rug) | N | steam ×6 (+ pillow, Q6) |
| CoffeeTableA | (28, 4.6, on rug) | N | |
| ArmchairA ×2 | (20.9, 4.2, on rug) E · (35.1, 4.2, on rug) W | | fully on the rug |
| SideTableB ×2 + TableLampA | (21.2, −0.4, on rug), (34.8, −0.4, on rug) | N | sofa ends |
| SofaTableA | (28, −3.75, 1.2) | N | behind the sofa, off the rug |
| ArmchairA (reading) + FloorLampA | (15.6, −5.5, 1.2) E · lamp (13.2, −8.6, 1.2) | | front-left corner, clear of window c 22 |
| BookshelfA + BookFillA | (13.0, 9.5, 1.2) | E | x 12 wall, north of the cased opening |
| PlantFiddleLeafA | (42, −8, 1.2) | — | |
| PlantMonsteraA | (41.3, 11.1, 1.2) | — | |
| ArtFrameC | wall (43.5, 9, 8.5) | W | x 44 wall, clear of window c 2 |
| CeilingLightB | (28, 2, 14.3) | — | |

### Hall (x −4..44, y 14..26)
| Asset | Pivot | Facing | Notes |
|---|---|---|---|
| StairStraight16 / WallRail16 / StairRail16 | see 2b | | |
| RugRect8x5 | (3, 20, 1.2) | — | landing, x −1..7 |
| RunnerRect20x3p2 | (22.4, 23.6, 1.2) | — | walkway beside the stair |
| ConsoleB + TableLampC | (9, 24.95, 1.2) | S | y 26 wall, x 7..11 |
| ArtFrameK | wall (9, 25.7, 8.8) | S | above the console |
| ArtFrameE ×2 | wall (20, 25.7, 8.8), (29, 25.7, 8.8) | S | |
| PlantSnakeA | (−2.7, 24.7, 1.2) | — | |
| CeilingLightA ×2 | (2, 20, 14.4), (38, 22, 14.4) | — | |

### Mudroom / laundry (x −36..−20, y 14..26)
| Asset | Pivot | Facing | Notes |
|---|---|---|---|
| WasherA | (−33.9, 15.85, 1.2) | N | y 14 wall |
| DryerA | (−30.7, 15.9, 1.2) | N | |
| LaundryShelfA | wall (−32.3, 14.3, 9.0) | N | above washer/dryer |
| UtilitySinkA | (−27.2, 15.35, 1.2) | N | |
| BinOfficeA | (−25.0, 14.95, 1.2) | N | TrashBin |
| LaundryBenchA + CoatHooksA | (−22.4, 15.1, 1.2) N · hooks wall (−22.4, 14.3, 6.2) | | cushion: Q6 |
| BasketA | on the dryer top or floor (−34, 24.5) clear of the leaf | | |
| RugRect7x4 | (−28, 21, 1.2) | — | in the path, clear of both leaves |
| MudroomStepA | garage side: (−37.3, 22, 0.6) | W | back edge on the wall |
| CeilingLightA | (−28, 20, 14.4) | — | |

### Pantry (x −20..−12, y 14..26)
PantryShelfA (6 × 8 × 1.5) ×3: (−16, 15.05, 1.2) facing N; (−18.95, 20, 1.2) facing E; (−13.05, 20, 1.2) facing W; aisle 4.4. Canisters / boxes from Clutter on the shelves. CeilingLightA (−16, 20).

### Half bath (x −12..−4, y 14..26)
ToiletA (−8, 24.55, 1.2) facing S · PedestalSinkA (−10.9, 19, 1.2) facing E · WallMirrorSmallA wall (−11.7, 19, 7.6) facing E · TowelRingA wall (−11.7, 22.5, 6.0) E · BinBathA (−11, 24.5, 1.2) · RugRect3p5x5 (−8.5, 19.5, 1.2) · CeilingLightA (−8, 20).

### Kitchen (x −36..−4, y 26..46)
Back run on the y 46 wall (face 45.5), all facing S, pivot y = 45.5 − depth/2, z 1.2:

| Asset | x range | Pivot |
|---|---|---|
| KitchenBaseEndL | −35.5..−32.9 | (−34.2, 44.25) |
| KitchenBaseA ×3 | −32.9..−25.7 | (−31.7), (−29.3), (−26.9) at y 44.25 |
| KitchenSinkBase + KitchenSinkA | −25.7..−22.1 | (−23.9, 44.25); sink centred on window c −24 |
| DishwasherA + KitchenCounterA on top (z 4.4) | −22.1..−19.7 | (−20.9, 44.1) |
| KitchenBaseA | −19.7..−17.3 | (−18.5, 44.25) |
| RangeA + RangeHoodA (wall pivot, bottom at 7.6) | −17.3..−14.3 | (−15.8, 44.05) |
| KitchenBaseA | −14.3..−11.9 | (−13.1, 44.25) |
| FridgeA + KitchenUpperFridge above (8.6..11.1) | −11.9..−8.9 | (−10.4, 43.9) |
| BinKitchenA | −8.85..−6.95 | (−7.9, 44.6) TrashBin |

Uppers (wall pivot on 45.5, bottom 7.0): KitchenUpperL c −33.1 (x −35.5..−30.7); KitchenUpperR c −18.9 (x −20.55..−17.25, between the window casing and the hood). The window casing ends at x −20.46: if the upper touches it, shift the dishwasher → fridge part of the run 0.2 east. No uppers over the window. Island: KitchenIsland (−24, 36.5, 1.2) facing S (x −28.2..−19.8, y 34.25..38.75; aisle to the counters 4.25). BarStoolA ×3 at (−26.6 / −24 / −21.4, 33.2) facing N. RunnerRect12x3p5 (−24, 40.9, 1.2) in the aisle. PendantA ×2 (−26 and −22, 36.5, bottom 8.7). WindowBenchA (−34.8, 38, 1.2) facing E under the side window (1.9 tall < 2.8 sill). Counter clutter: CoffeeMakerA, KnifeBlockA, CanisterSetA, ToasterA, KettleA, DishRackA, FruitBowlA (island). CeilingLightA (−14, 32).

### Dining (x −4..16, y 26..46)
| Asset | Pivot | Facing | Notes |
|---|---|---|---|
| RugRect14x10 | (8, 36, 1.2) | — | x 1..15, y 31..41 |
| DiningTableA | (8, 36, on rug) | N (long axis x) | x 4..12 |
| DiningChairA ×6 | (6, 32.4) N · (10, 32.4) N · (6, 39.6) S · (10, 39.6) S · (2.6, 36) E · (13.4, 36) W, all on rug | | steam seats |
| ChandelierLinearA | (8, 36, 9.2) | — | bottom pivot |
| SideboardA + VaseB + CandleB | (11, 27.2, 1.2) | N | y 26 wall, x 8..14 |
| ArtFrameI | wall (11, 26.3, 8.5) | N | above the sideboard |
| PlanterPatioA (inside) / PlantFiddleLeafA | (14, 44.1, 1.2) | — | clear of the slider (casing ends 8.54) |
Free path hall → slider: x −4..1.6.

### Family room (x 16..44, y 26..46)
| Asset | Pivot | Facing | Notes |
|---|---|---|---|
| TVUnitA + TvC | (25, 27.15, 1.2) | N | y 26 wall |
| ArtFrameG | wall (25, 26.3, 9.5) | N | above the TV |
| PosterA (old Poster_Family image) | wall (31.5, 26.3, 7.0) | N | |
| RugRect16x12 | (25, 35, 1.2) | — | x 17..33, y 29..41 |
| SectionalA + ThrowPillowA | (25, 35.8, on rug) | S | steam ×6; 6.5 free behind it |
| CoffeeTableB | (25, 30.6, on rug) | S | glass top: Q6 |
| SideTableC + TableLampC | (17.8, 37.5, 1.2) | S | |
| ArmchairA | (37.5, 40.5, 1.2) | W | clear of the cased-opening path |
| FloorLampA | (42.5, 44.5, 1.2) | — | |
| PlantPeaceLilyA | (17.8, 44.2, 1.2) | — | |
| CeilingLightB | (30, 36, 14.3) | — | |

### Garage (x −70..−36, y −10..30, floor 0.6)
WorkbenchA (−62, 27.9, 0.6) S · PegboardA wall (−62, 29.5, 6.9) S · ToolboxA on the bench · GarageShelvingA (−47, 28.45, 0.6) S and (−37.55, 8, 0.6) W · StorageTubA/B ×4 + CardboardBoxA/B by the shelving · StepLadderA (−68.5, 26, 0.6) E · BucketA, PaintCanA/B, BroomA by the bench · GarageLightA ×2 (−60, 10) and (−46, 10) on the ceiling. Middle of the floor stays clear (pressure washing, van-side door). Nothing within 4 of the mudroom step.

### Bedroom 2 (x −36..−4, y −10..14, carpet top 16.4)
| Asset | Pivot | Facing | Notes |
|---|---|---|---|
| BedSingleA + MattressSingleA + BlanketSingleA + PillowSingleA ×2 | frame (−24, 9.7, 16.4) | S | head on the y 14 wall; layout offsets from `gen_beds.layout.json` |
| NightstandB ×2 + TableLampA | (−28.0, 12.8) · (−20.0, 12.8) | S | |
| RugRect14x10 | (−24, 4, 16.4) | — | under the foot of the bed |
| DeskA + LaptopA | (−22, −8.4, 16.4) | N | between the 2 front windows |
| DeskChairA | (−22, −6.2, 16.4) | S | Q6 |
| DresserA | (−5.2, −3, 16.4) | W | x −4 wall, clear of the door leaf (y 8..13.7) |
| BookshelfA + BookFillA | (−34.8, 9.5, 16.4) | E | |
| BeanBagA | (−33.5, −7.2, 16.4) | E | |
| PlantSnakeA | (−34.5, 4.5, 16.4) | — | |
| BinOfficeA | (−18.4, −8.8, 16.4) | N | TrashBin |
| PosterA (old image) | wall (−22, −9.5, 23.0) | N | above the desk |
| ArtFrameH | wall (−24, 13.7, 23.5) | S | above the bed |
| CeilingLightA | (−20, 2, 28.6) | — | |

### Bath 2 (x −4..12, y −10..14)
VanityDoubleA (−2.55, 3, 16.4) E · WallMirrorWideA wall (−3.7, 3, 22.6) E · VanityLightA wall (−3.7, 3, 25.0) E · BathtubA (10.4, −6.7, 16.4) W + ShowerCurtainTypeA along it · ToiletA (10.55, 1, 16.4) W · TowelRingA wall (11.7, 4, 20.0) W · LinenCabinetA (9.5, 12.85, 16.4) S · RugRect5x4 (1.1, 3, 16.4) · BinBathA (−3.0, −1.2, 16.4) · TowelStoolA (7.6, −8.5, 16.4) · PlantTableA on the vanity · CeilingLightA (4, 2, 28.6).

### Bedroom 3 (x 12..44, y −10..14)
BedSingleA set (26, 9.7, 16.4) S · NightstandC ×2 (22, 12.8) and (30, 12.8) · RugRect14x10 (26, 4) · DeskA (13.4, 0, 16.4) E + DeskChairA (15.6, 0) W · DresserB (13.2, 8, 16.4) E · BookshelfA (15.5, 13.0, 16.4) S · BeanBagA (41.5, −7) · PlantFiddleLeafA (34, 12.4) · BinOfficeA (13.3, −3.5) · PosterClipA wall (28, −9.5, 22.5) N (between the windows) · ArtFrameB wall (26, 13.7, 23.5) S · CeilingLightA (28, 2, 28.6). The bedroom door leaf rests on the x 44 wall (y 8.3..13.7): keep it clear.

### Upstairs hall (x −36..44, y 14..26)
GalleryRail16 (24, 19.65, 16.4) along x · ConsoleC + VaseA (−30, 25.0, 16.4) S · ArtFrameF wall (−30, 25.7, 22.5) S · ArtFrameE ×2 wall (−20, 25.7, 22.5), (−8, 25.7, 22.5) S · PosterA wall (10, 25.7, 22.5) S · ArtFrameH wall (24, 14.3, 23.0) N (over the stairwell, seen across the rail) · ArtFrameC wall (15.7, 17, 22.4) W (pony wall) · PlantPeaceLilyA (−34.3, 15.6) · SideTableD + PlantTableA (34, 25.0) · CeilingLightA ×2 (−20, 20), (38, 20) · CeilingLightB over the stairwell (24, 17, 28.5).

### Master bath (x −36..−16, y 26..46)
ShowerStallA (−33.05, 43.0, 16.4) E (corner) · BathtubA (−26, 44.2, 16.4) S under the back window · VanityDoubleA (−26, 27.45, 16.4) N · WallMirrorWhiteA wall (−26, 26.3, 22.6) N · VanityLightA wall (−26, 26.3, 25.0) N · ToiletA (−17.45, 38, 16.4) W · TowelRingA wall (−16.3, 41.5, 20.0) W · RugRect8x5 (−26, 31.2, 16.4) · TowelStoolA (−21.8, 44.6) · BinBathA (−17.4, 35.5) · PlantSnakeA (−34.6, 27.4) · CeilingLightA (−26, 36).

### Walk-in closet (x −16..−4, y 26..46)
ClosetRailA ×4: (−14.75, 36) E, (−14.75, 40) E, (−5.25, 36) W, (−5.25, 40) W · ShoeRackA (−10, 44.9, 16.4) S under the window · BasketA (−6, 44.5) · CeilingLightA (−10, 36). Doors at y 27..33 on both side walls; the strip y 26..34 stays clear.

### Master bedroom (x −4..44, y 26..46)
| Asset | Pivot | Facing | Notes |
|---|---|---|---|
| BedQueenA + MattressQueenA + BlanketQueenA + PillowQueenA ×4 | frame (12, 30.6, 16.4) | N | head on the y 26 wall; 2 pillow rows (old house had 4 pillows) |
| NightstandA ×2 + TableLampA ×2 | (6.75, 27.2), (17.25, 27.2) | N | |
| RugRect18x12 | (12, 36, 16.4) | — | under the bed's foot and the loveseat |
| LoveseatA + ThrowPillowA | (12, 37.2, on rug) | N | faces the TV; steam ×4 |
| TVConsoleB + TvB | (12, 44.6, 16.4) | S | back wall between window c 4 and the slider |
| DresserC | (−2.8, 41, 16.4) | E | x −4 wall |
| DresserMirrorA | wall (−3.7, 41, 21.9) | E | mirror = window area |
| WindowBenchA | (4, 44.8, 16.4) | S | under the back window |
| ArmchairA | (36.5, 43.6, 16.4) | S | steam seat + back |
| ReadingTableA + TableLampB | (41.2, 44.5, 16.4) | S | |
| PlantFiddleLeafA | (−2.2, 35.8, 16.4) | — | |
| ArtFrameI | wall (12, 26.3, 23.8) | N | above the bed |
| CanvasPrintA (old poster image) | wall (24, 26.3, 22.0) | N | |
| CeilingLightB ×2 | (12, 36), (30, 36) at 28.5 | — | |

### Outside
| Item | Where (plan) | Notes |
|---|---|---|
| RoadA ×5 | x −110..90, y −92.3..−70.3 | asphalt (allowed) |
| CurbA | y −70.3..−68.5, gap x −68..−38 for `DrivewayApronA` | the two runs either side are not multiples of 20: resize the end pieces along their length |
| Sidewalk | x −110..90, y −68.5..−62.5, top 0.3 | one concrete CA part (Q4) |
| DrivewaySlabA ×5 | x −68..−38, y −62.5..−12.5 (centres y −57.5 … −17.5) | + `DrivewayRampA` y −12.5..−10.5 up to the `GarageThreshold26` |
| Walkway | x −1..5, from the sidewalk to the porch's bottom step (≈ y −22.5, measure) | concrete CA part |
| Walkway branch | x −38..−1, y −32..−28 | concrete CA part |
| Front beds | x −36..−12 and 16..44, y −20..−10.5 | MulchBed L/M/S + EdgingRunB; Hedge4/6, BoxwoodRound, HydrangeaBlue/Pink, FlowerClumps; all ≤ 3.6 tall (below the 4.0 sills) |
| Lawns (grass CA parts) | front L x −38..−1, y −62.5..−32 and −28..−20; front R x 5..60, y −62.5..−20; side x 44.5..60, y −10..46; behind garage x −70..−36.5, y 30.5..46; backyard (see 4) | |
| Gravel strip | x −80..−70, y −62.5..30 | plain gravel part or GravelStripA/B |
| Outdoor bins | BinWheelieA (−75, 10), BinRecycleA (−75, 16), facing E | TrashBin |
| MailboxA | (8.5, −60.5, 0.2) facing S | on the lawn edge, not on the sidewalk |
| HydrantA | (30, −61, 0.2) | lawn edge |
| StreetLampA | (−24, −60.5, 0.2) facing S | arm over the sidewalk |
| TreeShadeA / TreeOrnamentalA | (34, −42) / (−20, −46) | |
| Patio | x −20..24, y 46.5..62, top 0.3 | concrete CA part |
| PatioTableA + 4 PatioChairA + PatioUmbrellaA | table (−10, 54) | west of the slider path |
| GrillGasA | (19, 58.5) facing W | clear of the balcony posts |
| PlanterPatioA/B | (−7, 48.2), (11, 48.2) | either side of the slider |
| Fence | back y 78 (x −80..60 = 8 × 16 + 12), left x −80 (y 30..78 = 3 × 16), right x 60 (y 46..78 = 2 × 16), left return y 30 (x −80..−70: FenceRun8 + end post at the garage), right return y 46 (x 44.5..60: FenceRun8 + FenceGate + end post) | chain rule: next pivot = previous + (L1 + L2)/2. Back fence moves from y 80 to 78 so the runs fit |
| SteppingPathA ×3 | x 52, y −8..46 | side yard, to the gate |
| ShedA | (−66, 68) facing S | |
| TreeBackyardA ×2 | (−42, 70), (50, 57) | |
| SwingSetA | (49, 71.5) facing S | |
| RaisedBedA ×4 + TomatoStaked / Cabbage / Lettuce | x −16..26, y 72..77 | garden strip |

## 4. Cleaning areas

Every area gets `CleanArea` + `CleanType` + `DisplayName` + the attributes below, plus a new **`Room`** attribute (for the README "clean progress per room" item; nothing reads it yet). Library clean parts keep their mesh and are renamed `CA_<Type>_<Room><Thing>` so they read like today.

**Shared attributes (same as today):** Vacuum `Mess = Dust`, `SkipBlocked`, `BlockHeight 11` · PressureWash `SkipBlocked`, `BlockHeight 4` (garage 9), `CellSize` per area · Leaves `LeafDensity` 0.9 front / 0.6 side + back, `BlockHeight 4`, `SkipBlocked` · Steam `Faces`, `StainCount` 1 seat / pillow, 2 back, 3 blanket, `SkipBlocked` · Window `Face` = inside face, `TwoSided`, `BlockHeight 1.5`, `SkipBlocked` · Trash zones unchanged.

**How faces are set (fixes C1, C2):** worked out in Studio per part, not by hand. Windows: the face whose world normal points into the room the window belongs to. Back cushions: the face whose world normal points toward their own seat cushion (never Top/Bottom). Seats, pillows, blankets: `Top`. Mirrors: the face pointing away from the wall.

### Vacuum (22; today 20)
| Area | Part | Size |
|---|---|---|
| Bedroom 2, Bedroom 3, Master Bedroom, Walk-in Closet floors | resized `FloorCarpet8_CleanFloor` | 32 × 24, 32 × 24, 48 × 20, 12 × 20 |
| Upstairs Hall floor (new; replaces the old 36 × 4 hall rug) | 3 resized carpet pieces, same DisplayName | x −36..16 (52 × 12), x 16..32 y 19.4..26 (16 × 6.6), x 32..44 (12 × 12) |
| Rugs (15) | `<Rug>_CleanRug` | Office 10 × 6.6 · Foyer 9 × 7 · Hall 8 × 5 · Stair Hall runner 20.8 × 3.2 · Half Bath 3.5 × 5 · Laundry 7 × 4 · Kitchen runner 12.8 × 3.5 · Dining 14 × 10 · Family 16 × 12 · Living 18 × 12 · Bath 2 5 × 4 · Master Bath 8 × 5 · Bedroom 2 14 × 10 · Bedroom 3 14 × 10 · Master 18 × 12 |
Hard floors (wood, tile, slate) are not vacuum areas (decision 2026-12-14); they still get trash.

### Steam (46 at old parity; up to ~59 with Q6)
| Furniture | Clean parts | Count |
|---|---|---|
| Living SofaA | Seat1–3, Back1–3 | 6 |
| Living ArmchairA ×3 (incl. reading chair) | Seat, Back | 6 |
| Family SectionalA | Seat1–3, Back1–3 | 6 |
| Office ArmchairA + OfficeChairA | Seat, Back + Seat | 3 |
| Dining chairs ×6 | Seat | 6 |
| Master LoveseatA + ArmchairA | Seat1–2, Back1–2 + Seat, Back | 6 |
| Master bed | BlanketQueen (3 stains) + PillowQueen ×4 | 5 |
| Bedroom 2 / 3 beds | BlanketSingle + PillowSingle ×2 each | 6 |
| Q6 extras (recommended) | FoyerBench, LaundryBench, WindowBench ×2 (2 cushions each), DeskChair ×2, ThrowPillow ×3, PatioChair ×4 | +15 |

### Window (64 + optional; today 58 panes + 5 mirrors)
| Group | Units | Panes | TwoSided |
|---|---|---|---|
| Ground DH windows | office 2, living side 1, hall 1, kitchen 2, family 3 | 18 (`CleanGlass1/2` each) | true |
| Picture windows | living 2 × WindowPicture8 | 2 | true |
| Patio slider | DoorSlider12 | 2 | true |
| Front door | sidelights `CleanGlass4/5` + leaf lites `CleanGlass1–3` | 5 | true |
| Garage | WindowFixed5x4 ×2 | 2 | true |
| Upstairs DH windows | bedroom 2 ×3, bath 2 ×1, bedroom 3 ×3, hall ×2, master bath ×2, closet ×1, master ×2 | 28 | **false**, Face = inside |
| Balcony slider | DoorSlider12 | 2 | true (reachable from the deck) |
| Mirrors | foyer, half bath, bath 2, master bath, master dresser | 5 | false |
Not tagged: the rolled-up garage door glass (on the ceiling, out of reach).

### Pressure washing (14)
| Area | Part | CellSize |
|---|---|---|
| Driveway ×5 + ramp + apron | `DrivewaySlabA_CleanSurface` ×5, `DrivewayRampA_CleanSurface`, `DrivewayApronA_CleanSurface` (DisplayName "Driveway") | 0.7 |
| Porch | `PorchA_CleanSurface` | 0.5 |
| Garage Floor | `GarageSlabA_CleanSurface` (BlockHeight 9) | 0.6 |
| Balcony (new) | `BalconyA_CleanSurface` | 0.5 |
| Sidewalk, Walkway, Side Walkway, Back Patio | plain concrete parts (no library clean part, Q4) | 0.8, 0.4, 0.4, 0.6 |

### Leaves (10, grass parts)
Front Lawn L (x −38..−1, y −62.5..−32) · Front Lawn L2 (x −38..−1, y −28..−20) · Front Lawn R (x 5..60, y −62.5..−20) · Side Yard (x 44.5..60, y −10..46) · Behind Garage (x −70..−36.5, y 30.5..46) · Backyard 1 (x −80..−20, y 46..64) · Backyard 2 (x −80..−20, y 64..78, shed cut out by SkipBlocked) · Backyard 3 (x −20..24, y 62..70) · Backyard 4 (x 24..60, y 46..78) · Backyard 5 (x −20..24, y 70..78 between the raised beds; or merged into 3). Density 0.9 front, 0.6 elsewhere.

### Trash and bins
- Keep the 6 `TrashZones` parts as they are (same footprint): Downstairs (45, `DropFrom 12`), Upstairs (35, `DropFrom 11`), Garage (15, `DropFrom 9`), Front Yard (35), Backyard (30), Side Yard (10). Move the folder out of the old model first. (More trash and corner heaps is a separate README item.)
- `TrashBin` tag on 10 bin Models: kitchen (BinKitchenA), office, mudroom, bedroom 2, bedroom 3 (BinOfficeA), half bath, bath 2, master bath (BinBathA), outdoor BinWheelieA + BinRecycleA. Lids stay separate parts.

## 5. Build order and checks

### Build order (one Studio session at a time, Team Create)
0. User answers the open questions; kit additions for Q2 / Q3 made in Blender first (`kit_openings` / `kit_stairs`, 3d-modeling skill) and installed.
1. Move `SuburbanHouse.WorkVan` and `SuburbanHouse.TrashZones` to `Workspace.Map`, then move the old `SuburbanHouse` to `ServerStorage.SuburbanHouseOld` (backup; its areas go inactive). Check the van prompt and spawn still work.
2. New `Workspace.Map.SuburbanHouse` with folders `Shell/{Slab, Floors, WallsG, WallsU, Openings, Stair, Ceilings, Roof, Trim, Porch, Balcony, Garage}`, `Rooms/<Room>`, `Yard/{Street, Hardscape, Lawns, Beds, Fence, Trees, Outbuildings, Patio}`, `Lights`. A one-off Edit-mode Luau helper `place(asset, x, y, z, facing, offset)` does the plan → Roblox conversion (no runtime script).
3. Shell bottom up: slab + foundation → ground floors → ground walls + corners → ground openings → ceilings + upper slab (with the stairwell hole) → stair + rails → upper floors / carpets → upper walls → upper openings → upper ceilings → roof, gutters, downspouts, trim → porch, balcony, garage. **Check after each storey** (5.1–5.3) before going up.
4. Yard: street, curb, sidewalk, driveway, walkways, lawns, beds, fence, trees, shed, patio.
5. Rooms one at a time from the tables (ground, then upper), checking each room before the next.
6. Lights, then wall decor (frames, mirrors) last.
7. Tag pass (Studio Luau): find every clean part, rename, tag, set attributes and faces (section 4); print counts per type and per room.
8. Checks 5.1–5.9, screenshots, then playtest each cleaning type (5.10).
9. Docs: HOUSE_SPEC v2 (new rooms and wall lines), `Systems/Suburban House`, Changelog, Bugs (C1, C2 fixed), 00 Start Here. Commit only after the user approves.

### Checks (scripted in Studio, numbers reported)
| # | Check | Pass |
|---|---|---|
| 5.1 | **Floating / sunk:** ray down from 5 points under every floor-standing model (rooms + yard) | ≤ 0.05 off its support (rug top, floor, deck, slab) |
| 5.2 | **Wall items:** ray back from every frame, mirror, hook, ring, hood, upper, lantern | ≤ 0.02 to a `ShellWalls` piece (not a door, leaf, frame or opening); no opening within 0.6 of its edge |
| 5.3 | **Overlaps / z-fighting:** model bounding boxes vs each other and vs walls (allow ≤ 0.05); coplanar faces (rug bottoms vs floors are fine, CA parts never coplanar with another top) | 0 overlaps |
| 5.4 | **Walls and gaps:** every wall piece's ends meet a neighbour, corner or T within 0.01; total chain lengths match 2c; every opening filled by its unit; no free wall end except the pony wall | 0 gaps |
| 5.5 | **Doors:** every leaf is inside its room and ≤ 1 from the wall it rests on; nothing within 1 of a doorway; 4-wide clear zone in front of every door | all pass |
| 5.6 | **Reachability:** `PathfindingService` (AgentRadius 2, AgentHeight 5) from the sidewalk to every room centre, both stair ends, the balcony, patio, garage, each side yard and every bin; paths ≥ 4 wide | all reachable |
| 5.7 | **Windows:** count of `*_CleanGlass` / mirror parts = tagged window areas; each `Face` normal points into its room; no furniture taller than 2.8 within 3 of an inside face | equal; 0 bad faces |
| 5.8 | **No texture materials:** every BasePart in the new house is SmoothPlastic / Glass / Neon, except ground slabs (Concrete, Grass, Mulch-type Ground, Pebble/gravel, Asphalt) | 0 others |
| 5.9 | **Visual pass:** screenshots at eye height from the street, the front door, the landing, the stair top, every room door, the patio; one top-down per storey compared with section 2 | user reviews |
| 5.10 | **Playtest each cleaning type in the house:** vacuum a carpet and a rug (upstairs + downstairs) and empty at a bin; grab trash in each zone and empty the bag; steam a seat, a back cushion (stain on the visible face), a pillow, a blanket; wipe a ground window from both sides, an upstairs window from inside, a mirror; pressure wash driveway, porch, garage floor, balcony, patio, walkway; rake each lawn and empty the leaf bag | every type works, HUD names right |
| 5.11 | **Van and spawn:** E at the van, loadout, leave; spawn lands behind the van | works |

## 6. Open questions (each with a recommended option first)

1. **"No doors in front of the walk way": what did you mean?**
   - (Recommended) Door leaves and posts in walking paths: the upstairs doors swung out into the hall, the garage door leaf in the garage path, the stair starting inside a doorway, the balcony post in front of the patio door, and the front door / walkway / porch not lining up (D1–D7). The plan fixes all of these.
   - Something specific outside (tell me which door and which walkway).
2. **Kitchen window vs counter (L3).** The kit windows have a 4.0 sill; counters are 4.8.
   - (Recommended) Add a short over-counter window to the kit in Blender (`ExtWallWin6CounterG` + `WindowDH6Counter`, sill 4.4 above the wall base, 5.6 tall), used over the sink.
   - No window over the sink (solid back wall, window only on the side wall above the bench).
   - Keep the standard window and let the counter cross it (like today).
3. **Balcony rails.** `BalconyA` is 30 × 7.5, but the rails come in 8 and 12, which can't make 30 or 7.5.
   - (Recommended) Add `BalconyRail15` and `BalconyRail7p5` to `kit_stairs` in Blender.
   - Overlap an 8 and a 12 run (a doubled 2-stud stretch that may flicker).
4. **Big outdoor surfaces.**
   - (Recommended) Library clean parts where they are few and big (5 driveway slabs + ramp + apron, porch, garage floor, balcony); one plain concrete area each for sidewalk, walkway, branch and patio (the sidewalk would be 17 tiles, the walkway and patio pieces have no clean part).
   - Library tiles everywhere, each tile its own area.
5. **Carpets.**
   - (Recommended) One resized carpet piece per carpeted room (one vacuum area per room), and the upstairs hall becomes carpet (new vacuum area, replaces the hall rug).
   - Kit 8 × 8 carpet tiles (one area per tile, about 60 areas upstairs).
6. **Extra cleanable cushions** (benches, window benches, desk chairs, throw pillows, patio chairs; also the glass coffee table top). Today they are not cleaned.
   - (Recommended) Tag them all: about 15 more steam areas, more to do in every room.
   - Keep old parity only (46 steam areas).
7. **Master suite access.** The master bath is reached through the walk-in closet (bedroom → closet → bath), as today.
   - (Recommended) Keep it: a normal walk-through closet, both doors at the hall end of the closet so the path is 8 wide and clear.
   - Swap closet and bath so the bath opens straight off the bedroom (the closet then opens off the bath).
8. **Door leaves.** Leaves don't collide in the kit.
   - (Recommended) All doors stand open, resting against a wall (as planned), so you never walk through a closed-looking door.
   - Closed doors that open with E (needs a small script, other agents are on gameplay scripts).
9. **Pantry.**
   - (Recommended) Cased opening (no door): a leaf would block the shelves in an 8-wide pantry.
   - A door like the other rooms.
10. **Balcony deck.**
   - (Recommended) A new pressure-washing area (reachable through the master slider).
   - Not cleanable.
