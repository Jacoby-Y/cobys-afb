# Coby's AFB — Assets for Buildings

A library of furniture, fixtures, yard pieces and modular building kits for Roblox, made in Blender from Python generators. **471 assets in 32 families.** Full list: [CATALOG.md](CATALOG.md).

Every asset follows one style (clean realistic: real proportions, small bevels, real detail) and one shared colour palette, so pieces from different families match. Rules: [CONVENTIONS.md](CONVENTIONS.md).

## Quick start: build a house in Studio

You don't need Blender or Python for this.

1. **Get the library into your place.** Drag [`dist/AssetLibrary.rbxm`](dist/) into Studio's Explorer and drop it on **ServerStorage**. All 471 assets appear as Models in `ServerStorage.AssetLibrary.<Category>`, with the `Place` helper module included.
2. **Build the starter house.** Paste [`examples/starter_house.luau`](examples/starter_house.luau) into the command bar (View > Command Bar) and press Enter. You get a 32 × 34 one-storey cabin with walls, windows, doors, a roof, floors and furniture, at `ORIGIN` (the top of the file).
3. **Make it yours.** Every piece is a plain Model, so you can move, delete or duplicate them by hand. Or script it with the helper:

```lua
local Lib = require(game.ServerStorage.AssetLibrary.Place)
local w = Lib.place("ExtWallWin6G", 4, 0)    -- wall centred at x=4 on the wall line z=0, siding toward -Z
Lib.fill(w, "WindowDH6")                     -- puts the window in that wall's opening (sill and offsets handled)
Lib.place("SofaA", 3, 12, -90)               -- name, x, z, turn in degrees (90s), optional base height y
print(Lib.list("kitchen"))                   -- find names
```

**Rules for snapping pieces together** (full numbers in [kit/KIT_SPEC.md](kit/KIT_SPEC.md)):
- Walls are measured wall line to wall line, in lengths 2, 4, 8, 12 and 16. Put each piece's pivot at the middle of its stretch, e.g. an 8 then a 12 starting at x = 0 → centres 4 and 14.
- Ground-floor walls are 15.2 tall (upper floor 13.8, from 16.2). Exterior walls are 1.0 thick, interior walls 0.6.
- Wall pieces with an opening come in pairs with a unit: `ExtWallWin6G` + `WindowDH6`, `ExtWallFrontDoorG` + `DoorFront7`, `ExtWallSliderG` + `DoorSlider12`, `IntWallDoorG` + `DoorInteriorShaker`. Use `Lib.fill` and it lines them up.
- Put an `ExtCornerG` on every outside corner. Floors are 8 × 8 and 4 × 4 tiles. Roofs come in spans of 34 and 56 (wall line to wall line), placed on the wall top.
- Every asset's pivot is at its bottom centre. At rotation 0 its front faces -Z.

Names and pictures of everything: [CATALOG.md](CATALOG.md).

## What's inside

| Folder | What |
|---|---|
| `_core/` | `lib_common.py` (shared Blender helpers: shapes, bevels, per-swatch merge, export, renders, manifest), `palette.py` (named colour swatches), `install_asset.luau` (Studio installer), `place_asset.luau` (the `Place` helper) |
| `generators/` | One script per family: `gen_*.py` (furniture, appliances, decor, yard, office) and `kit_*.py` (modular shell kits) |
| `kit/KIT_SPEC.md` | Grid and sizes for the shell kits (walls, openings, roof, stairs, office) |
| `out/<family>/` | Built output: `.blend` (review file), `.glb` (one upload per family), `.json` manifest, `.install.luau`, `renders/` |
| `style_test/` | The three-style test that picked the look |
| `reference/suburban-house/` | The original one-off house scripts the library was rebuilt from. Reference only |
| `tools/` | `build_all.ps1` (rebuild families), `make_catalog.py` (regenerate CATALOG.md) |
| `dist/` | `AssetLibrary.rbxm`: the whole installed library, ready to drop into ServerStorage |
| `examples/` | `starter_house.luau`: a small house built with the `Place` helper |

### Families
- **Furniture:** cabinets, tables, chairs, upholstery, beds, shelving, soft goods (rugs, runners)
- **Appliances and fixtures:** kitchen, laundry, bath, electronics, lighting
- **Decor:** frames, plants, bins, clutter
- **Yard and street:** trees, shrubs, landscape, fence, outbuildings, play/patio, street
- **Office:** partitions, pods, appliances, decor
- **Shell kits:** walls, openings (windows, doors), roof and trim, stairs/rails/porch/garage, office shell

## Requirements
- **Blender 5.x** (generators are bpy scripts; tested on 5.3)
- **Python 3** or **uv**, only for `tools/make_catalog.py`
- **Git LFS**: `.blend`, `.glb` and `.png` files are stored with LFS. Run `git lfs install` once before cloning

## Build

```powershell
.\tools\build_all.ps1                     # every family
.\tools\build_all.ps1 gen_chairs kit_roof # only these
```
Or one family by hand:
```
blender --background --factory-startup --python generators/gen_chairs.py
```
Each run rewrites `out/<family>/` and then `CATALOG.md`. Scripts find `_core/` and `out/` relative to themselves, so the repo can live anywhere. Set `$env:BLENDER` if Blender isn't in `C:\Program Files\Blender Foundation\`.

The inspection contact sheets mentioned in some docstrings (`inspect/`) come from the separate `3d-modeling` Claude skill and are not part of this repo (they're gitignored).

## Install from source in Roblox Studio

Use this when you change or add assets. Otherwise the `.rbxm` in the quick start is simpler.

1. Create a ModuleScript `ServerStorage.AssetLibraryTools.InstallAsset` with the source of `_core/install_asset.luau` (once per place).
2. Upload the family's `.glb` (`out/<family>/<family>.glb`) with the 3D Importer or Open Cloud, and insert it into `ServerStorage` named as the manifest's `importName` (e.g. `_LibImport_gen_bins`).
3. Run `out/<family>/<family>.install.luau` in the command bar. Large families are split into `.install.part1..N.luau`; run each in order.
4. Assets appear as Models in `ServerStorage.AssetLibrary.<Category>.<Asset>`: anchored, pivot at the bottom centre with LookVector = front, each MeshPart coloured from its swatch, attributes `AssetName`, `Generator`, `LibraryVersion`, `Swatch`.
5. Add the helper (once per place): a ModuleScript `ServerStorage.AssetLibrary.Place` with the source of `_core/place_asset.luau`.
6. To refresh `dist/AssetLibrary.rbxm`: right-click `ServerStorage.AssetLibrary` > **Save to File…**, and save it over the old file.

**Mesh uploads:** the meshes in `dist/AssetLibrary.rbxm` and the IDs in [UPLOADS.md](UPLOADS.md) were uploaded on Coby's Roblox account. If they show up blank in your place, upload the `.glb` files yourself and install from source (steps above).

## Adding or changing assets
- Add a variant: a new call in the family's generator (one line, usually).
- New family: copy a small generator (e.g. `gen_bins.py`), keep the conventions, use existing swatches from `_core/palette.py` (add new ones there, never inline colours).
- Check every asset against the list in [CONVENTIONS.md](CONVENTIONS.md#checking-an-asset) before committing.

## License
[MIT](LICENSE): use the assets and code in any game, free or paid, and change them as you like. Keep the copyright notice in copies of the files.
