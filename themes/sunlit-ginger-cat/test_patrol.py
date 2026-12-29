"""Check branch joins using the serialized poses consumed by Wox."""

import math
import unittest

import patrol


def tracks(node):
    timeline = node["props"].get("timeline")
    if timeline and not timeline["loop"]:
        yield timeline["keyframes"]
    for child in node.get("children", []):
        yield from tracks(child)


def pose(frames, t):
    for left, right in zip(frames, frames[1:]):
        if left["at"] <= t < right["at"]:
            u = (t-left["at"])/(right["at"]-left["at"])
            curve = right.get("curve", "linear")
            if curve == "easeInOut":
                u = u*u*(3-2*u)
            else:
                assert curve == "linear", curve
            return {k: x if isinstance(x, bool) else x+(right[k]-x)*u
                    for k, x in left.items() if k not in ("at", "curve")}
    assert t == frames[-1]["at"]
    return {k: v for k, v in frames[-1].items() if k not in ("at", "curve")}


class PatrolTest(unittest.TestCase):
    def test_every_exit_matches_every_entrance(self):
        layer = patrol.surfaces()["App"]["WoxView"]["OuterDecoration"]
        joins = {}
        for edge in layer["Playback"]["Segments"]:
            joins.setdefault(edge["From"], set()).add(edge["StartMs"])
            joins.setdefault(edge["To"], set()).add(edge["EndMs"])
        for i, frames in enumerate(tracks(layer["View"]["root"])):
            for label, times in joins.items():
                expected = pose(frames, min(times))
                for t in times:
                    for key, value in pose(frames, t).items():
                        self.assertAlmostEqual(value, expected[key], delta=.00002,
                                               msg=f"{label} at {t}, track {i}, {key}")

    def test_planted_pad_stays_on_the_sill_as_body_advances(self):
        frames = patrol.gait(1)["keyframes"]
        for width in (360, 760, 1200):
            canvas = width+2*patrol.SIDE
            for start, end, direction in ((1280, 1890, 1), (30400, 30810, -1)):
                contacts = []
                for phase in (3, 4, 5):
                    t = round(start+(end-start)*phase/8)
                    leg = pose(frames, t)
                    angle = math.radians(leg["rotate"])
                    u, x = patrol.sill_position(t)
                    pad = leg["translateX"]+leg["translateXPercent"]*canvas/100-13*math.sin(angle)
                    contacts.append(x+u*canvas/100+direction*pad)
                    self.assertAlmostEqual(leg["translateY"]+13*math.cos(angle), 13, delta=.01)
                self.assertLess(max(contacts)-min(contacts), .25)

    def test_rail_only_covers_the_body_during_a_grip(self):
        back, rail, front = patrol.patrol()
        self.assertEqual(back["props"], front["props"])
        self.assertEqual(rail["props"]["style"], patrol.GARDEN)
        frames = rail["props"]["timeline"]["keyframes"]
        for t in (11000, 12700, 14100, patrol.BRANCH_TIMES["retreat"][0]+1500):
            self.assertEqual(pose(frames, t)["opacity"], 1)
        for name, (start, end) in patrol.BRANCH_TIMES.items():
            if name != "retreat":
                self.assertFalse(any(f["opacity"] for f in frames if start <= f["at"] <= end), name)
        for t in (0, 10300, 14500, 29000, patrol.BRANCH_TIMES["retreat"][1]):
            self.assertEqual(pose(frames, t)["opacity"], 0)

        for event in ("Show", "Clear"):
            triggers = {a["Target"]: a["Timeline"] for a in patrol.events()["Animations"] if a["On"] == event}
            self.assertEqual(triggers["walker"], triggers["walker-front"])

    def test_patrol_can_stay_upstairs_or_visit_the_perch(self):
        graph = patrol.playback()
        edges = graph["Segments"]
        start = graph["Start"]

        def reachable(origin, skip=None):
            seen, queue = set(), [origin]
            while queue:
                state = queue.pop()
                for item in edges:
                    dst = item["To"]
                    if item["From"] == state and dst != skip and dst not in seen:
                        seen.add(dst)
                        queue.append(dst)
            return seen

        self.assertIn(start, reachable(start, skip="perch"))
        self.assertIn("perch", reachable(start))
        self.assertIn("pot", reachable("crossing", skip=start))
        for label in {edge["From"] for edge in edges}:
            self.assertIn(label, reachable(start))
            self.assertIn(start, reachable(label))


if __name__ == "__main__":
    unittest.main()
