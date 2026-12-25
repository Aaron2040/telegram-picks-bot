"""Compile a country lookup grid for the private league chooser.

Input: Natural Earth 1:10m Admin 0 countries and Admin 1 states (public domain).
Output: one lossless 16-bit index per cell, packed as PNG for local web decoding.
The first 1080 rows cover the planet. The rest refine the European coastline.
"""
import json
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
# Indices 1..10 must correspond to the country keys in globe.js. Ocean is 0.
AVAILABLE = "ENG ESP ITA DEU FRA NLD PRT BEL TUR DNK".split()
TILES = [(-180, 90, 6, 1080), (-22, 74, 30, 1500)]


def features(name):
    path = ROOT / "tmp" / f"{name}10m.geojson"
    return json.loads(path.read_text(encoding="utf8"))["features"]


def regions(names):
    # 1..10 are stable league IDs. Every other territory gets a distinct ID,
    # including overseas areas where the domestic competition is unavailable.
    for f in features("world"):
        props = f["properties"]
        code = props["ADM0_A3"]
        name = props.get("NAME_ES") or props["ADMIN"]
        fallback = len(names)
        names.append(name)
        index = fallback
        if code in AVAILABLE:
            index = AVAILABLE.index(code) + 1
            names[index] = name
        yield index, fallback, f["geometry"]
    names[1] = "Inglaterra"
    for f in features("states"):
        if f["properties"].get("gu_a3") == "ENG":
            yield 1, 1, f["geometry"]


def channels(index):
    # Two independent bytes survive lossless decoding in the browser.
    return index & 255, index >> 8, 0


def build():
    grids = [Image.new("RGB", (2160, h)) for _, _, _, h in TILES]
    pens = [ImageDraw.Draw(grid) for grid in grids]
    names = [""] * (len(AVAILABLE) + 1)
    for index, fallback, geo in regions(names):
        polys = geo["coordinates"]
        if geo["type"] == "Polygon":
            polys = [polys]
        for polygon in polys:
            for n, ring in enumerate(polygon):
                xs, ys = zip(*ring)
                west, east, north, south = min(xs), max(xs), max(ys), min(ys)
                # Exclude overseas territories from domestic league highlighting.
                color = index if index > 10 or (-32 < west < 50 and 25 < north < 74) else fallback
                for (x, y, scale, h), pen in zip(TILES, pens):
                    if east < x or west > x + 2160 / scale or south > y or north < y - h / scale:
                        continue
                    if max(east - west, north - south) * scale < .6:
                        continue
                    pts = [((lon - x) * scale, (y - lat) * scale) for lon, lat in ring]
                    pen.polygon(pts, fill=channels(color) if not n else 0)
    atlas = Image.new("RGB", (2160, sum(grid.height for grid in grids)))
    atlas.paste(grids[0])
    atlas.paste(grids[1], (0, grids[0].height))
    for num, (lon, lat) in enumerate([(-1.5, 52.6), (-3.6, 40.4), (12.5, 42.8),
                                     (10.5, 51), (2, 46.5), (5.7, 52.1), (-8, 39.8),
                                     (4.5, 50.6), (34.4, 39), (9.2, 56.3)], 1):
        for x, y, s, h in TILES:
            assert atlas.getpixel((int((lon-x)*s), (1080 if s==30 else 0)+int((y-lat)*s))) == channels(num), num
    target = ROOT / "webapp" / "lab" / "atlas.png"
    # The map and its localised names share the existing flags module.
    module = target.with_name("flags.js")
    original = module.read_text(encoding="utf8")
    header, images = original.split("export default ", 1)
    header = header.split("export const countryNames = ", 1)[0]
    assert all(names[1:]) and len(names) < 65536
    labels = json.dumps(names, ensure_ascii=False, separators=(",", ":"))
    module.write_text(f"{header}export const countryNames = {labels};\nexport default {images}", encoding="utf8")
    atlas.save(target, optimize=True)
    print(target.name, target.stat().st_size, "bytes")


if __name__ == "__main__":
    build()
