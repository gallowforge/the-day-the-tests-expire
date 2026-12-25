"""The forecast: the list of coming last days, and the numbers, from data/certs.csv alone. Rule and test are those of PLAN.md.
python3 src/freeze.py     writes forecast/deadlines.csv, forecast/forecast.json and, if work/names.json is there, for-the-projects/coming.csv (private)"""
import csv, json, math, sys, time
from pathlib import Path
from measure import *
ROOT = Path(__file__).resolve().parent.parent
date = lambda t: time.strftime("%Y-%m-%d", time.gmtime(t))


def widen(tests, fate, share=.9):
    """the smallest factor (never under 1) on the distance from the middle with which this share of the past windows is inside"""
    need = []
    for w in tests:
        f, n = w["forecast"][fate], w["happened"][fate]
        need.append(0 if n == f["mid"] else (n - f["mid"]) / max(f["hi"] - f["mid"], .5) if n > f["mid"] else (f["mid"] - n) / max(f["mid"] - f["lo"], .5))
    return max(1.0, sorted(need)[math.ceil(share * len(need) - 1e-9) - 1]) if need else 1.0


def tested(rows, years=range(2014, 2025), n=4000):
    out = []
    for y in years:
        known, target = past(rows, jan(y)), window(rows, jan(y))
        if known and target:
            out.append({"start": y, "forecast": forecast(known, target, n), "happened": {f: sum(u["fate"] == f for u in target) for f in FATES}})
    return out


def main():
    rows = eligible(load(ROOT / "data/certs.csv"))
    tests = tested(rows)
    known, target = past(rows, END), window(rows, END)
    f = forecast(known, target)
    for fate in FATES:
        k, x = widen(tests, fate), f[fate]
        x["factor"] = k
        x["wide_lo"], x["wide_hi"] = max(0, math.floor(x["mid"] - k * (x["mid"] - x["lo"]))), min(f["n"], math.ceil(x["mid"] + k * (x["hi"] - x["mid"])))
    f["shares_known"] = {a: sum(u["fate"] == a for u in known) for a in FATES}
    f["certificates"] = sum(len(u["certs"]) for u in target)
    (ROOT / "forecast").mkdir(exist_ok=True)
    json.dump({"made_from_data_up_to": "2026-12-25T00:00:00Z", "score_from": "2029-07-01", "target": f, "tests": tests}, open(ROOT / "forecast/forecast.json", "w"), indent=1)
    with open(ROOT / "forecast/deadlines.csv", "w", newline="") as h:
        w = csv.writer(h, lineterminator="\n"); w.writerow(["deadline", "last_day", "certificate_sha256"])
        for i, u in enumerate(sorted(target, key=lambda u: (u["day"], u["certs"]))):
            w.writerows([i + 1, date(u["day"]), c] for c in u["certs"])
    names = ROOT / "work/names.json"
    if names.exists():
        who = json.load(open(names)); paths = json.load(open(ROOT / "work/paths.json")) if (ROOT / "work/paths.json").exists() else {}
        (ROOT / "for-the-projects").mkdir(exist_ok=True)
        with open(ROOT / "for-the-projects/coming.csv", "w", newline="") as h:
            w = csv.writer(h, lineterminator="\n"); w.writerow(["last_day", "project", "certificates", "files"])
            for u in sorted(target, key=lambda u: u["day"]):
                w.writerow([date(u["day"]), who[str(u["project"])], len(u["certs"]), "; ".join(sorted({p for c in u["certs"] for p in paths.get(c, [])}))])
    print(json.dumps(f, indent=1))
    for t in tests:
        print(t["start"], "n", t["forecast"]["n"], "known", t["forecast"]["known"], {k: (t["happened"][k], (t["forecast"][k]["lo"], t["forecast"][k]["mid"], t["forecast"][k]["hi"])) for k in FATES})


if __name__ == "__main__":
    main()
