"""Scores the forecast. From 1 July 2029 every deadline is decided; before that, the open ones are counted as open.
    python3 src/score.py            reads the main branch of every studied project anew (git and Python only, nothing of it is run), then prints forecast and outcome
    python3 src/score.py --kept     uses histories already read into work/score
A project that cannot be read any more is named, and its deadlines are counted apart."""
import csv, json, sys, time
from collections import defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
DAY, GRACE = 86400, 180


def fates(deadlines, lives, now, grace=GRACE):
    """deadlines: {number: (day, [certificates])}; lives: {certificate: (last moment, gone or None)}"""
    out = {}
    for k, (day, certs) in deadlines.items():
        have = [lives[c] for c in certs if c in lives]
        if not have:
            out[k] = "not found"
            continue
        t = sorted((g - n) / DAY if g is not None else float("inf") for n, g in have)[(len(have) - 1) // 2]
        last = max(n for n, _ in have)
        out[k] = "before" if t < 0 else "late" if t < grace else "still" if now >= last + grace * DAY else "open"
    return out


def read_list(path):
    d = {}
    for r in csv.DictReader(open(path)):
        d.setdefault(int(r["deadline"]), (r["last_day"], []))[1].append(r["certificate_sha256"])
    return d


def main():
    sys.path.insert(0, str(ROOT / "src"))
    import history
    kept, folder, now = "--kept" in sys.argv, ROOT / "work/score", time.time()
    repos = [r["repo"] for r in csv.DictReader(open(ROOT / "data/studied.csv"))]
    folder.mkdir(parents=True, exist_ok=True)
    first, lost = {}, []
    for i, r in enumerate(repos):
        f = folder / (r.replace("/", "~") + ".json")
        if not kept:
            print(f"\r{i + 1} of {len(repos)}", end="", file=sys.stderr, flush=True)
            (ROOT / "work/clones").mkdir(parents=True, exist_ok=True)
            history.one(r, folder)
        if not f.exists():
            lost.append(r)
            continue
        for c in json.load(open(f))["certs"]:
            e = c["in"][0]
            if c["fp"] not in first or e["from"] < first[c["fp"]][0]:
                first[c["fp"]] = (e["from"], c["na"], e["to"])
    got = fates(read_list(ROOT / "forecast/deadlines.csv"), {k: v[1:] for k, v in first.items()}, now)
    said = json.load(open(ROOT / "forecast/forecast.json"))["target"]
    print(f"\n{len(got)} deadlines; projects that could not be read: {', '.join(lost) or 'none'}")
    for k, words in (("before", "gone before the last day"), ("late", "gone in the 180 days after it"), ("still", "still there 180 days after it")):
        n = sum(v == k for v in got.values())
        print(f"{words:32} forecast {said[k]['mid']} ({said[k]['wide_lo']} to {said[k]['wide_hi']})   happened {n}")
    print(f"not decided yet {sum(v == 'open' for v in got.values())}, not found {sum(v == 'not found' for v in got.values())}")


if __name__ == "__main__":
    main()
