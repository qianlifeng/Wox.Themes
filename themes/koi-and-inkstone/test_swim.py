"""Check the homepage turns, including the stretches visible through card gaps."""

import json
import math
from pathlib import Path
import unittest

import swim


class TurnTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        defs = json.loads(Path(swim.__file__).with_name("theme.json").read_text())["Definitions"]
        cls.blank = defs["BlankSwim"]["children"][1]
        cls.tracks = [node["children"][0]["children"][1] for node in defs["WidgetSwims"]]
        cls.segments = defs["KoiRoutes"]

    def test_parent_stays_still_through_both_turns_in_every_lap(self):
        frames = swim.lanes()["keyframes"]
        for lap in range(0, swim.PERIOD, swim.LAP):
            for start, end in ((6600, 10500), (18000, 21400)):
                # Include the two keys bracketing the interval. Wox interpolates
                # between them even if the turn contains no lane keys.
                for a, b in zip(frames, frames[1:]):
                    if a["at"] < lap + end and b["at"] > lap + start:
                        for f in (a, b):
                            for key in ("translateXPercent", "translateX", "translateY"):
                                self.assertEqual(f[key], 0, (f["at"], key))

    def test_body_keeps_moving_forward_as_it_bends(self):
        frames = swim.home_route(swim.POND_HEIGHT)["keyframes"]
        swim.steer(frames, swim.POND_HEIGHT, closed=True)
        for a, b in zip(frames, frames[1:]):
            angle = math.radians((a["rotate"] + b["rotate"]) / 2)
            dy = b["translateY"] - a["translateY"]
            for width in (360, 800, 1200):
                dx = b["translateX"] - a["translateX"] + width / 100 * (
                    b["translateXPercent"] - a["translateXPercent"])
                forward = dx * math.cos(angle) + dy * math.sin(angle)
                self.assertGreater(forward, .9 * math.hypot(dx, dy), (width, a["at"]))

    def test_strokes_meet_on_identical_poses(self):
        for route in [self.blank, *self.tracks]:
            self.check_strokes(route)

    def check_strokes(self, route):
        strokes = route["children"]
        for prev, curr in zip(strokes[-1:] + strokes[:-1], strokes):
            for left, right in zip(prev["children"], curr["children"]):
                a, b = left["props"], right["props"]
                self.assertEqual(left["type"], right["type"])
                shape = "points" if left["type"] == "path-deform" else "path"
                self.assertEqual(a["keyframes"][-1][shape], b["keyframes"][0][shape])
                switch = next(f["at"] for f in curr["props"]["timeline"]["keyframes"]
                              if f["at"] and f["opacity"])
                for layer, progress in ((a, 1), (b, 0)):
                    keys = layer["timeline"]["keyframes"]
                    self.assertIn({"at": switch, "progress": progress}, keys)

    def test_widget_routes_reach_middle_and_bottom_rows(self):
        for route in self.tracks:
            frames = route["props"]["timeline"]["keyframes"]
            for width, height in ((360, 377), (800, 377), (1200, 550), (800, 209)):
                points = [(f["translateX"] + f["translateXPercent"]*width/100,
                           swim.POND_HEIGHT/2 + f["translateY"] + f["translateYPercent"]*height/100)
                          for f in frames]
                self.assertTrue(any(abs(x) < width*.08 and y > height*.48 for x, y in points))
                self.assertGreater(max(y for _, y in points), height*.70)
                self.assertTrue(all(abs(x) < width/2 and 0 < y < height-35 for x, y in points))

    def test_widget_courses_do_not_cross_themselves(self):
        def side(a, b, p):
            return (b[0]-a[0])*(p[1]-a[1]) - (b[1]-a[1])*(p[0]-a[0])

        for track in self.tracks:
            points = [(f["translateX"] + 8*f["translateXPercent"],
                       f["translateY"] + 3.77*f["translateYPercent"])
                      for f in track["props"]["timeline"]["keyframes"]]
            edges = list(zip(points, points[1:]))
            for i, (a, b) in enumerate(edges):
                for c, d in edges[i+2:]:
                    self.assertFalse(side(a,b,c)*side(a,b,d) < 0 and side(c,d,a)*side(c,d,b) < 0)

    def test_widget_routes_join_on_one_pose(self):
        joins = []
        for track in self.tracks:
            frame = next(f for f in track["props"]["timeline"]["keyframes"] if f["at"] == swim.JOIN)
            pose = [layer["props"]["keyframes"][0] for layer in track["children"][0]["children"]]
            joins.append((dict(frame, rotate=round(frame["rotate"] % 360, 3)), pose))
        self.assertEqual(len(joins), len(swim.COURSES))
        for join in joins[1:]:
            self.assertEqual(join, joins[0])

    def test_branching_never_repeats_a_course(self):
        self.assertEqual(self.segments, swim.routes())
        for edge in self.segments:
            exits = [e for e in self.segments if e["From"] == edge["To"]]
            last = swim.COURSE_ORDER[edge["EndMs"] // swim.LAP]
            choices = {swim.COURSE_ORDER[e["EndMs"] // swim.LAP] for e in exits}
            self.assertEqual(choices, set(swim.COURSES) - {last})
            self.assertTrue(all(e["StartMs"] % swim.LAP == swim.JOIN for e in exits))


if __name__ == "__main__":
    unittest.main()
