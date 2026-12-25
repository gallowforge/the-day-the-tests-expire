"""The measures of PLAN.md, on rows of data/certs.csv. Standard library only.

A DEADLINE is a project and a calendar day (UTC) on which at least one of its test certificates has its last moment.
Time is counted in days from that moment, day 0 being the first 24 hours after it."""
import calendar, collections, csv, random, time

DAY = 86400
END = calendar.timegm((2026, 12, 25, 0, 0, 0))          # nothing later is read
KINDS = ("replaced", "removed", "swapped", "moved")
INT = "project last_day not_before in_place gone authored next_last says_expired says_failing own_test vendored_or_other bundle public self_signed copies returns".split()


def load(path):
    out = []
    for r in csv.DictReader(open(path)):
        for k in INT:
            r[k] = int(r[k]) if r[k] != "" else None
        out.append(r)
    return out


def at_end(r, end):
    """the world as it was known at `end`"""
    if r["gone"] is not None and r["gone"] >= end:
        r = {**r, "gone": None, "how": "", "authored": None, "next_last": None}
    return r


def eligible(rows, end=END, life=30, dedupe=True, count=None):
    """test certificates of the project's own, each counted once, with at least `life` days left when they came in"""
    out = []
    for r in rows:
        if r["in_place"] >= end:
            why = "came after the last day of the data"
        elif not r["own_test"]:
            why = "in a folder of somebody else's code" if r["vendored_or_other"] else "not under a test path"
        elif r["bundle"] > 10:
            why = "in a file with more than ten certificates"
        elif r["public"]:
            why = "issued by a public authority"
        elif dedupe and r["origin"] == "pilot":
            why = "also in a project of the trial"
        elif dedupe and r["origin"] == "copy":
            why = "a copy; an earlier project has it"
        elif r["last_day"] < r["in_place"]:
            why = "had run out before it came in"
        elif r["last_day"] < r["in_place"] + life * DAY:
            why = f"less than {life} days left when it came in"
        else:
            out.append(at_end(r, end))
            continue
        if count is not None:
            count[why] = count.get(why, 0) + 1
    return out


def true_day(r):
    return r["last_day"]


def cohort(rows, day=true_day, before=90, end=END, follow=30, when="gone", first=False, key=None):
    """All deadlines with certificates in place `before` days ahead of the day and `follow` days of data after it.
    A deadline is over when at least half of its certificates are gone (or the first one, if first=True)."""
    units = collections.defaultdict(list)
    for r in rows:
        d = day(r)
        if d is None or d + follow * DAY > end:
            continue
        start = d - before * DAY
        if r["in_place"] > start or (r["gone"] is not None and r["gone"] <= start):
            continue
        units[(r["project"], (key or (lambda r: d // DAY))(r))].append((r, d))
    out = []
    for (p, k), v in sorted(units.items()):
        t = sorted((float("inf") if r["gone"] is None else r["authored"] if when == "authored" and r["how"] == "replaced" and r["authored"] else r["gone"], i) for i, (r, d) in enumerate(v))
        at, i = t[0 if first else (len(t) - 1) // 2]
        d = min(d for _, d in v)
        gone = [r for r, _ in v if r["gone"] is not None]
        how = collections.Counter(r["how"] for r in gone).most_common()
        how = next((k for k in KINDS if how and dict(how).get(k) == how[0][1]), "") if at < float("inf") else ""
        g = [r for r in gone if r["how"] == how]
        out.append({"project": p, "day": d, "n": len(v), "t": (at - d) / DAY if at < float("inf") else None, "how": how, "says": any(r["says_expired"] for r in g), "fails": any(r["says_failing"] for r in g),
                    "next": max((r["next_last"] for r in g if r["next_last"]), default=None), "at": at if at < float("inf") else None, "since": min(r["in_place"] for r, _ in v)})
    return out


def where(u):
    """what became of a deadline"""
    if u["t"] is None or u["how"] == "moved":
        return "still"
    side = "before" if u["t"] < 0 else "month" if u["t"] < 30 else "later"
    return side + ("" if u["how"] == "replaced" else "_out")


def boot(units, stat, n=4000, seed=1):
    """percentile interval; whole projects are drawn"""
    by = collections.defaultdict(list)
    for u in units:
        by[u["project"]].append(u)
    ps, rnd, got = sorted(by), random.Random(seed), []
    parts = {p: stat.part(by[p]) for p in ps}
    zero = [0.0] * len(next(iter(parts.values()))) if parts else []
    for _ in range(n):
        s = zero[:]
        for p in rnd.choices(ps, k=len(ps)):
            for i, x in enumerate(parts[p]):
                s[i] += x
        got.append(stat.whole(s))
    got = sorted(x for x in got if x is not None)
    full = stat.whole([sum(c) for c in zip(*parts.values())])
    if not got:
        return full, None, None
    return full, got[int(.025 * (len(got) - 1))], got[int(-(-.975 * (len(got) - 1) // 1))]


class Share:
    """share of deadlines for which yes(u) holds, among those for which among(u) holds"""
    def __init__(self, yes, among=lambda u: True, each_project=False):
        self.yes, self.among, self.each = yes, among, each_project

    def part(self, us):
        a = [u for u in us if self.among(u)]
        k = sum(bool(self.yes(u)) for u in a)
        return [k / len(a) if a else 0, 1 if a else 0] if self.each else [k, len(a)]

    def whole(self, s):
        return s[0] / s[1] if s[1] else None


class Jump:
    """replacements in the w days from the last moment on, and in the w days before it, each per 100 deadlines still open at the start of its window"""
    def __init__(self, w=30, form="ratio", kinds=("replaced",), each_project=False):
        self.w, self.form, self.kinds, self.each = w, form, kinds, each_project

    def part(self, us):
        w = self.w
        t = [(u["t"] if u["t"] is not None else float("inf"), u["how"]) for u in us]
        s = [sum(-w <= x < 0 and h in self.kinds for x, h in t), sum(x >= -w for x, _ in t), sum(0 <= x < w and h in self.kinds for x, h in t), sum(x >= 0 for x, _ in t)]
        return [x / len(us) for x in s] if self.each else s

    def whole(self, s):
        if not s[1] or not s[3]:
            return None
        a, b = s[0] / s[1], s[2] / s[3]
        if self.form == "difference":
            return 100 * (b - a)
        return b / a if a else (float("inf") if b else None)


def leave_one_out(units, stat):
    ps = sorted({u["project"] for u in units})
    v = []
    for p in ps:
        x = stat.whole([sum(c) for c in zip(*(stat.part([u for u in units if u["project"] == q]) for q in ps if q != p))])
        if x is not None:
            v.append(x)
    return min(v), max(v)


# ---------------------------------------------------------------- the forecast
def jan(y):
    return calendar.timegm((y, 1, 1, 0, 0, 0))


def window(rows, start, years=2, grace=180, end=END, upto=None):
    """deadlines in place at `start` whose last day lies in the `years` years after 1 January of start's coming year; with what became of them if that is known"""
    y = time.gmtime(start).tm_year + (0 if time.gmtime(start).tm_yday == 1 else 1)
    a, b, units = jan(y), jan(y + years), collections.defaultdict(list)
    for r in rows:
        if a <= r["last_day"] < b and r["in_place"] < start and (r["gone"] is None or r["gone"] >= start):
            units[r["project"], r["last_day"] // DAY].append(r)
    out = []
    for (p, d), v in sorted(units.items()):
        t = sorted((r["gone"] - r["last_day"]) / DAY if r["gone"] is not None else float("inf") for r in v)[(len(v) - 1) // 2]
        out.append({"project": p, "day": d * DAY, "certs": sorted(r["cert"] for r in v), "fate": "before" if t < 0 else "late" if t < grace else "still"})
    return out


FATES = ("before", "late", "still")


def past(rows, start, years=2, grace=180, first=2008):
    """what was known at `start`: every earlier window of the same length that was closed by then"""
    out, y = [], time.gmtime(start).tm_year + (0 if time.gmtime(start).tm_yday == 1 else 1)
    for s in range(first, y - years + 1):
        if jan(s + years) + grace * DAY <= start:
            out += [{**u, "window": s} for u in window([at_end(r, start) for r in rows if r["in_place"] < start], jan(s), years, grace)]
    return out


def forecast(known, target, n=4000, seed=2):
    """How many of the target deadlines end in each fate. Every project of the target gets the leaning of one past project, drawn by lot, pulled towards
    the mean of all as if by one more deadline; the past projects themselves are drawn anew each time. Median, 80% and 95% interval."""
    by = collections.defaultdict(lambda: [0, 0, 0])
    for u in known:
        by[u["project"]][FATES.index(u["fate"])] += 1
    if not by:
        return None
    ps, size, rnd = sorted(by), collections.Counter(u["project"] for u in target), random.Random(seed)
    got = []
    for _ in range(n):
        draw = [by[p] for p in rnd.choices(ps, k=len(ps))]
        tot = [sum(c) for c in zip(*draw)]
        mean = [x / sum(tot) for x in tot]
        k = [0, 0, 0]
        for p, m in sorted(size.items()):
            q = rnd.choices(draw, weights=[sum(x) ** .5 for x in draw])[0]
            w = [(a + b) / (sum(q) + 1) for a, b in zip(q, mean)]
            for f in rnd.choices(range(3), weights=w, k=m):
                k[f] += 1
        got.append(k)
    out = {"n": len(target), "projects": len(size), "known": len(known), "known_projects": len(ps)}
    for i, f in enumerate(FATES):
        v = sorted(x[i] for x in got)
        q = lambda a: v[round(a * (len(v) - 1))]
        out[f] = {"mid": q(.5), "lo80": q(.1), "hi80": q(.9), "lo": q(.025), "hi": q(.975)}
    return out
