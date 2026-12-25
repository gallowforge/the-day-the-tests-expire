"""Planted truth: made-up certificates whose answer is known. python3 -m unittest discover tests"""
import random, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from measure import *


def made(seed, projects=150, each=(1, 4), daily=.002, first_day=0.0, first_month=.0, after=None):
    """certificates of 1 to 5 years; on every day a chance `daily` to be replaced, plus `first_day` once at the last moment and `first_month` on each of the 30 days after"""
    R, rows = random.Random(seed), []
    for p in range(1, projects + 1):
        lean = R.uniform(.3, 1.7)
        for _ in range(R.randint(*each)):
            come = jan(2012) + R.randrange(9 * 365) * DAY + R.randrange(DAY)
            last = come + R.choice([365, 730, 1095, 1825]) * DAY
            t, gone = come, None
            while t < END:
                d = (t - last) // DAY
                h = daily * lean if d < 0 or after is None else after
                h += (first_day if d == 0 else 0) + (first_month if 0 <= d < 30 else 0)
                if R.random() < h:
                    gone = t + R.randrange(DAY)
                    break
                t += DAY
            rows.append({"project": p, "cert": str(R.random()), "last_day": last, "not_before": come, "in_place": come, "gone": gone, "how": "replaced" if gone else "", "authored": gone, "next_last": None, "says_expired": 0, "says_failing": 0,
                         "own_test": 1, "vendored_or_other": 0, "bundle": 1, "public": 0, "self_signed": 1, "copies": 1, "returns": 0, "origin": "first"})
    return rows


class Planted(unittest.TestCase):
    def test_nothing_happens_at_the_line(self):
        inside = 0
        for s in range(20):
            u = cohort(eligible(made(s)))
            v, lo, hi = boot(u, Jump(form="difference"), 400)
            inside += lo <= 0 <= hi
        self.assertGreaterEqual(inside, 17)

    def test_a_step_is_found_and_its_size(self):
        inside = 0
        for s in range(20):
            u = cohort(eligible(made(s, first_day=.3)))
            v, lo, hi = boot(u, Jump(form="difference"), 400)
            inside += lo <= 30 <= hi
            self.assertGreater(lo, 0)
        self.assertGreaterEqual(inside, 17)

    def test_the_false_date_shows_nothing_even_with_a_real_step(self):
        inside = 0
        for s in range(20):
            u = cohort(eligible(made(s, first_day=.3)), day=lambda r: r["last_day"] - 183 * DAY)
            v, lo, hi = boot(u, Jump(form="difference"), 400)
            inside += lo <= 0 <= hi
        self.assertGreaterEqual(inside, 17)

    def test_shares(self):
        u = cohort(eligible(made(1, projects=600, daily=0, first_day=.5)))
        v, lo, hi = boot(u, Share(lambda x: where(x) == "month"), 400)
        self.assertTrue(lo <= .5 <= hi)
        self.assertEqual(sum(where(x) == "before" for x in u), 0)
        self.assertEqual({where(x) for x in u}, {"month", "still"})

    def test_expired_on_arrival_is_left_out_and_counted(self):
        r = made(1)[:3]
        r[0]["in_place"] = r[0]["last_day"] + 5
        r[1]["in_place"] = r[1]["last_day"] - 5 * DAY
        c = {}
        self.assertEqual(len(eligible(r, count=c)), 1)
        self.assertEqual(c, {"had run out before it came in": 1, "less than 30 days left when it came in": 1})

    def test_thirty_files_at_once_are_one(self):
        r = made(1, projects=1, each=(1, 1), daily=0)
        many = [{**r[0], "cert": str(i), "gone": r[0]["last_day"] + 100, "how": "replaced"} for i in range(30)]
        u = cohort(eligible(many))
        self.assertEqual((len(u), u[0]["n"], where(u[0])), (1, 30, "month"))

    def test_the_future_is_not_read(self):
        r = made(4, first_day=.3)
        cut = jan(2018)
        a = window([at_end(x, cut) for x in r if x["in_place"] < cut], cut)
        self.assertTrue(a and all(u["fate"] == "still" for u in a))
        k = past(r, cut)
        self.assertTrue(k and max(u["day"] for u in k) + 180 * DAY <= cut)

    def test_the_forecast_holds_when_the_world_stays_the_same(self):
        ok = tried = 0
        for s in range(12):
            r = eligible(made(s, first_day=.35))
            for y in (2016, 2019, 2021):
                k, t = past(r, jan(y)), window(r, jan(y))
                f = forecast(k, t, 400)
                n = sum(u["fate"] == "late" for u in t)
                ok += f["late"]["lo80"] <= n <= f["late"]["hi80"]; tried += 1
        self.assertGreaterEqual(ok / tried, .68)


    def test_no_group_is_made_by_its_outcome(self):
        """every fate after the start of the window is dealt out anew: the cases stay the same ones, and so do the certificates of the forecast"""
        rows, R = made(9), random.Random(3)
        key = lambda rs: [(u["project"], u["day"], u["n"]) for u in cohort(rs)]
        target = lambda rs: [(u["project"], u["day"], u["certs"]) for u in window(rs, jan(2020))]
        def dealt(start):
            out = []
            for r in rows:
                a = start(r)
                if r["gone"] is None or r["gone"] > a:
                    g = R.choice([None, a + 1 + R.randrange(900 * DAY)])
                    r = {**r, "gone": g, "authored": g, "how": R.choice(KINDS) if g else "", "says_expired": R.randrange(2)}
                out.append(r)
            return out
        self.assertEqual(key(rows), key(dealt(lambda r: r["last_day"] - 90 * DAY)))
        self.assertEqual(target(rows), target(dealt(lambda r: jan(2020))))
        self.assertNotEqual(key(rows), key(dealt(lambda r: r["last_day"] - 200 * DAY)))     # the test can fail: fates before the window do decide


if __name__ == "__main__":
    unittest.main()
