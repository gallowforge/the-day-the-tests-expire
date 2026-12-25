"""The frame: the 200 most starred public, not archived, not forked repositories of each of 20 languages, as GitHub's search gives them.
Writes data/frame.csv. python3 src/frame.py   (40 calls of the search API)"""
import csv, json, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
LANG = ["C", "C++", "C#", "Clojure", "Dart", "Elixir", "Erlang", "Go", "Haskell", "Java", "JavaScript", "Kotlin", "Perl", "PHP", "Python", "Ruby", "Rust", "Scala", "Swift", "TypeScript"]
PER = 200
rows, seen = [], set()
for l in LANG:
    for page in (1, 2):
        for t in range(4):
            r = subprocess.run(["gh", "api", "-X", "GET", "search/repositories", "-f", f"q=language:{l} archived:false", "-f", "sort=stars", "-f", "per_page=100", "-f", f"page={page}"], capture_output=True, text=True)
            if r.returncode == 0:
                break
            time.sleep(30)
        else:
            sys.exit(r.stderr)
        for x in json.loads(r.stdout)["items"]:
            if x["full_name"].lower() not in seen:
                seen.add(x["full_name"].lower())
                rows.append([x["full_name"], l, x["stargazers_count"], x["size"], x["default_branch"], x["pushed_at"]])
        time.sleep(2.2)
(ROOT / "data").mkdir(exist_ok=True)
with open(ROOT / "data/frame.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow("repo language stars size_kb branch pushed".split()); w.writerows(rows)
print(len(rows))
