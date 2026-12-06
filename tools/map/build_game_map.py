"""Build a game-facing atlas without modifying DSH's source data or generator."""
import importlib.util
import json
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("atlas_source", Path(__file__).with_name("build_europe_map.py"))
source = importlib.util.module_from_spec(spec)
spec.loader.exec_module(source)
OUT = ROOT / "Assets/NewEra/Resources/StrategicMap"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    width, height = 2048, 1280
    # Scale the original projector rather than changing its margins or map extent.
    def point(lon, lat):
        x, y = source.MAIN.norm(source._unwrap(lon, 15), lat)
        return x * width, y * height

    land = Image.new("L", (width, height))
    pen = ImageDraw.Draw(land)
    for feature in source.load_geojson("ne_50m_land.geojson")["features"]:
        for polygon in source.iter_polys(feature["geometry"]):
            for index, ring in enumerate(polygon):
                pen.polygon([point(*p[:2]) for p in ring], fill=255 if index == 0 else 0)
    sea = Image.new("RGB", (width, height), "#497b87")
    ground = Image.new("RGB", (width, height), "#bac4a1")
    # Deterministic fine texture gives terrain a material surface, not random geography.
    pixels = ground.load()
    for y in range(height):
        for x in range(width):
            noise = ((x * 37 + y * 53 + (x * y) % 97) % 13) - 6
            pixels[x, y] = (186 + noise, 196 + noise, 161 + noise)
    sea.paste(ground, mask=land)
    coast = land.filter(ImageFilter.MaxFilter(7))
    coast = Image.eval(coast, lambda p: p)
    from PIL import ImageChops
    rim = ImageChops.subtract(coast, land)
    sea.paste(Image.new("RGB", sea.size, "#86a7a0"), mask=rim)
    dr = ImageDraw.Draw(sea)
    for name in ("ne_50m_rivers_lake_centerlines.geojson",):
        for feature in source.load_geojson(name)["features"]:
            for line in source.iter_lines(feature["geometry"]):
                dr.line([point(*p[:2]) for p in line], fill="#829eaa", width=1)
    for feature in source.load_geojson("ne_50m_lakes.geojson")["features"]:
        for polygon in source.iter_polys(feature["geometry"]):
            dr.polygon([point(*p[:2]) for p in polygon[0]], fill="#648e99")
    # Named mountain belts are broad illustrative relief, never an elevation model.
    belts = [
        [(-7, 43), (-3, 43), (0, 42.7), (2, 42.6)],
        [(5.8, 45), (7, 46), (9, 46.7), (11.5, 47), (14, 46.5)],
        [(9.5, 44.5), (11, 43.5), (13, 42.4), (15, 40.5), (16, 39)],
        [(17, 49), (20, 49), (24, 48), (25, 46), (23, 45)],
        [(6, 61), (8, 63), (12, 65), (16, 67)],
        [(-7, 31), (-4, 32), (0, 34), (5, 35)],
        [(30, 37), (33, 37.5), (36, 38), (40, 39)],
    ]
    for belt in belts:
        for a, b in zip(belt, belt[1:]):
            ax, ay = point(*a)
            bx, by = point(*b)
            steps = max(1, int(math.hypot(bx - ax, by - ay) / 9))
            for i in range(steps):
                t = i / steps
                x, y = ax + (bx - ax) * t, ay + (by - ay) * t
                if 0 <= x < width and 0 <= y < height and land.getpixel((int(x), int(y))):
                    dr.polygon([(x - 7, y + 4), (x, y - 8), (x + 8, y + 4)], fill="#8b9987")
                    dr.polygon([(x, y - 8), (x + 8, y + 4), (x + 1, y + 1)], fill="#728677")
                    dr.line([(x - 3, y - 3), (x, y - 8), (x + 3, y - 3)], fill="#d8ddca", width=1)
    sea.save(OUT / "terrain.png")
    folder = ROOT / "docs/大地图/data"
    payload = {name: json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))
               for name in ("locations", "roads", "polities", "regions")}
    payload["meta"] = json.loads((folder / "map_meta.json").read_text(encoding="utf-8"))
    (OUT / "atlas.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Built {width}x{height}; {len(payload['locations'])} locations, {len(payload['roads'])} routes")


if __name__ == "__main__":
    main()
