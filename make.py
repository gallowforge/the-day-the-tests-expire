#!/usr/bin/env python3
"""Builds everything from the raw table data/certs.csv: tests, forecast, numbers, figures, PDF and web page.
    ./make.py            the whole of it (the stamped forecast is recomputed and must come out the same)
    ./make.py paper      only the paper
The paper kit is used as it is; its environment gives the interpreter, and the paper's own figure is added for this one run."""
import json, os, shutil, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
KIT = Path(os.environ.get("PAPER_KIT", HERE / "paper-kit"))
PAPER = HERE / "paper/the-day-the-tests-expire"


def sh(*a, **k):
    print("·", " ".join(str(x) for x in a[:4]).replace(str(HERE) + "/", ""), flush=True)
    subprocess.run([str(x) for x in a], check=True, **k)


def main():
    if not (KIT / ".venv/bin/python").exists():
        sh(KIT / "paper", "setup")
    if not {"paper", "links", "--inside"} & set(sys.argv):
        tests = [subprocess.Popen([sys.executable, str(t)], stderr=subprocess.PIPE, text=True) for t in sorted((HERE / "tests").glob("test_*.py"))]
        for t in tests:
            said = t.communicate()[1]
            if t.returncode:
                raise SystemExit(said)
            print("·", t.args[1].rsplit("/", 1)[1], said.strip().splitlines()[-3])
        old = (HERE / "forecast/deadlines.csv").read_bytes(), (HERE / "forecast/forecast.json").read_bytes()
        sh(sys.executable, HERE / "src/freeze.py", stdout=subprocess.DEVNULL)
        if old != ((HERE / "forecast/deadlines.csv").read_bytes(), (HERE / "forecast/forecast.json").read_bytes()):
            raise SystemExit("the stamped forecast does not come out again")
    if "--inside" not in sys.argv:
        env = {**os.environ, "PYTHONPATH": f"{KIT}:{HERE / 'paper'}", "PYTHONDONTWRITEBYTECODE": "1", "UV_PROJECT_ENVIRONMENT": str(KIT / ".venv")}
        return sh(KIT / ".venv/bin/python", HERE / "make.py", "--inside", *sys.argv[1:], env=env, cwd=KIT)
    import csv
    from kit import cli
    import lastday
    lastday.register()
    d = PAPER / "data"
    d.mkdir(exist_ok=True)
    for f in ("measure.py", "judge.py"):
        shutil.copy(HERE / "src" / f, d / f)
    for f in ("certs.csv", "certs-corrected.csv", "projects.csv", "audit.json", "frame.json", "recount.json"):
        shutil.copy(HERE / "data" / f, d / f)
    shutil.copy(HERE / "data/reader-check-hist.json", d / "reader-check.json")
    f = json.load(open(HERE / "forecast/forecast.json"))
    from datetime import date
    last = {int(r["deadline"]): r["last_day"] for r in csv.DictReader(open(HERE / "forecast/deadlines.csv"))}
    f["target"]["days"] = [(date.fromisoformat(v) - date(2026, 12, 25)).days for v in last.values()]
    (d / "forecast.json").write_text(json.dumps(f, indent=1))
    if "links" in sys.argv:
        return cli.links(str(PAPER))
    cli.analyse(str(PAPER))
    out = cli.build(str(PAPER), strict="--loose" not in sys.argv)
    shutil.copytree(out, HERE / "public", dirs_exist_ok=True)
    print("·", HERE / "public")


if __name__ == "__main__":
    main()
