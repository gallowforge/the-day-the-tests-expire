"""The script last-days on repositories made for it, one case for each point that can go wrong. Needs openssl 3.4 or later to make the certificates.
LAST_DAYS_SH, LAST_DAYS_PATH: another shell, and a folder that is looked in first (for another openssl or awk)."""
import os, re, subprocess, sys, tempfile, time, unittest
from pathlib import Path
TOOL = Path(__file__).resolve().parent.parent / "last-days"
SHELL = os.environ.get("LAST_DAYS_SH", "sh")
NOW = int(time.time())
KEY = "-----BEGIN PRIVATE KEY-----\nMC4CAQAwBQYDK2VwBCIEIAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA\n-----END PRIVATE KEY-----\n"      # made up: all noughts


def cert(days, form="PEM", cn="t"):
    """a new certificate whose last moment is `days` days and one hour from now"""
    z = lambda s: time.strftime("%Y%m%d%H%M%SZ", time.gmtime(s))
    out = subprocess.run(["openssl", "req", "-x509", "-newkey", "ed25519", "-nodes", "-keyout", "/dev/null", "-subj", f"/CN={cn}", "-not_before", z(NOW - 4000 * 86400), "-not_after", z(NOW + days * 86400 + 3600)], capture_output=True, check=True).stdout
    return out if form == "PEM" else subprocess.run(["openssl", "x509", "-outform", "DER"], input=out, capture_output=True, check=True).stdout


def date(days):
    return time.strftime("%Y-%m-%d", time.gmtime(NOW + days * 86400 + 3600))


class LastDays(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.d = Path(t.name) / "a repo"; self.d.mkdir()
        subprocess.run(["git", "init", "-q", str(self.d)], check=True)

    def put(self, **files):
        for n, b in files.pop("files", {}).items():
            f = os.path.join(os.fsencode(self.d), os.fsencode(n))
            os.makedirs(os.path.dirname(f), exist_ok=True)
            with open(f, "wb") as h:
                h.write(b.encode() if isinstance(b, str) else b)
        subprocess.run(["git", "-C", str(self.d), "add", "-A"], check=True, capture_output=True)

    def run_it(self, *a, cwd=None, path=None):
        """(number it ended with, [(date, days left, file)], text of the error output)"""
        env = {**os.environ, "PATH": path if path is not None else os.environ.get("LAST_DAYS_PATH", "") + ":" + os.environ["PATH"]}
        r = subprocess.run([SHELL, str(TOOL), *a], cwd=cwd or self.d, capture_output=True, env=env, stdin=subprocess.DEVNULL, timeout=60)
        rows = [re.fullmatch(r"(\S+) +(-?\d+) days  (.*)", l) for l in os.fsdecode(r.stdout).splitlines()]
        self.assertTrue(all(rows), r.stdout)
        return r.returncode, [(m[1], int(m[2]), m[3]) for m in rows], os.fsdecode(r.stderr)

    def test_order_and_dates(self):
        self.put(files={"b.pem": cert(400), "a.pem": cert(30), "c.crt": cert(3000), "old.cer": cert(-100)})
        n, rows, err = self.run_it()
        self.assertEqual((n, rows), (0, [(date(d), d, f) for d, f in ((-100, "old.cer"), (30, "a.pem"), (400, "b.pem"), (3000, "c.crt"))]))
        self.assertIn("4 certificates; 0 files without one", err)

    def test_fail(self):
        self.put(files={"a.pem": cert(180), "b.pem": cert(400)})
        self.assertEqual(self.run_it("--fail", "180")[0], 0)                 # 180 days and one hour are left
        n, rows, err = self.run_it("--fail", "181")
        self.assertEqual((n, len(rows)), (1, 2)); self.assertIn("1 with fewer than 181 days left", err)
        for f, d in (("a.pem", 180), ("a.pem", 181), ("b.pem", 181)):       # the same answer as the check of one file in the paper
            one = subprocess.run(["openssl", "x509", "-checkend", str(d * 86400), "-noout", "-in", str(self.d / f)], capture_output=True).returncode
            self.assertEqual(one, int(f == "a.pem" and d == 181))

    def test_names(self):
        names = [" first blank.pem", "with  blanks .pem", "zertifikat-größe-证书.pem", "back\\slash.pem", 'quote".pem', "per%cent%s.pem", "tab\there.pem", "line\nbreak.pem", "-dash.pem", "$(touch x).pem", "a'b`c.pem", "star*.pem", 'back\\"both.pem', "sub folder/ä b.crt", "#x.pem", "bad\udcff.pem"]
        self.put(files={n: cert(100 + i) for i, n in enumerate(names)})
        n, rows, err = self.run_it("--fail", "50")
        self.assertEqual((n, [r[1] for r in rows]), (0, list(range(100, 100 + len(names)))), err)
        self.assertEqual(rows[0][2], names[0]); self.assertEqual(rows[2][2], names[2])
        self.assertFalse((self.d / "x").exists())

    def test_endings(self):
        self.put(files={"a.cert": cert(10), "B.PEM": cert(20), "c.Crt": cert(30), "D.CER": cert(40), "e.CERT": cert(50), "f.txt": cert(60), "pem": cert(70)})
        self.assertEqual([r[2] for r in self.run_it()[1]], ["a.cert", "B.PEM", "c.Crt", "D.CER", "e.CERT"])

    def test_bundle(self):
        self.put(files={"chain.pem": b"a word before\n" + cert(900) + KEY.encode() + b"subject=/CN=x\n" + cert(20) + cert(500).replace(b"\n", b"\r\n"), "kept.pem": cert(700).replace(b"-----BEGIN CERT", b"-----BEGIN X509 CERT").replace(b"-----END CERT", b"-----END X509 CERT")})
        n, rows, _ = self.run_it("--fail", "180")                            # the near one is the second of its file
        self.assertEqual((n, [r[1:] for r in rows]), (1, [(20, "chain.pem"), (500, "chain.pem"), (700, "kept.pem"), (900, "chain.pem")]))

    def test_no_certificate(self):
        locked = KEY.replace("PRIVATE", "ENCRYPTED PRIVATE")                 # must not ask for a password
        self.put(files={"key.pem": KEY, "locked.pem": locked, "empty.pem": "", "words.crt": "nothing here\n", "request.pem": KEY.replace("PRIVATE KEY", "CERTIFICATE REQUEST"), "bytes.cer": bytes(range(256)) * 9, "key.cer": b"\x30\x03\x02\x01\x01", "good.pem": cert(400)})
        n, rows, err = self.run_it("--fail", "180")
        self.assertEqual((n, len(rows)), (0, 1)); self.assertIn("1 certificates; 7 files without one", err); self.assertNotIn("could not be read", err)

    def test_der(self):
        self.put(files={"a.cer": cert(33, "DER"), "b.crt": cert(400, "DER")})
        self.assertEqual([r[1:] for r in self.run_it("--fail", "180")[1]], [(33, "a.cer"), (400, "b.crt")])
        self.assertEqual(self.run_it("--fail", "180")[0], 1)

    def test_broken_ones_are_named(self):
        whole = cert(500).decode().splitlines(True)
        self.put(files={"half.pem": "".join(whole[:3]), "junk.pem": "-----BEGIN CERTIFICATE-----\nAAAA\n-----END CERTIFICATE-----\n" + "".join(whole)})
        n, rows, err = self.run_it("--fail", "180")
        self.assertEqual((n, len(rows)), (0, 1))
        self.assertIn("could not be read: half.pem", err); self.assertIn("could not be read: junk.pem", err)

    def test_nothing_could_be_read(self):
        """an openssl that does not work must not look like good news"""
        self.put(files={"a.pem": cert(400)})
        b = self.d.parent / "bin"; b.mkdir(); (b / "openssl").write_text("#!/bin/sh\nexit 1\n"); (b / "openssl").chmod(0o755)
        self.assertEqual(self.run_it("--fail", "180", path=f"{b}:{os.environ['PATH']}")[0], 2)

    def test_skip_and_folder(self):
        self.put(files={"t/expired/a.pem": cert(-9), "t/expired-b.pem": cert(-8), "t/c.pem": cert(300), "d.pem": cert(301)})
        self.assertEqual(self.run_it("--fail", "180")[0], 1)
        n, rows, _ = self.run_it("--skip", "t/expired", "--fail", "180", "--skip", "t/expired-*")
        self.assertEqual((n, [r[2] for r in rows]), (0, ["t/c.pem", "d.pem"]))
        self.assertEqual([r[2] for r in self.run_it("--skip", "expired*", cwd=self.d / "t")[1]], ["c.pem"])

    def test_only_what_git_tracks(self):
        self.put(files={"a.pem": cert(300), "deleted.pem": cert(5)})
        (self.d / "new.pem").write_bytes(cert(1)); (self.d / "deleted.pem").unlink()
        self.assertEqual([r[2] for r in self.run_it("--fail", "180")[1]], ["a.pem"])

    def test_wrong_use(self):
        for a in (["--fail"], ["--fail", "soon"], ["--what"], ["x"]):
            self.assertEqual(self.run_it(*a)[0], 2, a)
        self.assertEqual(self.run_it(cwd=self.d.parent)[0], 2)
        self.assertEqual(self.run_it("--fail", "180")[0::2][0], 0)           # an empty repository
        self.assertIn("--skip", subprocess.run([SHELL, str(TOOL), "--help"], capture_output=True, text=True).stdout)


if __name__ == "__main__":
    unittest.main()
