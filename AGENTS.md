# AGENTS.md: technical guide

For AI coding agents and developers working on or with this repo. The plain-language intro for players and builders is [README.md](README.md).

## What this is

A library of furniture, fixtures, yard pieces and modular building kits for Roblox, made in Blender from Python generators. **599 assets in 41 families.** Full list: [CATALOG.md](CATALOG.md).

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
| `tools/` | `build_all.ps1` (rebuild families), `make_catalog.py` (regenerate CATALOG.md), `compress_images.py` (shrink PNG renders; build_all runs it) |

Families:
- **Furniture:** cabinets, tables, chairs, upholstery, beds, shelving, soft goods (rugs, runners)
- **Appliances and fixtures:** kitchen, laundry, bath, electronics, lighting
- **Decor:** frames, plants, bins, clutter
- **Yard and street:** trees, shrubs, landscape, fence, outbuildings, play/patio, street
- **Office:** partitions, pods, appliances, decor
- **Cinema:** lobby (deco lining, chandelier, banquette), props (counter, popcorn cart, soda fountain, kiosk, queue posts), facade and entrance, signs and marquee, seats, screen and curtains, crash debris, car park
- **Shell kits:** walls, openings (windows, doors), roof and trim, stairs/rails/porch/garage, office shell, cinema shell (brick walls, broken wall, stepped floor, stage)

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

The inspection contact sheets mentioned in some docstrings (`inspect/`) come from the separate `3d-modeling` Claude skill and are not part of this repo (they're gitignored).

## Install from source in Roblox Studio

Needed after changing or adding assets. Otherwise `dist/AssetLibrary.rbxm` is simpler.

1. Create a ModuleScript `ServerStorage.AssetLibraryTools.InstallAsset` with the source of `_core/install_asset.luau` (once per place).
2. Upload the family's `.glb` (`out/<family>/<family>.glb`) with the 3D Importer or Open Cloud, and insert it into `ServerStorage` named as the manifest's `importName` (e.g. `_LibImport_gen_bins`).
3. Run `out/<family>/<family>.install.luau` in the command bar. Large families are split into `.install.part1..N.luau`; run each in order.
4. Assets appear as Models in `ServerStorage.AssetLibrary.<Category>.<Asset>`: anchored, pivot at the bottom centre with LookVector = front, each MeshPart coloured from its swatch, attributes `AssetName`, `Generator`, `LibraryVersion`, `Swatch`.
5. Add the helper (once per place): a ModuleScript `ServerStorage.AssetLibrary.Place` with the source of `_core/place_asset.luau`.
6. Refresh `dist/AssetLibrary.rbxm`: right-click `ServerStorage.AssetLibrary` > **Save to File…** and save over the old file. Scripts can't save files, so this step is manual.

**Mesh uploads:** the meshes in `dist/AssetLibrary.rbxm` and the IDs in [UPLOADS.md](UPLOADS.md) were uploaded on Coby's Roblox account. If they show up blank in another account's place, upload the `.glb` files there and install from source.

## Adding or changing assets
- Add a variant: a new call in the family's generator (one line, usually).
- New family: copy a small generator (e.g. `gen_bins.py`), keep the conventions, use existing swatches from `_core/palette.py` (add new ones there, never inline colours).
- Check every asset against the list in [CONVENTIONS.md](CONVENTIONS.md#checking-an-asset) before committing.
- Keep [README.md](README.md) plain-language for non-technical readers; technical detail belongs here.
