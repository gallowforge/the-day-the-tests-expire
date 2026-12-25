"""The four predictions of PLAN.md, each judged in its frozen wording. Returns numbers and a verdict; the paper prints what stands here."""
from measure import *

MOVED = lambda r: r["last_day"] - 183 * DAY
PRETENDED = lambda r: r["in_place"] + 365 * DAY if r["last_day"] >= r["in_place"] + 730 * DAY else None


class Gap:
    """share saying 'expir' among replacements after, minus the share before"""
    def part(self, us):
        a, b = [u for u in us if where(u) == "month"], [u for u in us if where(u) == "before"]
        return [sum(u["says"] for u in a), len(a), sum(u["says"] for u in b), len(b)]

    def whole(self, s):
        return 100 * (s[0] / s[1] - s[2] / s[3]) if s[1] and s[3] else None


def judge(rows, n=4000):
    u, d, r = cohort(rows), Jump(form="difference"), Jump()
    diff, ratio = boot(u, d, n), boot(u, r, n)
    out = {"P1": {"difference": diff, "ratio": ratio, "answer": "refuted" if not (diff[1] > 0) else "held" if ratio[0] > 2 else "missed its mark"}}
    false = {k: (boot(cohort(rows, day=f), d, n), len(cohort(rows, day=f)), len({x["project"] for x in cohort(rows, day=f)})) for k, f in (("moved", MOVED), ("pretended", PRETENDED))}
    out["P2"] = {**{k: v[0] for k, v in false.items()}, "n": {k: v[1] for k, v in false.items()}, "projects": {k: v[2] for k, v in false.items()}, "answer": "refuted" if any(v[0][1] > 0 for v in false.values()) else "held"}
    still = boot(u, Share(lambda x: where(x) == "still"), n)
    out["P3"] = {"share": still, "answer": "refuted" if still[2] < 1 / 3 else "missed its mark" if still[0] < 1 / 3 else "held"}
    g = boot(u, Gap(), n)
    out["P4"] = {"gap": g, "answer": "not tested" if g[0] is None else "refuted" if g[0] <= 0 else "held" if g[1] > 0 else "not shown"}
    return out
