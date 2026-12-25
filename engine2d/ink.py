"""ink.py - drawn people that really move. Every figure has bones (hip, knees, elbows, neck), feet that stay on the ground, a face, clothes; every place is drawn by program."""
import math, random, functools
import cv2, numpy as np, skia, os
HERE = os.path.dirname(os.path.abspath(__file__)); FONT = HERE + "/fonts/Lilita.ttf"; MARK = HERE + "/fonts/Marker.ttf"
W, H, FPS = 1080, 1920, 30
INK = "#15161d"; PI = math.pi
def col(h, a=1.0):
    h = h.lstrip("#"); return skia.Color(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), max(0, min(255, int(255 * a))))
def mix(a, b, t):
    a, b = a.lstrip("#"), b.lstrip("#"); return "#" + "".join("%02x" % max(0, min(255, round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t))) for i in (0, 2, 4))
def fill(h, a=1.0, blur=0): 
    p = skia.Paint(AntiAlias=True, Color=col(h, a))
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p
def line(h, w, a=1.0, round_=0, blur=0):
    p = skia.Paint(AntiAlias=True, Color=col(h, a), Style=skia.Paint.kStroke_Style, StrokeWidth=w, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
    if round_: p.setPathEffect(skia.CornerPathEffect.Make(round_))
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p
def soft(p, r): p.setPathEffect(skia.CornerPathEffect.Make(r)); return p
def poly(pts, close=True, r=0):
    p = skia.Path(); n = len(pts)
    if r and close:
        for i in range(n):
            a, b, d = pts[i - 1], pts[i], pts[(i + 1) % n]; l1, l2 = math.hypot(a[0] - b[0], a[1] - b[1]) or 1e-6, math.hypot(d[0] - b[0], d[1] - b[1]) or 1e-6; k1, k2 = min(r, l1 / 2) / l1, min(r, l2 / 2) / l2
            q0, q1 = (b[0] + (a[0] - b[0]) * k1, b[1] + (a[1] - b[1]) * k1), (b[0] + (d[0] - b[0]) * k2, b[1] + (d[1] - b[1]) * k2); (p.lineTo if i else p.moveTo)(*q0); p.quadTo(*b, *q1)
        p.close(); return p
    p.moveTo(*pts[0])
    for q in pts[1:]: p.lineTo(*q)
    if close: p.close()
    return p
def body(c, pts, r, f, o): q = poly(pts, True, r); c.drawPath(q, fill(f)); c.drawPath(q, line(INK, o)); return q
def shape(c, pts, f, o=5, r=0, ink=INK, a=1.0):
    p = poly(pts, True, r); c.drawPath(p, fill(f, a))
    if o: c.drawPath(p, line(ink, o, a))
def oval(c, x, y, rx, ry, f, o=5, ink=INK, a=1.0):
    r = skia.Rect.MakeLTRB(x - rx, y - ry, x + rx, y + ry); c.drawOval(r, fill(f, a))
    if o: c.drawOval(r, line(ink, o, a))
def rect(c, x, y, w, h, f, o=5, r=0, ink=INK, a=1.0):
    q = skia.Rect.MakeXYWH(x, y, w, h); c.drawRoundRect(q, r, r, fill(f, a))
    if o: c.drawRoundRect(q, r, r, line(ink, o, a))
def grad(c, box, stops, vertical=True, a=1.0):
    x, y, w, h = box; p = skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([(x, y), (x, y + h) if vertical else (x + w, y)], [col(s[1], (s[2] if len(s) > 2 else 1) * a) for s in stops], [s[0] for s in stops])); c.drawRect(skia.Rect.MakeXYWH(x, y, w, h), p)
def glow(c, x, y, r, h, a=0.6, add=True, inner=0.0):
    p = skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial((x, y), r, [col(h, a), col(h, a * 0.45), col(h, 0)], [inner, 0.45, 1]))
    if add: p.setBlendMode(skia.BlendMode.kScreen)
    c.drawCircle(x, y, r, p)
def shade(c, x, y, rx, ry, a=0.35, h="#0a0b12"):
    c.save(); c.translate(x, y); c.scale(1, ry / rx); c.drawCircle(0, 0, rx, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial((0, 0), rx, [col(h, a), col(h, a * 0.7), col(h, 0)], [0, 0.5, 1]))); c.restore()
_F = {}
def font(size, path=FONT):
    if path not in _F: _F[path] = skia.Typeface.MakeFromFile(path)
    f = skia.Font(_F[path], size); f.setSubpixel(True); return f
def text(c, s, x, y, size, f="#ffffff", o=0, ink=INK, a=1.0, center=True, rot=0, path=FONT):
    ft = font(size, path); w = ft.measureText(s); c.save(); c.translate(x, y); c.rotate(rot); x0 = -w / 2 if center else 0
    if o: c.drawString(s, x0, 0, ft, line(ink, o, a))
    c.drawString(s, x0, 0, ft, fill(f, a)); c.restore(); return w
# ---------------------------------------------------------------- time
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ss(x): x = clamp(x); return x * x * (3 - 2 * x)
def out(x): x = clamp(x); return 1 - (1 - x) ** 3
def inn(x): x = clamp(x); return x ** 3
def back(x): x = clamp(x); return 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2
def lin(x): return clamp(x)
def lerp(a, b, u):
    if isinstance(a, dict): return {k: lerp(a[k], b[k], u) if k in b else a[k] for k in a} | {k: b[k] for k in b if k not in a}
    if isinstance(a, (tuple, list)): return tuple(lerp(x, y, u) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and not isinstance(a, bool): return a + (b - a) * u
    return a if u < 0.5 else b
def kf(t, keys):
    """keys: (time, value[, how it gets there])"""
    if t <= keys[0][0]: return keys[0][1]
    for k0, k1 in zip(keys, keys[1:]):
        if t < k1[0]: return lerp(k0[1], k1[1], (k1[2] if len(k1) > 2 else ss)((t - k0[0]) / max(1e-6, k1[0] - k0[0])))
    return keys[-1][1]
def wob(t, s=0, f=1.0): return math.sin(t * 2 * PI * f * 0.37 + s * 1.7) * 0.6 + math.sin(t * 2 * PI * f * 0.61 + s * 3.1) * 0.4
# ---------------------------------------------------------------- bones. A pose is in body heights, the person looks to the right, the ground is y = 0
TH, SH, UA, FA, TO, HR = 0.205, 0.205, 0.145, 0.145, 0.265, 0.135
def pose(**k): return dict(x=0.0, y=0.0, lean=0.0, tilt=0.0, la=(-0.12, 0.25), ra=(0.12, 0.25), lf=(-0.055, 0.0), rf=(0.055, 0.0), lt=0.0, rt=0.0, spin=0.0) | k
def breathe(t, s=0, **k):
    b = math.sin(t * 2.1 + s); p = pose(**k); p["y"] += 0.004 * b
    for q, z in (("la", -1), ("ra", 1)):
        if len(p[q]) == 2: p[q] = (p[q][0] + z * 0.02 * b, p[q][1])
    return p
STEP = 0.30
def walk(ph, s=STEP, lift=0.065, swing=0.55, **k):
    def foot(p):
        p %= 1.0
        if p < 0.55: return (s / 2 - s * p / 0.55, 0.0, 0.0 if p < 0.40 else 0.5 * (p - 0.40) / 0.15)
        q = (p - 0.55) / 0.45; return (-s / 2 + s * ss(q), -lift * math.sin(PI * q) ** 0.8, 0.5 * (1 - q) - 0.35 * math.sin(PI * q) if q < 0.8 else -0.2 * (1 - q) / 0.2)
    a, b = foot(ph), foot(ph + 0.5); w = math.sin(2 * PI * ph)
    return pose(y=0.012 * math.cos(4 * PI * ph), lean=0.07, tilt=-0.03, lf=a[:2], lt=a[2], rf=b[:2], rt=b[2], la=(-swing * math.cos(2 * PI * ph), 0.35), ra=(swing * math.cos(2 * PI * ph), 0.35)) | k
def walked(ph, h, s=STEP): return ph * s / 0.55 * h           # how far the body is after this many steps, so the feet do not slide
def run(ph, s=0.46, **k):
    def foot(p):
        p %= 1.0
        if p < 0.36: return (s / 2 - s * p / 0.36, 0.0, 0.7 * max(0, p - 0.2) / 0.16)
        q = (p - 0.36) / 0.64; return (-s / 2 + s * ss(q), -0.20 * math.sin(PI * q) ** 0.9 * (1.25 - 0.5 * q), 0.9 * (1 - q))
    a, b = foot(ph), foot(ph + 0.5)
    return pose(y=-0.02 + 0.028 * math.cos(4 * PI * ph + 0.6), lean=0.30, tilt=-0.18, lf=a[:2], lt=a[2], rf=b[:2], rt=b[2], la=(-0.95 * math.cos(2 * PI * ph), 1.55), ra=(0.95 * math.cos(2 * PI * ph), 1.55)) | k
def ran(ph, h, s=0.46): return ph * s / 0.36 * h
def flail(t, s=0, k=1.0): return pose(la=(-1.9 + 0.7 * math.sin(t * 13 + s), 0.5 + 0.5 * math.sin(t * 17 + s)), ra=(2.1 + 0.7 * math.sin(t * 12 + s + 2), 0.5 + 0.5 * math.sin(t * 15 + s)), lf=(-0.16 + 0.10 * math.sin(t * 11 + s), -0.06 + 0.08 * math.sin(t * 14 + s)), rf=(0.17 + 0.10 * math.sin(t * 12 + s + 2.5), -0.10 + 0.08 * math.cos(t * 13 + s)), lt=0.5, rt=0.3, lean=0.12 * math.sin(t * 7 + s), tilt=0.15 * math.sin(t * 6 + s + 1))
def knee(a, b, l1, l2, sgn):
    dx, dy = b[0] - a[0], b[1] - a[1]; d = min(math.hypot(dx, dy), (l1 + l2) * 0.999) or 1e-6; m = (l1 * l1 - l2 * l2 + d * d) / (2 * d); h = math.sqrt(max(0, l1 * l1 - m * m)); k = 1 / (math.hypot(dx, dy) or 1e-6)
    return (a[0] + (dx * m + sgn * dy * h) * k, a[1] + (dy * m - sgn * dx * h) * k), (a[0] + dx * k * d, a[1] + dy * k * d)
def joints(p, legs=1.0, arms=1.0):
    hip = (p["x"], -(TH + SH) * 0.985 * legs - 0.036 + p["y"]); L = p["lean"]; up = (math.sin(L), -math.cos(L)); neck = (hip[0] + up[0] * TO, hip[1] + up[1] * TO); sho = (hip[0] + up[0] * TO * 0.86, hip[1] + up[1] * TO * 0.86); j = {"hip": hip, "neck": neck, "sho": sho}
    for s, off in (("l", -1), ("r", 1)):
        hp = (hip[0] + off * 0.032, hip[1]); f = p[s + "f"]; k, f2 = knee(hp, (f[0], f[1] - 0.036), TH * legs, SH * legs, 1); j[s + "hp"], j[s + "k"], j[s + "f"] = hp, k, f2
        sp = (sho[0] + off * 0.062 * math.cos(L), sho[1] + off * 0.062 * math.sin(L)); a = p[s + "a"]
        if len(a) == 3: e, hd = knee(sp, (a[0], a[1]), UA * arms, FA * arms, a[2])                         # the hand is told where to be
        else: a1, a2 = a[0] + L * 0.4, a[0] + a[1] + L * 0.4; e = (sp[0] + UA * arms * math.sin(a1), sp[1] + UA * arms * math.cos(a1)); hd = (e[0] + FA * arms * math.sin(a2), e[1] + FA * arms * math.cos(a2))
        j[s + "s"], j[s + "e"], j[s + "h"] = sp, e, hd
    tl = L * 0.5 + p["tilt"]; j["tilt"] = tl; j["head"] = (neck[0] + math.sin(tl) * HR * 1.02, neck[1] - math.cos(tl) * HR * 1.02); return j
def limb(c, pts, w, f, o, bend=0.55):
    a, m, b = pts; p = skia.Path(); p.moveTo(*a); e1 = (a[0] + (m[0] - a[0]) * (1 - bend * 0.5), a[1] + (m[1] - a[1]) * (1 - bend * 0.5)); e2 = (m[0] + (b[0] - m[0]) * bend * 0.5, m[1] + (b[1] - m[1]) * bend * 0.5); p.lineTo(*e1); p.quadTo(*m, *e2); p.lineTo(*b)
    if o: c.drawPath(p, line(INK, w + 2 * o))
    c.drawPath(p, line(f, w))
# ---------------------------------------------------------------- faces and heads (radius 1)
def face(c, look, o):
    tr = look.get("turn", 0.6); lx, ly = look.get("lx", 0.0), look.get("ly", 0.0); mood = look.get("mood", "calm"); op = look.get("open", 1.0); cx = tr * 0.40; sp = 0.36 * (1 - 0.22 * abs(tr)); y = 0.10 + look.get("low", 0)
    big = {"scared": 1.35, "shock": 1.5, "sad": 1.0, "calm": 1.0, "angry": 1.0, "happy": 1.0, "grit": 1.0, "smug": 1.0}.get(mood, 1.0)
    for s in (-1, 1):
        ex = cx + s * sp; k = (1 - 0.28 * abs(tr)) if s * tr > 0.05 else 1.0; rx, ry = 0.215 * k * big, 0.27 * big
        if op < 0.18: c.drawLine(ex - rx * 0.8, y, ex + rx * 0.8, y, line(INK, 0.085)); continue
        if mood == "happy": q = skia.Path(); q.moveTo(ex - rx * 0.8, y + 0.08); q.quadTo(ex, y - 0.24, ex + rx * 0.8, y + 0.08); c.drawPath(q, line(INK, 0.09)); continue
        r = skia.Rect.MakeLTRB(ex - rx, y - ry * op, ex + rx, y + ry * op); c.drawOval(r, fill("#ffffff")); c.drawOval(r, line(INK, 0.06)); c.save(); c.clipPath(skia.Path().addOval(r), True); pr = 0.125 / (1.0 if big < 1.2 else 1.45); px, py = ex + lx * rx * 0.55 + tr * 0.03, y + ly * ry * 0.5; c.drawCircle(px, py, pr, fill(INK)); c.drawCircle(px + pr * 0.35, py - pr * 0.4, pr * 0.32, fill("#ffffff"))
        if mood in ("angry", "smug", "grit"): c.drawRect(skia.Rect.MakeLTRB(ex - rx * 1.2, y - ry * 1.2, ex + rx * 1.2, y - ry * 0.35), fill(look.get("skin", "#fffaf0")))
        c.restore()
        if mood in ("angry", "smug", "grit"): c.drawLine(ex - rx, y - ry * 0.35 - (0.0 if s > 0 else 0), ex + rx, y - ry * 0.35, line(INK, 0.06))
    m = look.get("mouth") or {"scared": "wave", "shock": "o", "sad": "frown", "angry": "frown", "happy": "smile", "grit": "grit", "smug": "smirk"}.get(mood, "line"); mx, my = cx + 0.02, 0.60 + look.get("low", 0); q = skia.Path(); tk = look.get("talk", 0)
    if tk > 0.12: r = skia.Rect.MakeLTRB(mx - 0.15 - 0.05 * tk, my - 0.07 - 0.13 * tk, mx + 0.15 + 0.05 * tk, my + 0.05 + 0.17 * tk); c.drawOval(r, fill("#5a1420")); c.drawOval(r, line(INK, 0.06)); return
    if m == "puff":
        for z in (-1, 1): r = skia.Rect.MakeLTRB(mx + z * 0.42 - 0.31, my - 0.30, mx + z * 0.42 + 0.31, my + 0.27); c.drawOval(r, fill(mix(look.get("skin", "#fffaf0"), "#ff9aa0", .30))); c.drawArc(r, 100 if z < 0 else -80, 160, False, line(INK, 0.055))
        c.drawCircle(mx, my, 0.085, fill("#5a1420")); c.drawCircle(mx, my, 0.085, line(INK, 0.05)); return
    if m == "line": q.moveTo(mx - 0.15, my); q.lineTo(mx + 0.15, my)
    elif m == "smile": q.moveTo(mx - 0.24, my - 0.05); q.quadTo(mx, my + 0.24, mx + 0.24, my - 0.05)
    elif m == "smirk": q.moveTo(mx - 0.16, my + 0.03); q.quadTo(mx + 0.12, my + 0.12, mx + 0.26, my - 0.10)
    elif m == "frown": q.moveTo(mx - 0.20, my + 0.10); q.quadTo(mx, my - 0.12, mx + 0.20, my + 0.10)
    elif m == "wave": q.moveTo(mx - 0.24, my + 0.04); q.quadTo(mx - 0.12, my - 0.11, mx, my + 0.02); q.quadTo(mx + 0.12, my + 0.13, mx + 0.24, my)
    elif m == "o": r = skia.Rect.MakeLTRB(mx - 0.14, my - 0.13, mx + 0.14, my + 0.20); c.drawOval(r, fill("#5a1420")); c.drawOval(r, line(INK, 0.06)); return
    elif m == "grin":
        g = look.get("grin", 1.0); w_ = 0.18 + 0.42 * g; y0 = my - 0.04 - 0.16 * g; q.moveTo(mx - w_, y0); q.quadTo(mx, my + 0.16 + 0.10 * g, mx + w_, y0); q.quadTo(mx, my + 0.26 + 0.62 * g, mx - w_, y0); q.close(); c.drawPath(q, fill("#ffffff")); c.save(); c.clipPath(q, True)
        for z in range(-5, 6): c.drawLine(mx + z * w_ / 4.6, my - 0.5, mx + z * w_ / 5.2, my + 0.9, line(INK, 0.032))
        c.restore(); c.drawPath(q, line(INK, 0.06)); return
    elif m == "grit": r = skia.Rect.MakeLTRB(mx - 0.24, my - 0.09, mx + 0.24, my + 0.10); c.drawRoundRect(r, 0.07, 0.07, fill("#ffffff")); c.drawRoundRect(r, 0.07, 0.07, line(INK, 0.06)); [c.drawLine(mx + z, my - 0.09, mx + z, my + 0.10, line(INK, 0.04)) for z in (-0.11, 0.0, 0.11)]; return
    c.drawPath(q, line(INK, 0.08))
def brows(c, look):
    tr = look.get("turn", 0.6); mood = look.get("mood", "calm"); big = {"scared": 1.35, "shock": 1.5}.get(mood, 1.0); cx = tr * 0.40; sp = 0.36 * (1 - 0.22 * abs(tr)); y = 0.10 + look.get("low", 0)
    if mood == "happy": return
    g, up = {"scared": (0.30, 0.06), "shock": (0.06, 0.16), "sad": (0.32, 0.0), "angry": (-0.30, -0.12), "grit": (-0.26, -0.10), "smug": (0, 0.05), "calm": (0.04, 0.0)}.get(mood, (0, 0))
    for s in (-1, 1):
        k = (1 - 0.28 * abs(tr)) if s * tr > 0.05 else 1.0; ex = cx + s * sp; by = y - 0.27 * big - 0.13 - up + (-0.07 * s if mood == "smug" else 0); c.drawLine(ex - 0.20 * k, by - s * g * 0.5, ex + 0.20 * k, by + s * g * 0.5, line(look["brow"], 0.10))
def santahat(c, o, tr=0.0, w=0.0):
    """A red hat with a white edge; units are head radii, the head is a circle around 0, 0."""
    x = tr * .10; body(c, [(p + x, q) for p, q in ((-1.02, -.55), (-.98, -1.10), (-.62, -1.72), (.05, -2.06), (.80, -1.98), (1.36, -1.52), (1.62 + w, -.92 - w), (1.40 + w, -.86 - w), (1.05, -1.22), (.86, -1.20), (.98, -.60))], .16, "#d8362f", o)
    c.drawPath(poly([(p + x, q) for p, q in ((-.66, -1.28), (-.10, -1.60), (.50, -1.60))], False, .2), line("#a02420", .09)); body(c, [(p + x, q) for p, q in ((-1.22, -.40), (-1.20, -.84), (-.40, -1.02), (.50, -1.02), (1.18, -.86), (1.20, -.44), (.46, -.60), (-.42, -.60))], .20, "#fffaf0", o)
    c.drawCircle(1.52 + x + w, -.74 - w, .27, fill("#fffaf0")); c.drawCircle(1.52 + x + w, -.74 - w, .27, line(INK, o))
HATS = {}
def head(c, who, look, o):
    """o: thickness of the outline in head radii"""
    sk = who.get("skin", "#fffaf0"); hr = who.get("hair", "#6b3f26"); st = who.get("top", "mop"); tr = look.get("turn", 0.6); look = {"skin": sk, "brow": mix(hr, INK, 0.45)} | look; L = line(INK, o, 1, 0.10)
    def blob(pts, f, r=0.12): body(c, [(x + tr * 0.10, y) for x, y in pts], r, f, o)
    if st == "long": blob([(-1.12, -0.3), (-0.7, -1.1), (0.4, -1.2), (1.05, -0.5), (1.12, 0.9), (0.8, 1.5), (-0.9, 1.55), (-1.2, 0.8)], hr, 0.4)
    if st == "pig": 
        for s in (-1, 1): c.save(); c.translate(s * 1.05 - tr * 0.1, -0.15); c.rotate(s * -28 + look.get("wind", 0) * 10); r = skia.Rect.MakeLTRB(-0.30, -0.1, 0.30, 1.15); c.drawOval(r, fill(hr)); c.drawOval(r, line(INK, o)); c.restore()
    c.drawCircle(0, 0, 1, fill(sk)); c.save(); c.clipPath(skia.Path().addCircle(0, 0, 1), True); c.drawCircle(0.30 * (1 if tr >= 0 else -1), -0.22, 1.12, line(mix(sk, "#8f93ad", 0.42), 0.34)); c.restore(); c.drawCircle(0, 0, 1, line(INK, o))
    if st != "helmet": face(c, look, o)
    if st == "cap": brows(c, look | {"low": look.get("low", 0) + 0.06})
    w = look.get("wind", 0) * 0.12
    if st in ("mop", "pig", "long"):
        blob([(-1.05, 0.18), (-1.13, -0.35), (-0.98 - w, -0.92), (-0.72 - w * 2, -1.20), (-0.60 - w, -1.02), (-0.28 - w * 3, -1.42), (-0.10 - w, -1.12), (0.28 - w * 3, -1.36), (0.38 - w, -1.05), (0.80 - w * 2, -1.12), (0.78, -0.86), (1.02, -0.50), (1.02, -0.12), (0.80, -0.40), (0.62, -0.10), (0.36, -0.44), (0.12, -0.14), (-0.16, -0.46), (-0.42, -0.10), (-0.64, -0.36), (-0.82, 0.10)] if st == "mop" else [(-1.08, 0.25), (-1.10, -0.45), (-0.70, -1.02), (0, -1.18), (0.72, -1.0), (1.06, -0.42), (1.02, 0.1), (0.7, -0.35), (0.1, -0.52), (-0.55, -0.30)], hr, 0.10 if st == "mop" else 0.3)
    if st == "bald": blob([(-1.03, 0.1), (-1.12, -0.25), (-0.95, -0.45), (-0.80, -0.05)], hr)
    if st == "bun": blob([(-0.3, -1.05), (-0.42, -1.45), (0, -1.68), (0.42, -1.42), (0.3, -1.05)], hr, 0.3); blob([(-1.06, 0.2), (-1.08, -0.45), (-0.6, -1.05), (0.1, -1.14), (0.76, -0.94), (1.04, -0.4), (0.98, 0), (0.55, -0.55), (-0.3, -0.62), (-0.8, -0.2)], hr, 0.3)
    if st == "cap" or who.get("cap"):
        k = who.get("cap") or "#4c5a6e"; blob([(-1.02, 0.15), (-1.08, -0.35), (-0.88, -0.32), (-0.80, 0.05)], hr); blob([(-1.18, -0.42), (-1.22, -0.86), (-0.62, -1.34), (0.25, -1.36), (0.92, -0.98), (1.06, -0.52)], k, 0.35); blob([(0.10, -0.60), (1.06, -0.62), (1.62, -0.40), (1.58, -0.26), (0.80, -0.36), (0.05, -0.40)], mix(k, INK, 0.25), 0.14)
    if st == "bowler": blob([(-0.62, -0.74), (-0.60, -1.35), (-0.25, -1.62), (0.28, -1.62), (0.62, -1.34), (0.64, -0.74)], "#2a2730", 0.25); blob([(-1.0, -0.66), (-0.95, -0.86), (0.95, -0.86), (1.0, -0.66)], "#2a2730", 0.1); c.drawRect(skia.Rect.MakeLTRB(-0.58 + tr * .1, -1.02, 0.60 + tr * .1, -0.88), fill("#a03a3a"))
    if who.get("beard"):
        b = who["beard"]; x = tr * 0.40; blob([(x - 0.52 - tr * .1, 0.42), (x - 0.2 - tr * .1, 0.30), (x - tr * .1, 0.40), (x + 0.2 - tr * .1, 0.30), (x + 0.50 - tr * .1, 0.44), (x + 0.42 - tr * .1, 0.58), (x - tr * .1, 0.50), (x - 0.44 - tr * .1, 0.60)], b, 0.12)
    if st == "chef": blob([(-1.0, 0.1), (-1.06, -0.40), (-0.86, -0.45), (-0.76, 0.0)], hr); blob([(-0.92, -0.46), (-1.02, -0.90), (-1.30, -1.30), (-0.95, -1.78), (-0.35, -1.72), (0.05, -2.02), (0.55, -1.72), (1.12, -1.70), (1.28, -1.22), (0.98, -0.88), (0.92, -0.46)], "#fffdf6", 0.30); c.drawLine(-0.9 + tr * .1, -0.80, 0.9 + tr * .1, -0.80, line(mix("#fffdf6", INK, .25), 0.05))
    if who.get("glasses"):
        for z in (-1, 1): c.drawCircle(tr * 0.40 + z * 0.34, 0.10, 0.36, line(INK, 0.075))
        c.drawLine(tr * 0.40 - 0.02, 0.08, tr * 0.40 + 0.02, 0.08, line(INK, 0.075))
    if st == "helmet":
        k = "#8d99ab"; c.save(); c.clipPath(skia.Path().addCircle(0, 0, 1), True); c.drawRect(skia.Rect.MakeLTRB(-1.1, -0.5, 1.1, 0.24), fill("#20232e")); c.restore(); x = tr * 0.40
        op = look.get("open", 1.0)
        for s in (-1, 1): c.drawOval(skia.Rect.MakeLTRB(x + s * 0.34 - 0.17, 0.02 - 0.075 * op, x + s * 0.34 + 0.17, 0.02 + 0.075 * op), fill("#ffe9a8"))
        blob([(-1.18, -0.02), (-1.10, -0.50), (-0.86, -1.05), (-0.28, -1.50), (0.0, -1.95), (0.28, -1.50), (0.86, -1.05), (1.10, -0.50), (1.18, -0.02), (0.6, -0.16), (-0.6, -0.16)], k, 0.14); c.drawLine(-1.0 + tr * .1, -0.50, 1.0 + tr * .1, -0.50, line("#d9a441", 0.13)); b = "#6d5a4a"; blob([(x - 0.66 - tr * .1, 0.62), (x - 0.30 - tr * .1, 0.30), (x - tr * .1, 0.42), (x + 0.30 - tr * .1, 0.30), (x + 0.66 - tr * .1, 0.62), (x + 0.2 - tr * .1, 0.60), (x - tr * .1, 0.54), (x - 0.2 - tr * .1, 0.60)], b, 0.10)
    if st != "helmet" and st != "cap": brows(c, look)
    if who.get("santa"): santahat(c, o, tr, look.get("wind", 0))
    if who.get("hat"): HATS.get(who["hat"], lambda *q: None)(c, o, tr, who)
    if look.get("sweat"): u = look["sweat"]; q = skia.Path(); q.moveTo(-0.95, -0.55 + u * 0.5); q.quadTo(-1.18, -0.15 + u * 0.5, -0.95, -0.08 + u * 0.5); q.quadTo(-0.74, -0.15 + u * 0.5, -0.95, -0.55 + u * 0.5); c.drawPath(q, fill("#8fd3ef")); c.drawPath(q, line(INK, 0.05))
    if look.get("tear"): u = look["tear"]; c.drawCircle(tr * 0.4 - 0.32, 0.35 + u * 0.6, 0.10, fill("#8fd3ef")); c.drawCircle(tr * 0.4 - 0.32, 0.35 + u * 0.6, 0.10, line(INK, 0.04))
# ---------------------------------------------------------------- the whole person
WHO = {
    "milo": dict(top="mop", hair="#6b3f26", shirt="#f0812b", pants="#53627c", shoe="#c8413a", hood=True, legs=0.93),
    "dad": dict(top="cap", hair="#4a2f20", cap="#5d6f86", beard="#4a2f20", shirt="#7d8a6a", pants="#4b4a55", shoe="#5b3a28", coat=True, wide=1.12),
    "sis": dict(top="pig", hair="#8a4f2c", shirt="#f2c23a", pants="#fffaf0", shoe="#7a5bb0", dress=True, legs=0.85),
    "guard": dict(top="helmet", shirt="#47566e", pants="#2c3140", shoe="#20222c", coat=True, belt="#d9a441", wide=1.22, glove="#d8dde6"),
    "lord": dict(top="bowler", hair="#3a2c2c", shirt="#7a3f5e", pants="#3a2c3a", shoe="#241a22", fur=True, wide=2.1, skin="#ffeedd"),
    "baker": dict(top="chef", hair="#7a4a2a", beard="#7a4a2a", shirt="#c98a5a", pants="#6b5a4c", shoe="#3c2f28", apron=True, wide=1.7, skin="#ffeedd"),
    "teacher": dict(top="bun", hair="#8f8a96", shirt="#4f6f7a", pants="#3f3a4c", shoe="#2c2836", dress=True, glasses=True),
    "papa": dict(top="mop", hair="#59412f", beard="#59412f", shirt="#8a7a5a", pants="#4f4a55", shoe="#3c2f28"), "mama": dict(top="long", hair="#5a3528", shirt="#b0685a", pants="#5a4a63", shoe="#3c2f38", dress=True),
    "son": dict(top="mop", hair="#59412f", shirt="#6b8fa8", pants="#5c5a66", shoe="#403a44"), "tot": dict(top="pig", hair="#5a3528", shirt="#e8a0b0", pants="#fffaf0", shoe="#a05a6a", dress=True, legs=0.85),
    "man": dict(top="bald", hair="#8a8a90", beard="#8a8a90", shirt="#6f93a8", pants="#5d5148", shoe="#3c2f28"),
    "woman": dict(top="bun", hair="#a65b35", shirt="#a86f86", pants="#5a4a63", shoe="#3c2f38", dress=True),
    "boy": dict(top="mop", hair="#2f2a33", shirt="#7fa08a", pants="#5c5a66", shoe="#403a44"), "girl": dict(top="long", hair="#caa04e", shirt="#8f86b8", pants="#fffaf0", shoe="#4a4058", dress=True)}
def person(c, who, x, y, h, p, look=None, flip=False, o=None, ground=True, item=None, spin=0.0, bare=None):
    """who stands with the feet at x, y and is h tall. spin turns the whole body around its middle."""
    w = WHO[who] if isinstance(who, str) else who; look = dict(look or {}); o = (o or max(2.2, h * 0.0085)) / h; k = w.get("wide", 1.0); j = joints(p, w.get("legs", 1.0), w.get("arms", 1.0))
    if ground: shade(c, x + (p["x"] + 0.01) * h * (-1 if flip else 1), y + 0.004 * h, h * 0.23 * k ** 0.5, h * 0.045, 0.42)
    c.save(); c.translate(x, y); c.scale(-h if flip else h, h)
    if spin: c.translate(0, -0.52); c.rotate(math.degrees(spin)); c.translate(0, 0.52)
    lw, aw = 0.062 * min(k, 1.25) ** 0.25, 0.052 * k ** 0.4; sleeve = w["shirt"]; gl = w.get("glove", w.get("skin", "#fffaf0")); dark = lambda q: mix(q, "#1b1d33", 0.28)
    def shoe(s, f):
        fx, fy = j[s + "f"]; t = p[s + "t"]; c.save(); c.translate(fx, fy); c.rotate(math.degrees(t)); b = bare == s or bare == "both"; body(c, [(-0.046, 0.036), (-0.050, -0.012), (-0.020, -0.040), (0.030, -0.036), (0.052, -0.012), (0.098, 0.004), (0.104, 0.036)], 0.026, "#fffaf0" if b else f, o); c.restore()
    def arm(s, f): limb(c, (j[s + "s"], j[s + "e"], j[s + "h"]), aw, f, o); hx, hy = j[s + "h"]; c.drawCircle(hx, hy, aw * 0.66, fill(gl)); c.drawCircle(hx, hy, aw * 0.66, line(INK, o))
    def leg(s, f, g): limb(c, (j[s + "hp"], j[s + "k"], j[s + "f"]), lw, f, o, 0.4); shoe(s, g)
    far, near = ("l", "r"); bare_legs = w.get("dress"); pc = w["pants"]
    if item and item.get("behind"): item["draw"](c, j)
    arm(far, dark(sleeve)); leg(far, dark(pc) if not bare_legs else mix(pc, "#8f93ad", 0.4), dark(w["shoe"])); leg(near, pc, w["shoe"])
    hx, hy = j["hip"]; sx, sy = j["sho"]; nx, ny = j["neck"]; L = p["lean"]; cs, sn = math.cos(L), math.sin(L); at = lambda u, v: (hx + sn * v + cs * u, hy - cs * v + sn * u)            # u across, v up along the back
    top, bot = 0.092 * k, (0.085 * k if not w.get("fur") else 0.115 * k)
    if w.get("hood"): body(c, [at(-0.115, TO * 0.80), at(-0.125, TO * 1.10), at(-0.03, TO * 1.24), at(0.07, TO * 1.12), at(0.07, TO * 0.9)], 0.05, dark(w["shirt"]), o)
    if w.get("coat"): pts = [at(-top, TO * 0.98), at(top, TO * 0.98), at(bot * 1.05, TO * 0.35), (hx + bot * 1.45 + j["rk"][0] * 0.25 - hx * 0.25, hy + 0.17), (hx - bot * 1.45 + j["lk"][0] * 0.25 - hx * 0.25, hy + 0.17), at(-bot * 1.05, TO * 0.35)]
    elif w.get("dress"): pts = [at(-top * .82, TO * 0.98), at(top * .82, TO * 0.98), at(bot * .85, TO * 0.35), (hx + bot * 1.75 + (j["rk"][0] - hx) * 0.4, hy + 0.13), (hx - bot * 1.75 + (j["lk"][0] - hx) * 0.4, hy + 0.13), at(-bot * .85, TO * 0.35)]
    elif w.get("fur"): pts = [at(-top * .6, TO * 1.02), at(top * .6, TO * 1.02), at(bot * 1.35, TO * 0.45), at(bot * 1.3, -0.08), at(0, -0.15), at(-bot * 1.3, -0.08), at(-bot * 1.35, TO * 0.45)]
    else: pts = [at(-top, TO * 0.98), at(top, TO * 0.98), at(bot * 1.03, TO * 0.3), at(bot * 1.05, -0.025), at(-bot * 1.05, -0.025), at(-bot * 1.03, TO * 0.3)]
    rr = 0.10 if w.get("fur") else 0.035; q = poly(pts, True, rr); c.drawPath(q, fill(w["shirt"])); c.save(); c.clipPath(q, True); d2 = poly([at(-top * 2.2, TO * 1.2), at(-top * 0.45, TO * 1.1), at(-bot * 0.5, -0.02), (hx - bot * 0.7, hy + 0.3), (hx - bot * 3, hy + 0.3)]); c.drawPath(d2, fill(dark(w["shirt"]), 0.75)); c.restore(); c.drawPath(q, line(INK, o))
    if w.get("hood"): c.drawLine(*at(0.035, TO * 0.86), *at(0.032, TO * 0.62), line("#fffaf0", 0.010)); c.drawLine(*at(0.068, TO * 0.84), *at(0.070, TO * 0.66), line("#fffaf0", 0.010)); z = poly([at(-0.035, 0.028), at(0.0, 0.085), at(0.072, 0.085), at(0.088, 0.03)], False); c.drawPath(z, line(dark(w["shirt"]), 0.010))
    if w.get("apron"): body(c, [at(-top * .55, TO * .74), at(top * .75, TO * .74), at(bot * 1.0, TO * .30), at(bot * 1.05, -0.10), at(-bot * .85, -0.10), at(-bot * .80, TO * .30)], 0.03, "#fffdf6", o)
    if w.get("belt"): c.drawLine(*at(-bot * 1.02, TO * 0.22), *at(bot * 1.05, TO * 0.22), line(INK, 0.045)); c.drawLine(*at(-bot * 1.0, TO * 0.22), *at(bot * 1.02, TO * 0.22), line("#6b4a34", 0.030)); u = at(bot * 0.35, TO * 0.22); c.drawRect(skia.Rect.MakeLTRB(u[0] - 0.022, u[1] - 0.022, u[0] + 0.022, u[1] + 0.022), fill(w["belt"])); c.drawRect(skia.Rect.MakeLTRB(u[0] - 0.022, u[1] - 0.022, u[0] + 0.022, u[1] + 0.022), line(INK, o * .8))
    if w.get("fur"): z = poly([at(-top * .85, TO * 1.0), at(-top * .3, TO * 1.12), at(top * .4, TO * 1.12), at(top * .85, TO * 1.0), at(top * .3, TO * 0.80), at(-top * .3, TO * 0.80)]); body(c, [at(-top * .85, TO * 1.0), at(-top * .3, TO * 1.12), at(top * .4, TO * 1.12), at(top * .85, TO * 1.0), at(top * .3, TO * 0.80), at(-top * .3, TO * 0.80)], 0.05, "#e8dcc8", o)
    c.save(); c.translate(*j["head"]); c.rotate(math.degrees(j["tilt"])); r = HR * w.get("hd", 1.0); c.scale(r, r); head(c, w, look, o / r); c.restore()
    if item and not item.get("behind"): item["draw"](c, j)
    arm(near, sleeve); c.restore(); return j
# ---------------------------------------------------------------- camera, light, film
class Cam:
    def __init__(s, x=0, y=0, z=1.0, rot=0.0, shake=0.0, t=0.0):
        s.x, s.y, s.z, s.rot = x, y, z, rot; s.sx, s.sy = shake * (math.sin(t * 61) + math.sin(t * 97 + 1)) * 0.5, shake * (math.sin(t * 71 + 2) + math.sin(t * 89)) * 0.5
    def on(s, c, d=1.0): z = 1 + (s.z - 1) * d; c.save(); c.translate(W / 2 + s.sx * d, H / 2 + s.sy * d); c.rotate(s.rot * d); c.scale(z, z); c.translate(-W / 2 - s.x * d, -H / 2 - s.y * d)
SMP = skia.SamplingOptions(skia.FilterMode.kLinear)
def picture(w, h, draw, blur=0, k=1.0):
    """A thing that does not change is drawn once."""
    s = skia.Surface(int(w * k), int(h * k)); c = s.getCanvas(); c.clear(0); c.scale(k, k); draw(c); im = s.makeImageSnapshot()
    if blur: s2 = skia.Surface(int(w * k), int(h * k)); s2.getCanvas().drawImage(im, 0, 0, SMP, skia.Paint(ImageFilter=skia.ImageFilters.Blur(blur * k, blur * k, skia.TileMode.kDecal))); im = s2.makeImageSnapshot()
    return im
def put(c, im, x, y, w=None, h=None, a=1.0): w = w or im.width(); h = h or im.height(); c.drawImageRect(im, skia.Rect.MakeXYWH(x, y, w, h), SMP, skia.Paint(AntiAlias=False, Alphaf=a) if a < 1 else None)
@functools.lru_cache(None)
def edge(): return picture(W, H, lambda c: c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Shader=skia.GradientShader.MakeRadial((W / 2, H * 0.46), H * 0.66, [col("#05060c", 0), col("#05060c", 0.04), col("#05060c", 0.50)], [0, 0.52, 1]))), k=0.25)
@functools.lru_cache(None)
def grain():
    r = np.random.default_rng(3); return [cv2.GaussianBlur(r.integers(0, 22, (H, W, 3), np.uint8), (3, 3), 0) if i < 0 else np.repeat(cv2.GaussianBlur(r.integers(0, 9, (H, W), np.uint8), (3, 3), 0)[:, :, None], 3, 2) for i in range(4)]
def caption(c, words, t, hot=(), y=1372, size=104):
    """words: (word, from, to, stop). At most three words stand there; the one that is spoken is bright and a little bigger."""
    groups, g = [], []
    for w in words:
        g.append(w)
        if len(g) == 3 or w[3] or sum(len(x[0]) for x in g) > 13: groups.append(g); g = []
    if g: groups.append(g)
    for i, g in enumerate(groups):
        end = groups[i + 1][0][1] if i + 1 < len(groups) else g[-1][2] + 0.28
        if not (g[0][1] <= t < end): continue
        z = [x[0].upper() for x in g]; f = font(size); gap = size * 0.24; ws = [f.measureText(x) for x in z]; tot = sum(ws) + gap * (len(z) - 1); k = min(1.0, 930 / tot); pop = 0.90 + 0.10 * back((t - g[0][1]) / 0.12); c.save(); c.translate(W / 2, y); c.scale(k * pop, k * pop); x = -tot / 2
        for q, (word, a, b, _) in enumerate(g):
            on = a <= t < (g[q + 1][1] if q + 1 < len(g) else 99); h = hot.get(z[q].lower().strip("'"), None) if hot else None; s = 1.07 if on else 1.0; c.save(); c.translate(x + ws[q] / 2, -size * 0.32); c.scale(s, s); f1 = h or "#ffffff"; f1 = f1 if on else mix(f1, "#a7abc0", 0.45)
            c.drawString(z[q], -ws[q] / 2, size * 0.32 + 7, f, line(INK, 26)); c.drawString(z[q], -ws[q] / 2, size * 0.32, f, line(INK, 22)); c.drawString(z[q], -ws[q] / 2, size * 0.32, f, fill(f1)); c.restore(); x += ws[q] + gap
        c.restore()
