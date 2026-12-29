"""Terrain packs from the public AWS Terrain Tiles (Mapzen terrarium; USGS 3DEP and others).

  dem.py regions               the regions to build, as JSON (for the workflow's matrix)
  dem.py low OUT               zoom 0-5, one file
  dem.py region X-Y OUT        dem-base-X-Y.ept (zoom 6-12) and dem-fine-X-Y.ept (zoom 13)

Heights are rounded to a step the slope hides (0.25 m on flat land, 1 m in the mountains) and saved as lossless WebP:
about a fifth of the size.
"""
import concurrent.futures as cf, io, json, os, sys, time, urllib.error, urllib.request
import numpy as np
from PIL import Image
from pack import REGION_Z, in_region, tiles_at, us_mask, write_pack

URL = 'https://elevation-tiles-prod.s3.amazonaws.com/terrarium/{}/{}/{}.png'
BASE_Z, FINE_Z = 12, 13
WORKERS = 24


def fetch(z, x, y):
    for attempt in range(6):
        try:
            return urllib.request.urlopen(URL.format(z, x, y), timeout=30).read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 404):
                return None  # the source has no such tile
        except OSError:
            pass
        time.sleep(1.5 ** attempt)
    raise RuntimeError(f'tile {z}/{x}/{y} could not be read')


def step_for(h, z):
    gy, gx = np.gradient(h, 40075016.7 / 2 ** z / 256 * 0.78)  # metres per pixel in the middle of the country
    slope = np.median(np.hypot(gx, gy))
    return 0.25 if slope < 0.02 else 0.5 if slope < 0.08 else 1.0


def encode(png, z):
    rgb = np.asarray(Image.open(io.BytesIO(png)).convert('RGB')).astype(np.int64)
    v = rgb[..., 0] * 65536 + rgb[..., 1] * 256 + rgb[..., 2]  # height + 32768, in 1/256 m
    unit = int(step_for(v / 256.0, z) * 256)
    v = np.minimum((v + unit // 2) // unit * unit, 0xFFFFFF)
    out = np.stack([v >> 16, v >> 8 & 255, v & 255], -1).astype(np.uint8)
    buf = io.BytesIO()
    Image.fromarray(out).save(buf, 'WEBP', lossless=True, quality=75, method=4)
    return buf.getvalue()


def one(t):
    png = fetch(*t)
    return t, encode(png, t[0]) if png else None


def build(path, wanted):
    with cf.ThreadPoolExecutor(WORKERS) as ex:
        got = dict(ex.map(one, sorted(wanted)))
    tiles = {k: v for k, v in got.items() if v}
    if len(tiles) < 0.98 * len(got):
        raise RuntimeError(f'{path}: only {len(tiles)} of {len(got)} tiles exist')
    write_pack(path, tiles)
    print(f'{os.path.basename(path)}: {len(tiles)} tiles, {os.path.getsize(path) / 1e6:.0f} MB', flush=True)


def main():
    cmd, mask = sys.argv[1], us_mask()
    if cmd == 'regions':
        print(json.dumps([f'{x}-{y}' for x, y in sorted(tiles_at(mask, REGION_Z))]))
    elif cmd == 'low':
        build(f'{sys.argv[2]}/dem-low.ept', {(z, x, y) for z in range(REGION_Z) for x, y in tiles_at(mask, z)})
    else:
        name, out = sys.argv[2], sys.argv[3]
        part = in_region(mask, tuple(map(int, name.split('-'))))
        build(f'{out}/dem-base-{name}.ept', {(z, x, y) for z in range(REGION_Z, BASE_Z + 1) for x, y in tiles_at(part, z)})
        build(f'{out}/dem-fine-{name}.ept', {(FINE_Z, x, y) for x, y in tiles_at(part, FINE_Z)})


if __name__ == '__main__':
    main()
