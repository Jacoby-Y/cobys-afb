---
name: 3d-modeling
description: Required process and quality bar for ANY 3D modeling or 3D design work, in any tool or engine - writing or editing a Blender/bpy script, procedural mesh code, a three.js/Unity/Unreal/Godot/Roblox model or scene, exporting/uploading/inserting a mesh, building props, creatures, characters, vehicles, buildings, kits, plants, gear or whole scenes, or assembling models from primitives/Parts. Load it before writing the first line of geometry, even for a "quick" prop or a small fix to an existing model.
---

# 3D modeling

The default failure is "it exported/rendered without errors, so it's done". That's not done. A
model is finished only when you have **looked at it from every side, written down what's wrong,
fixed it, and looked again**. Plan for at least two passes. The first version is never final.

## 1. Brief (write it down before any geometry)

- **What it is and where it's seen:** viewing distance (held in hand, on a table, across a
  field) and how big on screen. Detail goes where the camera gets close.
- **Real size** next to a person (or the project's player character). A door is ~2 m, a
  table ~0.75 m, a mug ~0.1 m. Check neighbouring assets in the project, don't guess.
- **Art direction:** match what's already in the project (look at a neighbouring asset
  first). If there's nothing yet, state the style in one line (e.g. "stylised, chunky, crisp
  low-poly, warm palette") and hold to it.
- **Silhouette in one sentence:** what makes it recognisable as a black shape? If you can't
  say it, the design isn't ready.
- **Parts list with how each part joins** (section 2). Name parts `<Prop>_<Role>`.
- **Budget:** triangles for the target (game prop, hero asset, offline render).

## 2. Construction rules

### Everything joins: no gaps, no hovering
- Every part physically meets another part or the ground. **Overlap** a little (~1-2% of
  the part's size): tenons go into the board above, handles go *into* the body, hinges wrap
  the door edge, chains go through the hooks, brackets go into the wall, spikes go into the
  spine, fins grow out of the body.
- Two parts that "touch" by placement maths are usually a hair apart and show a dark seam.
  Embed them instead.
- Only things that are meant to float (sparkles, droplets, magic orbits) may float, and say so.
- Where a joint should look built, show how: a collar, a peg, a band, a lip, a weld bead.

### Crisp, not playdough
- **Flat or auto-smooth shading with small chamfers** on hard surfaces (wood, stone,
  metal, crystal). Bevels small relative to the part (~3-8% of its smallest dimension). Big
  bevels plus smooth shading make everything look inflated.
- Soft goods (cloth, sacks, cushions, leaves) are *shaped* geometry with folds, seams and a
  defined edge, not noise-displaced spheres.
- Repeated elements (bricks, planks, tiles, shingles) on a grid: even courses, even joints,
  deliberate variation (a chipped corner, an offset board), never random rotation of all.
- Plan the **edges**: where one surface turns into another, is it sharp, chamfered or rolled?
  Decide per edge type and keep it consistent.

### Primitives are a starting block, not the model
- A model of untouched spheres, cylinders and boxes reads as placeholder. Use a raw primitive
  only for things that really are that shape (a coin, a barrel band).
- Shape forms from **profiles**: lathe/revolve a profile for round objects, sweep tubes along
  a curve with varying radius, extrude a shaped outline, loft between cross-sections; then
  cut, chamfer and taper.
- **Creatures and humanoids:** build along a spine curve with a cross-section that changes
  along its length (wider chest, pinched waist, tapered tail). Limbs are tubes with joint
  landmarks (shoulder, elbow, wrist, knee), not sausages. Heads have planes: brow, cheek,
  muzzle, jaw. Eyes, ears, horns and fins sit in sockets or blend out of the surface, not
  stuck on top. Give a pose with gesture (weight shift, head tilt, curve of action), never a
  stiff symmetric block. Sphere-on-sphere bodies are the clearest sign of a lazy model.
- Flat plates for fins, wings, leaves and blades need thickness, taper, a curved edge and
  some cupping or twist.
- Taper and asymmetry give life: few real things have parallel sides.

### Colour, material, light
- A small palette with **value contrast**: dark base, mid body, light accent. Check the
  silhouette tile and a greyscale read. Washed-out, low-contrast renders are a defect.
- Separate materials where real materials change (wood frame, iron band, glass).
- Glow/emissive only where the design calls for light. No clutter of particles or bloom.
- For a rendered scene: deliberate lighting (key, fill, rim or a sky with a clear sun
  direction) and a composition with a focal point and readable lines.

### Technical
- Model stands on z = 0 (or its real contact point), faces a known axis, real-world scale.
- Normals point out (most game engines draw single-sided). No coplanar overlapping faces
  (z-fighting). Remove faces nobody can see if they cost real triangles.
- Print triangle counts and sizes; compare with the budget.

## 3. Inspect: you must look

After every export, render views and **open the images**. For Blender/GLB work use the bundled
inspector, `scripts/inspect_glb.py` in this skill's folder (`.claude/skills/3d-modeling/` in the
project, or `~/.claude/skills/3d-modeling/` if installed for the user; works on any GLB/glTF):

```
blender --background --factory-startup --python .claude/skills/3d-modeling/scripts/inspect_glb.py \
  -- <file.glb> <out_dir> [--only Prop] [--free Role,Role] [--wall] [--front +Y|-Y] [--unit M NAME] [--ref H]
```

- In this repo `<out_dir>` is always `review/<family>/inspect` (gitignored; see AGENTS.md "Images: keep or review").
- It prints `FLOAT` (parts joined to nothing anchored), `GAP` (near-miss joints that almost
  touch), `SMOOTH` (mostly smooth-shaded faces) and triangle counts, and writes
  `<Prop>_sheet.png`: front 3/4, back 3/4, side, top, a close-up of the first gap, and the
  silhouette beside a reference figure.
- `FLOAT` and `GAP` must be **zero** except for parts you marked `--free` on purpose.
- Outside Blender (three.js, Unity, Studio...), take the same set of views yourself:
  front 3/4, back 3/4, side, top, a joint close-up and a silhouette next to a person.
- Then **write a critique** view by view: joints, edges, proportions, silhouette, scale,
  colour values, and how it compares with the brief and neighbouring assets. Name at least
  three concrete things to improve. "Looks good" is not a critique.
- Fix, re-export, re-inspect. Repeat until the critique only has nitpicks.

## 4. In context

Check it where it will be used: in the engine or the final scene, at the real camera distance,
under the real lighting (day and night if the project has both), next to its neighbours. Check
scale against the player, ground contact (no hovering, no sinking) and the art direction.
Fix what shows up there too. If you can't check in context, say so plainly.

## Done means

- [ ] Brief written (size, silhouette sentence, parts and joints, budget)
- [ ] Inspector or manual views: 0 floating, 0 gaps (or each listed as intentional), within budget
- [ ] Images looked at; written critique; at least one improvement pass made because of it
- [ ] No untouched primitive bodies on organic shapes; hard-surface edges crisp; fins/wings shaped
- [ ] Checked in context (or said clearly that it wasn't, and why)

When reporting, give the final image paths and list what you'd still improve. Don't call it
finished on the strength of the code.

## Project notes

If the project has its own asset pipeline notes (CLAUDE.md, AGENTS.md, a kit/helper module),
follow them on top of this. For **Roblox**: 1 stud = 0.28 m, the avatar is ~5 studs (1.4 m),
and if the export maps Blender +Y to the model's front, run the inspector with
`--unit 0.28 studs --ref 1.4 --front +Y`.
