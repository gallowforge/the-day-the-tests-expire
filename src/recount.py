"""A second count by another way, without der.py, history.py or lives(): the tree of each project is opened as it stood at the last moment and 30 days after it,
and the certificates of the case are looked for in it, by the hash of their decoded text. python3 src/recount.py   writes data/recount.json
It needs the clones, so it can be repeated only after src/history.py has read them again."""
import base64, collections, concurrent.futures as cf, csv, hashlib, json, re, subprocess
from pathlib import Path
from measure import DAY, cohort, eligible, load, where
ROOT = Path(__file__).resolve().parent.parent
TEXT = re.compile(rb"-----BEGIN (?:TRUSTED |X509 )?CERTIFICATE-----(.*?)-----END", re.S)
ENV = {"PATH": "/usr/bin", "GIT_NO_LAZY_FETCH": "1", "LC_ALL": "C", "GIT_CONFIG_GLOBAL": "/dev/null"}


def git(clone, *a, **k):
    return subprocess.run(["git", "-C", str(clone), *a], capture_output=True, env=ENV, **k).stdout


def hashes(b):
    if b[:1] == b"\x30":
        return {hashlib.sha256(b).hexdigest()}
    out = set()
    for m in TEXT.finditer(b):
        try:
            out.add(hashlib.sha256(base64.b64decode(re.sub(rb"[^A-Za-z0-9+/=]", b"", m[1]))).hexdigest())
        except ValueError:
            pass
    return out


def present(clone, moments):
    """{moment: hashes in any file with a certificate ending on the main branch as it stood then}"""
    line = [l.split() for l in git(clone, "log", "--first-parent", "--format=%H %ct", "HEAD").decode().splitlines()]
    trees, need = {}, set()
    for t in moments:
        h = next((h for h, c in line if int(c) < t), None)      # the newest commit made before the moment
        trees[t] = [l.split()[2] for l in git(clone, "ls-tree", "-r", h).decode("utf-8", "replace").splitlines() if re.search(r"\.(pem|crt|cer|cert)\"?$", l, re.I)] if h else []
        need |= set(trees[t])
    need, got = sorted(need), {}
    raw, i = git(clone, "cat-file", "--batch", input=("\n".join(need) + "\n").encode()), 0
    while i < len(raw):
        j = raw.index(b"\n", i); h = raw[i:j].split()
        if len(h) != 3:
            i = j + 1; continue
        n = int(h[2]); got[h[0].decode()] = hashes(raw[j + 1:j + 1 + n]); i = j + 2 + n
    return {t: set().union(*(got.get(o, set()) for o in trees[t])) for t in moments}


def main():
    el, who = eligible(load(ROOT / "data/certs.csv")), json.load(open(ROOT / "work/names.json"))
    u, certs = cohort(el), collections.defaultdict(list)
    for r in el:
        certs[r["project"], r["last_day"] // DAY].append(r)
    by = collections.defaultdict(list)
    for x in u:
        by[x["project"]].append(x)

    def one(p):
        seen = present(ROOT / "work/clones" / (who[str(p)].replace("/", "~") + ".git"), {int(x["day"]) + d for x in by[p] for d in (0, 30 * DAY)})
        out = []
        for x in by[p]:
            c = {r["cert"] for r in certs[p, x["day"] // DAY] if r["in_place"] <= r["last_day"] - 90 * DAY and (r["gone"] is None or r["gone"] > r["last_day"] - 90 * DAY)}
            gone = [2 * len(c - seen[int(x["day"]) + d]) >= len(c) for d in (0, 30 * DAY)]
            a, b = "before" if gone[0] else "month" if gone[1] else "after", where(x).replace("_out", "")
            out.append((a, b if b in ("before", "month") else "after", p, x["day"]))
        return out
    with cf.ThreadPoolExecutor(4) as ex:
        got = [y for z in ex.map(one, sorted(by)) for y in z]
    res = {"cases": len(got), "same": sum(a == b for a, b, *_ in got), "second_count": dict(sorted(collections.Counter(a for a, *_ in got).items())), "first_count": dict(sorted(collections.Counter(b for _, b, *_ in got).items()))}
    (ROOT / "data/recount.json").write_text(json.dumps(res, indent=1) + "\n")
    print(res)
    for a, b, p, d in got:
        if a != b:
            print("differs", who[str(p)], d, "second", a, "first", b)


if __name__ == "__main__":
    main()
