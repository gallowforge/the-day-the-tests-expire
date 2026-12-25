"""A made-up git repository with certificates made by openssl, whose history is known line by line."""
import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import history
from der import certificates
from paths import is_test, is_vendored
DAY = 86400


class Made(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.d = Path(cls.tmp.name) / "r"
        cls.d.mkdir()
        cls.t = 1577836800                                   # 1 January 2020
        cls.g("init", "-q", "-b", "main"); cls.g("config", "user.name", "x"); cls.g("config", "user.email", "x@example.org"); cls.g("config", "commit.gpgsign", "false")

    @classmethod
    def g(cls, *a, day=None, author=None):
        env = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null"}
        if day is not None:
            env |= {"GIT_COMMITTER_DATE": f"{cls.t + day * DAY} +0000", "GIT_AUTHOR_DATE": f"{cls.t + (author if author is not None else day) * DAY} +0000"}
        return subprocess.run(["git", "-C", str(cls.d), *a], check=True, capture_output=True, text=True, env=env).stdout

    @classmethod
    def cert(cls, cn, last, key=False):
        import time
        z = lambda s: time.strftime("%Y%m%d%H%M%SZ", time.gmtime(s))
        r = subprocess.run(["openssl", "req", "-x509", "-newkey", "ed25519", "-nodes", "-keyout", "/dev/stdout" if key else "/dev/null", "-subj", f"/CN={cn}", "-not_before", z(cls.t - DAY), "-not_after", z(cls.t + last * DAY)], capture_output=True, text=True, check=True)
        return r.stdout

    def put(self, name, text):
        f = self.d / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text)

    def commit(self, msg, day, author=None):
        self.g("add", "-A"); self.g("commit", "-q", "-m", msg, day=day, author=author)

    def test_all(self):
        a, b, c, d, dead = (self.cert(n, l, key=n == "a") for n, l in (("a", 100), ("b", 100), ("c", 400), ("d", 90), ("dead", 5)))
        a2, d2 = self.cert("a", 1000), self.cert("d", 1000)
        a1x = self.cert("a", 50)
        self.put("tests/a.pem", a); self.put("tests/b.crt", b); self.put("tests/old/c.pem", c); self.put("tests/keep.pem", b); self.put("tests/d.pem", d); self.put("vendor/x/tests/v.pem", self.cert("v", 70)); self.put("tests/key.pem", "-----BEGIN PRIVATE KEY-----\nAAAA\n-----END PRIVATE KEY-----\n")
        self.commit("first", 0)
        self.put("tests/dead.pem", dead); self.commit("an expired one, on purpose", 10)
        self.g("mv", "tests/old/c.pem", "tests/c-renamed.pem"); self.commit("rename", 20)
        (self.d / "tests/b.crt").unlink(); self.commit("one of two copies goes", 30)
        self.g("checkout", "-q", "-b", "side"); self.put("tests/a.pem", a2); self.commit("Fix failing tests: certificate expired", 99, author=99)
        self.g("checkout", "-q", "main"); self.put("README", "x"); self.commit("other", 100)
        self.g("merge", "-q", "--no-ff", "-m", "Merge side", "side", day=103)
        (self.d / "tests/keep.pem").unlink(); self.commit("the last copy goes", 120)
        (self.d / "tests/d.pem").unlink(); self.commit("oops", 121)
        self.put("tests/d.pem", d); self.commit("revert", 125)
        (self.d / "tests/d.pem").unlink(); self.put("tests/new-name.pem", d2); self.commit("same subject, new file", 130)
        self.put("tests/a.pem", a1x); self.commit("an older one", 140)
        self.g("mv", "tests/c-renamed.pem", "tests/c.txt"); self.commit("another ending", 150)
        bare = Path(self.tmp.name) / "bare.git"
        subprocess.run(["git", "clone", "-q", "--bare", str(self.d), str(bare)], check=True)
        subprocess.run(["git", "-C", str(bare), "config", "uploadpack.allowAnySHA1InWant", "true"], check=True)
        subprocess.run(["git", "-C", str(self.d), "config", "uploadpack.allowAnySHA1InWant", "true"], check=True)
        x = history.study("made/up", bare)
        got = {}
        for q in x["certs"]:
            e = q["in"][0]
            got.setdefault(q["cn"], []).append((q["na"], (e["from"] - self.t) // DAY, e["to"] and (e["to"] - self.t) // DAY, e["how"], e.get("says"), e.get("authored") and (e["authored"] - self.t) // DAY, len(q["in"]), q["own"]))
        T = self.t
        self.assertEqual(sorted(got["a"]), sorted([(T + 100 * DAY, 0, 103, "replaced", [True, True], 99, 1, True), (T + 1000 * DAY, 103, 140, "swapped", [False, False], None, 1, True), (T + 50 * DAY, 140, None, None, None, None, 1, True)]))
        self.assertEqual(got["b"], [(T + 100 * DAY, 0, 120, "removed", [False, False], None, 1, True)])
        self.assertEqual(got["c"], [(T + 400 * DAY, 0, 150, "moved", [False, False], None, 1, True)])
        self.assertEqual(sorted(got["d"]), sorted([(T + 90 * DAY, 0, 130, "replaced", [False, False], 130, 1, True), (T + 1000 * DAY, 130, None, None, None, None, 1, True)]))
        self.assertEqual(got["dead"], [(T + 5 * DAY, 10, None, None, None, None, 1, True)])
        self.assertFalse(got["v"][0][-1])
        self.assertNotIn("PRIVATE", json.dumps(x))

    def test_paths(self):
        for p, w in {"jstests/libs/ca.pem": 1, "a/latest/x.pem": 0, "contest/x.pem": 0, "MyAppTests/a.cer": 1, "test_certs/a.pem": 1, "attest/ca.pem": 0, "testCA.pem": 1, "e2e/x.pem": 1, "protests/a.pem": 0, "spec/a.pem": 1, "inspect/x.pem": 0, "examples/tls/ca.pem": 0}.items():
            self.assertEqual(is_test(p), bool(w), p)
        self.assertTrue(is_vendored("vendor/a/b.pem")); self.assertFalse(is_vendored("tests/vendoring.pem"))

    def test_garbage(self):
        self.assertEqual(certificates(b"-----BEGIN CERTIFICATE-----\nAAAA\n-----END CERTIFICATE-----\n"), ([], 1))
        self.assertEqual(certificates(b"\x30\x03\x02\x01\x01"), ([], 0))


if __name__ == "__main__":
    unittest.main()
