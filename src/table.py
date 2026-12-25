"""Step 3: one flat table from the histories, with numbers in place of project names.
python3 src/table.py HIST-FOLDER [--all]   writes data/certs.csv and work/names.json (private)"""
import csv, glob, hashlib, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
COLS = "project cert last_day not_before in_place gone how authored next_last says_expired says_failing own_test vendored_or_other bundle public self_signed copies returns origin".split()


def rows(x, pid, seen_first, pilot):
    for c in x["certs"]:
        e = c["in"][0]
        yield [pid, c["fp"], c["na"], c["nb"], e["from"], e["to"] or "", e["how"] or "", e.get("authored") or "", e.get("next_na") or "", int((e.get("says") or [0, 0])[0]), int((e.get("says") or [0, 0])[1]), int(c["own"]), int(c["test"] and not c["own"]),
               c["bundle"], int(c["sct"] or c["net"]), int(c["self"]), c["n_paths"], len(c["in"]) - 1, "pilot" if c["fp"] in pilot else "first" if seen_first[c["fp"]] == pid else "copy"]


LARGE = 100000                                                  # files


def main(out=ROOT / "data"):
    hist = [json.load(open(f)) for f in sorted(glob.glob(sys.argv[1] + "/*.json"))]
    known = {l.strip().lower() for l in open(ROOT / "data/pilot.csv")}
    hist = [x for x in hist if x["repo"].lower() not in known]
    if "--all" not in sys.argv:                                 # the five largest would have taken hours to load; the file lists were read before any history
        large = {x["repo"] for x in map(json.loads, open(ROOT / "work/scan.jsonl")) if x.get("files", 0) > LARGE}
        hist = [x for x in hist if x["repo"] not in large]
    pilot = {c["fp"] for f in glob.glob(str(ROOT / "work/hist-pilot") + "/*.json") for c in json.load(open(f))["certs"]}
    hist.sort(key=lambda x: hashlib.sha256(x["repo"].encode()).hexdigest())
    first = {}
    for i, x in enumerate(hist):
        for c in x["certs"]:
            k = (c["in"][0]["from"], i + 1)
            if c["fp"] not in first or k < first[c["fp"]]:
                first[c["fp"]] = k
    first = {k: v[1] for k, v in first.items()}
    with open(out / "certs.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(COLS)
        for i, x in enumerate(hist):
            w.writerows(rows(x, i + 1, first, pilot))
    with open(out / "projects.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow("project first_commit last_commit files_read files_not_read blocks_not_read months".split())
        for i, x in enumerate(hist):
            w.writerow([i + 1, x["first"], x["last"], x["files_read"], x["not_read"], x["blocks_bad"], " ".join(f"{m}:{n}" for m, n in x["months"].items())])
    json.dump({i + 1: x["repo"] for i, x in enumerate(hist)}, open(ROOT / "work/names.json", "w"), indent=0)
    json.dump({c["fp"]: c["paths"] for x in hist for c in x["certs"]}, open(ROOT / "work/paths.json", "w"))
    with open(ROOT / "data/studied.csv", "w") as f:             # the names alone, in the order of the alphabet; the numbers of data/certs.csv follow another order
        f.write("repo\n" + "".join(r + "\n" for r in sorted((x["repo"] for x in hist), key=str.lower)))
    print(len(hist), "projects")


if __name__ == "__main__":
    main()
