"""Who is missing: 200 repositories drawn by lot (fixed seed) from those of the frame that hold no such file today. Their whole past is read by history.py."""
import csv, json, random
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
known = {l.strip().lower() for l in open(ROOT / "data/pilot.csv")}
none = sorted(x["repo"] for x in map(json.loads, open(ROOT / "work/scan.jsonl")) if "error" not in x and x["repo"].lower() not in known and not any(t and not v for _, _, t, v in x["certs"]))
random.Random(20261225).shuffle(none)
with open(ROOT / "work/audit.jsonl", "w") as f:
    for r in none[:200]:
        f.write(json.dumps({"repo": r, "files": 0, "certs": [["", "", True, False]]}) + "\n")
print(len(none), "without; 200 drawn")
