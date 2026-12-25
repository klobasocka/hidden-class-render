"""cover.py - the thumbnail: the hero big and frightened, what he is afraid of behind him, two or three words, the name of the series and the number of the part."""
from film import *
PAL = {"fear": ("#2a1f5a", "#ff5a4a"), "funny": ("#1f7ac8", "#ffe27a"), "happy": ("#1f9a7a", "#ffe27a"), "sad": ("#2a4a7a", "#8fd3ff"), "action": ("#a83a2a", "#ffb04a"), "epic": ("#4a2a8a", "#d8a8ff"), "calm": ("#2a5a8a", "#ffe27a"), "hook": ("#3a2a7a", "#ffb04a"), "rules": ("#8a4a1f", "#ffe27a"), "choice": ("#2a5a8a", "#ffe27a")}
STY = {"horror": "fear", "mystery": "hook", "funny": "funny", "adventure": "action", "sad": "sad", "epic": "epic"}
def words_(c, s, y, f, size=205, wmax=970, rot=-3.0):
    """one or two lines, as big as they can be"""
    w = (s.upper().split() or ["WHAT?"])[:9]; best = None
    for k in range(1, len(w) + 1): a, b = " ".join(w[:k]), " ".join(w[k:]); m = max(font(100).measureText(a), font(100).measureText(b) if b else 0); z = min(size, 100 * wmax / m) * (1 if b else .96); best = (z, a, b) if best is None or z > best[0] + 1 else best
    z, a, b = best; c.save(); c.translate(540, y); c.rotate(rot); y0 = 0
    for l in (a, b):
        if l: text(c, l, 8, y0 + 14, z, INK, z * .24, a=.55); text(c, l, 0, y0, z, f if (b and l is b) or not b else "#ffffff", z * .22); y0 += z * .98
    c.restore(); return y + y0
def cover(st, out, n=None, kind=None):
    d = st.d; C = d.get("cover") or {}; sf = skia.Surface(W, H); c = sf.getCanvas(); m = STY.get(d.get("music"), "hook"); bg, hi_ = PAL[kind or m]; hero = st.find(C.get("id")) or next((a for a in st.actors if a.who), st.actors[0] if st.actors else None); foe = st.find(C.get("with")); foe = foe if foe is not hero else None; th = None if foe else TH.name_of(C.get("with")); foe = foe or (next((a for a in st.actors if a.beast and a is not hero), None) if not th else None); q = next((s for s in st.shots if s["on"] and hero and any(e["a"] is hero for e in s["on"]) and s["mood"] in ("fear", "action")), st.shots[0] if st.shots else {"place": "street", "light": "night"})
    c.save(); c.translate(540, 960); c.scale(1.25, 1.25); c.translate(-540, -1010); put(c, ST.still(q["place"], q["light"], st.seed % 40), X0, Y0, BW, BH); c.restore(); c.drawRect(skia.Rect.MakeWH(W, H), fill(bg, .62)); [c.drawPath(poly([(560, 1080), (560 + 1900 * math.cos(z), 1080 + 1900 * math.sin(z)), (560 + 1900 * math.cos(z + .13), 1080 + 1900 * math.sin(z + .13))]), fill(hi_, .30)) for z in [i * PI / 12 for i in range(24)]]; glow(c, 560, 1050, 760, hi_, .75)
    f = AC.mood(C.get("face"), "shock"); f = f if f in ("shock", "scared", "angry", "happy", "smug", "sad") else "shock"
    if foe:
        if foe.beast: s = 1500 / foe.beast["nat"]; s = min(s, 1250 / max(640, foe.beast.get("wide", 0) or 640)); CA.beast(c, foe.beast, 760, 1900 if foe.beast["kind"] != "thing" else 1700, s, 1.3, 0, 0, .75, .9, "angry" if m in ("horror", "fear", "hook", "action") else "smug", (-.8, .3), flip=True)
        else: person(c, foe.who, 800, 2350, 1500, pose(la=(-.6, 1.2), ra=(.4, 1.5)), {"mood": "smug", "turn": .5}, flip=True, ground=False)
        c.save(); c.clipRect(skia.Rect.MakeWH(W, H)); c.drawRect(skia.Rect.MakeWH(W, H), fill(bg, .16)); c.restore()
    elif th: h, w = TH.height(th); s = min(1050 / h, 820 / w); TH.draw(c, th, 730, 1560, s, 1.0, .6, words="?")
    if hero:
        if hero.who: h = 1560 if hero.h < 560 else 1700; person(c, hero.who, 370, 1130 + .84 * h, h, pose(la=(-.75, -2.1), ra=(.75, 2.1), lean=-.05, tilt=-.05) if f in ("shock", "scared") else pose(la=(-.6, 1.0), ra=(.9, 1.6), tilt=.04), {"mood": f, "turn": .5, "lx": .7, "ly": -.1, "sweat": .3 if f == "scared" else 0}, ground=False)
        else: s = min(1300 / hero.beast["nat"], 900 / max(640, hero.beast.get("wide", 0) or 640)); CA.beast(c, hero.beast, 380, 1860, s, 1.0, 0, 0, .5 if f != "shock" else 0, .7, f, (.5, 0))
    grad(c, (0, 1380, W, 540), [(0, "#05060f"), (1, "#05060f")], a=0) if False else c.drawRect(skia.Rect.MakeLTRB(0, 1300, W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, 1300), skia.Point(0, H)], [col("#05060f", 0), col("#05060f", .82)])))
    words_(c, clean(C.get("words")) or next((q["say"] for q in st.shots if q["say"]), "") or st.title, 400, hi_)
    t = st.title.upper(); z = min(120, 100 * 900 / font(100).measureText(t)); c.save(); c.translate(540, 1560); c.rotate(-1.5); w = font(z).measureText(t); R_ = skia.Rect.MakeLTRB(-w / 2 - 44, -z * .98, w / 2 + 44, z * .34); c.drawRoundRect(R_, 26, 26, line(INK, 22)); c.drawRoundRect(R_, 26, 26, fill("#fffaf0")); text(c, t, 0, 0, z, INK); c.restore()
    if n: c.save(); c.translate(540, 1672); s_ = f"PART {n}"; w = font(78).measureText(s_); R_ = skia.Rect.MakeLTRB(-w / 2 - 34, -72, w / 2 + 34, 24); c.drawRoundRect(R_, 22, 22, line(INK, 18)); c.drawRoundRect(R_, 22, 22, fill("#e8443a")); text(c, s_, 0, 0, 78, "#ffffff"); c.restore()
    put(c, edge(), 0, 0, W, H); a = sf.toarray(colorType=skia.kBGRA_8888_ColorType)[:, :, :3]; cv2.imwrite(out, a, [1, 92]); return a
if __name__ == "__main__":
    a = [cover(Story(json.load(open(f))), "/tmp/c.jpg", int(n)) for f, n in zip(sys.argv[2::2], sys.argv[3::2])]; cv2.imwrite(sys.argv[1], np.hstack([cv2.resize(x, (540, 960), interpolation=cv2.INTER_AREA) for x in a]), [1, 90])
