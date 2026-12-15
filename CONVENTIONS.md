# Conventions

Every asset in the library follows these rules, so pieces from any family fit together.

## Principles
1. **Count unique assets, not placed copies.** A repeat is a copy; a variant is the same generator with different settings.
2. **Generators over hand models.** Each family is one bpy script with parameters (size, style, colour). New variants cost one line.
3. **The shell is a kit.** Walls, windows, doors, stairs, rails and trim snap to a grid (see `kit/KIT_SPEC.md`). Buildings are assembled from the kit, not modelled.
4. **One shared palette.** Every part uses a named swatch from `_core/palette.py`, so the whole library can be restyled at once. Colour variants are a recolour in Studio, not a new mesh.
5. **Interactive surfaces stay separate.** Surfaces a game may want to interact with (cushions, pillows, blankets, rugs, glass, floor slabs) are their own meshes named `<Asset>_Clean<Part>`. Moving parts (lids, doors, drawers) are separate too.

## Style
**Clean realistic.** Real proportions, small bevels, real detail (handles, door seams, tapered legs, vents, piping), smooth shading with edges sharper than 35° kept crisp. Reference: row A in `style_test/`.

## Rules

| Rule | Value |
|---|---|
| Units | 1 Blender unit = 1 stud. Doorways 9 tall, kitchen counters 3.6 (carcass 3.2), vanities 3.2, seat tops ~1.6, nightstand 2.4 |
| Pivot | Bottom centre (floor contact point). Wall-mounted items: back centre. Held items also mark the hand with `a.grip()` (→ `Grip` Attachment in Studio) |
| Facing | Front faces −Y in Blender. In Studio the Model's pivot LookVector = front |
| Naming | Asset = PascalCase, no underscores (`NightstandA`, `SofaModern3`), unique across the whole library and misc. Parts = `<Asset>_<Role>` (`NightstandA_Body`) |
| Materials | One mesh per swatch per asset: parts sharing a swatch are merged. In Studio each becomes a MeshPart with the swatch's `Material` + `Color`. No textures, no palette image |
| Roblox materials | Every swatch is SmoothPlastic (Glass / Neon where needed); metals get a little `Reflectance`. Only ground slabs (concrete, turf, mulch, gravel, asphalt, soil) use a textured material |
| Separate pieces | Never merged: `_Clean*` surfaces and moving parts |
| Bevels | Every visible edge bevelled, 0.03–0.14 studs |
| Tris budget | Small decor ≤ 600 · furniture ≤ 2,500 · upholstery ≤ 6,000 · appliances / hero props ≤ 4,000 · trees ≤ 5,000 |
| Collision | Box for most, Hull for chairs and trees; set per asset in the manifest |
| Export | One `.glb` per family, meshes only, transforms applied, assets in rows along +X (wrapping to +Y) |
| Studio home | `ServerStorage.AssetLibrary.<Category>.<Asset>` (misc: `ServerStorage.MiscLibrary`): Model, anchored, WorldPivot at bottom centre facing front |
| Attributes | Model: `AssetName`, `Generator`, `LibraryVersion` (manifest format), `BuildHash` (which build), `GripOffset` (held items). MeshPart: `Swatch` |
| Lights | Soft. Indoor 0.2–0.45 brightness (table lamp 0.24, ceiling 0.3–0.36), outdoor up to 0.6. `lib_common.light()` caps at 0.6 and defaults to 0.3. Brighter lights wash pale rooms out to white |

## Shell kit grid
Walls snap to a 2-stud grid (lengths 2/4/8/12/16), 10 studs per house storey, 14 for the office. Exact numbers per piece in `kit/KIT_SPEC.md`.

## Checking an asset
Before an asset counts as done:
1. Render it from 4 sides (`out/<family>/renders/`; `review/<family>/rows/` has a closer view per row) and look at the render.
2. No blocky edges, no inside-out faces, no floating parts, nothing sinking into the floor.
3. Under the tris budget; pivot at the bottom centre; facing −Y.
4. `_Clean*` meshes present and named for every interactive surface.
5. In Studio: it sits on the floor at the right height and the scale matches the reference sizes above (doors, counters, seats).
6. Manifest entry filled in (size, tris, parts, notes for moving parts).
