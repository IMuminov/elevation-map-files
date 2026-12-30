"""Aerial photo packs from the USGS National Map's public imagery tiles (public domain; USDA, USGS The National Map).

  photo.py low OUT             zoom 0-5, one file
  photo.py region X-Y OUT      photo-base-X-Y.ept (zoom 6-13) and photo-fine-X-Y.ept (zoom 14, about 25 ft a dot)
  photo.py index VERSION sums.txt sizes.txt > index.json     (the two lists as in index.py)

Saved again as WebP: about half the size. Few connections on purpose: it is a public server.
"""
import concurrent.futures as cf, io, json, os, sys, time, urllib.error, urllib.request
from PIL import Image
from pack import REGION_Z, in_region, tiles_at, us_mask, write_pack

URL = 'https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile/{}/{}/{}'
BASE_Z, FINE_Z = 13, 14
WORKERS = 6
QUALITY = 60
MIN_TOTAL = 15e9  # less than this: the source had gaps, do not publish


def fetch(z, x, y):
    why = None
    for attempt in range(9):
        try:
            return urllib.request.urlopen(URL.format(z, y, x), timeout=30).read()  # row before column
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None  # outside the photos: open sea, over the border
            why = e
        except OSError as e:
            why = e
        time.sleep(min(60, 2 ** attempt))
    raise RuntimeError(f'tile {z}/{x}/{y} could not be read: {why}')


def one(t):
    raw = fetch(*t)
    if not raw:
        return t, None
    buf = io.BytesIO()
    Image.open(io.BytesIO(raw)).convert('RGB').save(buf, 'WEBP', quality=QUALITY, method=6)
    return t, buf.getvalue()


def build(path, wanted):
    tiles, began = {}, time.time()
    with cf.ThreadPoolExecutor(WORKERS) as ex:
        for i, (t, v) in enumerate(ex.map(one, sorted(wanted)), 1):
            if v:
                tiles[t] = v
            if i % 5000 == 0:
                print(f'{i} of {len(wanted)}, {time.time() - began:.0f} s', flush=True)
    write_pack(path, tiles)
    print(f'{os.path.basename(path)}: {len(tiles)} of {len(wanted)} tiles, {os.path.getsize(path) / 1e6:.0f} MB', flush=True)


def index(version, sums, sizes, regions):
    want = {'photo-low.ept'} | {f'photo-{k}-{x}-{y}.ept' for x, y in regions for k in ('base', 'fine')}
    if want != set(sums):
        raise SystemExit(f'missing: {sorted(want - set(sums))}, not known: {sorted(set(sums) - want)}')
    if sum(sizes[n] for n in sums) < MIN_TOTAL:
        raise SystemExit('too small: photos are missing')
    files = [{'name': n, 'part': 'fine' if n.startswith('photo-fine-') else 'base', 'bytes': sizes[n], 'sha256': sums[n]} for n in sorted(sums)]
    return {'v': 1, 'version': version, 'regionZoom': REGION_Z, 'fineZoom': FINE_Z, 'files': files}


def main():
    cmd, mask = sys.argv[1], us_mask()
    if cmd == 'low':
        build(f'{sys.argv[2]}/photo-low.ept', {(z, x, y) for z in range(REGION_Z) for x, y in tiles_at(mask, z)})
    elif cmd == 'index':
        read = lambda p: [line.split() for line in open(p) if line.strip()]
        sums = {n: s for s, n in read(sys.argv[3])}
        sizes = {n: int(b) for b, n in read(sys.argv[4])}
        json.dump(index(sys.argv[2], sums, sizes, tiles_at(mask, REGION_Z)), sys.stdout, separators=(',', ':'))
    else:
        name, out = sys.argv[2], sys.argv[3]
        part = in_region(mask, tuple(map(int, name.split('-'))))
        build(f'{out}/photo-base-{name}.ept', {(z, x, y) for z in range(REGION_Z, BASE_Z + 1) for x, y in tiles_at(part, z)})
        build(f'{out}/photo-fine-{name}.ept', {(FINE_Z, x, y) for x, y in tiles_at(part, FINE_Z)})


if __name__ == '__main__':
    main()
