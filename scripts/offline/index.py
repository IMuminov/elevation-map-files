"""Writes index.json for a folder listing of packs. Usage: index.py VERSION sums.txt sizes.txt > index.json
sums.txt: "<sha256>  <name>" lines; sizes.txt: "<bytes> <name>" lines. Fails when a region misses a part."""
import json, sys
from dem import FINE_Z
from pack import REGION_Z, tiles_at, us_mask


def index(version, sums, sizes, regions):
    files = [{'name': n, 'part': 'fine' if n.startswith('dem-fine-') else 'base', 'bytes': sizes[n], 'sha256': sums[n]} for n in sorted(sums)]
    names = set(sums)
    want = {'dem-low.ept', 'land-low.ept'} | {f'{k}-{x}-{y}.ept' for x, y in regions for k in ('dem-base', 'dem-fine', 'land')}
    if want - names:
        raise SystemExit(f'missing: {sorted(want - names)}')
    return {'v': 1, 'version': version, 'regionZoom': REGION_Z, 'fineZoom': FINE_Z, 'files': files}


if __name__ == '__main__':
    read = lambda p: [line.split() for line in open(p) if line.strip()]
    sums = {n: s for s, n in read(sys.argv[2])}
    sizes = {n: int(b) for b, n in read(sys.argv[3])}
    json.dump(index(sys.argv[1], sums, sizes, tiles_at(us_mask(), REGION_Z)), sys.stdout, separators=(',', ':'))
