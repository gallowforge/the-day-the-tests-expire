"""Step 2: the life of every certificate in one repository, read from git.
A certificate is told by the SHA-256 of its bytes. It is IN the repository on every commit of the main branch (first parents only)
whose tree holds it in any file with a certificate ending. So a renamed or copied file changes nothing, and a certificate is gone only
when the last file that held it has lost it. python3 src/history.py LIST.jsonl OUT-FOLDER   (resumes)"""
import collections, concurrent.futures as cf, json, os, re, subprocess, sys, time
from pathlib import Path
from der import certificates
from paths import SPECS, is_cert, is_test, is_vendored
ROOT = Path(__file__).resolve().parent.parent
ENV = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null", "LC_ALL": "C"}
ZERO, BACK = "0" * 40, 30 * 86400                    # a certificate that comes back within 30 days (a revert) was not gone
EXPIR = re.compile(r"expir", re.I)
FAIL = re.compile(r"\b(fail(s|ed|ing|ure|ures)?|break(s|ing)?|broken?|flaky)\b", re.I)


def run(args, timeout=600, **kw):
    r = subprocess.run(args, capture_output=True, timeout=timeout, env=ENV, **kw)
    if r.returncode:
        raise RuntimeError(" ".join(args[:6]) + ": " + r.stderr.decode("utf-8", "replace").strip()[-200:])
    return r.stdout


def changes(raw):
    """[(commit, committed, authored, [(path, old, new)])] from git log --raw -z"""
    out = []
    for part in raw.split(b"\x01C ")[1:]:
        head, _, rest = part.partition(b"\x02")
        h, ct, at = head.decode().split()
        f, ch = rest.lstrip(b"\n\0").split(b"\0"), []
        for i in range(0, len(f) - 1, 2):
            meta = f[i].strip(b"\n").split()
            if len(meta) == 5:
                mode_new, old, new = meta[1], meta[2].decode(), meta[3].decode()
                ch.append((f[i + 1].decode("utf-8", "replace"), old, ZERO if mode_new in (b"120000", b"160000") else new))
        out.append((h, int(ct), int(at), ch))
    return out


def blobs(g, oids):
    """reads the files; keeps certificates only"""
    out = {}
    p = subprocess.Popen([*g, "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env={**ENV, "GIT_NO_LAZY_FETCH": "1"})
    for o in oids:
        p.stdin.write(o.encode() + b"\n"); p.stdin.flush()
        h = p.stdout.readline().split()
        if len(h) != 3:
            out[o] = None
            continue
        b = p.stdout.read(int(h[2])); p.stdout.read(1)
        out[o] = certificates(b)
    p.stdin.close(); p.wait(); p.stdout.close()
    return out


def lives(log, content):
    """walks the main branch from its first commit to its last. Pure: tests feed it with made-up histories."""
    tree, holders, rec, now = {}, collections.defaultdict(set), {}, None
    for h, ct, at, ch in log:
        before = {fp for fp, s in holders.items() if s}
        lost, new, touched = {}, {}, {}
        for path, old, oid in ch:
            had = tree.pop(path, None)
            has = None if oid == ZERO else oid
            if has:
                tree[path] = has
            a = [c["fp"] for c in content.get(had, ([], 0))[0]] if had else []
            b = [c["fp"] for c in content.get(has, ([], 0))[0]] if has else []
            for fp in a:
                holders[fp].discard(path); lost.setdefault(fp, []).append(path)
            for fp in b:
                holders[fp].add(path)
            touched[path] = b
        after = {fp for fp, s in holders.items() if s}
        came = after - before
        for fp in came:
            r = rec.setdefault(fp, {"in": [], "paths": sorted(holders[fp])[:5], "n_paths": len(holders[fp])})
            if r["in"] and ct - r["in"][-1]["to"] <= BACK:
                r["in"][-1].update(to=None, how=None)
            else:
                r["in"].append({"from": ct, "add": h, "to": None, "how": None})
        for fp in before - after:
            at_path = sorted({x for p in lost.get(fp, []) for x in touched.get(p, []) if x != fp and x in came})
            still = any(p in tree for p in lost.get(fp, []))
            rec[fp]["in"][-1].update(to=ct, gone=h, how="", same_path=at_path, file_stays=still, came=sorted(came))
        now = h
    return rec


def judge(e, cert, certs, elsewhere):
    """replaced: the commit that took it out put in, in the same file or for the same subject, a certificate with a later last day.
    swapped: another certificate, none with a later last day. moved: the same bytes are still in the tree under another kind of name. removed: the rest."""
    later = [x for x in e["same_path"] if certs[x]["na"] > cert["na"]]
    later += [x for x in e["came"] if x not in later and certs[x]["subject"] == cert["subject"] and certs[x]["na"] > cert["na"]]
    if later:
        return "replaced", later
    if e["same_path"]:
        return "swapped", []
    return ("moved", []) if elsewhere else ("removed", [])


def study(repo, clone, head=None):
    g = ["git", "-C", str(clone)]
    fmt = "--format=%x01C %H %ct %at%x02"
    log = changes(run([*g, "log", "--first-parent", "--diff-merges=first-parent", "--reverse", "--raw", "-z", "--no-abbrev", "--no-renames", fmt, "HEAD", "--", *SPECS]))
    side = changes(run([*g, "log", "--raw", "-z", "--no-abbrev", "--no-renames", fmt, "HEAD", "--", *SPECS]))
    oids = sorted({n for _, _, _, ch in log for _, _, n in ch if n != ZERO})
    for i in range(0, len(oids), 5000):
        run([*g, "-c", "fetch.negotiationAlgorithm=noop", "fetch", "-q", "--no-tags", "--no-write-fetch-head", "--recurse-submodules=no", "--filter=blob:none", "--stdin", "origin"], input="\n".join(oids[i:i + 5000]).encode(), timeout=900)
    content = blobs(g, oids)
    missing = sum(v is None for v in content.values())
    content = {k: v or ([], 0) for k, v in content.items()}
    certs = {c["fp"]: c for v in content.values() for c in v[0]}
    holds = collections.defaultdict(set)
    for o, v in content.items():
        for c in v[0]:
            holds[c["fp"]].add(o)
    wrote = {}                                       # when the author wrote the change that brought a certificate, merges left out
    for h, ct, at, ch in side:
        for _, _, n in ch:
            for c in content.get(n, ([], 0))[0]:
                wrote[c["fp"]] = min(at, wrote.get(c["fp"], at))
    rec, trees, says, out = lives(log, content), {}, {}, []
    for fp, r in rec.items():
        c = certs[fp]
        for e in r["in"]:
            if e["to"]:
                elsewhere = False
                if not e["same_path"]:
                    if e["gone"] not in trees:
                        trees[e["gone"]] = {l.split()[2] for l in run([*g, "ls-tree", "-r", e["gone"]]).decode("utf-8", "replace").splitlines()}
                    elsewhere = bool(holds[fp] & trees[e["gone"]])
                e["how"], later = judge(e, c, certs, elsewhere)
                e["next_na"] = max((certs[x]["na"] for x in later), default=None)
                e["authored"] = min((wrote[x] for x in later if x in wrote), default=None)
                if e["gone"] not in says:
                    m = run([*g, "log", "-1", "--format=%B", e["gone"]]).decode("utf-8", "replace")
                    ps = run([*g, "rev-parse", e["gone"] + "^@"]).split()
                    if len(ps) > 1:
                        m += run([*g, "log", "-50", "--format=%B", f"{e['gone']}^1..{e['gone']}^2"]).decode("utf-8", "replace")
                    says[e["gone"]] = [bool(EXPIR.search(m)), bool(EXPIR.search(m) and FAIL.search(m))]
                e["says"] = says[e["gone"]]
            for k in ("same_path", "came", "file_stays"):
                e.pop(k, None)
        size = max(len(content[o][0]) for o in holds[fp])
        out.append({**c, "paths": r["paths"], "n_paths": r["n_paths"], "test": any(is_test(p) for p in r["paths"]), "own": any(is_test(p) and not is_vendored(p) for p in r["paths"]), "bundle": size, "in": r["in"]})
    touched = {h for h, *_ in log}
    months = collections.Counter()
    first = last = None
    for l in run([*g, "log", "--first-parent", "--format=%H %ct", "HEAD"]).decode().splitlines():
        h, ct = l.split()
        last, first = last or int(ct), int(ct)
        if h not in touched:
            months[time.strftime("%Y-%m", time.gmtime(int(ct)))] += 1
    return {"repo": repo, "head": run([*g, "rev-parse", "HEAD"]).decode().strip(), "first": first, "last": last, "months": dict(sorted(months.items())), "files_read": len(oids), "not_read": missing,
            "blocks_bad": sum(v[1] for v in content.values()), "certs": sorted(out, key=lambda c: c["fp"])}


def one(repo, outdir):
    safe = repo.replace("/", "~")
    dst, clone = outdir / f"{safe}.json", ROOT / "work/clones" / f"{safe}.git"
    if dst.exists():
        return repo, "kept"
    t = time.time()
    try:
        if not (clone / "done").exists():
            if clone.exists():
                subprocess.run(["gio", "trash", str(clone)], check=True)
            run(["git", "-c", "pack.threads=1", "-c", "core.deltaBaseCacheLimit=16m", "-c", "core.bigFileThreshold=8m", "clone", "-q", "--bare", "--filter=blob:none", "--single-branch", "--no-tags", f"https://github.com/{repo}.git", str(clone)], timeout=1500)
            (clone / "done").write_text("")
        x = study(repo, clone)
    except Exception as e:  # noqa: BLE001  the reason is written down, the repository is counted as not read
        with open(ROOT / "work/errors.txt", "a") as f:
            f.write(f"{repo}\t{type(e).__name__}\t{str(e)[-200:]!r}\n")
        return repo, f"error {type(e).__name__}"
    dst.write_text(json.dumps(x))
    return repo, f"{len(x['certs'])} certificates, {time.time() - t:.0f} s"


if __name__ == "__main__":
    src, outdir = Path(sys.argv[1]), Path(sys.argv[2])
    outdir.mkdir(parents=True, exist_ok=True); (ROOT / "work/clones").mkdir(parents=True, exist_ok=True)
    todo = []
    for l in open(src):
        x = json.loads(l)
        if any(t and not v for _, _, t, v in x.get("certs", [])):
            todo.append((x["files"], x["repo"]))
    todo.sort()
    with cf.ThreadPoolExecutor(int(sys.argv[3]) if len(sys.argv) > 3 else 2) as ex:
        for i, (r, s) in enumerate(ex.map(lambda t: one(t[1], outdir), todo)):
            print(i + 1, len(todo), r, s, flush=True)
