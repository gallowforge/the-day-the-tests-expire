"""Which files are looked at. Decided by the name of the file and its folders only."""
import re
EXT = re.compile(r"\.(pem|crt|cer|cert)$", re.I)
SPECS = [f":(icase)*.{e}" for e in ("pem", "crt", "cer", "cert")]
VENDOR = re.compile(r"(^|/)(vendor|vendored|node_modules|third[_-]?party|3rd[_-]?party|external|externals|extern|deps|bower_components|Pods|Carthage)(/|$)", re.I)
WORDS = re.compile(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+")


def is_cert(p):
    return bool(EXT.search(p))


def is_test(p):
    """a word of the path begins with test, fixture or mock, or is spec, specs or e2e; testDataBase gives test, data, base; a word that ends in tests counts too (jstests), but contests, protests, attests do not"""
    w = [x.lower() for x in WORDS.findall(p)]
    return any(re.match(r"(tests?|testing|testdata|testutils?|testcases?|testsuites?|testkit|testlib|testcerts?|testenv|unittests?|fixtures?|mocks?|mocked|specs?)$|(?!(?:con|pro|at)tests$)[a-z]*tests$", x) for x in w) or bool(re.search(r"(^|[/_.\-])e2e([/_.\-]|$)", p, re.I))


def is_vendored(p):
    return bool(VENDOR.search(p))
