"""Generate the vector artwork and motion in theme.json using only Python 3."""

import json
import math
import re
from itertools import count
from pathlib import Path

PERIOD = 36000
FUR, STRIPE, MILK, PINK = "#E8833A", "#C45D20", "#FFF6E8", "#F2A2A2"
INK, EDGE, LIGHT = "#2A1D15", "#803E23", "#FFAC52"
BOX = dict(width=120, height=64)
# Leave room for an event transform at the peak of a jump or a corner turn.
SIDE, TOP, BOTTOM = 96, 96, 52
GARDEN = dict(left=SIDE-56, right=SIDE-56, top=TOP-82, bottom=0)


# Each branch borrows poses from the original patrol. The two timestamps
# after its name are the exact entry and exit poses. Interior cues are
# (local time, pose time). Only the listed joints borrow the interior poses.
# The butterfly and the kitten have separate paths but always arrive together.
BRANCHES = {
    "sniff": (0, 0, 3300, dict(
        gaze=[(450, 17400), (880, 27500), (1370, 17500), (2180, 22200), (2680, 20250)],
        neck=[(550, 17400), (1450, 27500), (2100, 17400), (2500, 20140)],
        tail=[(810, 930), (1700, 6560), (2200, 4000)],
        lids=[(2000, 0), (2110, 1450), (2220, 0)],
        ears=[(420, 0), (520, 2605), (660, 0), (2500, 0), (2590, 625), (2700, 0)])),
    "loaf": (0, 0, 6200, dict(
        neck=[(450, 23600), (1000, 24100), (1580, 24700), (3650, 25600), (4920, 26500), (5660, 17400)],
        gaze=[(650, 23600), (1300, 24700), (4930, 26500), (5500, 17400)],
        lids=[(360, 0), (840, 24100), (5010, 26500), (5350, 26900)],
        yawn=[(410, 23560), (940, 24100), (1450, 24560)],
        breath=[(600, 23500), (1100, 24000), (2000, 24500), (2750, 25100),
                (3550, 25800), (4380, 26300), (5200, 26900)],
        ears=[(3600, 0), (3700, 625), (3850, 0)],
        tail=[(1350, 7070), (2690, 6560), (3790, 7070), (4150, 5900), (4930, 7070)])),
    "short_turn": (2480, 34480, 1820, dict(
        body=[(470, 10280), (490, 10310), (1030, 35750)],
        gaze=[(290, 3040), (470, 10280), (490, 10310), (1020, 17400)],
        neck=[(290, 3020), (470, 10280), (490, 10310), (1100, 17400)],
        tail=[(470, 10280), (490, 10310), (1030, 35750)],
        path=[(1090, 2480)], steps=[(1090, 570), (1270, 750), (1440, 925), (1620, 1100)],
        fly=[(620, 2860), (1190, 34800)],
        lids=[(370, 0), (465, 1450), (570, 0)])),
    "watch": (5830, 5830, 3850, dict(
        body=[(610, 10280), (3010, 10280)],
        gaze=[(390, 3620), (820, 3320), (1550, 3040), (2350, 2490), (2920, 3620)],
        neck=[(610, 10280), (1030, 3310), (1750, 3020), (2470, 10280), (2990, 3640)],
        lids=[(2130, 0), (2230, 1450), (2350, 0)],
        ears=[(1480, 0), (1570, 2605), (1710, 0)],
        tail=[(650, 35750), (1390, 7070), (2160, 5900), (3000, 6560)],
        fly=[(580, 32900), (1360, 33800), (2180, 5150), (2750, 32900), (3250, 6010)])),
    "middle_turn": (5830, 33350, 1550, dict(
        body=[(480, 10280), (500, 10310), (850, 35750)],
        gaze=[(260, 3620), (480, 10280), (500, 10310), (930, 17400)],
        neck=[(480, 10280), (500, 10310), (970, 17400)],
        tail=[(480, 10280), (500, 10310), (900, 35750)],
        lids=[(410, 0), (490, 1450), (580, 0)], fly=[(550, 32900), (1120, 33800)])),
    "retreat": (11000, 10300, 2300, dict(
        body=[(1130, 13250), (1720, 14100), (2080, 10700)],
        neck=[(530, 13250), (1050, 13600), (1470, 14100), (1910, 11600)],
        gaze=[(480, 13230), (960, 13700), (1340, 14060), (1940, 11600)],
        lids=[(1020, 0), (1120, 1450), (1250, 0)],
        path=[(1640, 11000)], tail=[(870, 12700), (1640, 14100)],
        fly=[(490, 12130), (1080, 12680), (1450, 13050), (1840, 12680)])),
    "rim_turn": (10300, 29600, 1210, dict(
        neck=[(330, 17400), (770, 29000)], gaze=[(320, 17400), (700, 29000)],
        body=[(420, 35750)], tail=[(430, 35750)], path=[(370, 10300)],
        steps=[(370, 570), (560, 750), (780, 925), (991, 1100)],
        fly=[(320, 10650), (630, 9360), (920, 28850)])),
    "follow": (15500, 26900, 3580, dict(
        neck=[(640, 16500), (1400, 17400), (2210, 18100), (2950, 27500)],
        gaze=[(510, 16500), (1320, 17400), (1920, 18100), (2820, 27500)],
        tail=[(710, 16300), (1790, 17600), (2550, 19500)],
        lids=[(1480, 0), (1600, 1450), (1700, 0)],
        fly=[(490, 16050), (950, 16550), (1590, 23100), (2270, 23800), (2880, 24700), (3290, 26300)])),
    "again": (31500, 8070, 2230, dict(
        body=[(470, 10310), (490, 10280), (1020, 880)],
        lids=[(180, 0), (420, 0), (480, 1450), (580, 0)],
        neck=[(470, 10310), (490, 10280), (910, 6050), (1510, 880)],
        gaze=[(470, 10310), (490, 10280), (930, 6030), (1620, 880)],
        tail=[(470, 10310), (490, 10280), (980, 930)], path=[(880, 31500)],
        steps=[(880, 570), (1080, 750), (1270, 925), (1470, 1100), (1650, 1280),
               (1790, 1430), (1940, 1580), (2090, 1730)],
        fly=[(600, 32300), (1060, 7320), (1500, 7770), (1780, 8150)])),
}


def playback():
    # Labels with the same pose can have different exits. A nap or a second
    # look must end before another one can start, even on a very long search.
    choices = []

    def link(src, dst, span, weight, low, high):
        start, end = BRANCH_TIMES[span] if isinstance(span, str) else span
        choices.append(dict(From=src, To=dst, StartMs=start, EndMs=end, Weight=weight,
                            MinDurationMs=low, MaxDurationMs=high))

    link("home", "awake", "sniff", 3, 2300, 4600)
    link("home", "awake", "loaf", 2, 5100, 9800)
    for origin in ("home", "awake"):
        link(origin, "listen", (0, 2480), 6, 2030, 3230)
    link("listen", "left", "short_turn", 2, 1420, 2400)
    link("listen", "chase", (2480, 3520), 9, 760, 1850)
    link("chase", "middle", (3520, 5830), 1, 1860, 2650)
    link("middle", "alert", "watch", 4, 3210, 6100)
    for origin in ("middle", "alert"):
        link(origin, "return", "middle_turn", 3, 1300, 2350)
        link(origin, "pot", (5830, 8070), 7, 2020, 2540)
    link("pot", "rim", (8070, 10300), 1, 1940, 3100)
    link("rim", "back", "rim_turn", 2, 1060, 1730)
    link("rim", "edge", (10300, 11000), 8, 590, 960)
    link("edge", "safe", "retreat", 3, 1940, 3700)
    link("safe", "back", "rim_turn", 1, 1070, 1800)
    link("edge", "drop", (11000, 14100), 7, 2320, 4700)
    link("drop", "perch", (14100, 15500), 1, 1310, 1530)
    link("perch", "up", "follow", 3, 2890, 4490)
    link("perch", "swat", (15500, 20000), 7, 3730, 5600)
    link("swat", "sleep", (20000, 23300), 1, 2880, 3840)
    link("sleep", "up", (23300, 26900), 1, 3260, 7240)
    link("up", "back", (26900, 29600), 1, 2420, 2910)
    link("back", "crossing", (29600, 31500), 1, 1630, 2270)
    link("crossing", "pot", "again", 3, 1940, 2720)
    link("crossing", "return", (31500, 33350), 7, 1410, 2420)
    link("return", "left", (33350, 34480), 1, 970, 1460)
    link("left", "home", (34480, PERIOD), 1, 1260, 1920)
    return dict(Start="home", Segments=choices)


# Leave a guard frame between unrelated ranges. Playback never samples it.
BRANCH_TIMES = {}
cursor = PERIOD
for name, (_, _, duration, _) in BRANCHES.items():
    BRANCH_TIMES[name] = cursor+1, cursor+1+duration
    cursor += 1+duration


def extend(values, part, curve):
    """Bake alternate routes into the same rig, sharing the original art."""
    def sample(t):
        for a, b in zip(values, values[1:]):
            if a[0] <= t < b[0]:
                # Branch endpoints must match Wox's eased sample, even
                # when a flower or wing is halfway through a stroke.
                u = (t-a[0])/(b[0]-a[0])
                if curve == "easeInOut":
                    u = u*u*(3-2*u)
                else:
                    assert curve is None
                return tuple(x if isinstance(x, bool) else x+(y-x)*u for x, y in zip(a[1:], b[1:]))
        assert t == values[-1][0]
        return tuple(values[-1][1:])

    frames = list(values)
    for name, (first, last, length, cues) in BRANCHES.items():
        start, end = BRANCH_TIMES[name]
        poses = cues.get(part, [])
        if part == "wings":
            beat = 880 if name in ("sniff", "loaf") else 650
            poses = [(t, 2300 if i%2 else 2463) for i, t in enumerate(range(beat//2, length-40, beat//2))]
        frames.append((start, *sample(first)))
        frames.extend((start+t, *sample(pose)) for t, pose in poses)
        frames.append((end, *sample(last)))

    # Remove the interior of flat holds. Never drop either side of a turn.
    result = [frames[0]]
    for a, b, c in zip(frames, frames[1:], frames[2:]):
        if a[1:] != b[1:] or b[1:] != c[1:]:
            result.append(b)
    result.append(frames[-1])
    assert len(result) <= 256 and all(a[0] < b[0] for a, b in zip(result, result[1:])), part
    return result


def track(channels, values, loop=True, part="body", curve=None):
    if loop and values[-1][0] == PERIOD:
        values = extend(values, part, curve)
        loop = False
    names = dict(x="translateX", y="translateY", r="rotate", s="scale", a="opacity", p="progress",
                 X="scaleX", Y="scaleY", u="translateXPercent", v="translateYPercent", f="flipX")
    frames = [dict(at=t, **{names[k]: v if isinstance(v, bool) else round(v, 5) for k, v in zip(channels, vs, strict=True)})
              for t, *vs in values]
    if curve:
        for frame in frames[1:]:
            frame["curve"] = curve
    return dict(duration=frames[-1]["at"], loop=loop, keyframes=frames)


def group(children, timeline=None, kind="stack", key=None, **style):
    props = dict(style=style)
    if timeline:
        props["timeline"] = timeline
    node = dict(type=kind, props=props, children=children)
    if key:
        node["key"] = key
    return node


def scene(children, timeline=None):
    return dict(version=1, root=group(children, timeline))


def oval(x, y, rx, ry=None):
    ry = ry if ry is not None else rx
    a, b = rx * .5523, ry * .5523
    return (f"M{x-rx} {y} C{x-rx} {y-b} {x-a} {y-ry} {x} {y-ry} "
            f"C{x+a} {y-ry} {x+rx} {y-b} {x+rx} {y} "
            f"C{x+rx} {y+b} {x+a} {y+ry} {x} {y+ry} C{x-a} {y+ry} {x-rx} {y+b} {x-rx} {y} Z ")


def art(color, paths, timeline=None, flip=1, w=120, h=64):
    """Paths share an origin at the center of their parent joint."""
    def commands(d):
        result = []
        for op, args in re.findall(r"([MLQCZ])([^MLQCZ]*)", d):
            nums = [float(v) for v in args.split()]
            assert len(nums) == dict(M=2, L=2, Q=4, C=6, Z=0)[op], d
            values = [round(.5 + v * (1/h if i % 2 else flip/w), 5) for i, v in enumerate(nums)]
            result.append(dict(op=op, values=values) if values else dict(op=op))
        return result

    props = dict(style=dict(width=w, height=h, color=color))
    if timeline:
        props["timeline"] = timeline
    if isinstance(paths, str):
        return dict(type="path", props=dict(props, path=commands(paths)))
    props["keyframes"] = [dict(at=round(i/(len(paths)-1), 6), path=commands(d)) for i, d in enumerate(paths)]
    return dict(type="morph-path", props=props)


def tail_shape(curve, start, end, radius, cap=False):
    """Sweep a band along the cubic spine. All coats share the same normal."""
    def point(t, across, along=0):
        a, b, c, d = curve
        z = 1-t
        p = z**3*a + 3*z*z*t*b + 3*z*t*t*c + t**3*d
        tangent = z*z*(b-a) + 2*z*t*(c-b) + t*t*(d-c)
        return p + (along + across*1j)*tangent/abs(tangent)

    steps = 10 if end-start > .5 else 3
    times = [start + (end-start)*i/steps for i in range(steps+1)]
    pts = [point(t, radius) for t in times]
    if cap:
        for i in range(1, 8):
            pts.append(point(end, radius*math.cos(i*math.pi/8), radius*math.sin(i*math.pi/8)))
    pts.extend(point(t, -radius) for t in reversed(times))
    pts.append(point(start, 0, 1.3))
    return " ".join(f"{'L' if i else 'M'}{p.real:.3f} {p.imag:.3f}" for i, p in enumerate(pts)) + " Z"


def tail(curves, beat):
    def band(color, a, b, r, cap=False):
        return art(color, [tail_shape(c, a, b, r, cap) for c in curves], beat)
    return [band(EDGE, 0, 1, 5.9, True), band(FUR, 0, 1, 4.7, True),
            band(STRIPE, .24, .36, 4.74), band(STRIPE, .54, .67, 4.74),
            band(MILK, .81, 1, 4.75, True)]


# Milliseconds, yaw toward the walking direction, pitch down. Both turns of
# the body pass through a frontal pose so the face never snaps on a flip.
LOOKS = [
    (0, 0, 0), (540, 0, 0), (910, .85, -.1), (2100, .9, 0),
    (2490, .09, .15), (2800, -.55, -.14), (3040, -.94, -.39), (3320, -.8, -.82),
    (3620, 0, -1), (3930, .82, -.68), (4450, .96, -.12), (5050, .8, 0),
    # Follow the flutter, reach up, then check the landing spot.
    (5520, .98, -.68), (6030, 1, -1), (6420, .86, -.45),
    (6780, .96, -.9), (7050, .94, -.3), (7420, .79, .62),
    (7860, .74, -.02), (8120, .21, -.75), (8520, .33, -.79),
    (8930, .98, -.25), (9350, .95, .16), (9920, .58, .84), (10260, 0, 0),
    # The butterfly skirts the pot and dives just beyond the mittens.
    (10350, 0, 0), (11000, .71, -.32), (11600, .92, -.42),
    (12180, .06, -.9), (12700, -.45, -.08), (13230, -.79, .5),
    (13700, -.54, .96), (14060, -.3, 1), (14650, -.2, .8),
    (15090, -.46, .32), (15500, -.76, .05), (16000, -.8, -.3),
    # It doubles back, lands between the ears, then escapes a tentative pat.
    (16500, -.23, -.96), (17400, .82, -.6), (18000, .5, -.95),
    (18600, 0, -1), (19100, 0, -.9), (19600, .07, -.8),
    (20000, .08, -.9), (20250, -.12, .35), (20550, -.85, -.54),
    (21000, -.62, -.96), (21500, .21, -.76), (22200, .64, .15),
    (22500, .44, .22), (22900, .45, -.48), (23300, 0, 0),
    (24000, .23, .21), (24700, .16, .38), (26500, .16, .38),
    # Wake, sight the upper ledge, spring back up and glance over a shoulder.
    (27000, .74, -.62), (27450, .86, -.83), (27900, .52, -1),
    (28400, .42, -.95), (29000, .93, -.27), (29400, .82, .34),
    (29900, .95, 0), (31050, .89, .1), (31550, 0, 0),
    (32100, -.83, -.14), (32550, -.8, -.09), (32960, 0, 0),
    (33400, .85, .1), (34800, .79, .05), (35400, .22, .21),
    (35700, 0, 0), (PERIOD, 0, 0)
]


def look(channels, pose):
    return track(channels, [(t, *pose(u, v)) for t, u, v in LOOKS], part="gaze")


def outline(left, right):
    """Join mirrored cubic arcs, each running from the crown to the chin."""
    def point(p):
        return f"{p[0]:.3f} {p[1]:.3f}"

    points = left + right[-2::-1]
    return "M" + point(points[0]) + " " + " ".join(
        "C" + " ".join(map(point, points[i:i+3])) for i in range(1, len(points), 3)) + " Z"


def portrait():
    # A three-quarter turn keeps the far eye visible at launcher size.
    # The brow travels less than the nose, the chin less than the brow.
    def skull(s, u):
        return [(1.5*u, -16), (s*12+2*u, -16), (s*17, -11), (s*18.2, -3),
                (s*18.8, -.8), (s*19.5, .2), (s*21.4, .7),
                (s*21, 1.8), (s*20.4, 2.3), (s*19.7, 2.7),
                (s*20.3, 4), (s*21.1, 4.7), (s*22, 5),
                (s*20.2, 12.8), (s*12+2.6*u, 17), (2.2*u, 17)]

    def bib(s, u):
        # A narrow blaze leads into the two soft pads below the nose.
        return [(8*u, -.8), (s*2.1+8*u, -.8), (s*2.1+8*u, 4.1), (s*5+7*u, 5.5),
                (s*10+5*u, 8), (s*14+2*u, 8.8), (s*19+.2*u, 5.9),
                (s*17.6+.5*u, 12), (s*10+3*u, 15.6), (2.2*u, 15.6)]

    turn = look("p", lambda u, v: ((u+1)/2,))

    def shape(color, profile, scale=1):
        paths = [outline(profile(-1, u), profile(1, u)) for u in (-1, 0, 1)]
        node = art(color, paths, turn)
        if scale != 1:
            node["props"]["style"]["scale"] = scale
        return node

    layers = [
        shape(EDGE, skull), shape("#FFAE55", skull, .925),
        art("#FFCA76", "M-14 -7 Q-8 -16 4 -14 Q-7 -13 -14 -7 Z"),
        art(STRIPE, "M-8 -12 Q-6 -13 -5 -13 Q-1 -2 -8 -12 Z M-2 -14 L2 -14 Q0 -3 -2 -14 Z M5 -13 Q7 -12.8 8 -12 Q1 -2 5 -13 Z",
            look("xyX", lambda u, v: (5.1*u, 1.55*abs(u)+.6*v, 1-.2*abs(u)))),
    ]
    for side in (-1, 1):
        layers.append(art(STRIPE, "M17 -3 Q8 -1 17.8 .1 Z M18.7 1.4 Q11 2 18 4.1 Z",
                          look("X", lambda u, v: (1-.05*max(0, side*u),)), flip=side))
    layers.append(shape(MILK, bib))
    return layers


def eyes():
    blink = [(0, 0)]
    for t in (1370, 2900, 4530, 7680, 9750, 12400, 15200, 18400, 19950, 22500):
        blink.extend([(t, 0), (t+75, 1), (t+119, 1), (t+215, 0)])
    blink.extend([(23550, 0), (24000, 1), (26500, 1), (26900, 0), (31400, 0),
                  (31480, 1), (31610, 0), (PERIOD, 0)])
    lid = track("Ya", [(t, 1-.9*v, 1-v) for t, v in blink], part="lids")
    shut = track("a", blink, part="lids")
    pupils = [(0, 0, 0)]
    for (t0, u0, v0), (t, u, v) in zip(LOOKS, LOOKS[1:]):
        if (u, v) != (u0, v0):
            start = max(pupils[-1][0]+1, t0 if t0 in (540, 10350) else t0-110)
            pupils += [(start, .78*u0, .68*v0), (start+110, .78*u, .68*v)]
    sight = track("xy", pupils+[(PERIOD, 0, 0)], part="gaze")
    # Pupils widen before the spring and again when the visitor gets close.
    focus = track("X", [(0, 1), (4960, 1), (5690, 1.21), (6730, 1.21), (7740, 1),
                        (17300, 1), (18450, 1.15), (20700, 1.15), (21700, 1), (PERIOD, 1)], part="gaze")
    for side in (-1, 1):
        def socket(u, v):
            far = max(0, side*u)
            return (side*(8.3-.95*u*u)+5.8*u, 1.12+1.9*v-.45*far,
                    1-.27*far, 1-.09*far)

        pupil = group([art("#392017", oval(0, -.44, 2.75, 3.5)),
                       art("#FFFEF4", oval(-.95, -1.75, 1.2)+oval(1.19, .93, .51))], sight, **BOX)
        eye = group([art("#50291D", oval(0, 0, 4.2, 4.8)),
                     art("#EEA03E", oval(0, .1, 3.35, 3.88)),
                     group([pupil], focus, **BOX)], lid, **BOX)
        closed = art("#512A1D", "M-4 -.4 Q0 2.4 4 -.4 Q0 5.8 -4 -.4 Z", shut)
        yield group([eye, closed], look("xyXY", socket), **BOX)


def head():
    parts = []
    for ear in (-1, 1):
        twitch = [(0, 0)]
        times = (2520, 4960, 6210, 11200, 19390, 20500, 26700, 33100) if ear == 1 else (
            540, 2840, 6360, 8410, 14700, 19900, 20650, 25200, 26600, 31100)
        for t in times:
            twitch.extend([(t, 0), (t+85, ear*17), (t+180, -ear*6), (t+300, 0)])
        pinna = group([
            art(EDGE, "M-9 2 Q-6 -9 4 -14 Q9 -16 7 2 L5 7 Z", flip=ear),
            art(LIGHT, "M-7 1 Q-4 -8 4 -12 Q7 -14 5 4 Z", flip=ear),
            art("#F59183", "M-4 0 Q0 -8 3 -9 Q5 -8 4 3 Z", flip=ear),
            art(MILK, "M0 0 L3 -4 L2 0 L4 -1 L3 3 Z", flip=ear)],
            track("r", twitch+[(PERIOD, 0)], part="ears"), **BOX)

        def swivel(u, v):
            far = max(0, ear*u)
            return (ear*(12-1.5*u*u)+1.2*u, -8+.65*far-.4*v, 6*u, 1-.16*far, 1-.09*far)

        parts.append(group([pinna], look("xyrXY", swivel), key="ear-front" if ear == 1 else "ear-back", **BOX))

    parts.extend(portrait())
    for side in (-1, 1):
        parts.append(art("#F48668", oval(0, 0, 3.1, 1.55),
                         look("xyX", lambda u, v: (side*(12.8-1.7*u*u)+4.6*u,
                                                   5.8+1.15*v, 1-.4*max(0, side*u)))))
        # Whiskers grow out of the muzzle. Their tips sweep past the cheeks.
        parts.append(art("#804026E6", "M0 0 Q10 -1.7 18 .7 Q10 -.65 0 .68 Z M1 2.6 Q10 2 16 6.5 Q10 3.1 1 3.3 Z",
                         look("xyX", lambda u, v: (side*8+6.7*u, 7.4+1.2*v, 1-.32*side*u)), flip=side))
    parts.extend(eyes())
    yawn = track("s", [(0, 0), (23560, 0), (23800, .61), (24100, 1), (24250, .93),
                       (24450, .42), (24560, 0), (PERIOD, 0)], part="yawn")
    parts.append(group([
        group([art("#7F3629", oval(0, 0, 3.2, 3.6)),
               art("#F99292", oval(.1, 1.75, 2.23, 1.3))], yawn, translateY=10.5, **BOX),
        art(EDGE, "M-.45 6 L.45 6 Q.9 10.4 4.2 8 Q3.6 11.5 0 9 Q-3.6 11.5 -4.2 8 Q-.9 10.4 -.45 6 Z"),
        art(EDGE, "M-2.6 5 Q-2.5 3.4 0 3.8 Q2.6 3.4 2.6 5 Q0 9.5 -2.6 5 Z"),
        art("#F38A84", "M-1.85 4.9 Q0 4.05 1.85 4.9 Q0 7.8 -1.85 4.9 Z")],
        look("xyX", lambda u, v: (7.7*u, 1.6*v, 1-.12*abs(u))), **BOX))
    return parts


# Distances along the ledge are fractions of the launcher width. Offsets and
# heights remain logical pixels so paws still land on the edge after resizing.
ROUTE = [
    (0, 0, 66, 0, 0), (570, 0, 66, 0, 0), (910, .024, 63, 0, 0),
    (2090, .158, 49, 0, 0), (2480, .18, 47, 0, 0),
    (3520, .18, 47, 0, 0), (3820, .20, 45, 0, 0),
    (4720, .385, 28, 0, 0), (5390, .498, 14, 0, 0),
    (5830, .52, 12, 0, 0), (6100, .52, 12, 0, 0),
    (6560, .52, 9, 0, 0), (6700, .54, 10, -8, -10),
    (6830, .58, 8, -19, -8), (6980, .63, 5, -26, -4),
    (7140, .69, 1, -29, 0), (7300, .75, -5, -26, 5),
    (7460, .81, -11, -17, 9), (7630, .87, -17, 0, 0),
    (8070, .87, -17, 0, 0), (9260, 1, -32, 0, 0),
    (9690, 1, -18, 0, 0), (10030, 1, -4, 0, 0),
    (10300, 1, 10, 0, 0), (10700, 1, 24, 3, 0),
    (11000, 1, 28, 5, 0), (13900, 1, 28, 5, 0),
    # The sixth field is the fraction of the window height, not of the
    # transparent canvas. Both feet and perch follow a resize during the leap.
    (14100, 1, 28, 5, 0), (14200, 1, 32, 2, 0, .012),
    (14400, 1, 39, 0, -4, .115), (14600, 1, 43, 0, -6, .32),
    (14800, 1, 41, -2, -3, .61), (15000, 1, 34, -7, 0, 1),
    (15110, 1, 33, -7, 0, 1), (15260, 1, 32, -9, 0, 1),
    (15400, 1, 32, -7, 0, 1), (26900, 1, 32, -7, 0, 1),
    (27400, 1, 39, -7, 0, 1), (27800, 1, 39, -7, 0, 1),
    (28000, 1, 36, -7, 0, 1), (28200, 1, 41, -11, 5, .59),
    (28400, 1, 43, -15, 6, .28), (28600, 1, 39, -17, 4, .09),
    (28800, 1, 28, -17, 1), (28960, 1, 15, -21, -3),
    (29100, 1, 2, -17, -6), (29300, 1, -16, 0, 0),
    (29600, 1, -28, 0, 0), (30000, 1, -51, 0, 0),
    (31200, .72, -19, 0, 0), (31500, .69, -16, 0, 0),
    (32550, .69, -16, 0, 0), (32900, .64, -10, 0, 0),
    (34700, .04, 66, 0, 0), (35100, 0, 72, 0, 0), (35500, 0, 66, 0, 0), (PERIOD, 0, 66, 0, 0)
]
# These are the planted beats of each walking bout. Align the step rate with
# the route, including the two pauses when the kitten looks over its shoulder.
WALKS = [(570, 1280, 1890, 2480), (3520, 4030, 4400, 4760, 5190, 5830),
         (8070, 8640, 9230, 10030), (29500, 29970, 30400, 30810, 31130, 31500),
         (32550, 33050, 33350, 33640, 33910, 34190, 34480, 34770, 35100)]


def sill_position(t):
    """Resolve the walk in canvas fractions and logical pixels, as in patrol()."""
    for a, b in zip(ROUTE, ROUTE[1:]):
        if a[0] <= t <= b[0]:
            u = (t-a[0])/(b[0]-a[0])
            return horizontal(a[1]+u*(b[1]-a[1]), a[2]+u*(b[2]-a[2]))
    raise ValueError(t)


def gait(sign, bob=False, lag=0):
    rest = (0, 0, 0) if bob else (0, 0, 0, 0)
    poses = [(0, *rest)]
    for beats in WALKS:
        direction = 1 if beats[0] < 10300 else -1
        for start, end in zip(beats, beats[1:]):
            for i in range(8):
                t = round(start+(end-start)*i/8)
                phase = math.pi*(i/4-lag)
                weight = min(1, (t-beats[0])/155, (beats[-1]-t)/160)
                if bob:
                    poses.append((t, 0, -1.95*math.sin(phase)**2*weight, 1.85*math.sin(2*phase)*weight))
                    continue

                # Follow the same point on the wood through mid-stance. Blend
                # back into the swing before the toes leave the surface.
                cycle = (phase/math.tau + (.5 if sign == 1 else 0) + .5) % 1 - .5
                contact = min(1, max(0, 2-8*abs(cycle)))
                anchor = t-cycle*(end-start)
                u, x = sill_position(t)
                fixed_u, fixed_x = sill_position(anchor)
                sweep = math.sin(math.tau*cycle)
                angle = 34*sweep*weight
                # The pad is 13 units below the shoulder. Compensate for the
                # arc so a planted paw stays level while the leg rotates.
                dx = 13*math.sin(math.radians(angle))
                dy = 13*(1-math.cos(math.radians(angle)))
                lift = 5.4*max(0, sign*math.cos(phase))**2
                slide = (1-contact)*(-11*sweep)+contact*direction*(fixed_x-x)
                poses.append((t, weight*contact*direction*(fixed_u-u),
                              dx+weight*slide, dy-weight*lift, angle))
        poses.append((beats[-1], *rest))
    return track("xyr" if bob else "uxyr", poses+[(PERIOD, *rest)], part="steps")


def leg(front, near):
    x = (11 if front else -14) + (-3 if near else 4)
    jump = -61 if front else 58
    turn = (10 if front else 8) * (1 if near else -1)
    # Two white mittens grip the plank.
    grip = (14 if near else -6) if front else turn
    level = 8.5 if front else 10
    poses = [(0, turn, 11, 0), (520, turn, 11, 0), (840, x, 11, 0),
             (6300, x, 11, 0), (6550, x, 11, jump/3), (6820, x, 7, jump),
             (7350, x, 7, jump), (7630, x, 11, 0), (9600, x, 11, 0),
             (9930, x, 10, jump*.45), (10270, turn, 11, 0), (10330, turn, 11, 0),
             (10700, grip, 8, 0), (11000, grip, level, 0), (14100, grip, level, 0),
             (14400, turn, 6, -20 if front else 22), (14700, turn, 9, 0),
             (15000, turn, 11, 0), (26900, turn, 11, 0),
             (27500, x, 11, -43 if front else 6), (27900, turn, 11, 0),
             (28200, turn, 5, jump*.5), (28600, turn, 5, jump*.5),
             (29000, x, 7, jump*.5), (29300, x, 11, 0),
             (35200, x, 11, 0), (35700, turn, 11, 0), (PERIOD, turn, 11, 0)]
    if front:
        # Stretch the leading mitten beyond the nose, then brace for impact.
        reach = 18 if near else 23
        poses[6:6] = [(6960, reach, 10, -69), (7120, reach, 11, -79 if near else -62)]
    if front and near:
        # One paw remains suspended while the butterfly crosses overhead.
        poses[3:3] = [(2400, x, 11, 0), (2640, x, 5, -25), (3060, x, 6, -33),
                      (3420, x, 5, -29), (3580, x, 11, 0)]
    parts = [
        art(EDGE, "M-6 -1 Q0 -9 5 -1 L4 7 Q10 15 4 16 L-3 16 Q-6 15 -6 -1 Z"),
        art(FUR if near else STRIPE, "M-5 -2 Q0 -8 4 -1 L3 11 L-4 11 Z"),
        art(MILK if near or front else "#EACCAD",
            "M-4 9 Q0 7 4 9 Q9 14 4 15 L-2 15 Q-5 15 -4 9 Z"),
        art("#CC977A", "M0 15 Q-.7 10 -1 15 Z M3 15 Q2 10 2 15 Z")]
    if front and near:
        # Swap the side view of the mitten for the raised, front-facing pad.
        tucked = track("a", [(0, 1), (22100, 1), (22200, 0), (23200, 0), (23300, 1), (PERIOD, 1)])
        parts = [group(parts, tucked, **BOX)]
    if not front:
        # The side-view legs fold away before the body turns towards us.
        folded = track("a", [(0, 0), (530, 0), (800, 1), (10000, 1), (10250, 0),
                             (27000, 0), (27400, 1), (27700, 1), (28000, 0),
                             (28600, 0), (29000, 1), (35400, 1), (35700, 0), (PERIOD, 0)])
        parts = [group(parts, folded, **BOX)]
    steps = gait(1 if front == near else -1, lag=0 if front else .18)
    if front:
        stretch = track("Y", [(0, 1), (6780, 1), (6960, 1.38), (7130, 1.42), (7420, 1), (PERIOD, 1)])
        parts = [group(parts, stretch, **BOX)]
    return group([group(parts, steps, **BOX)], track("xyr", poses), **BOX)


def hanging_paws():
    # Both heels sit behind the belly. The feet tuck back under the hips
    # before either a pull-up or a jump, with a slight kick on one side.
    paws = []
    for side in (-1, 1):
        foot = [
            art(EDGE, "M-6 -4 Q0 -9 6 -4 L6 3 C6 11 -6 11 -6 3 Z"),
            art(FUR, "M-5 -3 Q0 -8 5 -3 L5 3 L-5 3 Z"),
            art(MILK, "M-5 3 C-5 -1 5 -1 5 3 C5 9 -5 9 -5 3 Z"),
            art("#CC977A", "M-2 6 Q-1 1 -1 6 Z M1 6 Q2 1 2 6 Z")]
        swing = track("xyrY", [
            (0, 0, 0, 0, 0), (10450, 0, 0, 0, 0),
            (10960, 9*side, 18, -9*side, 1), (11600, 8*side, 17+side, 0, 1),
            (12600, 8*side, 17, -5*side, 1), (13150, 9*side, 17-side, -12*side, 1),
            (13850, 8*side, 18, 0, 1), (14100, 8*side, 17, -4*side, 1),
            (14400, 0, 0, 0, 0), (PERIOD, 0, 0, 0, 0)])
        paws.append(group(foot, swing, **BOX))
    return paws


def torso():
    # Each half step selects the next drawing. The upright pose follows
    # the loaf so the belly unfolds directly from the crouch at the rim.
    poses = [(0, 1), (480, 1), (850, .5), (6070, .5), (6560, 1),
             (6730, .3), (7300, .42), (7610, .55), (7740, 1),
             (7940, .38), (8150, .5), (10000, .5), (10300, 1),
             (11000, 1.5), (14200, 1.5), (14500, 1), (14950, .45),
             (15100, 1), (15250, .72), (15500, 1), (26900, 1),
             (27500, .22), (27900, 1), (28200, .2), (28900, .3),
             (29300, .6), (29400, .94), (29600, .5), (35200, .5),
             (35700, 1), (PERIOD, 1)]
    shape = track("p", [(t, value/1.5) for t, value in poses])
    layers = []
    for color, d, upright in [
        (EDGE, "M-25 6 C-26 -24 6 -24 21 3 C34 24 -25 30 -25 6 Z",
         "M-19 3 C-18 -25 20 -25 21 3 C23 24 -21 24 -19 3 Z"),
        (FUR, "M-23.6 6 C-25 -22 5 -22 20 4 C32 22 -24 28 -23.6 6 Z",
         "M-17.6 3 C-16.6 -23 18.6 -23 19.6 3 C21.6 22.5 -19.6 22.5 -17.6 3 Z"),
        (MILK, "M-19 15 Q-2 22 9 7 Q16 2 22 8 Q19 24 -11 19 Z",
         "M-11 5 Q1 -31 13 5 Q14 15 1 15 Q-12 15 -11 5 Z"),
        (STRIPE, "M-19 -8 Q-16 -11 -14 -11 Q-9 5 -19 -8 Z M-10 -13 L-4 -13 Q-3 6 -10 -13 Z M0 -13 L6 -10 Q2 4 0 -13 Z",
         "M-17 -4 Q-17 -6 -16 -8 Q-6 -3 -17 -4 Z M19 -4 L18 -8 Q8 -3 19 -4 Z M19 1 L19 5 Q8 3 19 1 Z")]:
        def pose(y_scale, drop):
            i = count()
            def shift(m):
                v = float(m[0])
                return str(round(v*y_scale+drop if next(i)%2 else v, 3))
            return re.sub(r"-?[0-9.]+", shift, d)
        layers.append(art(color, [pose(1.1, -1), pose(.86, 2), pose(.62, 12), upright], shape))
    # A small, quick wiggle preloads the pounce. The same shoulders rise
    # and settle with breathing once the eyes are closed on the lower ledge.
    weight = track("xyXY", [(0, 0, 0, 1, 1), (5710, 0, 0, 1, 1),
                            (6020, -1, 1, 1.02, .96), (6170, -3, 2, 1.04, .9),
                            (6300, 0, 1, 1.02, .94), (6450, -3, 2, 1.04, .91),
                            (6560, -2, 2, 1.03, .93), (6760, 0, 0, 1.13, .85),
                            (7330, 0, 0, 1.1, .85), (7620, 0, 0, 1, 1),
                            (7750, 0, 2, 1.11, .91), (8010, 0, 0, 1, 1),
                            (14960, 0, 0, 1, 1), (15110, 0, 2, 1.09, .91),
                            (15400, 0, 0, 1, 1), (23500, 0, 0, 1, 1),
                            (24000, 0, -1.7, .98, 1.07), (24500, 0, .8, 1, .96),
                            (25100, 0, -1.3, .99, 1.05), (25800, 0, .8, 1, .96),
                            (26300, 0, -1, .99, 1.04), (26900, 0, 0, 1, 1),
                            (PERIOD, 0, 0, 1, 1)], part="breath")
    return group([group(layers, weight, **BOX)], gait(1, True), **BOX)


def striped_tail():
    # Every pose starts at the same hip joint. Lower the tail by rotating
    # the whole curve after landing, then sweep just the tip as the cat sleeps.
    poses = [
        (0j, -23+0j, -7-36j, -24-28j),
        (0j, -27+2j, -16-27j, -33-21j),
        (0j, -19-3j, -21+7j, -36-2j),
        (0j, -17-1j, -36-17j, -47-6j),
        (0j, -23-5j, -47-1j, -49+16j),
    ]
    # Move the path down inside its raster box to fit the raised white tip.
    # Offset the drawing back up before applying rotation around the hip.
    poses = [tuple(point+4j for point in pose) for pose in poses]
    bend = track("p", [(0, .22), (930, 0), (2400, .12), (4000, .025),
                        (5900, .1), (6150, .28), (6340, .1), (6560, .37), (7070, .5), (7700, .43),
                        (8200, 0), (9600, .125), (11000, .47), (12700, .35),
                        (14100, .46), (14600, .25), (15000, .11), (15500, .42),
                        (16300, .82), (17600, 1), (19500, .75), (21600, .98),
                        (22600, .8), (23900, 1), (25400, .75), (26800, .97),
                        (27300, .65), (27700, .15), (28500, .54), (29200, .43),
                        (29800, 0), (31400, .17), (33400, .04), (35100, .16),
                        (35700, .22), (PERIOD, .22)], part="tail")
    angle = track("r", [(0, 0), (2320, 0), (2690, 10), (3200, 3), (3730, 0),
                        (5920, 0), (6230, -9), (6360, 6), (6510, -6), (6710, 0),
                        (10600, 0), (11200, -48), (13000, -32),
                        (14200, -46), (14700, 20), (15000, 9), (15400, -12),
                        (16300, -81), (17300, -78), (19300, -97), (21100, -76),
                        (22500, -106), (24000, -84), (25500, -96), (26800, -76),
                        (27300, -35), (27800, 0), (28300, -45), (28900, -31),
                        (29600, 0), (PERIOD, 0)], part="tail")
    tuck = track("xys", [(0, -12, 12, .72), (340, -12, 12, .72), (510, -9, 12, 0),
                          (530, -9, 12, 0), (890, -17, 8, 1),
                          (9980, -17, 8, 1), (10290, -9, 12, 0), (10310, -9, 12, 0),
                          (10900, -12, 9, .85), (14400, -12, 9, .85), (15500, -17, 8, .9),
                          (16200, -17, 8, 1), (26900, -17, 8, 1), (27300, -15, 8, .78),
                          (28600, -15, 8, .78), (29300, -17, 8, 1),
                          (35100, -17, 8, 1), (35750, -12, 12, .72), (PERIOD, -12, 12, .72)], part="tail")
    strands = group(tail(poses, bend), translateY=-4, **BOX)
    joint = group([strands], key="tail", **BOX)
    return group([group([joint], angle, **BOX)], tuck, **BOX)


def cat():
    neck = [(0, 0, 4, 0), (430, 0, 5, 0), (880, 18, -4, 0),
            (2100, 18, -4, 0), (2500, 15, -4, 5), (3020, 7, -6, 9),
            (3310, 8, -7, 13), (3640, 14, -8, 0), (4040, 18, -5, -9), (5100, 18, -4, 0),
            (5650, 20, -6, -14), (6050, 20, -8, -20), (6560, 21, 2, -9),
            (6800, 21, -2, -13), (7100, 21, -3, -4), (7590, 22, -3, 7), (7750, 19, 5, 5),
            (7950, 18, -5, 0), (9490, 18, -4, 0), (9930, 22, 2, 12),
            (10270, 0, 4, 0), (10330, 0, 4, 0), (11000, 7, -1, 6),
            (11600, 8, -1, -10), (12300, 5, -3, -2), (12700, 3, -2, 7),
            (13250, 0, 1, -10), (13600, 2, 1, -6),
            (14100, 6, -2, -4), (14600, 3, -4, -3), (15000, 0, 2, 0),
            (15100, 0, 6, 0), (15300, 0, 1, 0), (15500, -3, 3, -4),
            (16500, 0, 0, 7), (17400, 6, 1, -10), (18100, 4, 0, -7),
            (18600, 0, 2, 0), (19700, 0, 2, 0), (20000, 0, 1, -2),
            (20140, 0, 5, 10), (20260, 0, 3, -10), (20380, -1, 2, 5),
            (20550, -5, 1, 11), (21100, -3, 1, 6), (21700, 2, 3, -8),
            (22200, 3, 4, -7), (22900, 2, 2, -6), (23300, 0, 3, 2),
            (23600, 0, 4, 0), (24100, 0, 0, -4), (24700, 0, 6, -3),
            (25600, 0, 5, -3), (26500, 0, 6, -3), (27000, 5, -2, -13),
            (27500, 9, 1, -21), (27900, 7, -1, -17), (28200, 0, -6, -12),
            (28600, 0, -7, -11), (29000, 15, -3, 0), (29300, 18, -3, 0),
            (29400, 18, 3, 2), (29600, 18, -4, 0), (31100, 18, -4, 0),
            (31600, 14, -4, 0), (32200, 8, -5, 8), (32550, 8, -5, 8),
            (33400, 18, -4, 0), (35200, 18, -4, 0),
            (35700, 0, 4, 0), (PERIOD, 0, 4, 0)]
    face = group([group(head(), gait(1, True, lag=.16), **BOX)],
                 track("xyr", neck, part="neck"), **BOX)
    switch = track("f", [(0, True), (520, False), (10300, True), (PERIOD, True)])
    # Raise a paw after the butterfly slips between the ears.
    paw = group([art(EDGE, oval(0, 0, 6.7, 6.4)), art(MILK, oval(0, 0, 5.7, 5.5)),
                 art(PINK, oval(0, 1.3, 2.7, 2)+oval(-3, -1.5, 1.1)+oval(0, -2.8, 1.1)+oval(3, -1.5, 1.1))],
                track("xyra", [(0, 11, 21, 0, 0), (22100, 11, 21, 0, 0), (22200, 12, 20, 0, 1),
                                (22450, 15, 12, -15, 1), (22600, 15, 12, 13, 1),
                                (22800, 15, 12, -13, 1), (23000, 15, 12, 10, 1),
                                (23200, 11, 21, 0, 1), (23300, 11, 21, 0, 0),
                                (PERIOD, 11, 21, 0, 0)]), **BOX)
    # Keep both mittens above the plank as the ribcage drops below it.
    hang = track("yXYr", [(0, 0, 1, 1, 0), (10300, 0, 1, 1, 0), (10700, 15, .88, 1.04, 3),
                          (11000, 22, .84, 1.09, 7), (12000, 21, .84, 1.08, 4),
                          (13300, 23, .84, 1.11, -2), (14100, 21, .84, 1.08, 5),
                          (14500, 6, .94, 1.1, 0), (14800, 0, 1, 1, 0), (PERIOD, 0, 1, 1, 0)])
    body = group([striped_tail(), *hanging_paws(), leg(False, False), torso(), leg(False, True)], hang, **BOX)
    # One route controls both halves. The sill stays in window coordinates
    # between the hanging torso and the two paws hooked over its top.
    back = group([body], switch, key="walker", **BOX)
    front = group([leg(True, False), leg(True, True), face, paw], switch, key="walker-front", **BOX)
    return back, front


def horizontal(fraction, offset, width=BOX["width"]):
    # A fraction of the inner window, expressed in full-canvas coordinates.
    return fraction*100, offset + SIDE*(1-2*fraction) - width/2


def sill_shadow():
    # Keep the contact shadow on the wood as the kitten leaves the sill.
    anchors = [(t, *horizontal(f, x)) for t, f, x, *_ in ROUTE]
    weight = track("Xa", [(0, .75, 1), (940, 1, 1), (6550, 1, 1),
                           (7140, .56, .25), (7630, 1.12, 1), (7970, 1, 1),
                           (9850, 1, 1), (10300, .25, 0), (29100, .25, 0),
                           (29300, 1, 1), (35100, 1, 1), (35700, .75, 1), (PERIOD, .75, 1)], part="path")
    shade = art("#81350E54", oval(0, 0, 23, 1.7), weight)
    return group([shade], track("ux", anchors, part="path"), top=TOP-38, **BOX)


def patrol():
    def position(t, f, x, y, angle, height=0):
        return t, *horizontal(f, x), height*100, y-height*(TOP+BOTTOM), angle

    route = track("uxvyr", [position(*p) for p in ROUTE], part="path")
    back, front = cat()
    # The hind feet walk on top of the sill. Only draw the rail over the
    # body while hanging. The pull-up inherits the same pose cues as the jump.
    # Turns also borrow the facing pose at 10310, before either paw grips.
    grip = track("a", [(0, 0), (10320, 0), (10360, 1), (14200, 1),
                       (14340, 0), (PERIOD, 0)])
    return [group([back], route, top=TOP-63, **BOX),
            group(sill(), grip, **GARDEN),
            group([front], route, top=TOP-63, **BOX)]


def perch():
    # Extend a short ledge from the toolbar's right end. Keep all paint
    # outside the controls, even when the action labels fill the bar.
    slide = track("x", [(0, -66), (13700, -66), (14300, 0),
                        (28100, 0), (28900, -66), (PERIOD, -66)], part="scene")
    wood = [dict(type="view", props=dict(style=dict(left=0, top=0, width=64,
            height=h, borderRadius=h/2, backgroundColor=c)))
            for c, h in [("#9A5732", 7), ("#E9A15B", 5.6), ("#FFD496", 2)]]
    return group(wood, slide, right=SIDE-60, bottom=BOTTOM+6, width=64, height=7)


def sparkle(x, y, r):
    return (f"M{x} {y-r} Q{x} {y} {x+r*.7} {y} Q{x} {y} {x} {y+r} "
            f"Q{x} {y} {x-r*.7} {y} Q{x} {y} {x} {y-r} Z ")


def sill():
    # Leave a visible rounded end beyond the kitten's right shoulder.
    def plank(color, y, height, inset):
        return dict(type="view", props=dict(style=dict(left=inset, right=inset-41, top=y, height=height,
                    borderRadius=height/2, backgroundColor=color)))

    pieces = [plank("#9A5732", 75, 7, 43), plank("#E9A15B", 75, 5.6, 44),
              plank("#FFD496", 75, 2, 45)]
    for sign in (1, -1):
        align = {"left": 57} if sign == 1 else {"right": 57}
        grain = "M-57 0 Q-33 -1.7 -12 0 Q-33 -.4 -57 .8 Z M6 0 Q19 -2 55 .4 Q24 -.8 6 1 Z"
        pieces.append(group([art("#BC723F", grain, flip=sign)], top=47, **align, **BOX))
    return pieces


def window_garden():
    pieces = sill()
    # Small pots of daisies bookend the long horizontal silhouette.
    for sign, scale in [(1, .76), (-1, 1)]:
        align = {"left": 21} if sign == 1 else {"right": 40}
        leaves = [
            art("#45664B", "M-10 13 Q-12 4 -25 -1 Q-25 11 -10 13 Z M-5 12 Q8 8 10 -10 Q-2 -6 -5 12 Z M3 13 Q19 12 20 3 Q8 1 3 13 Z M-4 13 L-14 -19 L-12 -19 L-2 13 Z M3 13 L15 -13 L17 -13 L5 14 Z"),
            art("#85A35C", "M-6 13 C-19 4 -19 -3 -15 -8 Q-5 -5 -6 13 Z M0 12 Q-6 -10 -1 -17 Q8 -3 0 12 Z M8 13 Q12 -1 27 -1 Q24 9 8 13 Z M-15 -10 Q-23 -8 -25 -18 Q-16 -19 -15 -10 Z"),
            art("#BCD473", "M-1 12 Q-1 -1 15 -3 Q12 7 -1 12 Z M-10 11 Q-14 -1 -29 -5 Q-27 4 -10 11 Z"),
        ]
        blooms = []
        for x, y, r in [(-13, -19, 4.6), (16, -12, 3.7), (5, -4, 3.1)]:
            flowers = "".join(oval(x+math.sin(i*math.tau/6)*r, y+math.cos(i*math.tau/6)*r, r*.7)
                              for i in range(6))
            blooms += [art("#FFFBE5", flowers), art("#F6AE31", oval(x, y, r*.67))]
        pot = [
            art("#9D5138", "M-16 9 L16 9 L12 24 Q11 27 8 27 L-8 27 Q-12 27 -12 24 Z"),
            art("#DD7950", "M-14 10 L12 10 L9 25 L-9 25 Z"),
            art("#F4A46D", "M-17 8 Q-18 11 -16 13 L16 13 Q18 11 17 8 Z"),
            art("#FFDC9F", "M-14 9 L12 9 L12 10 L-14 10 Z M-11 16 L-7 16 L-6 23 L-9 23 Z"),
            art("#FFEDD0", oval(0, 19, 1.3)+oval(5, 19, 1.3)+oval(-5, 19, 1.3))]
        # Pivot where the stems meet the rim. The blossom tips settle last.
        sway, nod = [(0, 0, 0)], [(0, 0)]
        for t in ((2250, 35400) if sign == 1 else (8150, 9020, 11150, 27250, 28850)):
            sway.extend([(t, 0, 0), (t+130, -4*sign, .7), (t+315, 2*sign, -.35), (t+540, 0, 0)])
            nod.extend([(t+55, 0), (t+185, -2*sign), (t+370, sign), (t+570, 0)])
        stems = dict(**BOX, transformOriginY=42/64)
        tips = group(blooms, track("r", nod+[(PERIOD, 0)], part="scene", curve="easeInOut"), **stems)
        foliage = group(leaves+[tips], track("ry", sway+[(PERIOD, 0, 0)], part="scene", curve="easeInOut"), **stems)
        pieces.append(group([foliage]+pot, **align, top=43-27*scale, scale=scale, **BOX))
        glints = sparkle(29, -12, 6)+sparkle(43, 3, 3.5)+oval(19, -1, 1.6)+oval(51, -9, 1)
        pieces.append(group([art("#FFF5B2", glints, flip=sign)], track("a", [
            (0, .83), (990, .32), (2150, 1), (3000, .83)]), top=12, **align, **BOX))
    return pieces


def wings():
    # Slower folds while perched, short bursts of fast strokes in free flight.
    flutter = [(0, .58)]
    for start, end, beat in [(0, 2300, 780), (2300, 7600, 326), (7600, 9160, 520),
                              (9160, 14400, 320), (14400, 18550, 330), (18550, 20000, 670),
                              (20000, 22850, 305), (22850, 27000, 385), (27000, PERIOD, 850)]:
        for t in range(start, end, beat):
            if t > flutter[-1][0] and t+beat//2 < end:
                flutter += [(t, 0), (t+beat//2, 1)]
    # Both wings fold around the same spine. Keep the body at full width.
    fold = track("X", [(t, 1-.72*v) for t, v in flutter+[(PERIOD, .58)]], part="wings", curve="easeInOut")
    layers = [
        ("#A45729", "M0 2 C1 -10 14 -12 9 -3 Q8 0 5 1 C12 6 4 10 0 2 Z"),
        ("#FFD251", "M0 2 C2 -8 12 -11 8 -3 Q6 0 0 2 Z"),
        ("#FFF2BC", "M.5 2 C5 -1 10 5 5 6 Q3 6 .5 2 Z")]
    panels = [art(c, path, flip=side, w=24, h=24) for side in (-1, 1) for c, path in layers]
    parts = [group(panels, fold, width=24, height=24)]
    return parts+[art("#713B2C", oval(0, .4, .95, 4.4)+
                      "M0 -2 Q-2 -6 -4 -6 Q-1 -6 0 -3 Q2 -6 4 -6 Q1 -5 0 -2 Z", w=24, h=24)]


def flight_curve(points):
    """Cubic interpolation with zero velocity at stops and turnarounds."""
    def tangent(i, k):
        if i == 0 or i == len(points)-1:
            return 0
        a, b, c = points[i-1:i+2]
        left = (b[k]-a[k])/(b[0]-a[0])
        right = (c[k]-b[k])/(c[0]-b[0])
        return 2*left*right/(left+right) if left*right > 0 else 0

    for i, (a, b) in enumerate(zip(points, points[1:])):
        dt = b[0]-a[0]
        for j in range(3):
            u = j/3
            def sample(k):
                return (a[k]+(b[k]-a[k])*u*u*(3-2*u) +
                        dt*u*(1-u)*((1-u)*tangent(i, k)-u*tangent(i+1, k)))
            yield (a[0]+round(dt*u), *(sample(k) for k in range(1, len(a))))
    yield points[-1]


def chase():
    # One butterfly travels from flower to flower, down the right edge and
    # back. Offsets are relative to the same two ledges as the kitten.
    # Time, fraction of width, x, fraction of height, y, roll, size.
    points = [
        (0, 0, 15, 0, -47, -9, .69), (2250, 0, 15, 0, -47, -9, .69),
        (2590, 0, 37, 0, -67, 19, .83), (2860, .05, 41, 0, -49, -6, .9),
        (3280, .18, -2, 0, -68, 16, .95), (3620, .18, 61, 0, -79, 4, 1),
        (3980, .28, 82, 0, -62, 19, .92), (4490, .39, 92, 0, -39, 7, .98),
        (4920, .48, 91, 0, -57, 19, 1), (5500, .52, 68, 0, -46, -5, .88),
        (6010, .52, 64, 0, -61, -15, .95), (6450, .52, 63, 0, -37, 14, .93),
        (6810, .58, 70, 0, -60, 15, .9), (6980, .63, 54, 0, -50, 6, .9),
        (7140, .69, 51, 0, -64, 17, .9), (7320, .77, 40, 0, -82, 9, .88),
        (7770, 1, -89, 0, -72, 21, .85), (8150, 1, -57, 0, -59, -14, .73),
        (9020, 1, -57, 0, -59, -14, .73), (9360, 1, -17, 0, -77, 12, .95),
        (9780, 1, 41, 0, -49, 28, .88), (10100, 1, 61, 0, -66, -4, .92),
        (10650, 1, -12, 0, -74, -25, .95), (11150, 1, -44, 0, -57, -7, .81),
        (11620, 1, -23, 0, -49, 10, .91), (12130, 1, 20, 0, -71, 9, 1),
        (12680, 1, 59, 0, -44, 22, .93), (13050, 1, 80, 0, -12, -8, .93),
        (13400, 1, 63, .2, 4, 8, .86), (13900, 1, 82, .6, -11, 13, .87),
        (14450, 1, 59, .84, -5, -18, .8), (14980, 1, 78, 1, -22, 20, .94),
        (15500, 1, 74, 1, -43, -18, .86), (16050, 1, 60, 1, -75, -11, .9),
        (16550, 1, 25, 1, -86, -22, .84), (17200, 1, 10, 1, -61, 8, .76),
        (17700, 1, 16, 1, -75, 12, .78), (18200, 1, 41, 1, -69, -4, .78),
        (18600, 1, 32, 1, -56, -10, .68), (19700, 1, 32, 1, -56, -10, .68),
        (20020, 1, 32, 1, -57, -10, .68), (20210, 1, 57, 1, -66, 24, .82),
        (20550, 1, 78, 1, -50, 11, .86), (21100, 1, 48, 1, -86, -18, .86),
        (21600, 1, 15, 1, -67, -15, .74), (22220, 1, 9, 1, -35, -5, .74),
        (22400, 1, 14, 1, -38, 9, .73), (22620, 1, 8, 1, -61, -18, .87),
        (23100, 1, 43, .86, -63, 25, .84), (23800, 1, 76, .56, -48, 14, .8),
        (24700, 1, 38, .22, -25, -23, .78), (25500, 1, 57, 0, -35, 11, .81),
        (26300, 1, 14, 0, -72, -14, .86), (27250, 1, -57, 0, -59, 3, .7),
        (28850, 1, -57, 0, -59, 3, .7), (29400, 1, -106, 0, -77, -19, .88),
        (30800, .75, 10, 0, -55, 14, .85), (31600, .69, 39, 0, -67, 6, .9),
        (32300, .69, 51, 0, -51, -15, .84), (32900, .69, -20, 0, -76, -17, .85),
        (33800, .37, -28, 0, -66, -24, .78), (34800, .08, 12, 0, -72, -14, .74),
        (35400, 0, 15, 0, -47, -9, .69), (PERIOD, 0, 15, 0, -47, -9, .69)]
    flight = track("uxvyrs", [(t, *horizontal(f, x, 24), 100*h, y-h*(TOP+BOTTOM), r, scale)
                                for t, f, x, h, y, r, scale in flight_curve(points)], part="fly")
    return group(wings(), flight, key="visitor", width=24, height=24, top=TOP-12)


def petal():
    # Occasional petals drift independently of the one butterfly in the story.
    drift = track("xyra", [(0, 0, 1, 0, 0), (450, 13, 8, 60, .94),
                            (920, 40, 17, 130, .91), (1530, 31, 31, 245, .84),
                            (1940, 49, 42, 324, .79), (2480, 72, 51, 420, 0)], False)
    leaf = art("#FFF6DC", "M-4 -2 Q-1 -5 4 2 Q-3 4 -4 -2 Z", w=12, h=12)
    return dict(MinIntervalMs=8300, MaxIntervalMs=21800,
                RandomPosition=dict(Edge="Top", Width=84, Height=64, Left=34, Right=34, RandomFlipX=True),
                View=scene([group([leaf], drift, width=12, height=12)],
                           track("a", [(0, 1), (2480, 1)], False)))


def yarn(size, rolling=True):
    return group([
        art("#A3392A", oval(0, 0, 4.94), w=10, h=10),
        art("#D9523D", oval(-.25, -.46, 4.32), w=10, h=10),
        art("#FFA680", "M-4 0 Q-2 -4 2 -4 Q-2 -2 -4 1 Z M-3 2 Q0 -2 4 -2 Q0 -.5 -2 3 Z M-1 2 Q0 1 4 1 Q3 4 2 4 Q3 2 -1 2 Z", w=10, h=10)
    ], track("r", [(0, 0), (900, 360)]) if rolling else None, width=10, height=10, scale=size/10)


def events():
    dust = [group([art("#FFEAA1", sparkle(0, 0, 5)+oval(8, -4, 1.2))],
                  track("xya", [(0, 0, 0, 0), (255, 0, 0, 0), (350, i*6, -8, 1),
                                 (710, i*16, -22, 0)], False), left=SIDE+6+i*24, top=TOP-41, **BOX)
            for i in (-1, 1)]
    # Keep both halves of the pose aligned. A small lift leaves the grip intact.
    landing = track("yXY", [(0, -32, .96, 1.03), (105, -27, 1, 1), (210, -14, .95, 1.08),
                             (280, 3, 1.12, .87), (355, -2, .98, 1.03), (450, 0, 1, 1)], False)
    hop = track("yXY", [(0, 0, 1, 1), (80, 1, 1.04, .96), (225, -2, .98, 1.04),
                        (350, .5, 1.02, .98), (470, 0, 1, 1)], False, curve="easeInOut")
    flutter = track("y", [(0, 0), (80, 1), (225, -3), (470, 0)], False, curve="easeInOut")
    flick = track("rY", [(0, 0, 1), (100, -6, 1.05), (205, 7, 1.12),
                          (310, -5, 1), (410, 3, 1), (540, 0, 1)], False)
    listen = track("rY", [(0, 0, 1), (75, 14, 1.08), (180, -5, 1.02), (320, 0, 1)], False)
    return dict(OnShow=scene(dust, track("a", [(0, 1), (710, 1)], False)),
                Animations=[dict(On="SearchStarted", Target="ear-front", Timeline=listen),
                            dict(On="ActionsOpened", Target="ear-back", Timeline=listen),
                            *[dict(On=event, Target=target, Timeline=motion)
                              for event, motion in (("Show", landing), ("Clear", hop))
                              for target in ("walker", "walker-front")],
                            dict(On="Clear", Target="visitor", Timeline=flutter),
                            dict(On="Clear", Target="tail", Timeline=flick)],
                OnInterval=[petal()])


def panel_kitten():
    # A still face at frame zero keeps reduced motion legible. The short
    # greeting belongs to the panel itself, so closing it removes the pose.
    def ink(color, path):
        return art(color, path, w=46, h=26)

    head = [
        ink(EDGE, "M-15 6 Q-17 -3 -14 -10 Q-12 -12 -6 -6 Q0 -8 6 -6 Q12 -12 14 -10 Q17 -3 15 6 Q0 11 -15 6 Z"),
        ink(LIGHT, "M-14 5 Q-16 -2 -13 -9 L-6 -4 Q0 -6 6 -4 L13 -9 Q16 -2 14 5 Q0 9 -14 5 Z"),
        ink(PINK, "M-13 -3 L-13 -7 L-9 -4 Z M13 -3 L13 -7 L9 -4 Z"),
        ink(STRIPE, "M-4 -4 L-2 -5 L-2 -1 Z M-1 -5 L1 -5 L0 -1 Z M2 -5 L4 -4 L2 -1 Z"),
        ink(MILK, "M-11 6 Q-4 4 0 1 Q4 4 11 6 Q0 9 -11 6 Z"),
        ink(EDGE, "M-9 0 Q-6 3 -3 0 Q-6 6 -9 0 Z M3 0 Q6 3 9 0 Q6 6 3 0 Z M-2 3 L2 3 Q0 7 -2 3 Z"),
        ink(EDGE, "M-9 4 L-20 2 L-9 3 Z M9 4 L20 2 L9 3 Z M-9 5 L-20 6 L-9 4 Z M9 5 L20 6 L9 4 Z")]
    greet = track("yr", [(0, 0, 0), (95, 1, -5), (215, -1, 3), (330, 0, 0)], False, curve="easeInOut")
    paws = [ink(EDGE, oval(-10, 7, 4.6, 3)+oval(10, 7, 4.6, 3)),
            ink(MILK, oval(-10, 7, 3.55, 2)+oval(10, 7, 3.55, 2))]
    return dict(View=scene([group([group(head, greet, width=46, height=26, transformOriginY=.73)]+paws,
                                  right=12, top=2, width=46, height=26)]))


def motion():
    pads = oval(-8, -2, 2.1, 3)+oval(-3, -6, 2.3, 3.1)+oval(3, -6, 2.3, 3.1)+oval(8, -2, 2.1, 3)
    pads += "M-6 4 Q0 -5 6 4 Q9 11 0 8 Q-9 11 -6 4 Z"

    def stamp(delay, x, y, angle, size):
        frames = [(0, 0, 1.17)] if delay else []
        frames += [(delay, 0, 1.17), (delay+125, .6, .93), (delay+210, .52, 1), (delay+710, 0, 1)]
        return group([art("#DD8262", pads, w=24, h=24)], track("as", frames, False, curve="easeInOut"),
                     right=x, top=y, width=24, height=24, rotate=angle, scale=size)

    def prints(*marks):
        return dict(Region="QueryBox", Layer="BelowContent", DurationMs=940, View=scene(list(marks)))

    single = prints(stamp(0, 34, 10, 15, .82))
    pair = prints(stamp(0, 48, 15, -14, .65), stamp(210, 27, 6, 12, .64))
    # The loose strand follows the contour around corners with the same
    # clock as the ball. Short passes between results retain their phase.
    strand = scene([art("#CD644F", "M-5 0 Q0 -1.5 5 0 L5 1 Q0 -.6 -5 1 Z", w=10, h=10)])
    end = scene([art("#CD644F", "M-5 0 Q-3 3 0 1 Q2 -1 5 0 L5 1 Q2 0 0 2 Q-4 4 -5 0 Z", w=10, h=10)])
    yarn_clip = dict(Region="ResultItemActive", Layer="BelowContent", DurationMs=13500, View=scene([yarn(9)]),
                     Path=dict(Kind="Contour", Segments=3, Spacing=8, Size=10, Body=strand, Tail=end,
                               FrontLayer="BelowContent"))
    return dict(Clips=dict(Paw=single, Steps=pair, Yarn=yarn_clip), Rules=[
        dict(On="SearchStarted", Interrupt="Ignore", Run=dict(Choose=[
            dict(Weight=3, Do=dict(Play="Paw")), dict(Weight=1, Do=dict(Play="Steps"))])),
        dict(On="SelectionChanged", Interrupt="Continue", Run=dict(Sequence=[
            dict(DelayMs=460), dict(Repeat="WhileVisible", Do=dict(Play="Yarn"))]))])


def surfaces():
    outside = dict(Insets=dict(Top=TOP, Right=SIDE, Bottom=BOTTOM, Left=SIDE), Draggable=False,
                   View=scene([group(window_garden(), **GARDEN), perch(), sill_shadow(), *patrol(), chase()]),
                   Triggers=events(), Playback=playback())
    # A loose thread curls into a heart between the toolbar controls.
    thread = ("M-59 6 Q-41 2 -27 5 C-9 9 1 1 -6 -7 Q-11 -11 -14 -5 "
              "C-24 -18 -30 1 -11 5 Q-2 8 12 5 Q20 3 32 5 L32 6 "
              "Q21 4 12 6 Q-2 9 -11 6 C-33 1 -23 -20 -14 -7 Q-10 -13 -5 -8 "
              "C3 1 -7 11 -27 6 Q-41 3 -59 7 Z")
    drawing = group([art("#B95D46", thread, w=120, h=24),
                     group([yarn(17, rolling=False)], left=92, top=6, width=10, height=10)], width=120, height=24, translateY=7)
    toolbar = dict(MinFreeWidth=120, PreferCenter=True, View=scene([
        group([drawing], kind="row", top=0, bottom=0, left=0, right=0, alignItems="center")]))
    # Bind the query underlay (including the Motion clip) to measured free space.
    glint = group([art("#EC9E553D", sparkle(0, 0, 4), w=10, h=10)], right=32, top=13, width=10, height=10)
    query = dict(MinFreeWidth=76, View=scene([glint]), States=dict(Idle=dict(Opacity=0), Searching=dict(Opacity=1)))
    return dict(App=dict(WoxView=dict(OuterDecoration=outside)),
                ActionContainer=dict(WoxView=dict(Background=panel_kitten())),
                QueryBox=dict(WoxView=dict(Background=query)),
                Toolbar=dict(WoxView=dict(Background=toolbar)))


def formatted(value, depth=0):
    """Keep short objects and individual drawing commands on one line."""
    raw = json.dumps(value, ensure_ascii=False)
    if len(raw) < 130 or not isinstance(value, (dict, list)):
        return raw
    pad = "  " * depth
    if isinstance(value, dict):
        items = [json.dumps(k)+": "+formatted(v, depth+1) for k, v in value.items()]
        braces = "{}"
    else:
        items = [formatted(v, depth+1) for v in value]
        braces = "[]"
    return braces[0]+"\n"+",\n".join(pad+"  "+s for s in items)+"\n"+pad+braces[1]


if __name__ == "__main__":
    path = Path(__file__).with_name("theme.json")
    theme = json.loads(path.read_text(encoding="utf-8"))
    theme.update(Surfaces=surfaces(), Motion=motion())
    path.write_text(formatted(theme)+"\n", encoding="utf-8")
