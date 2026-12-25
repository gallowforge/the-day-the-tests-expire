"""Step 1: the list of files of each repository of the frame, today. One shallow copy without file contents each; no call of the core API.
Keeps the paths of certificate files. Resumes. python3 src/scan.py [frame.csv] [out.jsonl]"""
import concurrent.futures as cf, csv, json, os, subprocess, sys, tempfile
from pathlib import Path
from paths import is_cert, is_test, is_vendored
ROOT = Path(__file__).resolve().parent.parent
FRAME, OUT = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "data/frame.csv"), Path(sys.argv[2] if len(sys.argv) > 2 else ROOT / "work/scan.jsonl")
ENV = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null", "GIT_LFS_SKIP_SMUDGE": "1"}
(ROOT / "work/tmp").mkdir(parents=True, exist_ok=True)


def one(repo):
    with tempfile.TemporaryDirectory(dir=ROOT / "work/tmp") as t:
        try:
            r = subprocess.run(["git", "-c", "pack.threads=1", "clone", "-q", "--bare", "--depth", "1", "--filter=blob:none", "--single-branch", "--no-tags", f"https://github.com/{repo}.git", t + "/r"],
                               capture_output=True, text=True, timeout=300, env=ENV)
            if r.returncode:
                return {"repo": repo, "error": r.stderr.strip()[-150:]}
            g = ["git", "-C", t + "/r"]
            head = subprocess.run([*g, "log", "-1", "--format=%H %ct"], capture_output=True, text=True, env=ENV).stdout.split()
            ls = subprocess.run([*g, "ls-tree", "-r", "-z", "HEAD"], capture_output=True, env=ENV).stdout.decode("utf-8", "replace").split("\0")
        except subprocess.TimeoutExpired:
            return {"repo": repo, "error": "timeout"}
    files = [l.split("\t", 1) for l in ls if l]
    got = [(m.split()[2], p) for m, p in files if m.split()[1] == "blob" and is_cert(p)]
    return {"repo": repo, "head": head[0] if head else "", "when": int(head[1]) if head else 0, "files": len(files), "certs": [[o, p, is_test(p), is_vendored(p)] for o, p in got]}


if __name__ == "__main__":
    done = {json.loads(l)["repo"] for l in open(OUT)} if OUT.exists() else set()
    todo = [r["repo"] for r in csv.DictReader(open(FRAME)) if r["repo"] not in done]
    with open(OUT, "a") as f, cf.ThreadPoolExecutor(2) as ex:
        for i, x in enumerate(ex.map(one, todo)):
            f.write(json.dumps(x) + "\n"); f.flush()
            if i % 250 == 0:
                print(i, len(todo), flush=True)
