"""Every number, table row and mark of the paper, from data/certs-corrected.csv and the sealed forecast.
data/certs.csv is the sealed table; it is read only to say what the correction changed."""
import collections, csv, json, statistics, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "data"))
from kit.results import Results
from measure import *
from judge import MOVED, PRETENDED, judge

R = Results(HERE / "derived")
date = lambda t: time.strftime("%-d %b %Y", time.gmtime(t))
DIFF, RATIO = Jump(form="difference"), Jump()
rows, sealed, projects = load(HERE / "data/certs-corrected.csv"), load(HERE / "data/certs.csv"), list(csv.DictReader(open(HERE / "data/projects.csv")))
frame, fell = json.load(open(HERE / "data/frame.json")), {}
el = eligible(rows, count=fell)
u = cohort(el)
N, P = len(u), len({x["project"] for x in u})


def share(name, yes, among=lambda x: True, says="", units=None, dp=0):
    k = units or u
    v, lo, hi = boot(k, Share(yes, among))
    a = [x for x in k if among(x)]
    R.put(name, v, lo, hi, sum(bool(yes(x)) for x in a), len(a), "pct", dp, says or name)
    return v, lo, hi


# ---------------------------------------------------------------- what fell out
for k, v, s in (("frame", frame["frame"], "repositories in the frame"), ("frame.unread", frame["unread"], "repositories whose file list could not be read"), ("pilot.inside", frame["pilot_inside"], "projects of the trial inside the frame"),
                ("toolarge", frame["too_large"], "projects with more than 100,000 files, not read"), ("holding", frame["holding"], "projects with a certificate file under a test path today"), ("studied", len(projects), "projects whose history was read"),
                ("certs.all", len(rows), "certificates in all files, by project"), ("certs", len(el), "certificates counted"), ("certs.projects", len({r["project"] for r in el}), "projects with a counted certificate")):
    R.put(k, v, says=s)
for k, w in (("path", "not under a test path"), ("vendor", "in a folder of somebody else's code"), ("bundle", "in a file with more than ten certificates"), ("public", "issued by a public authority"), ("pilot", "also in a project of the trial"),
             ("copy", "a copy; an earlier project has it"), ("dead", "had run out before it came in"), ("short", "less than 30 days left when it came in")):
    R.put(f"out.{k}", fell.get(w, 0), says=w)
R.put("ranout", sum(r["last_day"] < END for r in el), says="counted certificates whose last day has passed")
R.put("n", N, says="deadlines in the main group"); R.put("n.projects", P, says="projects in the main group"); R.put("n.certs", sum(x["n"] for x in u), says="certificates in the main group")
R.put("most", max(collections.Counter(x["project"] for x in u).values()), says="deadlines of the project with the most")

# ---------------------------------------------------------------- what became of them
W = lambda *k: (lambda x: where(x) in k)
share("before", W("before"), says="replaced in the 90 days before the last day")
share("month", W("month"), says="replaced in the 30 days after")
share("later", W("later"), says="replaced later")
share("still", W("still"), says="still there")
share("out", W("before_out", "month_out", "later_out"), says="taken out or swapped, not replaced by a later one")
share("anybefore", W("before", "before_out"), says="gone before the last day, by any way")
share("anymonth", W("month", "month_out"), says="gone in the 30 days after, by any way")
share("anylater", W("later", "later_out"), says="gone later, by any way")
share("after.of.replaced", W("month", "later"), W("before", "month", "later"), "of those replaced, replaced only after")
month = [x for x in u if where(x) == "month"]
share("week", lambda x: x["t"] < 7, W("month"), "of the replacements in the first 30 days, those in the first 7")
share("day", lambda x: x["t"] < 1, W("month"), "of the replacements in the first 30 days, those in the first 24 hours")
R.put("month.median", statistics.median(x["t"] for x in month), dp=1, says="days from the last moment to the replacement, middle case of the first 30 days")
for name, st, s in (("diff", DIFF, "more replacements per 100 open deadlines in the 30 days after than in the 30 before"), ("ratio", RATIO, "times as many")):
    v, lo, hi = boot(u, st)
    R.put(f"jump.{name}", v, lo, hi if hi < 1e9 else 999, n=N, dp=0 if name == "diff" else 1, says=s)
    a, b = leave_one_out(u, st)
    R.put(f"loo.{name}", v, a, b if b < 1e9 else 999, dp=0 if name == "diff" else 1, says="the same with one project left out, smallest and largest")
sides = Jump().part(u) if False else [sum(-30 <= (x["t"] if x["t"] is not None else 1e9) < 0 and x["how"] == "replaced" for x in u), sum((x["t"] if x["t"] is not None else 1e9) >= -30 for x in u), len(month), sum((x["t"] if x["t"] is not None else 1e9) >= 0 for x in u)]
R.put("rate.before", sides[0] / sides[1], k=sides[0], n=sides[1], unit="pct", dp=0, says="replaced in the 30 days before, of those open")
R.put("rate.after", sides[2] / sides[3], k=sides[2], n=sides[3], unit="pct", dp=0, says="replaced in the 30 days after, of those open")

# ---------------------------------------------------------------- those that were gone long before the day, and so are no cases
day, cases_of = collections.defaultdict(list), {(x["project"], x["day"] // DAY) for x in u}
for r in el:
    if r["last_day"] + 30 * DAY <= END:
        day[r["project"], r["last_day"] // DAY].append(r)
early, came = [], 0
for (p, k), v in sorted(day.items()):
    had = sorted((r for r in v if r["in_place"] <= r["last_day"] - 90 * DAY), key=lambda r: r["gone"] or 1e12)
    if (p, k) in cases_of:
        continue
    if not had:
        came += 1
        continue
    assert all(r["gone"] <= r["last_day"] - 90 * DAY for r in had)
    how = collections.Counter(r["how"] for r in had); how = next(h for h in KINDS if how[h] == max(how.values()))
    m = had[(len(had) - 1) // 2]
    early.append({"project": p, "day": min(r["last_day"] for r in had), "n": len(had), "t": (m["gone"] - m["last_day"]) / DAY, "how": how, "says": any(r["says_expired"] for r in had), "since": min(r["in_place"] for r in had)})
assert len(early) + came + N == len(day)
R.put("early", len(early), k=len(early), n=len(day), says="last days that had no certificate left 90 days before, of all that passed")
R.put("early.year", sum(x["t"] < -365 for x in early), k=sum(x["t"] < -365 for x in early), n=len(early), says="of these, gone more than a year before")
R.put("came", came, says="last days whose certificates came less than 90 days before")
R.put("drawn", len(early) + N, says="last days drawn in the first figure"); R.put("drawn.projects", len({x["project"] for x in early + u}), says="their projects")

# ---------------------------------------------------------------- what the correction of "replaced" changed, and the copied release
def rates(x):
    t = [(y["t"] if y["t"] is not None else 1e9, y["how"]) for y in x]
    return sum(-30 <= a < 0 and h == "replaced" for a, h in t), sum(a >= -30 for a, _ in t), sum(0 <= a < 30 and h == "replaced" for a, h in t), sum(a >= 0 for a, _ in t)
old = cohort(eligible(sealed))
assert [(x["project"], x["day"], x["t"]) for x in old] == [(x["project"], x["day"], x["t"]) for x in u], "the correction must change no case and no date"
o = rates(old)
R.put("old.before", o[0] / o[1], k=o[0], n=o[1], unit="pct", says="replaced in the 30 days before, by the faulty rule"); R.put("old.after", o[2] / o[3], k=o[2], n=o[3], unit="pct", says="replaced in the 30 days after, by the faulty rule")
v, lo, hi = boot(old, DIFF); R.put("old.diff", v, lo, hi, n=N, dp=0, says="the step by the faulty rule")
for r in rows:
    r["release"] = int(r["release"])
own = cohort([r for r in el if not r["release"]])
copied = [x for x in u if (x["project"], x["day"]) not in {(y["project"], y["day"]) for y in own}]
assert len({x["project"] for x in copied}) == 1 and all(where(x) == "still" for x in copied), "the sentence about the copied release is no longer true"
R.put("copied", len(copied), says="cases that lie in a folder named by a library and its version; all are of one project and still there")
share("own.still", W("still"), units=own, says="still there, without the copied release")
v, lo, hi = boot(own, DIFF); R.put("own.diff", v, lo, hi, n=len(own), dp=0, says="the step without the copied release")

# ---------------------------------------------------------------- the words of the commits; what the new one bought
share("says.after", lambda x: x["says"], W("month"), "commits that say expir, first 30 days after")
share("says.before", lambda x: x["says"], W("before"), "commits that say expir, before")
share("fails.after", lambda x: x["fails"], W("month"), "commits that say expir and name a failure, first 30 days after")
new = [(x["next"] - x["at"]) / DAY / 365.25 for x in month if x["next"]]
R.put("bought", statistics.median(new), n=len(new), dp=1, says="years until the last day of the new certificate, middle case, first 30 days after")
R.put("bought.short", sum(x < 2 for x in new) / len(new), k=sum(x < 2 for x in new), n=len(new), unit="pct", says="new certificates with under two years")
late = collections.Counter(x["project"] for x in u if where(x) in ("month", "month_out", "later", "later_out"))
R.put("again", sum(v > 1 for v in late.values()), k=sum(v > 1 for v in late.values()), n=len(late), says="projects late at two last days or more, of those late at one")

# ---------------------------------------------------------------- judged by the program
j = judge(el)
R.put("p1.answer", {"held": 1, "missed its mark": .5}.get(j["P1"]["answer"], 0), says="P1"); R.put("p2.answer", int(j["P2"]["answer"] == "held"), says="P2"); R.put("p3.answer", {"held": 1, "missed its mark": .5}.get(j["P3"]["answer"], 0), says="P3"); R.put("p4.answer", {"held": 1, "not shown": .5}.get(j["P4"]["answer"], 0), says="P4")
for k in ("moved", "pretended"):
    v, lo, hi = j["P2"][k]
    R.put(f"false.{k}", v, lo, hi, n=j["P2"]["n"][k], dp=1, says=f"the jump at a false date: {k}")
v, lo, hi = j["P4"]["gap"]
R.put("says.gap", v, lo, hi, dp=0, says="share saying expir after minus before, points")

# ---------------------------------------------------------------- the main result under every other choice
active = {int(p["project"]): {m.split(":")[0] for m in p["months"].split()} for p in projects}
def alive(x):
    a = time.gmtime(x["day"]); m = a.tm_year * 12 + a.tm_mon - 1
    return any(f"{(m - i) // 12}-{(m - i) % 12 + 1:02d}" in active[x["project"]] for i in range(1, 13))
nodup = eligible(rows, dedupe=False)
half = eligible(rows, life=180)
OTHER = [("As planned", u, DIFF, 1), ("group", "At a false date: no jump expected"), ("Last day moved half a year back", cohort(el, day=MOVED), DIFF, 0), ("Long-lived ones, a year after they came in", cohort(el, day=PRETENDED), DIFF, 0),
         ("group", "Another way to count"), ("Date the author wrote, not date of commit", cohort(el, when="authored"), DIFF, 0), ("Any way out, not only replaced", u, Jump(form="difference", kinds=KINDS[:3]), 0), ("Each project counts once", u, Jump(form="difference", each_project=True), 0),
         ("First certificate gone, not half", cohort(el, first=True), DIFF, 0), ("Copies of other projects kept", cohort(nodup), DIFF, 0), ("Without the copied release of a library", own, DIFF, 0), ("180 days or more left on arrival", cohort(half), DIFF, 0), ("Only projects with other work that year", [x for x in u if alive(x)], DIFF, 0),
         ("group", "Another length of time"), ("7 days on each side", u, Jump(7, "difference"), 0), ("14 days on each side", u, Jump(14, "difference"), 0), ("60 days on each side", u, Jump(60, "difference"), 0), ("90 days on each side", u, Jump(90, "difference"), 0),
         ("In place 30 days ahead", cohort(el, before=30), DIFF, 0), ("In place 180 days ahead", cohort(el, before=180), DIFF, 0)]
table, low = [], []
for o in OTHER:
    if o[0] == "group":
        table.append({"group": o[1]}); continue
    v, lo, hi = boot(o[1], o[2], 4000)
    table.append({"label": o[0], "v": v, "lo": lo, "hi": hi, "n": len(o[1]), "s": 2 if o[3] else 1} | ({"main": True} if o[3] else {}))
    if "false" not in str(table[-2:-1]) and o[0] not in ("Last day moved half a year back", "Long-lived ones, a year after they came in"):
        low.append(lo)
R.put("other.lowest", min(low), says="lowest interval end of the jump under every other way to count")
R.put("other.n", len(low) - 1, says="other ways to count")
R.put("alive", sum(alive(x) for x in u), k=sum(alive(x) for x in u), n=N, says="deadlines in projects with other commits in the year before")
share("alive.still", W("still"), alive, "still there, projects with other commits in the year before")
R.figure("choices", {"rows": table, "value": {"dp": 0, "unit": ""}, "n_label": "cases", "x": {"min": -20, "max": 60, "ticks": [-20, 0, 20, 40, 60], "label": "replacements per 100: after minus before", "ref": {"v": 0, "label": "no jump"}}})

# ---------------------------------------------------------------- the step in what was left out
OUT = {"path": lambda r: not r["own_test"] and not r["vendored_or_other"], "bundle": lambda r: r["own_test"] and r["bundle"] > 10}
for name, yes in OUT.items():
    x = cohort([at_end(r, END) for r in rows if yes(r) and r["last_day"] >= r["in_place"] + 30 * DAY])
    v, lo, hi = boot(x, DIFF)
    R.put(f"left.{name}", v, lo, hi, n=len(x), dp=0, says=f"the step in cases that were left out: {name}")

# ---------------------------------------------------------------- who is missing
a = json.load(open(HERE / "data/audit.json"))
for k in ("drawn", "read", "with_past", "deadlines", "late", "without"):
    R.put(f"audit.{k}", a[k], says=f"random repositories without a file today: {k}")
chk = json.load(open(HERE / "data/reader-check.json"))
R.put("reader.same", chk["same_last_moment"], k=chk["same_last_moment"], n=chk["read_by_both"], says="last moments read the same by openssl")
rc = json.load(open(HERE / "data/recount.json"))
R.put("recount.same", rc["same"], k=rc["same"], n=rc["cases"], says="cases that a second count puts in the same group")
R.put("reader.ours", chk["only_ours"], says="certificates that only our reader could read"); R.put("reader.openssl", chk["only_openssl"], says="certificates that only openssl could read")

# ---------------------------------------------------------------- the forecast
f = json.load(open(HERE / "data/forecast.json"))
t, tests = f["target"], f["tests"]
R.put("coming", t["n"], says="deadlines in 2027 and 2028"); R.put("coming.projects", t["projects"], says="projects with one"); R.put("coming.certs", t["certificates"], says="certificates behind them")
for k in ("before", "late", "still"):
    R.put(f"fc.{k}", t[k]["mid"], t[k]["wide_lo"], t[k]["wide_hi"], says=f"forecast: {k}")
    R.put(f"fc.{k}.factor", t[k]["factor"], dp=1, says="factor of the widening")
    R.put(f"fc.{k}.in", sum(w["forecast"][k]["lo"] <= w["happened"][k] <= w["forecast"][k]["hi"] for w in tests), k=sum(w["forecast"][k]["lo"] <= w["happened"][k] <= w["forecast"][k]["hi"] for w in tests), n=len(tests), says="past windows inside the plain 95% interval")
R.put("fc.known", t["known"], says="past deadlines that feed the forecast")

assert forecast(past(el, END), window(el, END)) == {k: ({q: w for q, w in v.items() if q in ("mid", "lo80", "hi80", "lo", "hi")} if isinstance(v, dict) else v) for k, v in t.items() if k in ("n", "projects", "known", "known_projects", "before", "late", "still")}, "the corrected table would give another forecast"
R.put("fc.copied", sum(any(r["release"] and r["cert"] in x["certs"] for r in el) for x in window(el, END)), says="coming last days that lie in the copied release")

# ---------------------------------------------------------------- the signature figure
LO, HI = -183, 365
state = lambda x: "early" if x["t"] is not None and x["t"] < -90 else {"before": "before", "before_out": "before", "month": "month", "month_out": "month", "later": "later", "later_out": "later", "still": "still"}[where(x)]
year = lambda s: time.strftime("%Y", time.gmtime(s))
def span(d):
    d = abs(d)
    return f"{d * 24:.0f} hours" if d < 1.95 else f"{d:.0f} days" if d < 60 else f"{d / 30.4375:.0f} months" if d < 730 else f"{d / 365.25:.1f} years"
cases = []
for x in sorted(early + u, key=lambda x: (x["day"], x["project"])):
    s, many = state(x), f'{x["n"]} certificates' if x["n"] > 1 else "1 certificate"
    end = x["t"] if x["t"] is not None and x["how"] != "moved" else (END - x["day"]) / DAY
    got = "still there on 25 December 2026" if s == "still" else {"replaced": "replaced", "removed": "taken out", "swapped": "swapped for one that ends no later"}[x["how"]] + f' {span(x["t"])} ' + ("before" if x["t"] < 0 else "after") + " the last moment"
    line2 = "the commit says “expir…”" if x["says"] and s != "still" else "the commit does not say “expir…”" if s != "still" else f'{span(end)} after the last moment'
    cases.append({"state": s, "start": round((x["since"] - x["day"]) / DAY, 3), "end": round(end, 3), "facet": f"ran out in {year(x['day'])}", "head": f"One project, {many}", "said": [date(x["day"])], "got": [got], "got_end": line2})
MO = 30.4375
days, PITCH = t["days"], min(2.4, 288 / (N + len(early)))
fc = lambda k: f'{t[k]["mid"]} ({t[k]["wide_lo"]} to {t[k]["wide_hi"]})'
R.figure("lastday", {
    "lead": f"The past: {N + len(early)} last days in {len({x['project'] for x in early + u})} projects", "scope": "A thread is one last day of a project’s test certificates. It ends where they were gone.",
    "states": {"early": {"label": "gone more than 90 days before it", "style": "trace", "social": "gone long before"}, "before": {"label": "gone in the 90 days before it", "style": "trace", "social": "in the 90 days before"}, "month": {"label": "gone within 30 days after it", "style": "alert", "social": "in the 30 days after"}, "later": {"label": "gone later than that", "style": "alert"}, "still": {"label": "still there today", "style": "alert", "social": "still there"}},
    "order": ["early", "before", "month", "later", "still"], "count": "month", "cases": cases, "from": LO, "to": HI, "cut_label": "the last day", "before_label": "not run out", "after_label": "run out, still in the tests", "after_short": "run out, still there", "pitch": [PITCH, max(PITCH, 1.5)], "inside": ["early", "before", "month"], "big": {"early": 20, "before": 20, "month": 30},
    "ticks": [[-183, "−6+"], [-91, "−3"], [0, "0"], [91, "3"], [183, "6"], [365, "12+ months"]],
    "facet": "Year", "tally": "last days", "said_label": "Last day of the certificate", "got_label": "What became of it", "strong": "got", "stamp": "", "unit": "Orange says that the certificate had run out. It does not say that a test failed: we ran none, and an old certificate may do no harm.",
    "social": [f"{N + len(early)} last days of test certificates, one thread each"],
    "ahead": {"lead": f'Ahead: {t["n"]} last days', "scope": "Each upright mark is a last day still to come. What happens after it is not known yet.", "days": days, "span": 737, "years": [[7, "2027"], [372, "2028"]], "today": "",
              "number": str(t["late"]["mid"]), "interval": f'of {t["n"]}  ({t["late"]["wide_lo"]} to {t["late"]["wide_hi"]})', "words": "will be gone only after the day, within 180 days of it: our forecast",
              "also": f'Gone before it: {fc("before")}. Still there 180 days later: {fc("still")}. Sealed on 25 December 2026, to be scored from 1 July 2029.'}})
json.dump({"judged": j}, open(HERE / "derived/judged.json", "w"), indent=1, default=str)
R.save()
