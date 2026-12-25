"""The paper's own figure, drawn with the canvas of the paper kit. The kit itself is not changed: make.py registers this kind for one build.

One thread is one deadline. Its certificates hang from the left; the upright line is their last day. A thread ends where they were gone. What runs on
beyond the line is orange. To the right the same threads for the days ahead: each ends at a last day that has not come."""
from kit.figures.canvas import text_width, wrap
from kit.figures.parts import need
from kit.figures.signature import check_cases, foot
from kit.figures import theme as T

L, S, N, B = T.SIZE["label"], T.SIZE["small"], T.SIZE["name"], T.SIZE["big"]


def threads(c, d, x0, x1, y, pitch, fill=(.42, .74)):
    """the past; returns the place of every group"""
    lo, hi = d["from"], d["to"]
    k = (x1 - x0) / (hi - lo)
    at = lambda t: x0 + (min(max(t, lo), hi) - lo) * k
    cut, spans, q = at(0), [], 0
    for name in d["order"]:
        ids = sorted((i for i, e in enumerate(d["cases"]) if e["state"] == name), key=lambda i: ((-1 if name == "still" else 1) * d["cases"][i]["end"], i))
        a = y + q * pitch
        for i in ids:
            e, ty = d["cases"][i], y + (q + .5) * pitch
            xe = at(e["end"])
            xs = min(at(e.get("start", lo)), cut - 3)
            xe = max(xe, xs + 3)                        # one that was gone before the drawing begins keeps a stump
            c.case(i, xs, ty, max(xe, cut) if xe > cut else xe, ty, cls="ln")
            c.line(xs, ty, min(xe, cut), ty, "trace", max(.55, pitch * fill[0]))
            if xe > cut:
                c.line(cut, ty, max(xe, cut + 3), ty, "alert", pitch * fill[1])
            c.end()
            q += 1
        spans.append((name, a, y + q * pitch, len(ids)))
        q += d.get("space", 0) / pitch
    return cut, at, spans, y + q * pitch


def label(c, d, name, n, x, ya, yb, w, taken, big=17):
    """the number of a group and its words, beside its threads"""
    st = d["states"][name]
    room = lambda extra: wrap(st["label"], w - extra, L, 500)
    num = text_width(str(n), big, 600)
    beside = big > 17  # a large number has its words to the right of it
    lines = room(num + 9) if beside else room(0)
    h = max(big * .8, 14.5 * len(lines) - 3) if beside else 16 + 14 * len(lines)
    y = max((ya + yb) / 2 - h / 2, taken)
    c.text(x, y + (h / 2 + big * .36 if beside else 14), str(n), big, 600, "alert" if st["style"] == "alert" else "ink")
    for q, s in enumerate(lines):
        c.text(x + (num + 9 if beside else 0), y + (h / 2 - 7.25 * len(lines) + 11.2 if beside else 29) + (14.5 if beside else 14) * q, s, weight=500)
    return y + h + 5


def ahead(c, d, x0, x1, y, pitch):
    """the days that have not come: a thread to each, and an upright mark where it will end"""
    a, span = d["ahead"], d["ahead"]["span"]
    at = lambda t: x0 + t / span * (x1 - x0)
    days = sorted(a["days"])
    end = y + pitch * len(days)
    for t, s in a["years"]:
        c.line(at(t), y - 4, at(t), end + 3, "line2", .8)
    for q, t in enumerate(days):
        ty = y + (q + .5) * pitch
        c.line(x0, ty, at(t), ty, "trace", max(.55, pitch * .42))
        c.line(at(t), ty - max(2, pitch * .62), at(t), ty + max(2, pitch * .62), "ink", 2)
    return at, end


def lastday(c, d):
    check_cases(d)
    n, wide = len(d["cases"]), not c.narrow
    need(sorted({e["state"] for e in d["cases"]}) <= sorted(d["order"]), "a state is not drawn")
    left = 452 if wide else c.w
    lab = 118 if wide else 112
    x0, x1 = 1, left - lab - 10
    y = 0
    for t in wrap(d["lead"], left - 8, N, 600):
        c.text(0, y + 11, t, "name", 600)
        y += 16.5
    for t in wrap(d["scope"], left - 8, S):
        c.text(0, y + 10, t, "small", color="body")
        y += 13.5
    head = y
    y += 27
    pitch = d["pitch"][0 if wide else 1]
    cut, at, spans, end = threads(c, d, x0, x1, y, pitch)
    c.rect(cut - 1.4, y - 7, 2.8, end - y + 11, "ink")
    c.text(cut, y - 12, d["cut_label"], weight=600, anchor="middle")
    c.text(x1, y - 12, d["after_label"] if wide else d["after_short"], "small", color="alert", anchor="end")
    if wide:
        c.text(x0, y - 12, d["before_label"], "small", color="muted")
    low, top = y - 6, y - 4
    for name, a, b, k in spans:
        if name in d["inside"]:  # in the white field beside the line, where these threads are missing
            top = label(c, d, name, k, cut + 13, a, b, x1 - cut - 16, top, d["big"][name]) - 2
        else:
            low = label(c, d, name, k, x1 + 12, a, b, lab - 4, low)
    base = max(end, low - 6) + 4
    c.line(x0, end + 4, x1, end + 4, "line2", .8)
    for m, s in d["ticks"]:
        c.line(at(m), end + 4, at(m), end + 8, "line2", .8)
        w = text_width(s, S)
        c.text(min(max(at(m), x0 + w / 2), x1 - w / 2), end + 19, s, "small", color="muted", anchor="middle")
    base = max(base, end + 24)
    # ---- the other half
    a = d["ahead"]
    if wide:
        xa, xb, y2 = left + 26, c.w - 2, 0
        c.line(left + 8, 0, left + 8, base, "line")
    else:
        xa, xb, y2 = 1, c.w - 2, base + 14
        c.line(0, y2 - 6, c.w, y2 - 6, "line")
        y2 += 4
    for t in wrap(a["lead"], xb - xa, N, 600):
        c.text(xa, y2 + 11, t, "name", 600)
        y2 += 16.5
    for t in wrap(a["scope"], xb - xa, S):
        c.text(xa, y2 + 10, t, "small", color="body")
        y2 += 13.5
    y2 = max(y2 + 27, y) if wide else y2 + 27
    words = 27 + 14.5 * len(wrap(a["words"], xb - xa, L, 500)) + 13 * len(wrap(a["also"], xb - xa, S))
    step = min(6, (end + 24 - y2 - words - 14) / len(a["days"])) if wide else 2.6
    at2, e2 = ahead(c, d, xa, xb, y2, step)
    c.text(xa, y2 - 12, a["today"], "small", color="muted")
    for i, (t, s) in enumerate(a["years"]):
        stop = a["years"][i + 1][0] if i + 1 < len(a["years"]) else a["span"]
        c.text((at2(t) + at2(stop)) / 2, y2 - 12, s, weight=600, anchor="middle")
    ye = e2 + 14
    kw = c.text(xa, ye + 17, a["number"], 24, 600, "alert")
    c.text(xa + kw + 7, ye + 17, a["interval"], weight=500, color="body")
    ye += 27
    for s in wrap(a["words"], xb - xa, L, 500):
        c.text(xa, ye + 8, s, weight=500)
        ye += 14.5
    for s in wrap(a["also"], xb - xa, S):
        c.text(xa, ye + 9, s, "small", color="muted")
        ye += 13
    c.h = foot(c, d, max(base, ye + 4) + 8)


def social(c, d, x, y, w, h):
    """the preview image: only the past, large"""
    c.text(x, y + 24, d["social"][0], 25, 600)
    y, h = y + 88, h - 88
    from types import SimpleNamespace
    pitch = h / len(d["cases"])
    lab = 330
    cut, at, spans, end = threads(c, {**d, "space": 0}, x, x + w - lab, y, pitch, (1.1, 1.1))
    c.rect(cut - 3.5, y - 8, 7, h + 14, "ink")
    c.text(cut, y - 18, d["cut_label"], 25, 600, anchor="middle")
    low = 0
    for name, a, b, k in spans:
        s = d["states"][name].get("social")
        if s:
            ym = low = max((a + b) / 2, low + 46)
            kw = c.text(x + w - lab + 22, ym + 14, str(k), 40, 600, "alert" if d["states"][name]["style"] == "alert" else "ink")
            c.text(x + w - lab + 34 + kw, ym + 11, s, 25, 500)


def register():
    from kit import render, social as pic
    from kit.figures import signature, templates
    for t in (signature.KINDS, templates.KINDS):
        t["lastday"] = lastday
    signature.EXPLORE.add("lastday")
    render.EXPLORE.add("lastday")
    pic.KINDS["lastday"] = social
