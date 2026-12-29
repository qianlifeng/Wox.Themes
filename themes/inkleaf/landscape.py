"""Rebuild the static query illustration in theme.json using only Python 3."""

import json
from itertools import groupby
from pathlib import Path
from random import Random

WIDTH, HEIGHT = 248, 46
PAPER, MIST, ROCK, INK = range(4)
PALETTE = {MIST: "#B9BAB4", ROCK: "#656661", INK: "#232422"}


def landscape():
    rng = Random(17)
    pixels = [[PAPER] * WIDTH for _ in range(HEIGHT)]

    def line(x, y, length, tone=INK):
        for i in range(max(0, x), min(x + length, WIDTH)):
            pixels[y][i] = tone

    def ridge(points, base, tone, roughness):
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            for x in range(x0, x1):
                top = round(y0 + (y1 - y0) * (x - x0) / (x1 - x0) + rng.uniform(-roughness, roughness))
                for y in range(top, base + 1):
                    pixels[y][x] = tone

    def pine(x, y, height, tone):
        for dy in range(height):
            radius = round(dy * 0.21 * (0.6 + (dy % 5) / 8)) if dy < 0.86 * (height - 1) else 0
            line(x - radius, y - height + dy + 1, 2 * radius + 1, tone)

    # Sunset and birds.
    for y in range(4, 27):
        for x in range(72, 95):
            if (x - 83) ** 2 + (y - 15) ** 2 < 121:
                pixels[y][x] = INK if y < 17 or (x + y) % 2 else ROCK
    for x, y, wing in [(12, 17, 3), (26, 9, 4), (43, 12, 2), (39, 4, 2)]:
        for j in range(wing + 1):
            level = y + round((wing - j) ** 2 / wing * 0.65)
            line(x - j, level, 1)
            line(x + j, level, 1)
        line(x - wing - 1, y, 2)
        line(x + wing, y, 2)
    for x, y, length in [(58, 16, 19), (64, 18, 24), (91, 12, 14), (79, 20, 23)]:
        line(x, y, length, PAPER)

    # Dither opposite faces of the mountain in different pairs of greys.
    ridge([(6, 34), (24, 28), (32, 29), (53, 21), (68, 24), (74, 22), (85, 26), (109, 16),
           (129, 23), (161, 12), (171, 14), (189, 8), (215, 23), (238, 19), (248, 34)], 33, MIST, 0.7)
    ridge([(0, 34), (30, 32), (61, 27), (75, 31), (99, 26), (118, 18), (124, 17), (140, 4),
           (145, 6), (151, 12), (160, 15), (171, 22), (205, 31)], 33, ROCK, 0.65)
    for y in range(4, 34):
        for x in range(96, 205):
            if pixels[y][x] != ROCK:
                continue
            crest = 141 - (y - 4) * 0.61 + rng.uniform(-1.3, 1.3)
            if y < 13 + 3 * ((x // 4) % 2) + rng.random() * 3 and (x < crest or x > crest + 5):
                pixels[y][x] = PAPER if x < crest else MIST
            elif x < crest:
                pixels[y][x] = MIST if (x + y) % 2 or y > 28 else ROCK
            elif (x + y) % 2 == 0 or x < crest + 3:
                pixels[y][x] = INK

    for x in range(104, 240, 3):
        pine(x, 33, rng.randint(2, 6) + max(0, (x - 158) // 10), ROCK)
    ridge([(93, 34), (132, 32), (158, 29), (173, 30), (187, 26), (214, 27), (232, 29), (248, 31)], 34, INK, 1)
    for x, y, height in [(152, 31, 9), (161, 31, 14), (169, 31, 8), (176, 31, 11),
                         (206, 28, 12), (215, 30, 21), (226, 31, 30), (237, 32, 20), (244, 32, 12)]:
        pine(x, y, height, INK)

    # Cabin with a pitched roof and chimney.
    for y in range(7):
        line(182 - y, 16 + y, 13 + 2 * y)
        if y >= 2:
            line(184 - y, 16 + y, 2 * y - 3, PAPER)
    for y in range(23, 29):
        line(177, y, 22)
        line(178, y, 9, PAPER)
        if y >= 24:
            line(181, y, 3)
    for y in (24, 25):
        line(190, y, 2, PAPER)
        line(194, y, 2, PAPER)
    for y in range(13, 18):
        line(192, y, 2)
    for x, y in [(191, 11), (190, 10), (187, 9), (185, 9), (181, 8)]:
        line(x, y, 2, ROCK)

    # Mirror the shoreline in broken, progressively shorter rows.
    for x in range(5, WIDTH):
        for dy in range(0, 10, 2):
            tone = pixels[33 - dy][x]
            if tone and rng.random() < 0.85 - dy * 0.085:
                line(x, 35 + dy, 1, max(MIST, tone - 1))
    for x, y, length in [(22, 34, 46), (45, 36, 13), (72, 37, 19), (74, 39, 12), (78, 41, 7),
                         (81, 43, 4), (101, 36, 29), (116, 38, 7), (146, 37, 52), (159, 39, 16),
                         (182, 41, 12), (202, 39, 31), (218, 37, 27), (230, 41, 9)]:
        line(x, y, length)
    return pixels


def drawing():
    # Leave paper transparent and combine adjacent pixels into horizontal runs.
    runs = {tone: [] for tone in PALETTE}
    for y, row in enumerate(landscape()):
        x = 0
        for tone, group in groupby(row):
            length = len(list(group))
            if tone != PAPER:
                runs[tone].extend([x, y, length, 1])
            x += length
    items = [dict(kind="rects", fill=color, rects=runs[tone]) for tone, color in PALETTE.items()]
    style = dict(right=2, bottom=3, width=WIDTH, height=HEIGHT)
    return dict(type="drawing", props=dict(width=WIDTH, height=HEIGHT, style=style, items=items))


if __name__ == "__main__":
    path = Path(__file__).with_name("theme.json")
    theme = json.loads(path.read_text(encoding="utf-8"))
    view = dict(version=1, root=dict(type="stack", children=[drawing()]))
    query = dict(WoxView=dict(Background=dict(MinFreeWidth=WIDTH + 24, View=view)))
    # Keep the generated drawing compact without minifying the editable styles.
    theme["Surfaces"]["QueryBox"] = "__landscape__"
    document = json.dumps(theme, ensure_ascii=False, indent=2)
    compact = json.dumps(query, separators=(",", ":"))
    path.write_text(document.replace('"__landscape__"', compact) + "\n", encoding="utf-8")
