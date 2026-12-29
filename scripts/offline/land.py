"""Splits Planetiler's output (land.mbtiles, OpenMapTiles layout, © OpenStreetMap contributors) into packs:
land-low.ept (zoom 0-5) and land-X-Y.ept (zoom 6-13). Usage: land.py land.mbtiles OUT"""
import os, sqlite3, sys
from pack import REGION_Z, in_region, tiles_at, us_mask, write_pack

LAND_Z = 13


def main():
    db, out, mask = sqlite3.connect(sys.argv[1]), sys.argv[2], us_mask()

    def build(name, part, zooms):
        tiles = {}
        for z in zooms:
            want = tiles_at(part, z)
            x0, x1 = min(x for x, _ in want), max(x for x, _ in want)
            y0, y1 = min(y for _, y in want), max(y for _, y in want)
            top = 2 ** z - 1  # mbtiles count rows from the south
            rows = db.execute(
                'select tile_column, tile_row, tile_data from tiles where zoom_level=? and tile_column between ? and ? and tile_row between ? and ?',
                (z, x0, x1, top - y1, top - y0))
            for x, row, data in rows:
                if (x, top - row) in want:
                    tiles[(z, x, top - row)] = data
        if not tiles:
            print(f'{name}: no tiles', flush=True)
            return
        path = f'{out}/{name}.ept'
        write_pack(path, tiles)
        print(f'{name}: {len(tiles)} tiles, {os.path.getsize(path) / 1e6:.0f} MB', flush=True)

    build('land-low', mask, range(REGION_Z))
    for x, y in sorted(tiles_at(mask, REGION_Z)):
        build(f'land-{x}-{y}', in_region(mask, (x, y)), range(REGION_Z, LAND_Z + 1))


if __name__ == '__main__':
    main()
