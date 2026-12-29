"""The file format of the downloadable map, and which tiles it holds (lower 48 states).

A pack (.ept) is: "EPT1", the number of tiles (u32), then one 20-byte entry per tile sorted by key
(u64 key = z<<48 | x<<24 | y, u64 offset, u32 length), then the tiles' bytes. Numbers are big-endian.
The Android app reads it with core/TilePack.kt (elevation-android); a shared test file keeps the two alike.
"""
import json, math, os, struct
from PIL import Image, ImageDraw, ImageFilter

BORDERS = os.path.join(os.path.dirname(__file__), '../../public/states/borders.json')
MASK_Z = 10      # the border is followed in tiles of this zoom (about 19 mi), plus one tile around it
REGION_Z = 6     # one file per tile of this zoom
NOT_LOWER_48 = {'AK', 'HI', 'PR', 'VI', 'GU', 'AS', 'MP'}


def key(z, x, y):
    return z << 48 | x << 24 | y


def write_pack(path, tiles):
    """`tiles`: (z, x, y) -> bytes. Written beside and renamed, so a half-written file never has the final name."""
    items = sorted((key(*k), v) for k, v in tiles.items())
    at = 8 + 20 * len(items)
    with open(path + '.part', 'wb') as f:
        f.write(b'EPT1' + struct.pack('>I', len(items)))
        for k, v in items:
            f.write(struct.pack('>QQI', k, at, len(v)))
            at += len(v)
        for _, v in items:
            f.write(v)
    os.replace(path + '.part', path)


def tile_xy(lng, lat, z):
    n = 2 ** z
    return (lng + 180) / 360 * n, (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n


def us_mask():
    """The zoom-10 tiles that touch the lower 48, as a set of (x, y)."""
    data = json.load(open(BORDERS))
    n = 2 ** MASK_Z
    img = Image.new('1', (n, n))
    draw = ImageDraw.Draw(img)
    for s in data['states']:
        if s['code'] in NOT_LOWER_48:
            continue
        for ring in s['rings']:
            x = y = 0
            pts = []
            for i in range(0, len(ring), 2):
                x, y = x + ring[i], y + ring[i + 1]
                pts.append(tile_xy(x / data['scale'], y / data['scale'], MASK_Z))
            draw.polygon(pts, fill=1, outline=1)
    px = img.convert('L').filter(ImageFilter.MaxFilter(3)).load()
    return {(x, y) for x in range(n) for y in range(n) if px[x, y]}


def tiles_at(mask, z):
    """Every tile of zoom z over the mask."""
    if z <= MASK_Z:
        k = MASK_Z - z
        return {(x >> k, y >> k) for x, y in mask}
    k = 2 ** (z - MASK_Z)
    return {(x * k + i, y * k + j) for x, y in mask for i in range(k) for j in range(k)}


def in_region(mask, region):
    k = MASK_Z - REGION_Z
    return {(x, y) for x, y in mask if (x >> k, y >> k) == region}
