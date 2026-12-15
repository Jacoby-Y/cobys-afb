"""Shrink the repo's PNG renders in place: 256-colour palette PNGs, same file names.

    uv run --no-project --with pillow python tools/compress_images.py [folder ...]

With no folders it does the whole repo (skipping .git). Images that are already
palette PNGs are left alone, so running it again is safe and fast. PNGs written in the
last 30 seconds are skipped (another family's Blender may still be writing them), and a
file that can't be read is reported and skipped, so parallel builds can't break a run.
"""
import os
import sys
import time

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def compress(path):
    im = Image.open(path)
    if im.mode == "P":
        return 0
    im.load()
    before = os.path.getsize(path)
    if im.mode != "RGBA":
        im = im.convert("RGBA")
    # Renders are opaque: drop alpha so the better RGB quantizer can be used.
    if im.getchannel("A").getextrema()[0] == 255:
        out = im.convert("RGB").quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG)
    else:
        out = im.quantize(256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.FLOYDSTEINBERG)
    out.save(path, optimize=True)
    return before - os.path.getsize(path)


def main(folders):
    saved = n = 0
    for folder in folders or [ROOT]:
        for d, dirs, files in os.walk(folder):
            dirs[:] = [x for x in dirs if x != ".git"]
            for f in files:
                if f.lower().endswith(".png"):
                    path = os.path.join(d, f)
                    try:
                        if time.time() - os.path.getmtime(path) < 30:
                            continue
                        s = compress(path)
                    except Exception as e:  # half-written or locked file: leave it for the next run
                        print(f"skipped {path}: {e}")
                        continue
                    saved += s
                    n += s > 0
    print(f"compressed {n} PNGs, saved {saved / 1e6:.1f} MB")


if __name__ == "__main__":
    main(sys.argv[1:])
