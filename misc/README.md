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

## Build

`..\tools\build_all.ps1` builds these along with everything else (`.\tools\build_all.ps1 gen_cars` for one). By hand:

```
blender --background --factory-startup --python misc/generators/gen_cars.py
```

Install in Studio the same way as a library family (see [AGENTS.md](../AGENTS.md#install-from-source-in-roblox-studio)), using `misc/out/<family>/`.
