"""Reads what is needed from an X.509 certificate with the standard library only: last day, subject, issuer, and signs of a public
certificate authority. Certificates in test suites are often broken on purpose, so a strict parser would lose some of them.
Private keys are never parsed, stored or printed: only text between BEGIN CERTIFICATE and END CERTIFICATE is looked at."""
import base64, binascii, calendar, hashlib, re

BLOCK = re.compile(rb"-----BEGIN (?:X509 |TRUSTED )?CERTIFICATE-----(.*?)-----END (?:X509 |TRUSTED )?CERTIFICATE-----", re.S)
SCT, AIA, CRL = bytes.fromhex("060a2b06010401d679020402"), bytes.fromhex("06082b06010505070101"), bytes.fromhex("0603551d1f")
RESERVED = re.compile(r"(^|\.)(test|example|invalid|localhost|local|lan|internal|localdomain)$|(^|\.)example\.(com|org|net)$|^[\d.]+$|^[^.]+$")


class Bad(ValueError):
    pass


def tlv(b, i, end):
    """one DER element: tag, start of its content, end of its content"""
    if i + 2 > end:
        raise Bad("short")
    tag, n, i = b[i], b[i + 1], i + 2
    if n & 128:
        k = n & 127
        if not 1 <= k <= 4 or i + k > end:
            raise Bad("length")
        n, i = int.from_bytes(b[i:i + k], "big"), i + k
    if i + n > end:
        raise Bad("runs over")
    return tag, i, i + n


def when(tag, s):
    s = s.decode("ascii")
    m = re.fullmatch(r"(\d{2}|\d{4})(\d\d)(\d\d)(\d\d)(\d\d)(\d\d)?(?:\.\d+)?(Z|[+-]\d{4})?", s)
    if not m or (tag == 0x17) != (len(m[1]) == 2):
        raise Bad("time")
    y = int(m[1])
    if tag == 0x17:
        y += 1900 if y >= 50 else 2000
    mo, d, h, mi, se = (int(x or 0) for x in m.groups()[1:6])
    if not (1 <= mo <= 12 and 1 <= d <= calendar.monthrange(y or 4, mo)[1] and h < 24 and mi < 60 and se < 61):
        raise Bad("time")
    t = calendar.timegm((y, mo, d, h, mi, se)) if y else -62167219200
    if m[7] and m[7] != "Z":
        t -= (1 if m[7][0] == "+" else -1) * (int(m[7][1:3]) * 3600 + int(m[7][3:]) * 60)
    return t


def name(b):
    """the common name, or the last text of the name"""
    out = [m[1] for m in re.finditer(rb"\x06\x03\x55\x04\x03[\x0c\x13\x14\x16\x1e](.)", b, re.S)]
    if out:
        m = list(re.finditer(rb"\x06\x03\x55\x04\x03[\x0c\x13\x14\x16\x1e](.)", b, re.S))[-1]
        return b[m.end():m.end() + m[1][0]].decode("latin-1")
    return ""


def read(der):
    """dict of one certificate, or Bad"""
    t, i, e = tlv(der, 0, len(der))
    if t != 0x30:
        raise Bad("no certificate")
    size = e
    t, i, e = tlv(der, i, e)
    if t != 0x30:
        raise Bad("no body")
    t, a, z = tlv(der, i, e)
    if t == 0xA0:
        t, a, z = tlv(der, z, e)
    if t != 2:
        raise Bad("no serial")
    _, _, z = tlv(der, z, e)                    # algorithm
    _, a, z = tlv(der, z, e)                    # issuer
    issuer = der[a:z]
    t, a, z = tlv(der, z, e)                    # validity
    if t != 0x30:
        raise Bad("no validity")
    t1, a1, z1 = tlv(der, a, z)
    t2, a2, z2 = tlv(der, z1, z)
    nb, na = when(t1, der[a1:z1]), when(t2, der[a2:z2])
    _, a, z = tlv(der, z, e)
    subject, rest = der[a:z], der[z:e]
    hosts = re.findall(rb"https?://([A-Za-z0-9.\-]+)", rest)
    far = [h.decode().lower() for h in hosts if not RESERVED.search(h.decode().lower().rstrip("."))]
    return {"fp": hashlib.sha256(der[:size]).hexdigest(), "nb": nb, "na": na, "subject": hashlib.sha256(subject).hexdigest()[:16], "cn": name(subject)[:80],
            "self": subject == issuer, "sct": SCT in rest, "net": bool(far) and (AIA in rest or CRL in rest), "root": False}


def certificates(blob):
    """(list of certificates, number of blocks that could not be read) of one file"""
    out, bad = [], 0
    found = [m[1] for m in BLOCK.finditer(blob)]
    if not found and blob[:1] == b"\x30" and b"-----" not in blob[:64]:
        try:                                    # a bare DER file; a key in DER fails here because its first element is a number
            return [read(blob)], 0
        except (Bad, UnicodeDecodeError, ValueError):
            return [], 0
    for body in found:
        try:
            body = b"".join(l for l in body.splitlines() if b":" not in l)
            out.append(read(base64.b64decode(re.sub(rb"\s", b"", body), validate=True)))
        except (Bad, binascii.Error, UnicodeDecodeError, ValueError):
            bad += 1
    return out, bad
