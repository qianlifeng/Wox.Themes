"""Regenerate both koi animations. Wox reads only the resulting theme.json."""

import json
import math
import re
from bisect import bisect_right
from itertools import permutations
from pathlib import Path
from typing import NamedTuple

SIZE = 76
# Keep the pose canvas shorter than a query-only window. The outlines are
# normalized to this height, so the koi retains its original proportions.
POND_HEIGHT = 46
TURN_HEIGHT = 44
# Each bout includes a push, a softer correction, then a glide.
HOME_BOUTS = (5080, 6120, 5520, 5680)
CRUISE_SPEED = 49.01705  # logical units per second during a normal pass
POSES = 15
LENGTH = 68
FORK = 61
PUSH_MS = round(sum(HOME_BOUTS) / len(HOME_BOUTS) * .42)

FLANK = [(3, 4.5), (10, 7), (19, 7.8), (27, 7.3), (35, 5.4),
         (42, 3.5), (48, 2.4), (52, 1.8)]
BODY = [(0, 0)] + FLANK + [(56, 0)] + [(s, -d) for s, d in reversed(FLANK)]
TAIL = [(45, -2), (54, -3), (61, -7.5), (68, -9.5), (65, -3),
        (FORK, 0), (65, 3), (68, 9.5), (61, 7.5), (54, 3), (45, 2)]


class Pose(NamedTuple):
    knots: list[dict[str, float]]
    fins: dict[str, list[dict]]
    silhouette: list[float]


def contour(pts, height, tension):
    """Fit cubic handles in the same coordinate system as the input points."""
    def command(op, *coords):
        return {"op": op, "values": [round(value, 5) for x, y in coords
                                   for value in (x / SIZE, .5 + (y - SIZE / 2) / height)]}

    path = [command("M", pts[0])]
    for i, a in enumerate(pts):
        prev, b, after = pts[i - 1], pts[(i + 1) % len(pts)], pts[(i + 2) % len(pts)]
        c1 = [a[k] + tension * (b[k] - prev[k]) / 6 for k in (0, 1)]
        c2 = [b[k] - tension * (after[k] - a[k]) / 6 for k in (0, 1)]
        path.append(command("C", c1, c2, b))
    return path + [{"op": "Z"}]


def body_layers(height):
    """Paint the flat body once for each canvas height used by the routes."""
    def outline(points, tension=1):
        # The spine runs from nose to tail (leftward), reversing its normal.
        path = contour([(SIZE * s / LENGTH, SIZE / 2 - d) for s, d in points],
                       height, tension)
        # The fork's cubic handles can extend beyond the final station.
        for cmd in path:
            values = cmd.get("values", [])
            values[::2] = [max(0, min(1, x)) for x in values[::2]]
        return path

    def pair(points, tension=1):
        return outline(points, tension) + outline([(s, -d) for s, d in points], tension)

    tail = outline(TAIL, .66)
    rays = pair([(53, 1.5), (59, 3.8), (67, 8.5), (60, 6)], 0.55)

    body = outline(BODY)
    red = outline([(0, 0), (3, 4.5), (10, 7), (13, 6.5), (12, 3),
                   (15, 0), (12, -3), (14, -6.8), (10, -7), (3, -4.5)])
    red += outline([(18, -7.7), (24, -7.2), (29, -6.4), (28, -3),
                    (32, 0), (28, 4), (25, 6.9), (19, 7.6),
                    (20, 4), (16, 1), (18, -2), (21, -4)], 0.8)
    red += outline([(33, -5.8), (39, -4.1), (46, -2.6), (52, -2),
                    (60, 0), (52, 2), (46, 2.6), (39, 4.1),
                    (34, 5.6), (36, 2), (32, 0), (36, -2)], 0.7)
    light = outline([(3, 0), (5, 2.4), (9, 2.8), (10, 0), (9, -2.6), (5, -2.2)])
    light += outline([(23, -1.1), (28, -1), (32, 0), (28, 0)], 0.45)
    eyes = pair([(4, 4.8), (5, 3.9), (6.5, 4.6), (6, 5.9), (4.5, 5.7)])
    return [{"color": color, "path": path} for color, path in [
        ("#C83E2BDA", tail), ("#F3EFE6AD", rays), ("$vars.Paper", body),
        ("$vars.Cinnabar", red), ("#F4F1E8", light), ("$vars.Ink", eyes),
    ]]


def pose(t, height, bend=0, steering=None, frame=None, effort=1):
    """Sample a half-unit spine for steering, fin placement and the wake origin."""
    def pulse(at, width):
        # Wrapped distance keeps the first push continuous across the loop.
        return math.exp(-0.5 * (((t - at + .5) % 1 - .5) / width) ** 2)

    def angle(s):
        u = max(0, (s - 8) / 46)
        # Muscle action starts behind the gills. The flexible fin trails the
        # peduncle, with less force and a slightly longer recovery.
        delay = .32 * min(u, 1) + .20 * max(0, u - 1)
        amplitude = .055 + .55 * min(u, 1) ** 1.45
        drive = (pulse(.02 + delay, .066) - .90 * pulse(.187 + delay, .078)
                 + .58 * pulse(.357 + delay, .077) - .29 * pulse(.53 + delay, .09))
        swim = amplitude * drive + .07 * u * math.sin(math.tau * (t - .14 * u))
        if steering is not None:
            return steering(s) + effort * swim
        # Curl the spine over the crest, keeping the tail flexible.
        return swim + bend * (min(s, 56) - 29) / 30

    x, y = SIZE / 2 + 32, SIZE / 2 + .42 * math.cos(math.tau * t) + 8 * bend
    spine = [(x, y)]
    for i in range(2 * LENGTH):
        a = angle((i + 0.5) / 2)
        x -= 0.5 * math.cos(a)
        y += 0.5 * math.sin(a)
        spine.append((x, y))

    axis = 0
    fork = None
    if steering is not None:
        # Align the drawing with the nose-to-tail chord and compensate on
        # the parent. This keeps the spine midpoint on the original route.
        dx, dy = spine[0][0] - spine[-1][0], spine[0][1] - spine[-1][1]
        axis = math.atan2(dy, dx)
        ca, sa = math.cos(axis), math.sin(axis)
        cx, cy = spine[LENGTH]
        spine = [((x-cx)*ca + (y-cy)*sa, (y-cy)*ca - (x-cx)*sa) for x, y in spine]
        # Leave more room for the tips of the fork than for the nose.
        lift = .43 * spine[0][1]
        spine = [(x + SIZE/2 + 1, y + SIZE/2 - lift) for x, y in spine]
        frame["rotate"] = round(frame["rotate"] + math.degrees(axis), 3)
        heading = math.radians(frame["rotate"])
        scale = frame.get("scale", 1)
        cos, sin = scale*math.cos(heading), scale*math.sin(heading)
        frame["translateX"] = round(frame["translateX"] - cos - lift*sin, 3)
        frame["translateY"] = round(frame["translateY"] - sin + lift*cos, 3)

        x, y = spine[2*FORK]
        x, y = x - SIZE/2, y - SIZE/2
        fork = (frame["translateX"] + x*cos - y*sin,
                frame["translateY"] + x*sin + y*cos,
                frame["rotate"] - math.degrees(angle(FORK) + axis))

    def point(s, offset):
        x, y = spine[round(2 * s)]
        a = angle(s) + axis
        return (x + offset * math.sin(a), y + offset * math.cos(a))

    def outline(points, tension):
        return contour([point(s, d) for s, d in points], height, tension)

    # The inside fin folds back a little while the other steadies the turn.
    fins, rays = [], []
    for side in (-1, 1):
        fan = 12.1 + 1.7 * pulse(.68 + .07 * side, .17) - 1.3 * pulse(.18 + .08 * side, .1)
        if steering is not None:
            turn = steering(44) - steering(12)
            fan -= side * 1.45 * math.tanh(turn)
        tip = 26 + (12 - fan) * .85
        fins += outline([(12, 5*side), (18, 10*side), (tip, fan*side),
                         (24, 9*side), (20, 6*side)], .7)
        rays += outline([(15, 7*side), (19, 9*side), (tip, (fan-.5)*side),
                         (20, 10*side)], .45)

    # Preserve the route fitter's original silhouette samples, including
    # the flexible fin tips, even though only the fins need posed outlines.
    def projected(vertices):
        for s, d in vertices:
            x, y = point(s, d)
            yield round(x / SIZE, 5)
            yield round(.5 + (y - SIZE / 2) / height, 5)

    silhouette = [*projected(BODY + BODY[:1]),
                  *(v for cmd in fins for v in cmd.get("values", [])[-2:]),
                  *projected(TAIL + TAIL[:1])]
    # One knot every four logical units, including both ends.
    assert (len(spine) - 1) % 8 == 0
    knots = [{"x": round(x / SIZE, 6), "y": round(.5 + (y - SIZE / 2) / height, 6)}
             for x, y in spine[::8]]
    return Pose(knots, {"#C83E2BDA": fins, "#F3EFE6AD": rays}, silhouette), fork


def jump_layers(height):
    bouts = HOME_BOUTS
    # Two guard poses give WoxView identical tangents at either end.
    bends = {6: -.10, 7: .15, 8: .64, 9: .23, 10: -.08}
    poses = [pose((i % POSES) / POSES, height, bends.get(i, 0))[0]
             for i in range(-1, POSES + 2)]
    frames = []
    start = 0
    for duration in bouts:
        # Reset between identical poses in one millisecond. Vary the glide
        # length more than the effort by keeping the push nearly constant.
        for at, phase in [(0, 0), (PUSH_MS, .42), (duration - 1, 1)]:
            frames.append({"at": start + at,
                           "progress": round((1 + phase * POSES) / (POSES + 2), 7)})
        start += duration
    frames.append(dict(frames[0], at=start))
    beat = {"duration": start, "loop": True, "keyframes": frames}
    return fish_layers(poses, height, beat)


def fish_layers(poses, height, beat):
    """Keep the two independently fanning pectorals and their rays behind the body."""
    style = {"width": SIZE, "height": height}
    keys = [(round(i / (len(poses) - 1), 7), p) for i, p in enumerate(poses)]
    layers = []
    for color in poses[0].fins:
        frames = [{"at": at, "path": p.fins[color]} for at, p in keys]
        layers.append({"type": "morph-path", "props": {
            "style": {**style, "color": color}, "keyframes": frames, "timeline": beat,
        }})

    layers.append({"type": "path-deform", "props": {
        "style": style, "layers": {"$ref": f"KoiBody{height}"},
        "keyframes": [{"at": at, "points": p.knots} for at, p in keys],
        "timeline": beat,
    }})
    return layers


def swim_phase(ms):
    """Use the same push and glide timing on every route."""
    ms %= sum(HOME_BOUTS)
    for bout in HOME_BOUTS:
        if ms < bout:
            if ms < PUSH_MS:
                return .42 * ms / PUSH_MS
            return .42 + .58 * (ms - PUSH_MS) / (bout - PUSH_MS)
        ms -= bout


def arc_lengths(frames):
    """Measure the reference path at 800 logical units."""
    distance = [0.]
    for a, b in zip(frames, frames[1:]):
        dx = b["translateX"] - a["translateX"] + 8 * (
            b.get("translateXPercent", 0) - a.get("translateXPercent", 0))
        distance.append(distance[-1] + math.hypot(dx, b["translateY"] - a["translateY"]))
    return distance


def steer(frames, height, offset=0, closed=False):
    """Bend each station along the route, independently of the tail beat."""
    distance = arc_lengths(frames)
    headings = [math.radians(f["rotate"]) for f in frames]

    def direction(d):
        lap = 0
        if closed:
            lap, d = divmod(d, distance[-1])
        d = max(0., min(distance[-1], d))
        i = min(len(frames) - 2, bisect_right(distance, d) - 1)
        u = (d - distance[i]) / (distance[i+1] - distance[i])
        return headings[i] + u*(headings[i+1] - headings[i]) + lap*(headings[-1] - headings[0])

    def smooth(x):
        # Smooth sharp changes of curvature without cutting the corner.
        return (direction(x-10) + 2*direction(x-5) + 3*direction(x)
                + 2*direction(x+5) + direction(x+10)) / 9

    poses, forks = [], []
    for frame, d, heading in zip(frames, distance, headings):
        def steering(s):
            # The skull stays rigid. Shoulders anticipate the bend, while
            # the fin trails the path just taken by the rest of the fish.
            ahead = LENGTH/2 - min(60, max(8, s))
            return heading - smooth(d + (1 if closed else .83)*ahead)

        phase = swim_phase(frame["at"] + offset)
        # As the body coils, ease off the lateral beat. Let the tail push
        # again as the shoulders straighten on the way out.
        effort = 1 - .55 * min(1, abs(steering(50) - steering(10))) if closed else 1
        drawing, fork = pose(phase, height, steering=steering, frame=frame, effort=effort)
        poses.append(drawing)
        forks.append(fork)
    return poses, forks


def stroke_layers(frames, poses, height, start, end, closed=False):
    """Fit the 18 shared pose keys to the most informative poses."""
    duration = frames[-1]["at"]
    # Wrapped samples keep the home swim continuous through time zero.
    count = len(frames)-1

    def time(i):
        return frames[i % count]["at"] + (i // count) * duration

    def drawing(i):
        return poses[i % count if closed else i]

    # Spend keys on changes of silhouette, particularly the nose, fins and
    # tail. The eyes and painted markings inherit the exact same timing.
    vertices = {i: drawing(i).silhouette for i in range(start, end+1)}

    def error(i, a, b):
        u = (time(i)-time(a))/(time(b)-time(a))
        return max(abs(y - (x + u*(z-x))) * (SIZE if j%2 == 0 else height)
                   for j,(x,y,z) in enumerate(zip(vertices[a],vertices[i],vertices[b])))

    keys = [start, 0, end] if start < 0 else [start, end]
    while len(keys) < min(18, end-start+1):
        _, new = max((error(i,a,b),i) for a,b in zip(keys,keys[1:]) for i in range(a+1,b))
        keys.append(new)
        keys.sort()

    # Keep the sampled silhouette and fin handles inside the rotating canvas.
    for i in keys:
        assert all(0 <= n <= 1 for n in vertices[i]), time(i)
        for path in drawing(i).fins.values():
            assert all(0 <= n <= 1 for cmd in path for n in cmd.get("values", ())), time(i)

    progress = [(time(i), round(j/(len(keys)-1), 7)) for j,i in enumerate(keys)]
    if closed:
        # Only this stroke's interval is visible. Hold its first pose until entry.
        progress = [(t%duration,u) for t,u in progress]
        progress.sort()
        if progress[0][0] > 0:
            progress.insert(0, (0, 0))
        progress.append((duration, progress[0][1]))
    beat = {"duration": duration, "loop": closed,
            "keyframes": [{"at": t, "progress": u} for t,u in progress]}
    return fish_layers([drawing(i) for i in keys], height, beat)


def home_route(height):
    """Follow a closed Catmull-Rom curve relative to the top of the launcher."""
    # Surface in the clear middle of the empty query, then turn under the
    # opaque cards. The return pass crests a little further to the right.
    points = [(-143, 83), (-78, 52), (-14, 46), (58, 51), (119, 80),
              (174, 126), (202, 182), (160, 211), (122, 160),
              (105, 98), (64, 55), (6, 47), (-53, 66), (-97, 119),
              (-147, 169), (-201, 169), (-197, 119)]
    # Lengthen the tangents at the two tight bends so the nose rounds
    # each apex in one arc instead of pivoting at the control points.
    frames = curve(points, closed=True, height=height, tangents={6: 1.45, 7: 1.5, 15: 1.65})
    duration = sum(HOME_BOUTS)
    # Keep moving through the apex, where spline samples bunch together.
    distance = arc_lengths(frames)
    for d, f in zip(distance, frames):
        f["at"] = round(d * duration / distance[-1])
    # Retiming the whole pose keeps the nose tangent to the curved route.
    start = 0
    for bout in HOME_BOUTS:
        for frame in frames:
            t = (frame["at"] - start) / bout
            if 0 < t < 1:
                frame["at"] += round(145 * math.sin(math.tau * t))
        start += bout
    return {"duration": duration, "loop": True, "keyframes": frames}


def curve(points, closed, height, tangents=None, vertical=(), fixed=.6):
    """Sample a spline with the fish facing along its tangent."""
    frames = []
    steps = 12
    count = (len(points) if closed else len(points) - 1) * steps
    if not closed:
        # Extend both end tangents, without a bend toward the opposite end.
        def extend(a, b):
            return (2*a[0] - b[0], 2*a[1] - b[1])
        points = [extend(points[0], points[1]), *points, extend(points[-1], points[-2])]
    for i in range(count + 1):
        k, j = divmod(i, steps)
        if not closed:
            k += 1
            if i == count:
                k, j = k - 1, steps
        u = j / steps
        a, b, c, d = (points[n % len(points)] for n in range(k - 1, k + 3))

        def sample(axis):
            p = b[axis]
            q = (c[axis] - a[axis]) / 2
            r = (d[axis] - b[axis]) / 2
            if axis == 0:
                if k % len(points) in vertical:
                    q = 0
                if (k+1) % len(points) in vertical:
                    r = 0
            if tangents:
                q *= tangents.get(k % len(points), 1)
                r *= tangents.get((k + 1) % len(points), 1)
            delta = c[axis] - p
            m, n = 3 * delta - 2 * q - r, q + r - 2 * delta
            return p + u * (q + u * (m + u * n)), q + u * (2 * m + 3 * u * n)

        x, dx = sample(0)
        y, dy = sample(1)
        angle = math.degrees(math.atan2(dy, dx))
        # Unwrap the tangent so crossing 180 degrees never spins the fish.
        if frames:
            angle += 360 * round((frames[-1]["rotate"] - angle) / 360)
        # Keep part of each turn at a fixed radius on narrow windows.
        frame = {"at": 0, "translateX": round(x, 2)}
        if closed:
            frame.update(translateX=round(x * fixed, 2), translateXPercent=round(x * (1-fixed) / 8, 4))
        frame.update(translateY=round(y - height / 2, 2), rotate=round(angle, 2))
        frames.append(frame)

    return frames


def result_swims(definitions):
    """One selection clock owns the route, pose and wake across row changes."""
    clips = {}

    def passage(name, width, height, left, positions, points, offset):
        frames = curve(points, closed=False, height=height)
        total = 0
        for i, f in enumerate(frames):
            f["translateX"] = round(f["translateX"] - SIZE / 2, 2)
            if i:
                prev = frames[i-1]
                total += math.hypot(f["translateX"] - prev["translateX"],
                                    f["translateY"] - prev["translateY"])
                f["at"] = round(total * 1000 / CRUISE_SPEED)
        duration = frames[-1]["at"]
        for f in frames:
            # Decelerate into the glide without changing the mean speed.
            f["at"] += round(115 * math.sin(math.tau * f["at"] / duration))
        # Keep the 76-unit artwork at the same scale on each route.
        for f in frames:
            f["scale"] = round(.78+.22*min(1, f["at"]/790, (duration-f["at"])/890), 3)
        poses, forks = steer(frames, height, offset)
        layers = stroke_layers(frames, poses, height, 0, len(frames)-1)
        fish = {"type": "stack", "props": {
            "style": {"width": SIZE, "height": height, "left": 0, "top": 0},
            "timeline": {"duration": duration, "keyframes": frames}}, "children": layers}
        fade = [{"at": 0, "opacity": 0}, {"at": 780, "opacity": 1},
                {"at": duration - 920, "opacity": 1}, {"at": duration, "opacity": 0}]
        times = [round(duration*.39)] if width < 300 else [1400, 3320]
        marks = tail_marks(frames, forks, times)
        trail = wake(height, duration, marks)
        # Map each route into the usable row width. Mirroring the whole
        # canvas keeps the wake and fins in sync with the body.
        contents = define(definitions, "Koi" + name, [trail, fish])
        for direction, fraction in zip(("Right", "Left"), positions):
            style = {"width": width, "height": height, "left": 0, "top": 0,
                     "translateYPercent": 50, "translateY": -height/2,
                     "translateXPercent": fraction*100,
                     "translateX": round(left - fraction*(width+left+8), 2),
                     "flipX": direction == "Left", "overflow": "hidden"}
            lane = box("stack", style, contents,
                       timeline={"duration": duration, "keyframes": fade})
            clips["Koi"+name+direction] = {
                "Region": "ResultItemActive", "Layer": "BelowContent",
                "DurationMs": duration,
                "View": {"version": 1, "root": box("stack", {}, [lane])}}

    passage("Arch", 278, POND_HEIGHT, 82, (.23, .85),
            [(38, 63), (80, 30), (133, 21), (193, 23), (240, 60)], 0)
    passage("Wave", 334, POND_HEIGHT, 94, (.76, .36),
            [(38, -15), (86, 19), (143, 28), (203, 18), (252, 22), (296, 54)], 5080)
    passage("Turn", 190, TURN_HEIGHT, 38, (.48, .69),
            [(38, -10), (76, 16), (119, 24), (148, 10), (141, -28)], 11200)

    def choose(steps):
        return {"Choose": [{"Weight": 1, "Do": step} for step in steps]}

    # Choose reserves its longest branch. Permuting the same three passes
    # keeps the durations equal, so shorter turns leave no extra blank time.
    def route(name):
        return choose({"Play": "Koi"+name+d} for d in ("Left", "Right"))

    cycle = choose({"Sequence": [route(name) for name in order]}
                   for order in permutations(("Arch", "Wave", "Turn")))
    # Keep one motion clock across all selected rows, including empty queries.
    rule = {"On": "SelectionChanged", "Interrupt": "Continue", "Run": {
        "Sequence": [{"DelayMs": 1100}, {"Repeat": "WhileVisible", "Do": cycle}]}}
    return clips, rule


def plays_koi(step, clips):
    """Find generated plays inside a repeat, sequence or weighted choice."""
    if isinstance(step, list):
        return any(plays_koi(child, clips) for child in step)
    if isinstance(step, dict):
        return step.get("Play") in clips or any(plays_koi(child, clips) for child in step.values())
    return False


# Keep the original 22.4 s circuit and tail clock.
TOP = 68
LAP = sum(HOME_BOUTS)
# Lateral distance from centre (% of launcher width), vertical offset (px).
# The two shorelines share this score so the fish never splits at the rim.
LANES = [(-2.5, -3), (2, 2), (6, 0), (-2, -8), (2.5, 3), (-.5, -4),
         (2, -6), (-8, 0), (-3, 4), (.5, -9), (-1.5, 1), (3, -2),
         (-.5, -7), (1.5, 3), (-4, 0), (-2.5, -5), (2.5, 1), (.5, -4)]
PERIOD = LAP * len(LANES) // 2


def pass_time(index):
    return (index // 2) * LAP + (14250 if index % 2 else 2850)


# These are source ranges for the clock to choose from, not a fixed schedule.
JUMP_PASSES = (2, 7, 14)
JUMPS = [(pass_time(i), -1 if i % 2 else 1) for i in JUMP_PASSES]
IMPACT = 335  # relative to the crest, when the nose contacts the water
# Offsets for a leap change only in the gap between the two visible tracks.
FLIGHT_END = 2700
CRUISE_START = 3350


def loop(frames):
    assert len(frames) <= 256 and all(a["at"] < b["at"] for a, b in zip(frames, frames[1:]))
    return {"duration": PERIOD, "loop": True, "keyframes": frames}


# Cut at the same submerged pose in every lap. Both neighboring lanes
# reach the same offset with zero lateral drift before choosing a new lap.
JOIN = 19750


# Each excursion starts and ends swimming north on the same short straight.
# The banks are drawn at 800 x 377. Only the widget homepage uses this depth.
COURSES = {
    "Reed": [(-138, 67), (-66, 39), (20, 43), (105, 70), (192, 97),
             (246, 156), (236, 235), (165, 281), (62, 261), (-26, 289),
             (-109, 305), (-159, 266)],
    "Bend": [(-115, 92), (-28, 164), (35, 252), (109, 303), (199, 280),
             (235, 203), (196, 108), (113, 54), (18, 39), (-79, 51),
             (-176, 42), (-244, 91), (-254, 184), (-228, 254), (-184, 252)],
    "Cove": [(-211, 82), (-251, 124), (-235, 222), (-169, 293), (-75, 303),
             (20, 274), (102, 239), (206, 192), (245, 110), (192, 46),
             (82, 39), (4, 77), (-36, 159), (-72, 225), (-133, 244)],
}
# The early and late leap each replace a pass near the corresponding bank.
COURSE_ORDER = ("Reed", "Reed", "Bend", "Bend", "Cove", "Reed", "Bend", "Reed", "Cove")


def widget_route(name, height):
    points = [(-168, 166), (-168, 119), *COURSES[name], (-168, 213)]
    frames = curve(points, closed=True, height=height, vertical={1, len(points)-1}, fixed=.22)
    distance = arc_lengths(frames)
    # Put the junction on the existing pond clock. Rotate the samples at
    # time zero, preserving a continuous, unwrapped heading through the cut.
    split = min(range(len(frames)), key=lambda i: abs(distance[i]/distance[-1]*LAP - (LAP-JOIN)))
    winding = frames[-1]["rotate"] - frames[0]["rotate"]
    for i, (f, d) in enumerate(zip(frames, distance)):
        if i < split:
            f["at"] = JOIN + round(d / distance[split] * (LAP-JOIN))
            f["rotate"] += winding
        else:
            f["at"] = round((d-distance[split]) / (distance[-1]-distance[split]) * JOIN)
    last = dict(frames[split], at=LAP, rotate=frames[split]["rotate"]+winding)
    frames = frames[split:-1] + frames[:split] + [last]
    # A push and a glide in each stretch, with zero timing offset at the join.
    for f in frames:
        start, end = (0, JOIN) if f["at"] <= JOIN else (JOIN, LAP)
        cycles = 4 if start == 0 else 1
        f["at"] += round(85 * math.sin(math.tau * cycles * (f["at"]-start)/(end-start)))
    return {"duration": LAP, "loop": True, "keyframes": frames}


def widget_swims(height):
    tracks = []
    for name in COURSES:
        route = widget_route(name, height)
        fish = swimmer(route, height, (5000, 12500, JOIN))
        # Scale the path, never the fish. Keep the surface at 40 and the
        # bottom passage above the toolbar as the number of rows changes.
        for f in route["keyframes"]:
            depth = (f["translateY"] + height/2 - 40) / 270
            f["translateYPercent"] = round(90 * depth, 4)
            f["translateY"] = round(f["translateY"] - 377 * .9 * depth, 3)
        # Intervals are delimited by the same junction used by Playback.
        keys = [{"at": 0, "opacity": int(COURSE_ORDER[0] == name)}]
        for lap in range(len(COURSE_ORDER)):
            visible = int(COURSE_ORDER[(lap+1) % len(COURSE_ORDER)] == name)
            if visible != keys[-1]["opacity"]:
                keys.append({"at": lap*LAP + JOIN, "opacity": visible, "curve": "step"})
        keys.append(dict(keys[0], at=PERIOD))
        tracks.append(box("stack", {"left": 0, "right": 0, "top": 0, "height": height},
                          [fish], timeline=loop(keys)))
    return tracks


def routes():
    jumps = {index // 2 for index in JUMP_PASSES}
    jump_courses = {COURSE_ORDER[i] for i in jumps}
    assert len(COURSE_ORDER)*LAP == PERIOD
    segments = []

    def add(start, end, lap, weight=1, phase=0):
        begin = lap * LAP + phase if start == "Open" else (lap-1)*LAP + JOIN
        finish = lap * LAP + JOIN
        segment = {"From": start, "To": end+COURSE_ORDER[lap], "Weight": weight,
                   "StartMs": begin, "EndMs": finish}
        if lap not in jumps:
            # Give the two longer meanders more time than the direct crossing.
            pace = 1 if COURSE_ORDER[lap] == "Reed" else 1.16
            segment.update(MinDurationMs=round((finish-begin)*pace*.94),
                           MaxDurationMs=round((finish-begin)*pace*1.12))
        segments.append(segment)

    for lap, course in enumerate(COURSE_ORDER):
        if lap not in jumps:
            for phase in (0, 490, 960, 1520, 2120, 2780):
                add("Open", "Ready", lap, 3 if course == "Reed" else 1, phase)
            for phase in (11720, 12080, 12500, 13050, 13500, 14070):
                add("Open", "Glide", lap, 3 if course == "Bend" else 1, phase)
        if not lap:
            continue
        for previous in COURSES:
            if previous == course:
                continue
            if lap in jumps:
                add("Ready"+previous, "Dive", lap, 6)
            else:
                # Two ordinary swims between leaps. No consecutive repeats.
                if previous in jump_courses:
                    add("Dive"+previous, "Glide", lap)
                add("Glide"+previous, "Ready", lap)
                add("Ready"+previous, "Ready", lap)
    return segments


def lanes():
    """Vary the surface passes, leaving both submerged turns on the spine route."""
    frames = []
    for i, (x, y) in enumerate(LANES):
        # Card gaps reveal the whole turn. Never slide the parent across it.
        # Keep ordinary variations small relative to the forward swim speed.
        if i in JUMP_PASSES:
            # The leaves have fixed widths. Centre the leap at 440 px.
            offset = (x*800/360, -x*8*440/360, 0)
            samples = (FLIGHT_END, CRUISE_START)
        else:
            offset = (x, 0, y)
            # Sample the wrapped approach exactly at playback time zero.
            samples = (0, 700, 1400, 2100, pass_time(0), 3350, 3750)
        for ms in samples:
            t = (ms - samples[0]) / (samples[-1] - samples[0])
            weight = 1 - t*t*(3-2*t)
            percent, dx, dy = (round(v*weight, 4) for v in offset)
            for dt in (-ms, ms) if ms else (0,):
                frames.append({"at": (pass_time(i)+dt) % PERIOD, "translateXPercent": percent,
                               "translateX": dx, "translateY": dy})
    frames.sort(key=lambda f: f["at"])
    assert frames[0]["at"] == 0
    frames.append(dict(frames[0], at=PERIOD))
    return loop(frames)


def flight(height, waterline):
    """Replace just the exposed arc of a jumping pass. No wind-up or stop."""
    # Distances on the approach and exit. Meet the ballistic arc at 800 ms
    # with forward momentum, and turn back under the opaque cards.
    shoulder = [(800,83.2,39.16,53.71), (900,93,55,51), (1020,102,66,42),
                (1190,111,73,32), (1460,124,80,27), (2040,148,94,33),
                (FLIGHT_END,171,114,49)]
    path = [(-t,-x,y,-angle) for t,x,y,angle in reversed(shoulder)]
    for ms in range(-750, 800, 50):
        t = ms / 1000
        path.append((ms, 104*t, -37+119*t*t, math.degrees(math.atan2(177*t,104))))
    path += shoulder
    frames = []
    for crest, sign in JUMPS:
        for ms, x, y, angle in path:
            frames.append({"at": crest+ms, "translateX": round(sign*x, 2),
                           "translateY": round(y + waterline - height/2, 2),
                           "rotate": round(sign*angle, 2), "flipX": sign < 0,
                           "opacity": int(abs(ms) < FLIGHT_END)})
    return loop([dict(frames[0], at=0), *frames, dict(frames[0], at=PERIOD)])


def cruise(height):
    # Fade into the depths instead of popping between tracks in a card gap.
    keys = [{"at": 0, "opacity": 1}]
    for crest, _ in JUMPS:
        for ms, alpha in [(-3750,1), (-CRUISE_START,0), (CRUISE_START,0), (3750,1)]:
            keys.append({"at": crest+ms, "opacity": alpha})
    keys.append({"at": PERIOD, "opacity": 1})
    style = {"left": 0, "right": 0, "top": 0, "height": height}
    blank = box("stack", style, [{"$ref": "BlankSwim"}], timeline={"$ref": "KoiLanes"})
    blank["key"] = "blank-swim"
    widgets = box("stack", style, {"$ref": "WidgetSwims"})
    widgets["key"] = "widget-swim"
    return box("stack", style, [blank, widgets], timeline=loop(keys))


def swimmer(route, height, cuts_ms):
    frames = route["keyframes"]
    poses, _ = steer(frames, height, closed=True)
    passes = []
    clock = [f["at"] for f in frames]
    # Each pass and each turn gets a full set of poses. Switch on a shared
    # sample so the head, spine and tail agree on both sides of every cut.
    cuts = [bisect_right(clock, ms)-1 for ms in cuts_ms]
    count = len(frames)-1
    for a, b in zip([cuts[-1] - count, *cuts[:-1]], cuts):
        layers = stroke_layers(frames, poses, height, a, b, closed=True)
        first = int(a < 0)
        start, end = sorted((clock[a % count], clock[b]))
        visible = {"duration": LAP, "loop": True, "keyframes": [
            {"at": 0, "opacity": first}, {"at": start, "opacity": 1-first, "curve": "step"},
            {"at": end, "opacity": first, "curve": "step"}, {"at": LAP, "opacity": first}]}
        passes.append(box("stack", {"width": SIZE, "height": height}, layers, timeline=visible))
    return centered(SIZE, height, passes, timeline=route)


def box(kind, style, children, **props):
    return {"type": kind, "props": {"style": style, **props}, "children": children}


def centered(width, height, children, **props):
    art = box("stack", {"width": width, "height": height}, children, **props)
    return box("row", {"left": 0, "right": 0, "top": 0, "height": height},
               [{"type": "spacer"}, art, {"type": "spacer"}])


def drawing(width, height, items, style, timeline):
    return {"type": "drawing", "props": {"width": width, "height": height,
            "items": items, "style": style, "timeline": timeline}}


def ellipse(x, y, rx, ry, color):
    return {"kind": "ellipse", "x": x, "y": y, "radiusX": rx, "radiusY": ry, "fill": color}


def water():
    """Ripples sit exactly under the lotus leaves, 5 units above the paper."""
    behind, front = [], []

    def paint(target, w, h, items, keys):
        frames = [{"at": 0, "opacity": 0}]
        for crest, sign in JUMPS:
            for k in keys:
                frames.append(dict(k, at=k["at"]+crest, translateX=k["translateX"]*sign,
                                   rotate=k["rotate"]*sign, flipX=sign < 0))
        frames.append({"at": PERIOD, "opacity": 0})
        style = {"left": (240-w)/2, "top": TOP-5-h/2}
        target.append(drawing(w, h, items, style, loop(frames)))

    def key(at, x, y, alpha, sx=1, sy=1, rotate=0):
        return {"at": at, "translateX": round(x, 2), "translateY": round(y, 2),
                "opacity": round(alpha, 3), "scaleX": round(sx, 3),
                "scaleY": round(sy, 3), "rotate": round(rotate, 2)}

    # The outer ring rolls out ahead of a finer echo.
    for at, x, reach in [(-680, -54, .83), (IMPACT, 56, 1)]:
        for delay, size, opacity in [(0, reach, .83), (160, reach*.75, .61)]:
            t = at+delay
            ring = {"kind": "ellipse", "x": 68, "y": 11, "radiusX": 65, "radiusY": 6.7,
                    "stroke": {"color": "$vars.Paper", "width": 1.4}}
            under = dict(ring, y=11.9, stroke={"color": "$vars.Ink", "width": 1.35})
            paint(behind if x < 0 else front, 136, 22, [under, ring],
                  [key(t+age, x, 0, opacity*fade, s*size, s*size)
                   for age, s, fade in [(0,.08,0), (110,.32,1), (405,.67,.8),
                                        (810,.9,.36), (1310,1,0)]])

    # Tapered brushstrokes form a brief crown where the head hits the water.
    for side in (-1, 1):
        def stroke(op, *coords):
            return {"op": op, "values": [30+side*v if i%2 == 0 else v
                                          for i, v in enumerate(coords)]}
        shape = [stroke("M", 0, 21), stroke("Q", 10, 17, 12, 6),
                 stroke("Q", 12, 15, 15, 14), stroke("Q", 20, 10, 28, 9),
                 stroke("Q", 17, 12, 14, 19), stroke("Q", 12, 22, 0, 21), stroke("Z")]
        paint(front, 60, 42, [{"kind": "path", "path": shape, "fill": "#F3EFE6D9", "stroke": {"width": .62, "color": "#1F211E92"}}],
              [key(IMPACT+age, 56+side*spread, 0, alpha, sx, sy)
               for age, spread, alpha, sx, sy in [(0,0,0,.15,.1), (108,2,.9,.74,1),
                                                    (206,5,.66,1,.7), (396,11,0,1.2,.08)]])

    # Each drop has its own flight time, gravity and tangent.
    drops = [(-45, 18, 1.3), (-29, 32, 1.65), (-15, 23, 1),
             (12, 35, 1.4), (24, 19, 1.9), (37, 28, 1.2), (48, 13, .9)]
    for i, (dx, height, radius) in enumerate(drops):
        t = IMPACT + 24 + (i*37 % 84)
        flight = round(107 * math.sqrt(height))
        keys = []
        for j in range(13):
            u = j/12
            dy = -4*height*u*(1-u)
            alpha = min(1, 6*u, 5*(1-u))
            angle = math.degrees(math.atan2(dx, 4*height*(1-2*u)))
            keys.append(key(t+round(flight*u), 56+dx*u, dy, alpha,
                            1, 1+.55*abs(1-2*u), angle))
        paint(front, 8, 10, [ellipse(4, 5, radius, radius*1.15, "#232522BA"),
                             ellipse(3.6, 4.5, radius*.72, radius*.81, "$vars.Paper")], keys)
        if abs(dx) >= 35:
            touch = t + flight
            rim = {"kind": "ellipse", "x": 14, "y": 4, "radiusX": 13, "radiusY": 3,
                   "stroke": {"color": "$vars.Wash", "width": 1.0}}
            paint(front, 28, 8, [rim], [
                key(touch, 56+dx, 0, 0, .1, .1),
                key(touch+85, 56+dx, 0, .37, .54, .54),
                key(touch+430, 56+dx, 0, 0, 1, 1)])
    return behind, front


def wake(height, duration, anchors):
    """Leave short, fading pairs of brush strokes at past tail positions."""
    items = []
    for side in (-1, 1):
        def cmd(op, *coords):
            return {"op": op, "values": [v if i%2 == 0 else 11+side*v
                                          for i,v in enumerate(coords)]}
        items.append({"kind": "path", "fill": "$vars.Paper",
                      "path": [cmd("M", 1, 9), cmd("Q", 23, 8, 48, 1),
                               cmd("Q", 27, 10, 1, 9), cmd("Z")]})
    keys = [{"at": 0, "opacity": 0}]
    for t, x, y, deg in anchors:
        for age, opacity, scale in [(0,0,.22), (160,.32,.59), (490,.16,.86), (850,0,1)]:
            drift = -(24*scale+3)
            keys.append({"at": t+age, "opacity": opacity, "scaleX": scale, "scaleY": scale,
                         "translateX": round(x+drift*math.cos(math.radians(deg)),2),
                         "rotate": deg,
                         "translateY": round(y+drift*math.sin(math.radians(deg)),2)})
    keys.append({"at": duration, "opacity": 0})
    return drawing(50, 22, items, {"left": (SIZE-50)/2, "top": height/2-11},
                   {"duration": duration, "loop": False, "keyframes": keys})


def tail_marks(frames, forks, times):
    """Sample the fork and its heading before the whole lane is mirrored."""
    marks = []
    clock = [f["at"] for f in frames]
    for at in times:
        i = bisect_right(clock, at) - 1
        u = (at-clock[i]) / (clock[i+1]-clock[i])
        x, y, angle = (a + u*(b-a) for a,b in zip(forks[i], forks[i+1]))
        marks.append((at, x, y, round(angle, 2)))
    return marks


def define(definitions, name, value):
    definitions[name] = value
    return {"$ref": name}


def playback(target):
    return {"Group": "Pond", "Start": "Open", "Target": target,
            "Segments": {"$ref": "KoiRoutes"}}


def pond(exterior):
    # Author the same seam crossing in both local coordinate systems.
    h = TOP if exterior else POND_HEIGHT
    # Use one local fish canvas on both sides of the waterline.
    fish = centered(SIZE, POND_HEIGHT, {"$ref": "KoiJump"},
                    timeline=flight(POND_HEIGHT, TOP if exterior else 0))
    if exterior:
        behind, front = water()
        art = [centered(240, h, behind), fish, centered(240, h, front)]
    else:
        art = [fish]
    track = box("stack", {"left": 0, "right": 0, "top": 0, "height": h},
                art, timeline={"$ref": "KoiLanes"})
    bounds = {"height": TOP} if exterior else {"bottom": 0}
    group = box("stack", {"left": 0, "right": 0, "top": 0,
                          **bounds, "overflow": "hidden"}, [track] if exterior else [{"$ref": "KoiCruise"}, track])
    group["key"] = "koi-surface" if exterior else "koi-underwater"
    return group


def homepage():
    # Reduced motion holds frame zero. All later frames use the full pose,
    # even if the first query was started immediately after opening Wox.
    root = box("stack", {}, [pond(False)], timeline={"duration": 1, "keyframes": [
        {"at": 0, "opacity": 0}, {"at": 1, "opacity": 1, "curve": "step"}]})
    states = swim_states()
    states["Idle"]["HiddenTargets"] = ["widget-swim"]
    states["HomeWidgets"] = {"Opacity": 1, "HiddenTargets": ["blank-swim"]}
    return {"View": {"version": 1, "root": root}, "States": states,
            "Playback": playback("koi-underwater")}


def swim_states(surface=None):
    # Keep both halves on the same clock while the lotus opens over a
    # results page. Only a search pauses the scene.
    hidden = {"HiddenTargets": [surface]} if surface else {"Opacity": 0}
    return {"Idle": {"Opacity": 1, "TransitionMs": 0},
            "HomeResults": hidden, "HomeMixed": hidden,
            "Searching": {**hidden, "Paused": True, "TransitionMs": 0}}


def leaf_motion(leaf, bank, side):
    """Let only the rim facing the fish pitch up, then settle at the stem."""
    keys = [{"at": 0, "rotate": 0, "translateY": 0}]
    for crest, direction in JUMPS:
        if side == -direction:
            start = crest - 615
            pulses = [(0, 0), (245, 1.08), (600, -0.33), (926, 0.11), (1290, 0)]
        else:
            start = crest + IMPACT + WAVE_TRAVEL
            pulses = [(0, 0), (205, 1.4), (528, -0.62), (855, 0.29), (1200, -0.1), (1580, 0)]
        for delay, lift in pulses:
            keys.append(
                {
                    "at": start + delay,
                    "translateY": round(-lift * 0.72, 3),
                    "rotate": round(side * lift * 1.14, 3),
                    "curve": "easeInOut",
                }
            )
    keys.append(dict(keys[0], at=PERIOD))
    style = bank["props"]["style"]
    # Fit three gentle swells into each lap. Even at a random cut the
    # source clocks differ by whole laps, so the leaves keep their phase.
    breeze = {"duration": LAP, "loop": True, "keyframes": []}
    for i in range(49):
        u = math.tau * i / 48
        sway = 0.84 * math.sin(3 * u) + 0.16 * math.sin(2 * u * side)
        breeze["keyframes"].append(
            {"at": round(i * LAP / 48), "translateY": round(-1.52 * sway, 3), "rotate": round(-side * 1.4 * sway, 3)}
        )
    pivot = 0.66 if side < 0 else 0.39
    tilt = box(
        "stack",
        {"width": style["width"], "height": TOP, "transformOriginX": pivot, "transformOriginY": 0.68},
        [leaf],
        timeline=loop(keys),
    )
    return box("stack", style, [tilt], timeline=breeze)


WAVE_TRAVEL = 640


def shore_wave():
    """Carry the outer crest to the inner edge of the landing-side leaf."""
    keys = [{"at": 0, "opacity": 0}]
    for index, (crest, sign) in zip(JUMP_PASSES, JUMPS):
        offset = LANES[index][0] * 800 / 360
        # Interpolate in canvas percentages plus pixels, as in lanes().
        origin = (50 + offset, sign * 56 - offset * 4.4)
        edge = (100, -164) if sign > 0 else (0, 158)
        for delay, u, alpha, size in [
            (0, 0, 0, 0.18),
            (116, 0.24, 0.52, 0.53),
            (325, 0.62, 0.45, 0.97),
            (WAVE_TRAVEL, 1, 0.32, 1.28),
            (939, 1.08, 0, 1.52),
        ]:
            keys.append(
                {
                    "at": crest + IMPACT + delay,
                    "opacity": alpha,
                    "translateXPercent": round(origin[0] * (1 - u) + edge[0] * u, 4),
                    "translateX": round(origin[1] * (1 - u) + edge[1] * u - 22, 3),
                    "scaleX": size,
                    "flipX": sign < 0,
                }
            )
    keys.append({"at": PERIOD, "opacity": 0})
    strokes = []
    for dy, color in [(0.75, "#1F211EAA"), (0, "$vars.Paper")]:
        strokes.append(
            {
                "kind": "path",
                "fill": color,
                "path": [
                    {"op": "M", "values": [1, 1 + dy]},
                    {"op": "Q", "values": [75, 4 + dy, 8, 7 + dy]},
                    {"op": "Q", "values": [64, 4 + dy, 1, 1 + dy]},
                    {"op": "Z"},
                ],
            }
        )
    return drawing(44, 9, strokes, {"left": 0, "top": TOP - 9}, loop(keys))


def dewdrop(bank):
    """Roll an existing pearl along the vein, then let gravity take over."""
    rear = bank["children"][1]
    style = rear["props"]["style"]
    items = rear["props"]["items"]
    if len(items) == 58:
        bead = items[49:52]
        del items[49:52]
    else:
        bead = bank["children"][2]["props"]["items"]
    assert bead[1]["x"] == 38 and bead[1]["y"] == 25
    # Eleven breeze cycles keep the contact points identical on replay.
    breeze = bank["props"]["timeline"]["duration"]
    duration = breeze * 11
    keys = [{"at": 0, "opacity": 1}]
    rings = []

    def point(x, y, cx, cy, deg):
        a = math.radians(deg)
        return (
            cx + (x - cx) * math.cos(a) - (y - cy) * math.sin(a),
            cy + (x - cx) * math.sin(a) + (y - cy) * math.cos(a),
        )

    def local(x, y):
        w, h = style["width"], style["height"]
        cx, cy = style["left"] + w / 2, style["top"] + h / 2
        return point(style["left"] + x * w / 112, style["top"] + y * h / 44, cx, cy, style["rotate"])

    ox = style["left"] + 38 * style["width"] / 112
    oy = style["top"] + 25 * style["height"] / 44
    x0, y0 = local(38, 25)
    for at in (12500, 33300, 69200):

        def pose(ms, x, y, alpha=1, sx=1, sy=1):
            keys.append(
                {
                    "at": at + ms,
                    "translateX": round(x - ox, 3),
                    "translateY": round(y - oy, 3),
                    "opacity": alpha,
                    "scaleX": sx,
                    "scaleY": sy,
                }
            )

        for ms, x, y in [
            (-1570, 38, 25),
            (-1370, 37.4, 25.3),
            (-1040, 33, 27.2),
            (-800, 27, 30),
            (-584, 21.6, 33.4),
            (-438, 18.7, 35.6),
            (-334, 18.1, 36),
        ]:
            pose(ms, *local(x, y))
        x1, y1 = local(18.1, 36)
        # Solve for the waterline in the swaying parent's local coordinates.
        phase = math.sin(math.tau * at / breeze)
        x, _ = point(x1 - 1, y1, 95, 34, 1.7 * phase)
        x2, y2 = point(x, TOP - 5 + 2 * phase, 95, 34, -1.7 * phase)
        for i in range(9):
            u = i / 8
            pose(-300 + round(300 * u), x1 + (x2 - x1) * u, y1 + (y2 - y1) * u * u, 1, 1 - 0.24 * u, 1 + 0.48 * u)
        pose(28, x2, y2, 0, 1.18, 0.5)
        pose(2350, x0, y0, 0, 0.12, 0.12)
        pose(5900, x0, y0, 0.67, 0.71, 0.71)
        pose(8450, x0, y0)
        ring = {"kind": "ellipse", "x": 26, "y": 5, "radiusX": 24, "radiusY": 3.3}
        rings.append(
            drawing(
                52,
                10,
                [
                    dict(ring, y=5.7, stroke={"color": "#1F211EA0", "width": 1}),
                    dict(ring, stroke={"color": "$vars.Paper", "width": 0.93}),
                ],
                {"left": round(x + 3 - 26, 2), "top": TOP - 10},
                {
                    "duration": duration,
                    "loop": True,
                    "keyframes": [
                        {"at": 0, "opacity": 0},
                        *[
                            {"at": at + t, "scaleX": s, "scaleY": s, "opacity": a}
                            for t, s, a in [
                                (0, 0.07, 0),
                                (104, 0.35, 0.83),
                                (383, 0.72, 0.56),
                                (780, 0.96, 0.19),
                                (1120, 1.06, 0),
                            ]
                        ],
                        {"at": duration, "opacity": 0},
                    ],
                },
            )
        )
    keys.append({"at": duration, "opacity": 1})
    # Scale the detached bead around its centre instead of the leaf centre.
    bank["children"][2:] = [
        drawing(
            112,
            44,
            bead,
            dict(
                style,
                transformOriginX=38 / 112,
                transformOriginY=25 / 44,
                translateX=round(x0 - ox, 3),
                translateY=round(y0 - oy, 3),
            ),
            {"duration": duration, "loop": True, "keyframes": keys},
        )
    ]
    return rings


def petal_breeze(flower):
    # A petal consists of four registered ink layers. Pivot them together
    # around the receptacle without replaying their opening morph.
    raw = []
    for child in flower["children"]:
        raw.extend(child["children"] if child.get("type") == "stack" else [child])
    layers = []
    for i, start in enumerate([0, 4, 8, 12, 16, 22, 26, 30, 34, 38]):
        if start == 22:
            layers.extend(raw[20:22])
        petals = raw[start : start + 4]
        assert len(petals) == 4 and all(n["type"] == "morph-path" for n in petals)
        tip = petals[0]["props"]["keyframes"][-1]["path"][1]["values"][-2]
        spread = (tip - 0.5) * 2
        # Slowly vary the strength over several breaths. The quiet intro
        # protects the original bud silhouette for the entire opening.
        duration = 8800 + 8 * (5700 + i * 227)
        keys = [{"at": 0, "rotate": 0, "scaleY": 1}]
        for j in range(81):
            u = j / 80
            t = math.tau * u
            envelope = min(1, u * 10, (1 - u) * 10)
            swell = envelope * (0.74 + 0.26 * math.sin(2 * t + i * 0.4)) * math.sin(8 * t + i * 0.89)
            keys.append(
                {
                    "at": 8800 + round((duration - 8800) * u),
                    "rotate": round(1.7 * spread * swell, 3),
                    "scaleY": round(1 + 0.017 * swell, 4),
                }
            )
        layers.append(
            box(
                "stack",
                {"width": 80, "height": 44, "transformOriginX": 0.5, "transformOriginY": 0.795},
                petals,
                timeline={"duration": duration, "loop": True, "keyframes": keys},
            )
        )
    flower["children"] = [*layers, raw[42]]


def exterior(base):
    outer = json.loads(json.dumps(base))
    assert outer["Insets"] == {"Top": TOP}
    root = outer["View"]["root"]
    children = root["children"]
    if children[-2].get("key") == "pond-scene":
        reflections, left, right = children[:2], children[2], children[3]
        _, west, east = children[-2]["children"]
        left_leaf, right_leaf = [n["children"][0]["children"][0] for n in (west, east)]
        flower = children[-1]["children"][0]
    else:
        _, *reflections, left, right = children
        left_leaf = left["children"].pop()
        flower = right["children"].pop()
        right_leaf = right["children"].pop()
    petal_breeze(flower)
    rings = dewdrop(left)
    fish = pond(True)
    fish["children"].insert(0, shore_wave())
    scene = box(
        "stack",
        {"left": 0, "right": 0, "top": 0, "height": TOP},
        [fish, leaf_motion(left_leaf, left, -1), leaf_motion(right_leaf, right, 1)],
    )
    scene["key"] = "pond-scene"
    bloom = box("stack", right["props"]["style"], [flower], timeline=right["props"]["timeline"])
    root["children"] = [*reflections, left, right, *rings, scene, bloom]
    outer["States"] = swim_states(fish["key"])
    outer["Playback"] = playback(scene["key"])
    return outer


if __name__ == "__main__":
    source = Path(__file__).with_name("theme.json")
    text = source.read_text(encoding="utf-8")
    expected = json.loads(text)
    # Preserve the formatting and contents of the other scenes.
    outer = expected["Surfaces"]["App"]["WoxView"]["OuterDecoration"]
    definitions = dict(expected.get("Definitions", {}))
    for height in (POND_HEIGHT, TURN_HEIGHT):
        definitions[f"KoiBody{height}"] = body_layers(height)
    definitions.update(KoiRoutes=routes(), KoiLanes=lanes(),
                       KoiJump=jump_layers(POND_HEIGHT), KoiCruise=cruise(POND_HEIGHT))
    definitions["BlankSwim"] = swimmer(home_route(POND_HEIGHT), POND_HEIGHT, (6100, 11000, 17100, 21800))
    definitions["WidgetSwims"] = widget_swims(POND_HEIGHT)
    clips, rule = result_swims(definitions)
    if "Definitions" not in expected:
        at = text.index('  "Surfaces":')
        text = text[:at] + '  "Definitions": {},\n' + text[at:]
        expected["Definitions"] = {}
    motion = expected["Motion"]
    # Replace both the old selection rule and the search-bound one without
    # removing BrushWake, which also listens to SearchStarted.
    rules = [r for r in motion["Rules"] if not plays_koi(r["Run"], clips)]
    for path, scene in [(("Definitions",), definitions),
                        (("Motion",), {"Clips": {**motion["Clips"], **clips},
                                      "Rules": [*rules, rule]}),
                        (("Surfaces", "App", "WoxView", "OuterDecoration"), exterior(outer)),
                        (("Surfaces", "App", "WoxView", "Background"), homepage())]:
        target = expected
        start = 0
        for name in path:
            start = text.index("{", text.index(json.dumps(name), start))
            target = target[name]
        target.clear()
        target.update(scene)
        _, end = json.JSONDecoder().raw_decode(text, start)
        fragment = json.dumps(scene, indent=2, ensure_ascii=False)
        fragment = re.sub(r'\{\s*"op": "[MLCQZ]"[^{}]*\}',
                          lambda m: json.dumps(json.loads(m[0])), fragment)
        fragment = re.sub(r'\{\s*"at": [0-9]+,[^{}]*?\}',
                          lambda m: json.dumps(json.loads(m[0])), fragment)
        if path == ("Definitions",):
            # Keep one named fragment per line in the distributable theme.
            fragment = "{\n  " + ",\n  ".join(
                json.dumps(name) + ": " + json.dumps(value, separators=(",", ":"), ensure_ascii=False)
                for name, value in scene.items()) + "\n}"
        text = text[:start] + fragment.replace("\n", "\n" + "  " * len(path)) + text[end:]
    assert json.loads(text) == expected
    source.write_text(text, encoding="utf-8")
