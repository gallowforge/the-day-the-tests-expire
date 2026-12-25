"""Counts of the frame, and what the 200 repositories without a file today once held. python3 src/audit.py"""
import csv, glob, json
from pathlib import Path
import table
from measure import *
ROOT = Path(__file__).resolve().parent.parent
known = {l.strip().lower() for l in open(ROOT / "data/pilot.csv")}
scan = [json.loads(l) for l in open(ROOT / "work/scan.jsonl")]
mine = [x for x in scan if x["repo"].lower() not in known]
hold = [x for x in mine if any(t and not v for _, _, t, v in x.get("certs", []))]
large = [x for x in hold if x["files"] > table.LARGE]
json.dump({"frame": len(scan), "unread": sum("error" in x for x in mine), "pilot_inside": len(scan) - len(mine), "holding": len(hold), "too_large": len(large)}, open(ROOT / "data/frame.json", "w"), indent=1)
have = {l.split(",")[1] for l in open(ROOT / "data/certs.csv")}
rows, past, drawn = [], 0, sum(1 for _ in open(ROOT / "work/audit.jsonl"))
files = sorted(glob.glob(str(ROOT / "work/hist-audit/*.json")))
for i, f in enumerate(files):
    x = json.load(open(f))
    new = [dict(zip(table.COLS, r)) for r in table.rows(x, i + 1, {c["fp"]: i + 1 for c in x["certs"]}, have)]
    new = eligible([{k: (None if v == "" and k in INT else v) for k, v in r.items()} for r in new])
    past += bool(new); rows += new
u = cohort(rows)
json.dump({"drawn": drawn, "read": len(files), "without": len(mine) - len(hold), "with_past": past, "certificates": len(rows), "deadlines": len(u), "late": sum(where(x).startswith(("month", "later")) for x in u), "fates": {k: sum(where(x) == k for x in u) for k in sorted({where(x) for x in u})}}, open(ROOT / "data/audit.json", "w"), indent=1)
print(open(ROOT / "data/frame.json").read(), open(ROOT / "data/audit.json").read())
