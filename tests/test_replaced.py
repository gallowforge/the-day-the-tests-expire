"""The corrected rule for "replaced" on a made-up repository. The first case is the fault that the review found: it fails under the old rule."""
import os, subprocess, sys, tempfile, time, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import history, replaced
DAY, T = 86400, 1577836800


class Copied(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name); self.d = self.root / "r"; self.d.mkdir()
        self.g("init", "-q", "-b", "main"); self.g("config", "user.name", "x"); self.g("config", "user.email", "x@example.org"); self.g("config", "uploadpack.allowAnySHA1InWant", "true")

    def g(self, *a, day=0):
        when = f"{T + day * DAY} +0000"
        subprocess.run(["git", "-C", str(self.d), *a], check=True, capture_output=True, env={**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_COMMITTER_DATE": when, "GIT_AUTHOR_DATE": when})

    def cert(self, cn, last):
        z = lambda s: time.strftime("%Y%m%d%H%M%SZ", time.gmtime(s))
        return subprocess.run(["openssl", "req", "-x509", "-newkey", "ed25519", "-nodes", "-keyout", "/dev/null", "-subj", f"/CN={cn}", "-not_before", z(T - DAY), "-not_after", z(T + last * DAY)], capture_output=True, text=True, check=True).stdout

    def commit(self, day, files):
        for name, text in files.items():
            f = self.d / name
            f.unlink() if text is None else (f.parent.mkdir(parents=True, exist_ok=True), f.write_text(text))
        self.g("add", "-A"); self.g("commit", "-q", "-m", "x", day=day)

    def both(self):
        """{common name: (word of the old rule, word of the corrected one, day of the new last day)}"""
        clone = self.root / "work/clones/made~up.git"
        subprocess.run(["git", "clone", "-q", "--bare", str(self.d), str(clone)], check=True)
        x = history.study("made/up", clone)
        keep, replaced.ROOT = replaced.ROOT, self.root
        try:
            new = replaced.one("made/up", x)
        finally:
            replaced.ROOT = keep
        return {c["cn"]: (c["in"][0]["how"], new[c["fp"]][0], new[c["fp"]][1] and (new[c["fp"]][1] - T) // DAY) for c in x["certs"] if c["fp"] in new}

    def test_the_fault_of_the_old_rule(self):
        good, other, early = self.cert("good", 1000), self.cert("other", 1000), self.cert("early", 50)
        self.commit(0, {"tests/server.pem": self.cert("copied-over", 100), "tests/good.pem": good, "tests/other.pem": other, "tests/early.pem": early,
                        "tests/gone.pem": self.cert("only-deleted", 100), "tests/back.pem": self.cert("an-older-one", 100), "tests/new.pem": self.cert("renewed", 100)})
        self.commit(103, {"tests/server.pem": good})                                    # a later one that was there already is copied over it
        self.commit(110, {"tests/gone.pem": None})                                      # deleted; later ones stand elsewhere, but this commit did not put them there
        self.commit(120, {"tests/back.pem": early})                                     # an earlier one that was there already
        self.commit(130, {"tests/new.pem": self.cert("renewed", 900)})                  # the plain case, alike under both rules
        got = self.both()
        self.assertEqual(got["copied-over"], ("removed", "replaced", 1000))
        self.assertEqual(got["only-deleted"], ("removed", "removed", None))
        self.assertEqual(got["an-older-one"], ("removed", "swapped", None))
        self.assertEqual(got["renewed"], ("replaced", "replaced", 900))

    def test_the_same_subject_in_another_file(self):
        later = self.cert("server", 1000)
        self.commit(0, {"tests/a.pem": self.cert("server", 100), "docs/later.pem": later})
        self.commit(103, {"tests/a.pem": None, "tests/b.pem": later})
        self.assertEqual(self.both()["server"], ("removed", "replaced", 1000))

    def test_a_folder_with_a_version(self):
        for p, w in {"x/mbedtls-2.6.0/tests/a.pem": 1, "deps/bearssl-0.6/test/a.crt": 1, "tests/v1.2/a.pem": 0, "tests/openssl/a.pem": 0, "test/lib-3/a.pem": 0, "tests/server-1.2.pem": 0}.items():
            self.assertEqual(bool(replaced.RELEASE.search(p)), bool(w), p)


if __name__ == "__main__":
    unittest.main()
