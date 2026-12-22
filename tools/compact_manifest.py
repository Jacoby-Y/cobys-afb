"""out/<family>/<family>.json -> <family>.compact.txt, the short input of InstallCompact in Studio.
Usage: python tools/compact_manifest.py <family> [...]"""
import json
import math
import os
import sys

root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
for gen in sys.argv[1:]:
    m = json.load(open(os.path.join(root, "out", gen, gen + ".json"), encoding="utf-8"))
    swatches, centres, lines = {}, {}, []
    for a in m["assets"]:
        light = a.get("light")
        lt = "-" if not light else ",".join(str(light[k]) for k in ("part", "kind", "brightness", "range", "color", "shadows"))
        lines.append("|".join(("A", a["name"], a["category"], a["collision"], a.get("pivot", "bottom"), lt)))
        groups = {}
        for pname, p in a["parts"].items():
            swatches[p["swatch"]] = (p["color"], p["material"], p["transparency"], p["reflectance"])
            centres[pname] = p["center"]
            flags = ("" if p["collide"] else "c") + ("d" if p["doubleSided"] else "")
            if pname == f"{a['name']}_{p['swatch']}":
                groups.setdefault(flags, []).append(p["swatch"])
            else:
                lines.append("|".join(("P", pname, p["swatch"], flags)))
        lines += ["|".join(("Q", flags, ",".join(s))) for flags, s in groups.items()]
    names = list(centres)
    a, b = max(((x, y) for i, x in enumerate(names) for y in names[i + 1:]),
               key=lambda pr: math.dist(centres[pr[0]][:2], centres[pr[1]][:2]))
    head = ["|".join(("G", gen, str(m["libraryVersion"]), m["buildHash"], m["libraryRoot"], m["importName"]))]
    head += ["|".join(("S", k) + tuple(str(v) for v in s)) for k, s in swatches.items()]
    head += ["|".join(["R", n] + [f"{v:.4f}" for v in centres[n]]) for n in (a, b)]
    text = "\n".join(head + lines) + "\n"
    open(os.path.join(root, "out", gen, gen + ".compact.txt"), "w", encoding="utf-8", newline="\n").write(text)
    print(gen, len(text))
