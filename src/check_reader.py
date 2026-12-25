"""The reader is measured first: every certificate read by der.py against openssl, on the files of the studied clones.
python3 src/check_reader.py HIST-FOLDER [largest number]   writes work/reader-check-NAME.json; only dates and hashes are kept"""
import base64, calendar, concurrent.futures as cf, glob, json, re, subprocess, sys, time
from pathlib import Path
from der import BLOCK, certificates
from history import SPECS, ZERO, changes, run
ROOT = Path(__file__).resolve().parent.parent


def ask(pem):
    r = subprocess.run(["openssl", "x509", "-noout", "-enddate", "-fingerprint", "-sha256", "-dateopt", "iso_8601"], input=pem, capture_output=True)
    m = re.search(rb"notAfter=(\S+ \S+?)Z?\n.*?=([0-9A-F:]+)", r.stdout, re.S)
    if r.returncode or not m:
        return None
    try:
        return m[2].decode().replace(":", "").lower(), calendar.timegm(time.strptime(m[1].decode(), "%Y-%m-%d %H:%M:%S"))
    except ValueError:
        return None


def files(clone):
    g = ["git", "-C", str(clone)]
    oids = sorted({n for _, _, _, ch in changes(run([*g, "log", "--first-parent", "--diff-merges=first-parent", "--raw", "-z", "--no-abbrev", "--no-renames", "--format=%x01C %H %ct %at%x02", "HEAD", "--", *SPECS])) for _, _, n in ch if n != ZERO})
    p = subprocess.run([*g, "cat-file", "--batch"], input="\n".join(oids).encode() + b"\n", capture_output=True, env={"GIT_NO_LAZY_FETCH": "1", "PATH": "/usr/bin"}).stdout
    i = 0
    while i < len(p):
        j = p.index(b"\n", i); h = p[i:j].split()
        if len(h) != 3:
            i = j + 1; continue
        n = int(h[2]); yield p[j + 1:j + 1 + n]; i = j + 2 + n


if __name__ == "__main__":
    src, most = Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 10 ** 9
    pem, ours = {}, {}
    for f in sorted(src.glob("*.json")):
        for b in files(ROOT / "work/clones" / (f.stem + ".git")):
            for c in certificates(b)[0]:
                ours[c["fp"]] = c["na"]
            for m in BLOCK.finditer(b):
                pem.setdefault(m[0], None)
            if b[:1] == b"\x30":
                pem.setdefault(b"-----BEGIN CERTIFICATE-----\n" + base64.encodebytes(b) + b"-----END CERTIFICATE-----\n", None)
        if len(pem) > most:
            break
    with cf.ThreadPoolExecutor(12) as ex:
        theirs = [x for x in ex.map(ask, pem) if x]
    theirs = dict(theirs)
    both = ours.keys() & theirs.keys()
    res = {"read_by_both": len(both), "same_last_moment": sum(ours[k] == theirs[k] for k in both), "only_ours": len(ours.keys() - theirs.keys()), "only_openssl": len(theirs.keys() - ours.keys())}
    (ROOT / f"data/reader-check-{src.name}.json").write_text(json.dumps(res, indent=1) + "\n")
    print(res)
