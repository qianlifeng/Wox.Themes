"""Rebuild the firework layers in theme.json. No runtime assets are needed."""

import json
import math
import random
from pathlib import Path

GOLD = "#FFBC55"
CORAL = "#FF7561"
ICE = "#72DFFF"
WHITE = "#FFF3D6"
ASCENT = 420
LIFETIME = 1750
HEIGHT = 72
WATERLINE = HEIGHT - 14


def dot(x, y, radius, color):
    return dict(kind="circle", x=round(x, 2), y=round(y, 2), radius=round(radius, 2), fill=color)


def glow(x, y, radius, color, strength=1):
    # Thin overlapping washes approximate a radial falloff on a WoxView canvas.
    return [dot(x, y, radius * i / 20, color + f"{round((11 - i / 2) * strength):02X}") for i in range(20, 0, -1)]


def spark(x, y, r, color):
    return [
        dot(x, y, r * 3.15, color + "18"),
        dot(x, y, r * 2.05, color + "50"),
        dot(x, y, r * 1.3, color + "B0"),
        dot(x, y, r * 0.93, WHITE),
    ]


def drawing(w, h, items, **position):
    style = dict(width=w, height=h, **position)
    return dict(type="drawing", props=dict(width=w, height=h, items=items, style=style))


def animate(node, frames, period=0, offset=0):
    keys = [
        dict(at=t, opacity=round(alpha, 3), scale=round(scale, 4), translateY=round(y, 2))
        for t, alpha, scale, y in frames
    ]
    if keys[0]["at"]:
        keys.insert(0, dict(at=0, opacity=0))
    if period and keys[-1]["at"] < period:
        keys.append(dict(at=period, opacity=0))
    node["props"]["timeline"] = dict(
        duration=keys[-1]["at"], loop=bool(period), elapsed=offset, keyframes=keys
    )
    return node


def rays(seed, radius, count):
    rng = random.Random(seed)
    for i in range(count):
        angle = math.tau * (i + rng.uniform(-0.43, 0.43)) / count
        distance = radius * rng.uniform(0.59, 1.10)
        yield math.cos(angle) * distance, math.sin(angle) * distance, rng.uniform(0.69, 1.22)


def place(node, key, side, center, top):
    node["key"] = key
    style = node["props"]["style"]
    if side in ("across", "bay", "center"):
        # Keep the whole burst in the span. The bay ends before the east tower.
        percent = 50 if side == "center" else center
        span_loss = style["width"] + (206 if side == "bay" else 0)
        offset = center if side == "center" else 0
        style.update(left=0, top=top, translateXPercent=percent,
                     translateX=round(offset - span_loss * percent / 100, 2))
    else:
        style.update({side: center - style["width"] / 2, "top": top})
    return node


def shell(seed, radius, color, height, delay=0, period=0, offset=0):
    """Sample groups of sparks on the same ballistic path at different ages."""
    mid = math.ceil(radius * 1.1 + 3)
    size = 2 * mid
    points = list(rays(seed, radius, round(radius * 1.23)))
    layers = []
    burst = delay + ASCENT

    def layer(items, frames, half=mid):
        node = drawing(2 * half, 2 * half, items, left=mid - half, top=mid - half)
        layers.append(animate(node, frames, period, offset))

    # The rocket slows near the apex. Its trailing embers arrive slightly later.
    for k in reversed(range(6)):
        items = spark(5, 5, 1.33 - 0.15 * k, GOLD)
        frames = []
        for ms in (0, 50, 120, 200, 280, 350, ASCENT):
            p = ms / ASCENT
            alpha = min(1, p * 8, (1 - p) * 6) * (1 - 0.14 * k)
            frames.append((delay + ms + k * 17, alpha, 1, height * (1 - p) ** 2.2))
        layer(items, frames, half=5)

    layer(
        # Translucent smoke preserves contrast on a bright desktop.
        glow(mid, mid, mid, "#18203C", 0.5) + glow(mid, mid, mid * 0.78, color),
        [
            (burst + t, a, s, 0)
            for t, a, s in [(0, 0, 0.45), (115, 0.86, 0.85), (480, 0.72, 1.2), (1350, 0, 1.45)]
        ],
    )
    layer(
        glow(mid, mid, 12, WHITE) + spark(mid, mid, 2.4, WHITE),
        [(burst + t, a, s, 0) for t, a, s in [(0, 0, 0.2), (26, 1, 1), (100, 0.68, 0.8), (310, 0, 0.4)]],
    )

    # Scaling about the centre supplies radial motion. Gravity is applied
    # separately so even upward-moving sparks eventually fall. Delay each
    # trail sample instead of drawing a permanent line to the explosion.
    def trajectory(lag, intensity, group=None):
        frames = []
        for ms in (0, 60, 145, 235, 350, 500, 680, 850, 990, 1100, 1210, 1330, 1470, 1610, LIFETIME):
            p = ms / LIFETIME
            scale = 1 - (1 - p) ** 3
            fall = 10 * p**2
            fade = min(1, p * 12, (1 - p) / 0.55)
            if lag:
                fade *= max(0, min(1, (0.81 - p) / 0.37))
            if group is not None and p > 0.53:
                fade *= 0.61 + 0.39 * math.sin(p * 32 + group * 2.1)
            frames.append((burst + ms + lag, fade * intensity, scale, fall))
        return frames

    for k in reversed(range(1, 6)):
        items = []
        for x, y, r in points:
            width = r * (1.25 - k * 0.12)
            items.append(dot(mid + x, mid + y, width, color))
        layer(items, trajectory(k * 55, 1 - k * 0.145))

    for group in range(3):
        items = []
        for i, (x, y, r) in enumerate(points[group::3]):
            items.extend(spark(mid + x, mid + y, r * 1.04, color))
            if i % 2 == 0:
                items.extend(
                    spark(mid + 0.48 * x, mid + 0.48 * y, r * 0.79, GOLD if color != GOLD else WHITE)
                )
        layer(items, trajectory(0, 1, group))

    return dict(type="stack", props=dict(style=dict(width=size, height=size)), children=layers)


def reflection(seed, color, delay, period, offset):
    rng = random.Random(seed)
    items = []
    for y in range(1, 19, 2):
        rects = []
        for _ in range(4):
            w = rng.uniform(2, 14)
            x = 40 + rng.gauss(0, 6 + y / 3) - w / 2
            rects.extend([round(x, 1), y, round(w, 1), 0.8])
        items.append(dict(kind="rects", rects=rects, fill=color + f"{160 - 7*y:02X}"))
    node = drawing(80, 20, items)
    node["props"]["style"]["width"] = 48
    node["props"]["style"]["height"] = HEIGHT - WATERLINE - 2
    frames = [
        (delay + ASCENT + t, a, s, 0)
        for t, a, s in [
            (0, 0, 0.65),
            (70, 1, 0.8),
            (230, 0.64, 0.9),
            (450, 0.89, 1),
            (720, 0.58, 0.95),
            (900, 0.68, 1),
            (1500, 0, 1),
        ]
    ]
    animate(node, frames, period, offset)
    # Spread the light over the water while the vertical ripple settles.
    for frame in node["props"]["timeline"]["keyframes"]:
        if "scale" in frame:
            size = frame.pop("scale")
            frame.update(scaleX=round(size * 1.14, 3), scaleY=round(1.6 - size, 3))
    return node


def show(specs, period=0):
    sky, water = [], []
    for seed, side, x, y, radius, color, time in specs:
        delay, offset = (0, (ASCENT - time) % period) if period else (time, 0)
        node = shell(seed, radius, color, WATERLINE - y, delay, period, offset)
        top = y - node["props"]["style"]["height"] / 2
        sky.append(place(node, f"shell-{seed}", side, x, top))
        echo = reflection(seed, color, delay, period, offset)
        # Use the same anchor for the burst and its reflection.
        echo["props"]["style"]["width"] = node["props"]["style"]["width"]
        water.append(place(echo, f"reflection-{seed}", side, x, WATERLINE + 1))
    return sky, water


def event(children, duration):
    root = dict(type="stack", children=children, props=dict(style=dict(left=0, right=0, top=0, bottom=0)))
    animate(root, [(0, 1, 1, 0), (duration, 1, 1, 0)])
    return dict(version=1, root=root)


def miniature(seed, size, color, **position):
    mid = size / 2
    items = glow(mid, mid, mid, color)
    for x, y, r in rays(seed, mid * 0.79, max(14, size // 2)):
        for i in range(4):
            t = 1 - i * 0.081
            items.append(
                dot(mid + x * t, mid + y * t, r * (0.8 - 0.1 * i), color + ("FE", "BB", "86", "41")[i])
            )
        items.extend(spark(mid + x, mid + y, 0.8 * r, color))
        if y > 0 or x > 0:
            items.append(dot(mid + x * 0.42, mid + y * 0.42, 0.65 * r, WHITE + "C8"))
    return drawing(size, size, items, **position)


def rebuild(theme):
    surfaces = theme["Surfaces"]
    top = surfaces["App"]["WoxView"]["OuterDecoration"]
    top["Insets"]["Top"] = HEIGHT
    scene = top["View"]["root"]["children"]
    fixed = {n.get("key"): n for n in scene}

    # Both vessels keep their size, bobbing and phase on a wider or narrower bay.
    for name, extent, fade in [("aqua-luna", 31, 26), ("star-ferry", -35, -30)]:
        boat = fixed[name + "-track"]["children"][0]
        frames = boat["props"]["timeline"]["keyframes"]
        for frame, percent in zip(frames, (extent, fade, -fade, -extent), strict=True):
            frame.pop("translateX", None)
            frame["translateXPercent"] = percent

    # The first frame doubles as the reduced-motion illustration.
    sky, water = show(
        [
            (10, "across", 33, 25, 20, GOLD, -620),
            (11, "bay", 80, 23, 18, CORAL, -540),
            (12, "left", 61, 22, 15, ICE, 1090),
            (13, "center", -16, 27, 20, GOLD, 2480),
            (14, "right", 65, 24, 17, GOLD, 4170),
            (15, "across", 28, 25, 18, CORAL, 5590),
        ],
        period=7920,
    )
    scene[:] = [
        fixed["sky-stars"],
        *sky,
        fixed["peak-backdrop"],
        fixed["skyline"],
        fixed["harbour-waterline"],
        *water,
        fixed["aqua-luna-track"],
        fixed["star-ferry-track"],
    ]

    finale, reflections = show(
        [
            (30, "across", 28, 25, 18, GOLD, 0),
            (31, "right", 99, 25, 18, GOLD, 155),
            (32, "center", 0, 28, 21, GOLD, 495),
        ]
    )
    top["Triggers"] = dict(
        OnClear=event(finale + reflections, 3000),
        OnInterval=[
            dict(
                MinIntervalMs=10500,
                MaxIntervalMs=18500,
                RandomPosition=dict(Edge="Top", Width=64, Height=HEIGHT, Left=110, Right=142, Top=0, Bottom=0),
                View=event(
                    [
                        place(shell(45, 16, WHITE, WATERLINE - 25), "silver", "left", 32, 2),
                        place(reflection(45, WHITE, 0, 0, 0), "silver-light", "left", 32, WATERLINE + 1),
                    ],
                    2500,
                ),
            )
        ],
    )

    action = surfaces["ActionContainer"]["WoxView"]["Background"]["View"]["root"]["children"]
    for i, (right, size, color) in enumerate([(110, 34, GOLD), (16, 32, CORAL)]):
        node = miniature(i, size, color, right=right, top=0)
        action[i + 1] = animate(
            node,
            [(0, 0.5, 0.42, 0), (190 + i * 95, 1, 0.86, 0), (455 + i * 95, 0.96, 1, 1), (820, 0.72, 1.02, 2)],
        )
    preview = surfaces["Preview"]["WoxView"]["Background"]["View"]["root"]["children"]
    preview[0] = miniature(19, 88, GOLD, right=20, top=16)
    preview[0]["props"]["style"]["opacity"] = 0.35


if __name__ == "__main__":
    path = Path(__file__).with_name("theme.json")
    theme = json.loads(path.read_text(encoding="utf-8"))
    rebuild(theme)
    path.write_text(json.dumps(theme, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
