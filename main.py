#!/usr/bin/env python3
"""The Cat Is Innocent: one flat illustration, drawn in pure stdlib.

A prim orange cat sits upright with its eyes serenely closed and a
sheet of toilet paper draped over its head like a veil. The rest of
the roll trails in a long white ribbon across the floor from the bare
cardboard tube still hanging on the wall holder, and ends tucked
under the cat's front paws. One clue, no caption.

Everything is rasterised by hand into a supersampled pixel buffer
(filled ellipses, polygons and stamped discs) and encoded as a
1024x1024 PNG with zlib. No randomness, no network, no fonts:
two runs produce byte-identical output.
"""

import math
import os
import struct
import zlib

SIZE = 1024
SS = 2                      # supersampling factor for clean edges
W = SIZE * SS
BUF = bytearray(W * W * 3)


def _set(x, y, rgb):
    i = (y * W + x) * 3
    BUF[i], BUF[i + 1], BUF[i + 2] = rgb


def _span(y, x0, x1, rgb):
    if y < 0 or y >= W:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    BUF[i:i + (x1 - x0 + 1) * 3] = bytes(rgb) * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, rgb):
    for y in range(int(y0 * SS), int(y1 * SS) + 1):
        _span(y, int(x0 * SS), int(x1 * SS), rgb)


def ellipse(cx, cy, rx, ry, rgb):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(y, int(cx - dx), int(cx + dx), rgb)


def polygon(points, rgb):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for a, b in zip(nodes[::2], nodes[1::2]):
            _span(y, int(a), int(b), rgb)


def disc(cx, cy, r, rgb):
    ellipse(cx, cy, r, r, rgb)


def stroke(points, width, rgb, step=3.0):
    """Thick polyline: stamp discs along every segment."""
    r = width / 2
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        dist = math.hypot(x1 - x0, y1 - y0)
        n = max(1, int(dist / step))
        for i in range(n + 1):
            disc(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, r, rgb)


def arc(cx, cy, r, a0, a1, width, rgb):
    pts = []
    steps = max(8, int(abs(a1 - a0) * r / 4))
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    stroke(pts, width, rgb)


def curve(points, samples=220):
    """Catmull-Rom spline through points, for the paper ribbon."""
    pts = [points[0]] + list(points) + [points[-1]]
    out = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        seg = max(4, samples // (len(points) - 1))
        for j in range(seg):
            t = j / seg
            t2, t3 = t * t, t * t * t
            out.append(tuple(
                0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t
                       + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                       + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3)
                for k in (0, 1)))
    out.append(points[-1])
    return out


def downscale():
    rows = []
    for y in range(SIZE):
        row = bytearray()
        base = y * SS * W * 3
        for x in range(SIZE):
            i = base + x * SS * 3
            j = i + W * 3
            row += bytes((
                (BUF[i] + BUF[i + 3] + BUF[j] + BUF[j + 3]) // 4,
                (BUF[i + 1] + BUF[i + 4] + BUF[j + 1] + BUF[j + 4]) // 4,
                (BUF[i + 2] + BUF[i + 5] + BUF[j + 2] + BUF[j + 5]) // 4,
            ))
        rows.append(bytes(row))
    return rows


def write_png(path, rows):
    raw = b"".join(b"\x00" + r for r in rows)

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


WALL = (243, 229, 207)
FLOOR = (176, 122, 74)
FLOOR_LINE = (150, 100, 58)
TRIM = (250, 246, 238)
DOOR_IN = (34, 88, 95)
DOOR_TILE = (52, 117, 124)
RUG = (46, 127, 122)
RUG_EDGE = (34, 100, 96)
PAPER = (255, 255, 255)
PAPER_EDGE = (198, 198, 192)
PAPER_SHADE = (158, 108, 66)
TUBE = (183, 138, 92)
TUBE_DARK = (141, 103, 64)
CHROME = (148, 156, 164)
CAT = (245, 155, 60)
CAT_DARK = (216, 121, 36)
CREAM = (255, 241, 221)
PINK = (242, 160, 160)
NOSE = (232, 118, 128)
INK = (74, 48, 32)


def perforations(pts, every=16, half=17):
    for i in range(every, len(pts) - 4, every):
        x, y = pts[i]
        dx, dy = pts[i + 3][0] - pts[i - 3][0], pts[i + 3][1] - pts[i - 3][1]
        norm = math.hypot(dx, dy) or 1
        px, py = -dy / norm, dx / norm
        for t in (-half, -half / 3, half / 3, half):
            disc(x + px * t, y + py * t, 3.2, PAPER_EDGE)


def draw_scene():
    # Room: warm wall, plank floor, baseboard.
    rect(0, 0, SIZE, 664, WALL)
    rect(0, 664, SIZE, SIZE, FLOOR)
    for y in (736, 812, 890, 962):
        rect(0, y, SIZE, y + 5, FLOOR_LINE)
    for x, y in ((180, 664), (560, 736), (880, 664), (330, 812),
                 (720, 890), (120, 890), (950, 812)):
        rect(x, y, x + 5, y + 72, FLOOR_LINE)
    rect(0, 636, SIZE, 668, TRIM)

    # Rug under the cat.
    ellipse(712, 912, 338, 96, RUG_EDGE)
    ellipse(712, 906, 322, 88, RUG)

    # Bathroom doorway on the left, door ajar into teal tile.
    rect(52, 72, 328, 668, TRIM)
    rect(82, 102, 298, 668, DOOR_IN)
    rect(82, 102, 298, 330, DOOR_TILE)
    for y in (158, 214, 270):
        rect(82, y, 298, y + 4, DOOR_IN)
    polygon([(298, 102), (252, 140), (252, 668), (298, 668)], (40, 102, 110))
    disc(268, 400, 9, CHROME)

    # The evidence: a bare cardboard tube on its holder...
    rect(362, 322, 392, 392, CHROME)
    rect(386, 346, 424, 366, CHROME)
    rect(408, 310, 500, 402, TUBE)
    ellipse(408, 356, 18, 46, TUBE_DARK)
    ellipse(500, 356, 18, 46, TUBE)
    ellipse(500, 356, 8, 22, TUBE_DARK)
    rect(408, 310, 500, 338, PAPER)          # last scrap still wrapped on
    rect(408, 338, 500, 344, PAPER_EDGE)
    for x in (434, 458, 480):
        rect(x, 348, x + 4, 398, TUBE_DARK)

    # ...and the whole roll trailed across the floor to the cat.
    ribbon = curve([(452, 402), (428, 502), (472, 592), (416, 682),
                    (474, 762), (356, 836), (524, 892), (664, 850),
                    (716, 902)])
    stroke([(x + 7, y + 11) for x, y in ribbon], 56, PAPER_SHADE, step=5)
    stroke(ribbon, 58, PAPER_EDGE, step=5)
    stroke(ribbon, 50, PAPER, step=5)
    perforations(ribbon)
    polygon([(286, 884), (352, 868), (366, 908), (300, 926)], PAPER)
    polygon([(150, 770), (204, 758), (212, 792), (158, 804)], PAPER)

    # Cat, sitting primly: tail curled round, front paws together.
    ellipse(725, 928, 238, 44, RUG_EDGE)
    tail = curve([(848, 742), (928, 830), (862, 922), (748, 940)])
    stroke(tail, 58, CAT, step=5)
    for x, y in ((902, 812), (884, 878), (816, 922)):
        stroke([(x - 16, y - 20), (x + 14, y + 18)], 13, CAT_DARK)
    ellipse(725, 808, 198, 168, CAT)
    ellipse(572, 850, 82, 98, CAT)
    ellipse(878, 850, 82, 98, CAT)
    arc(572, 850, 82, -1.2, 1.5, 9, CAT_DARK)
    arc(878, 850, 82, 1.6, 4.3, 9, CAT_DARK)
    ellipse(725, 696, 138, 172, CAT)
    ellipse(725, 736, 84, 128, CREAM)
    rect(650, 716, 702, 902, CAT)
    rect(748, 716, 800, 902, CAT)
    stroke([(652, 740), (652, 892)], 8, CAT_DARK)
    stroke([(798, 740), (798, 892)], 8, CAT_DARK)
    # The ribbon's end, tucked visibly under the front paws.
    tongue = curve([(548, 898), (628, 928), (716, 920)])
    stroke(tongue, 56, PAPER_EDGE, step=5)
    stroke(tongue, 48, PAPER, step=5)
    perforations(tongue, every=30, half=15)
    ellipse(676, 908, 44, 27, CREAM)
    ellipse(774, 908, 44, 27, CREAM)
    for x in (662, 690, 760, 788):
        stroke([(x, 892), (x, 914)], 5, INK)
    arc(878, 850, 96, 0.4, 2.2, 9, CAT_DARK)

    # Head: ears up, eyes serenely shut, blameless.
    polygon([(608, 398), (636, 258), (720, 350)], CAT)
    polygon([(842, 398), (814, 258), (730, 350)], CAT)
    polygon([(632, 372), (648, 300), (694, 350)], PINK)
    polygon([(818, 372), (802, 300), (756, 350)], PINK)
    disc(725, 474, 154, CAT)
    for x0, y0, x1, y1 in ((586, 512, 626, 524), (588, 556, 628, 552),
                           (864, 512, 824, 524), (862, 556, 822, 552)):
        stroke([(x0, y0), (x1, y1)], 11, CAT_DARK)
    ellipse(725, 552, 88, 60, CREAM)
    polygon([(705, 524), (745, 524), (725, 548)], NOSE)
    arc(707, 550, 18, 0.1, 2.6, 6, INK)
    arc(743, 550, 18, 0.5, 3.0, 6, INK)
    arc(660, 486, 31, math.pi * 1.08, math.pi * 1.92, 10, INK)
    arc(790, 486, 31, math.pi * 1.08, math.pi * 1.92, 10, INK)
    for x0, y0, x1, y1 in ((648, 540, 522, 518), (646, 564, 528, 574),
                           (802, 540, 928, 518), (804, 564, 922, 574)):
        stroke([(x0, y0), (x1, y1)], 5, INK)

    # The veil: one sheet of the roll, worn like a bonnet.
    band = [(598, 436), (638, 322), (725, 294), (812, 322), (852, 436),
            (802, 458), (725, 430), (648, 458)]
    drape_l = [(594, 424), (652, 452), (644, 652), (598, 620)]
    drape_r = [(856, 424), (798, 452), (806, 652), (852, 620)]
    for shape in (band, drape_l, drape_r):
        polygon([(x + 6, y + 8) for x, y in shape], PAPER_EDGE)
    for shape in (band, drape_l, drape_r):
        polygon(shape, PAPER)
    for x in range(640, 820, 30):
        disc(x, 356 + abs(x - 725) // 6, 3.4, PAPER_EDGE)
    for x, y in ((618, 606), (644, 622), (832, 606), (806, 622)):
        disc(x, y, 3.4, PAPER_EDGE)


def main():
    draw_scene()
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    n = write_png(out, downscale())
    print("wrote %s (%d bytes, %dx%d)" % (out, n, SIZE, SIZE))


if __name__ == "__main__":
    main()
