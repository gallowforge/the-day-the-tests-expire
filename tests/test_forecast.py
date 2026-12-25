"""The scoring program and the measures give one answer; the widening does what the plan says."""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src")); sys.path.insert(0, str(Path(__file__).resolve().parent))
from measure import *
from freeze import widen
from score import fates
from test_measure import made


class Score(unittest.TestCase):
    def test_same_fates_as_the_measures(self):
        rows = eligible(made(3, projects=200, first_day=.3))
        start = jan(2020)
        target = window([at_end(r, start) for r in rows if r["in_place"] < start], start)          # what a list frozen then would hold
        truth = window(rows, start)
        lives = {r["cert"]: (r["last_day"], r["gone"]) for r in rows}
        got = fates({i: (None, u["certs"]) for i, u in enumerate(target)}, lives, END)
        self.assertEqual([got[i] for i in range(len(target))], [u["fate"] for u in truth])
        self.assertEqual({u["fate"] for u in truth}, set(FATES))
        early = fates({i: (None, u["certs"]) for i, u in enumerate(target)}, {k: (n, None) for k, (n, g) in lives.items()}, start)
        self.assertEqual(set(early.values()), {"open"})

    def test_widen(self):
        w = lambda n: {"forecast": {"late": {"mid": 10, "lo": 5, "hi": 15}}, "happened": {"late": n}}
        self.assertEqual(widen([w(10)] * 10, "late"), 1.0)
        self.assertEqual(widen([w(10)] * 9 + [w(20)], "late"), 1.0)
        self.assertEqual(widen([w(10)] * 8 + [w(20)] * 2, "late"), 2.0)


if __name__ == "__main__":
    unittest.main()
