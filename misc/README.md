# Misc. models

Models that have nothing to do with buildings: weapons, cars and other stand-alone props. They share the library's style, palette and Blender helpers but are kept apart from it: they build to `misc/out/`, are not listed in [CATALOG.md](../CATALOG.md) and are not in `dist/AssetLibrary.rbxm`.

| Folder | What |
|---|---|
| `generators/` | One script per family, e.g. `gen_cars.py`, `gen_weapons.py` |
| `out/<family>/` | Built output, same files as the main library (`.blend`, `.glb`, `.json`, `.install.luau`, `renders/`) |
| [NEXT_MODELS.md](NEXT_MODELS.md) | What's planned |

## Writing a misc generator

Same as a library generator (copy one from `../generators/`), with two changes: the paths point up one more folder, and `Library` is given the `misc/` folder so the build lands in `misc/out/`.

```python
HERE = os.path.dirname(os.path.abspath(__file__))
MISC = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(MISC, "..", "_core"))
sys.path.insert(0, os.path.join(MISC, "..", "generators"))  # only if you reuse helpers like gen_bath.loft
from lib_common import Library  # noqa: E402

lib = Library("gen_cars", root=MISC)
```

Follow [CONVENTIONS.md](../CONVENTIONS.md): pivot at the bottom centre, front toward -Z, colours from `_core/palette.py`.

Held items (weapons, tools) are seen close up, so they get more shape and detail than room props: bodies are lofted through rounded cross-sections (`loft` / `sweep_sec` in `gen_weapons.py`), not extruded side outlines, and the budget is about 8,000 triangles (up to 10,000 with a scope). Build them in metres at real size and scale to studs at the end (1 stud = 0.28 m).

- **Held items** (weapons, tools): call `a.grip((x, y, z))` with the hand position in final asset coordinates (studs, after any scaling). The pivot stays at the bottom centre; in Studio the Model gets a `Grip` Attachment there (oriented like the pivot, LookVector = front) and a `GripOffset` attribute, ready for a Tool's Handle.
- **Separate parts** (wheels, doors, a shotgun pump): `keep=True` and a role of their own each (`WheelFL`, `WheelFR`, `WheelRL`, `WheelRR`). Without `keep`, parts of one swatch merge into one mesh; two kept parts with the same role fail the build.
- **Names** are shared with the main library: a misc asset can't reuse a library asset's name.

## Build

`..\tools\build_all.ps1` builds these along with everything else (`.\tools\build_all.ps1 gen_cars` for one). By hand:

```
blender --background --factory-startup --python misc/generators/gen_cars.py
```

Install in Studio the same way as a library family (see [AGENTS.md](../AGENTS.md#install-from-source-in-roblox-studio)), using `misc/out/<family>/`. Misc models install into `ServerStorage.MiscLibrary` (not `AssetLibrary`), so saving `AssetLibrary` to `dist/AssetLibrary.rbxm` leaves them out. `Place` finds them too.
