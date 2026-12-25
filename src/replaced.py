"""The corrected rule for "replaced", and the corrected table. Made after a review on 25 December 2026; the table data/certs.csv is sealed and stays as it is.

The fault: history.judge() looks only at certificates that are new to the whole repository. When a commit copies a later certificate, which the repository
already held somewhere else, over an old one, it wrote "removed". PLAN.md says "put in, in the same file or for the same subject", and so does this rule.
Everything else in the table is unchanged, but for one new column: `release` is 1 if every file of the certificate lies in a folder named by a
library and its version number (as in name-1.2.3/), that is, in a copy of somebody else's release.

python3 src/replaced.py HIST-FOLDER   reads work/clones and data/certs.csv, writes data/certs-corrected.csv and data/correction.json"""
import collections, concurrent.futures as cf, csv, hashlib, json, re, sys
from pathlib import Path
from history import SPECS, ZERO, blobs, changes, run
ROOT = Path(__file__).resolve().parent.parent
RELEASE = re.compile(r"(^|/)[A-Za-z][\w+]*?[-_]v?\d+(\.\d+)+[^/]*/")
FMT = "--format=%x01C %H %ct %at%x02"


def put_in(ch, content):
    """({path: certificates that this commit put in that file}, {path: certificates that it took out of that file})"""
    new, out = {}, {}
    for path, old, oid in ch:
        a, b = ({c["fp"] for c in content.get(o, ([], 0))[0]} for o in (old, oid))
        new[path], out[path] = b - a, a - b
    return new, out


def outcome(fp, ch, content, before):
    """what the commit with the changes `ch` did to the certificate fp, and the later certificates it put in its place. `before`: the word of the old rule"""
    certs = {c["fp"]: c for v in content.values() for c in v[0]}
    new, out = put_in(ch, content)
    here = {x for p in new if fp in out[p] for x in new[p]} - {fp}
    alike = {x for p in new for x in new[p] if x != fp and certs[x]["subject"] == certs[fp]["subject"]}
    later = sorted(x for x in here | alike if certs[x]["na"] > certs[fp]["na"])
    assert later or before != "replaced", "the corrected rule must hold every case of the old one"
    return ("replaced", later) if later else ("swapped", []) if here else (before, [])


def one(repo, hist):
    """{certificate: (word, last day of the new one, when the author wrote the change)} for every certificate that is gone"""
    ends = {c["fp"]: c["in"][0] for c in hist["certs"] if c["in"][0]["to"]}
    if not ends:
        return {}
    g = ["git", "-C", str(ROOT / "work/clones" / (repo.replace("/", "~") + ".git"))]
    hs = sorted({e["gone"] for e in ends.values()})
    did = {}
    for i in range(0, len(hs), 500):
        for h, ct, at, ch in changes(run([*g, "log", "--no-walk=unsorted", "--diff-merges=first-parent", "--raw", "-z", "--no-abbrev", "--no-renames", FMT, *hs[i:i + 500], "--", *SPECS])):
            did[h] = (ct, at, ch)
    content = {k: v or ([], 0) for k, v in blobs(g, sorted({o for _, _, ch in did.values() for _, a, b in ch for o in (a, b) if o != ZERO})).items()}
    na, res = {c["fp"]: c["na"] for v in content.values() for c in v[0]}, {}
    for fp, e in ends.items():
        ct, at, ch = did[e["gone"]]
        assert ct == e["to"], (repo, fp)
        word, later = outcome(fp, ch, content, e["how"])
        wrote = e.get("authored")
        if later and not wrote:                     # the old rule knew no author date here: the first commit of the merged branch that touched the file, else the commit itself
            paths = [p for p, a, b in ch if fp in {c["fp"] for c in content.get(a, ([], 0))[0]}]
            side = changes(run([*g, "log", "--raw", "-z", "--no-abbrev", "--no-renames", FMT, f"{e['gone']}^1..{e['gone']}", "--", *[f":(literal){p}" for p in paths]]))
            wrote = min([a for _, _, a, c in side if c] or [at])
        res[fp] = (word, max((na[x] for x in later), default=None), wrote if later else None)
    return res


def main():
    hist = {}
    for f in Path(sys.argv[1]).glob("*.json"):
        x = json.load(open(f)); hist[x["repo"]] = x
    repos = sorted((r["repo"] for r in csv.DictReader(open(ROOT / "data/studied.csv"))), key=lambda r: hashlib.sha256(r.encode()).hexdigest())     # the order of the numbers in the table
    with cf.ThreadPoolExecutor(4) as ex:
        now = dict(enumerate(ex.map(lambda r: one(r, hist[r]), repos), 1))
    release = {i: {c["fp"] for c in hist[r]["certs"] if all(RELEASE.search(p) for p in c["paths"])} for i, r in enumerate(repos, 1)}
    moved, same = collections.Counter(), 0
    with open(ROOT / "data/certs.csv") as a, open(ROOT / "data/certs-corrected.csv", "w", newline="") as b:
        rows = csv.DictReader(a); w = csv.DictWriter(b, rows.fieldnames + ["release"], lineterminator="\n"); w.writeheader()
        for r in rows:
            p = int(r["project"])
            if r["gone"]:
                word, last, wrote = now[p][r["cert"]]
                moved[f"{r['how']} to {word}" if word != r["how"] else "unchanged"] += 1
                same += r["how"] == "replaced" and (str(last), str(wrote)) != (r["next_last"], r["authored"])
                r.update(how=word, next_last=last or "", authored=wrote or "")
            w.writerow({**r, "release": int(r["cert"] in release[p])})
    out = {"ended": sum(moved.values()), **dict(sorted(moved.items())), "replaced_under_both_with_another_date": same}
    (ROOT / "data/correction.json").write_text(json.dumps(out, indent=1) + "\n")
    print(out)


if __name__ == "__main__":
    main()
