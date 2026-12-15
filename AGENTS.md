# AGENTS.md: technical guide

For AI coding agents and developers working on or with this repo. The plain-language intro for players and builders is [README.md](README.md).

## What this is

A library of furniture, fixtures, yard pieces and modular building kits for Roblox, made in Blender from Python generators. **1006 assets in 55 families.** Full list: [CATALOG.md](CATALOG.md).

Every asset follows one style (clean realistic: real proportions, small bevels, real detail) and one shared colour palette, so pieces from different families match. Rules: [CONVENTIONS.md](CONVENTIONS.md).

## Layout

| Folder | What |
|---|---|
| `_core/` | `lib_common.py` (shared Blender helpers: shapes, bevels, per-swatch merge, export, renders, manifest), `palette.py` (named colour swatches), `install_asset.luau` (Studio installer), `place_asset.luau` (the `Place` helper) |
| `generators/` | One script per family: `gen_*.py` (furniture, appliances, decor, yard, office) and `kit_*.py` (modular shell kits) |
| `kit/KIT_SPEC.md` | Grid and sizes for the shell kits (walls, openings, roof, stairs, office) |
| `out/<family>/` | Built output: `.blend` (review file), `.glb` (one upload per family), `.json` manifest, `.install.luau`, `renders/` |
| `dist/` | `AssetLibrary.rbxm`: the whole installed library (the `Place` module included), ready to drop into ServerStorage |
| `examples/` | `starter_house.luau`: a furnished 32 × 34 cabin built with the `Place` helper |
| `docs/images/` | Screenshots used by the README |
| `style_test/` | The three-style test that picked the look |
| `reference/suburban-house/` | The original one-off house scripts the library was rebuilt from. Reference only |
| `misc/` | Models unrelated to buildings (weapons, cars): own `generators/`, `out/` and `NEXT_MODELS.md`, kept out of CATALOG.md and the `.rbxm`. See [misc/README.md](misc/README.md) |
| `.claude/skills/3d-modeling/` | The Claude skill used for all modelling here: process and quality bar (`SKILL.md`) and the GLB inspector (`scripts/inspect_glb.py`: floating parts, gaps, contact sheets) |
| `tools/` | `build_all.ps1` (rebuild families), `make_catalog.py` (regenerate CATALOG.md), `compress_images.py` (shrink PNG renders; build_all runs it) |

Families:
- **Furniture:** cabinets, tables, chairs, upholstery, beds, shelving, soft goods (rugs, runners)
- **Appliances and fixtures:** kitchen, laundry, bath, electronics, lighting
- **Decor:** frames, plants, bins, clutter
- **Yard and street:** trees, shrubs, landscape, fence, outbuildings, play/patio, street
- **Office:** partitions, pods, appliances, decor
- **Cinema:** lobby (deco lining, chandelier, banquette), props (counter, popcorn cart, soda fountain, kiosk, queue posts), facade and entrance, signs and marquee, seats, screen and curtains, crash debris, car park
- **Post office:** lobby and service counter, PO boxes and parcel lockers, mail and packages, sorting room, loading dock and mail trucks, exterior and street (collection boxes, mailboxes, flagpole, signs)
- **Big Boy Cleaners HQ:** cleaning equipment (scrubber, extractor, washer cart, shelving, spill pallet, racks), HQ props (crew zone, bay sign, sign band, pylon sign, dispatch kiosk, newspaper box, high-bay and wall-pack lights), HQ lobby furniture (beam seats, service counter, guest chair, wall sink, snack vending, furnace)
- **Vehicles:** parked cars (SedanA, HatchbackA) from one car generator
- **Shell kits:** walls, openings (windows, doors), roof and trim, stairs/rails/porch/garage, office shell, cinema shell (brick walls, broken wall, stepped floor, stage), post office shell (brick walls, arched windows, entrance, roll-down grille, PO box wall, terrazzo, hip and flat roofs), shop shell (`kit_shop`: block and metal-panel walls on a 1.5-stud grid, overhead-door bay wall and door, storefront, divider walls, bar joist, roof deck, canopy, enclosure)

## In Studio: the `Place` helper

`ServerStorage.AssetLibrary.Place` (source: `_core/place_asset.luau`) places assets by name. It runs from the command bar or a server script.

```lua
local Lib = require(game.ServerStorage.AssetLibrary.Place)
local w = Lib.place("ExtWallWin6G", 4, 0)    -- wall centred at x=4 on the wall line z=0, siding toward -Z
Lib.fill(w, "WindowDH6")                     -- puts the window in that wall's opening (sill and offsets handled)
Lib.place("SofaA", 3, 12, -90)               -- name, x, z, turn in degrees (90s), optional base height y, parent
print(Lib.list("kitchen"))                   -- find names
Lib.grid = 2                                 -- optional: snap x/z to a grid (off by default)
```

Rules for putting pieces together (full numbers in [kit/KIT_SPEC.md](kit/KIT_SPEC.md)):
- Every asset's pivot is at its bottom centre. At rotation 0 its front faces -Z (the pivot's LookVector). Kit walls: front = exterior (siding); the pivot is on the wall line at the base.
- Walls are measured wall line to wall line, in lengths 2, 4, 8, 12 and 16. Put each piece's pivot at the middle of its stretch, e.g. an 8 then a 12 starting at x = 0 → centres 4 and 14.
- Ground-floor walls are 15.2 tall (upper floor 13.8, from 16.2). Exterior walls are 1.0 thick, interior walls 0.6.
- Wall pieces with an opening pair with a unit: `ExtWallWin6G` + `WindowDH6`, `ExtWallFrontDoorG` + `DoorFront7`, `ExtWallSliderG` + `DoorSlider12`, `IntWallDoorG` + `DoorInteriorShaker`. `Lib.fill` applies the sill and the pivot offsets from KIT_SPEC.
- `ExtCornerG` on every outside corner (turn 0 / -90 / 180 / 90 going round). Floors are 8 × 8 and 4 × 4 tiles, 0.2 thick. Roofs come in spans of 34 and 56 (wall line to wall line), pivot on the wall top. `examples/starter_house.luau` shows all of these working together.

## Images: keep or review

Two kinds of image, and nothing in between:
- **Kept** (committed, always compressed): `out/<family>/renders/overview_front|back.png` (linked from CATALOG.md) and images a doc links to (`docs/images/`, README). `lib.finish()` compresses the overviews as it writes them (via `tools/compress_images.py`, needs uv); any other image you commit, run that tool on first.
- **Review only** (never committed): row renders, inspector contact sheets, test-assembly scenes, comparison shots, screenshots. All of it goes under `review/<family>/` (or `review/<topic>/`), which is gitignored as a whole. Never write review images into `out/`, `docs/` or next to a generator. Clean up by deleting `review/`; builds recreate what they need.

## Requirements (building assets)
- **Blender 5.x** (generators are bpy scripts; tested on 5.3)
- **Python 3** or **uv**, only for `tools/make_catalog.py`
- **Git LFS**: `.blend`, `.glb`, `.png`, `.jpg`, `.rbxm` and `.rbxl` files are stored with LFS. Run `git lfs install` once before cloning

## Build

```powershell
.\tools\build_all.ps1                     # every family
.\tools\build_all.ps1 gen_chairs kit_roof # only these
```
Or one family by hand:
```
blender --background --factory-startup --python generators/gen_chairs.py
```
Each run rewrites `out/<family>/` and then `CATALOG.md`; `build_all.ps1` then shrinks the renders with `tools/compress_images.py` (needs uv). After building one family by hand, run `uv run --no-project --with pillow python tools/compress_images.py out`. Scripts find `_core/` and `out/` relative to themselves, so the repo can live anywhere. Set `$env:BLENDER` if Blender isn't in `C:\Program Files\Blender Foundation\`.

The inspection contact sheets come from the `3d-modeling` Claude skill in [.claude/skills/3d-modeling/](.claude/skills/3d-modeling/SKILL.md) and go to `review/<family>/inspect/` (see Images below). Claude Code picks the skill up automatically in this repo; to run the inspector by hand:
```
blender --background --factory-startup --python .claude/skills/3d-modeling/scripts/inspect_glb.py -- out/gen_chairs/gen_chairs.glb review/gen_chairs/inspect --unit 0.28 studs --ref 1.4
```

## Install from source in Roblox Studio

Needed after changing or adding assets. Otherwise `dist/AssetLibrary.rbxm` is simpler.

1. Create a ModuleScript `ServerStorage.AssetLibraryTools.InstallAsset` with the source of `_core/install_asset.luau` (once per place).
2. Upload the family's `.glb` (`out/<family>/<family>.glb`) with the 3D Importer or Open Cloud, and insert it into `ServerStorage` named as the manifest's `importName` (e.g. `_LibImport_gen_bins`). Record the upload in [UPLOADS.md](UPLOADS.md): asset ID and the manifest's `buildHash`, replacing the family's old row.
3. Run `out/<family>/<family>.install.luau` in the command bar. Large families are split into `.install.part1..N.luau`; run each in order. The installer stops, before changing anything, if another family already has an asset with one of these names.
4. Assets appear as Models in `ServerStorage.AssetLibrary.<Category>.<Asset>` (misc families: `ServerStorage.MiscLibrary`, so they stay out of the `.rbxm`): anchored, pivot at the bottom centre with LookVector = front, each MeshPart coloured from its swatch, attributes `AssetName`, `Generator`, `LibraryVersion` (manifest format), `BuildHash` (which build), `Swatch`. Held items also get a `Grip` Attachment and a `GripOffset` attribute.
5. Add the helper (once per place): a ModuleScript `ServerStorage.AssetLibrary.Place` with the source of `_core/place_asset.luau`.
6. Refresh `dist/AssetLibrary.rbxm`: right-click `ServerStorage.AssetLibrary` > **Save to File…** and save over the old file. Scripts can't save files, so this step is manual.

**Mesh uploads:** the meshes in `dist/AssetLibrary.rbxm` and the IDs in [UPLOADS.md](UPLOADS.md) were uploaded on Coby's Roblox account. If they show up blank in another account's place, upload the `.glb` files there and install from source.

## Adding or changing assets
- Planned models are listed in [NEXT_MODELS.md](NEXT_MODELS.md). Delete an item from it once it is built; delete a section once it is empty.
- Add a variant: a new call in the family's generator (one line, usually).
- New family: copy a small generator (e.g. `gen_bins.py`), keep the conventions, use existing swatches from `_core/palette.py` (add new ones there, never inline colours).
- Check every asset against the list in [CONVENTIONS.md](CONVENTIONS.md#checking-an-asset) before committing.
- Asset names are global across every family, library and misc: `Place` finds assets by name alone. `lib.finish()` fails the build if another family already ships a name, and `make_catalog.py` fails on duplicates. Use specific names (`BoothTufted`, not `Booth`).
- Swatches: a shared colour goes in `_core/palette.py`. A generator-local `PALETTE.update()` may repeat a core swatch unchanged but not change it, and must not reuse another family's local name for a different colour (`make_catalog.py` warns: the cinema families already have nine such clashes, e.g. three different `cin_red`).
- Held items (weapons, tools): pivot at the bottom centre like everything else, plus `a.grip((x, y, z))` for the hand position (studs, after any scaling). The installer adds a `Grip` Attachment there.
- Separate moving parts (wheels, doors) need `keep=True` and their own role each (`WheelFL`, `WheelFR`): parts sharing a swatch are otherwise merged into one mesh, and two kept parts with one role fail the build.
- Families with many assets are laid out in rows. Besides `renders/overview_front|back.png`, the build writes `review/<family>/rows/row_NN.png` (one per row): check those, the overview is too small to judge single assets.
- Keep [README.md](README.md) plain-language for non-technical readers; technical detail belongs here.

## Modelling many assets at once

When asked for a batch (several items, a whole section of NEXT_MODELS.md, "do all the cars"), work by family, not item by item:

1. **Plan first, in one pass.** Sort the items into families: an existing generator gets new variant calls; items that don't fit one get a new generator. Similar items are one generator with parameters (every sedan, SUV and pickup is `gen_cars.py` with different numbers), never one script per asset. Read the family's existing generator and CONVENTIONS.md once, up front.
2. **Shared files first, by one agent.** Any new swatches go into `_core/palette.py`, and any new shared helper goes into `_core/lib_common.py`, before the family work starts. These are the only files families share, so after this step families can't collide.
3. **One agent per family, in parallel.** Renders are limited to 2 Blender processes at a time machine-wide (`$env:AFB_RENDER_SLOTS` to change); other builds wait for a slot. Each family writes only its own generator and its own `out/<family>/` (or `misc/out/<family>/`), so families can be built side by side. Use the `do-all` skill (or the Agent tool) with one agent per family; the 3D work runs on Opus and must load the `3d-modeling` skill. Never split one family across agents: they would overwrite the same generator.
4. **One Blender run per family.** Add every variant of the family, then build it once (`blender ... --python generators/gen_x.py`) and check the whole family at once (renders, contact sheet, CONVENTIONS checklist). Fix and rebuild the family, not single assets.
5. **Finish once, at the end.** After all families are done: `python tools/make_catalog.py`, then `compress_images.py` on `out` and `misc/out` (or one `build_all.ps1 <names>` run for exactly the families touched), delete the built items from NEXT_MODELS.md, then one commit. Don't rerun `build_all.ps1` with no names for a batch: it rebuilds all 41 families. Don't commit intermediate fix-and-rebuild rounds: every committed rebuild stores a new copy of the family's `.blend`, `.glb` and renders in Git LFS.
6. **Studio last.** Upload and install each family's `.glb` once, after its build is final, not after every fix.
