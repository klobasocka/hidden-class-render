"""sound.py - noises, voices and music. The music never stops, it only moves slowly between fuller and quieter; loud noises stand between the words."""
import wave, random, numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
SR = 24000; rng = np.random.default_rng(5)
def band(x, lo, hi, o=2): return sosfilt(butter(o, [max(20, lo) / (SR / 2), min(.98, hi / (SR / 2))], "band", output="sos"), x).astype(np.float32)
def T(d): return np.arange(int(d * SR), dtype=np.float32) / SR
def noise(d): return rng.standard_normal(int(d * SR)).astype(np.float32)
def env(d, *p): return np.interp(T(d) / d, [q[0] for q in p], [q[1] for q in p]).astype(np.float32)
def whoosh(d, f0, f1, peak=.5):
    n = noise(d); o = np.zeros_like(n); L = len(n); k = 12; en = np.interp(np.arange(L) / L, [0, peak, 1], [0, 1, 0]) ** 1.6
    for i in range(k): a, b = i * L // k, min(L, (i + 1) * L // k + 480); f = f0 * (f1 / f0) ** ((i + .5) / k); o[a:b] += band(n[max(0, a - 400):b], f * .6, f * 1.6)[-(b - a):] * np.interp(np.arange(b - a), [0, 480, b - a - 480, b - a], [0, 1, 1, 0])
    return o * en
def thud(d=.7, f=70, click=.5): t = T(d); return (np.sin(2 * np.pi * (f * t + f * .9 * (1 - np.exp(-t * 26)) / 26 * 3)) * np.exp(-t * 7) + click * band(noise(d), 200, 2400) * np.exp(-t * 60)).astype(np.float32)
def coin(p=1.0): t = T(.32); return sum(a * np.sin(2 * np.pi * f * p * t) * np.exp(-t * k) for f, a, k in ((2310, .5, 16), (3940, .35, 22), (5480, .2, 30), (7300, .1, 40))).astype(np.float32)
def pluck(f, d=1.3): t = T(d); return (sum(np.sin(2 * np.pi * f * h * t) * np.exp(-t * (2.6 + 1.7 * h)) / h ** 1.35 for h in range(1, 7)) * np.minimum(1, t * 300)).astype(np.float32)
def box(f, d=2.4): t = T(d); return ((np.sin(2 * np.pi * f * t) * np.exp(-t * 2.4) + .35 * np.sin(2 * np.pi * f * 3.01 * t) * np.exp(-t * 6) + .14 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 14)) * np.minimum(1, t * 500)).astype(np.float32)
def bell(f, d=4.0): t = T(d); return (sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * k) for r, a, k in ((.5, .5, .7), (1, 1, 1.0), (1.19, .5, 1.3), (1.5, .35, 1.6), (2, .6, 1.8), (2.74, .3, 2.6), (3, .2, 3), (4.07, .15, 4.5))) * np.minimum(1, t * 400)).astype(np.float32)
def tick(f=1900): t = T(.05); return (np.sin(2 * np.pi * f * t) * np.exp(-t * 130) + .5 * band(noise(.05), 2500, 9000) * np.exp(-t * 200)).astype(np.float32)
def click(f0=180, f1=900, k=70): return band(noise(.12), f0, f1) * np.exp(-T(.12) * k)
def growl(d, f=58, up=0.0): t = T(d); s = np.sign(np.sin(2 * np.pi * (f * t + up * f * t * t / d / 2 + 2.5 * np.sin(2 * np.pi * 5.3 * t) / 5))) * (.6 + .4 * np.sin(2 * np.pi * 23 * t)); return (band(s.astype(np.float32) + .8 * noise(d), 60, 620) * env(d, (0, 0), (.2, 1), (.7, .8), (1, 0))).astype(np.float32)
def purr(d): t = T(d); return (band(noise(d), 90, 420) * (.5 + .5 * np.sin(2 * np.pi * 24 * t)) ** 2 * env(d, (0, 0), (.15, 1), (.85, 1), (1, 0))).astype(np.float32)
def step(f=95): return thud(.16, f, 1.1) * .6
def tone(d, f0, f1, k=0.0, vib=0.0): t = T(d); f = f0 * (f1 / f0) ** (t / d) * (1 + vib * np.sin(2 * np.pi * 6 * t)); return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, t * 60) * np.minimum(1, (d - t) * 60) * np.exp(-t * k)).astype(np.float32)
def creak(d=.7, f=70): t = T(d); return (np.sign(np.sin(2 * np.pi * np.cumsum(f + 46 * t + 14 * np.sin(t * 31)) / SR)) * env(d, (0, 0), (.14, 1), (.85, .6), (1, 0))).astype(np.float32) * .5
def pan_hit(): t = T(1.1); return (sum(a_ * np.sin(2 * np.pi * f_ * t) * np.exp(-t * k_) for f_, a_, k_ in ((412, 1, 5), (903, .8, 6), (1460, .5, 8), (2210, .4, 11), (3070, .25, 15))) / 2).astype(np.float32)
def scratch(d=.22): return band(noise(d), 1800, 7500) * env(d, (0, 0), (.2, 1), (.8, .8), (1, 0))
def swish(d=.22, a=700, b=3800): return band(noise(d), a, b) * env(d, (0, 0), (.2, 1), (.75, .7), (1, 0))
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def rs(x, k): n = int(len(x) / k); return np.interp(np.arange(n) * k, np.arange(len(x)), x).astype(np.float32)          # k > 1: higher and shorter
def many(*q):
    """(sound, when, loudness) ... -> one sound"""
    n = max(int(t * SR) + len(x) for x, t, g in q); o = np.zeros(n, np.float32)
    for x, t, g in q: i = int(t * SR); o[i:i + len(x)] += x * g
    return o
def far(x, w=.35): return many((x, 0, 1), *[(band(x, 300, 3400), t, g * w) for t, g in ((.13, .8), (.27, .5), (.43, .3), (.61, .15))])
def screech(d=.9): t = T(d); f = 1250 + 700 * np.exp(-t * 5) - 380 * t + 190 * np.sin(2 * np.pi * 34 * t); x = np.sin(2 * np.pi * np.cumsum(f) / SR) * .5 + np.sin(2 * np.pi * np.cumsum(f * 1.52) / SR) * .25; return ((x + .5 * band(noise(d), 1200, 5200)) * env(d, (0, 0), (.06, 1), (.55, .8), (1, 0))).astype(np.float32)
def ringing(d): t = T(d); ph = t * 25; a = np.floor(ph) % 2; k = np.exp(-(ph % 1) * 3.2); return ((sum(g * np.sin(2 * np.pi * f * t) for f, g in ((2090, .5), (3480, .3))) * (a == 0) + sum(g * np.sin(2 * np.pi * f * t) for f, g in ((2350, .5), (3890, .3))) * (a == 1)) * k * env(d, (0, 0), (.03, 1), (.9, 1), (1, 0))).astype(np.float32)
def fire(d): n = noise(d); r = np.random.default_rng(3); a = np.interp(np.arange(len(n)), np.linspace(0, len(n), int(d * 26) + 2), r.uniform(.2, 1, int(d * 26) + 2)); return ((band(n, 90, 700) * .8 + band(n, 1200, 5200) * a ** 4 * .8) * env(d, (0, 0), (.12, 1), (.88, 1), (1, 0))).astype(np.float32)
def rain(d): return (band(noise(d), 900, 7000) * .5 * env(d, (0, 0), (.08, 1), (.92, 1), (1, 0))).astype(np.float32)
def glass(): r = random.Random(4); return many((band(noise(.5), 2600, 10500) * np.exp(-T(.5) * 11), 0, 1.0), (thud(.25, 150, 1.0), 0, .8), *[(tone(.22, r.uniform(2600, 6400), r.uniform(2400, 6000), 16), r.uniform(0, .45), .16) for _ in range(16)])
def knocks(n=3, gap=.17): return many(*[(band(thud(.13, 230, 1.6), 140, 2400), i * gap, 1.6) for i in range(n)])
def beat(n=2, gap=.85): return many(*[z for i in range(n) for z in ((thud(.35, 52, .05), i * gap, 1.0), (thud(.35, 50, .05), i * gap + .20, .8))])
def rises(ms, gap=.07, d=1.6, f=box): return many(*[(f(hz(m), d), i * gap, .5) for i, m in enumerate(ms)])
def phone(): return many(*[(tone(.055, 1250 if i % 2 else 1560, 1250 if i % 2 else 1560), i * .06, .4) for i in range(10)], *[(tone(.055, 1250 if i % 2 else 1560, 1250 if i % 2 else 1560), .85 + i * .06, .4) for i in range(6)])
def siren(d=1.4): t = T(d); return (band((np.sign(np.sin(2 * np.pi * np.cumsum(620 + 260 * np.sin(2 * np.pi * 1.1 * t)) / SR))).astype(np.float32), 400, 3000) * .35 * env(d, (0, 0), (.1, 1), (.85, 1), (1, 0))).astype(np.float32)
def claps(d=1.3): r = random.Random(2); return many(*[(band(noise(.05), 700, 4200) * np.exp(-T(.05) * 70), r.uniform(0, d), r.uniform(.3, .9)) for _ in range(70)], (band(noise(d), 500, 2500) * env(d, (0, 0), (.2, 1), (.6, .8), (1, 0)), 0, .25))
def laughter(): return many(*[(tone(.13, 420 - 26 * i, 330 - 24 * i, 0, .02) + .4 * tone(.13, 840 - 52 * i, 660 - 48 * i), i * .17, .5) for i in range(5)])
def evil(): return many(*[(growl(.24, 88 - 5 * i), i * .25, 1.0) for i in range(4)])
def scream(): d = 1.0; t = T(d); f = 760 + 520 * np.minimum(1, t * 7) - 260 * t + 26 * np.sin(2 * np.pi * 27 * t); p = 2 * np.pi * np.cumsum(f) / SR; return ((np.sin(p) + .5 * np.sin(2 * p) + .3 * np.sin(3 * p) + .5 * band(noise(d), 1500, 5000)) * env(d, (0, 0), (.05, 1), (.7, .85), (1, 0)) * .45).astype(np.float32)
def roar(): return (growl(1.2, 64, -16) * 1.2 + .5 * band(noise(1.2), 200, 1600) * env(1.2, (0, 0), (.12, 1), (.6, .7), (1, 0))).astype(np.float32)
def boom(): return many((thud(1.1, 46, .5), 0, 1.3), (band(noise(1.2), 60, 900) * np.exp(-T(1.2) * 4.5), 0, .9))
def thunder(): return many((band(noise(.3), 300, 5000) * np.exp(-T(.3) * 14), 0, .8), (band(noise(2.2), 40, 420) * env(2.2, (0, 0), (.05, 1), (.2, .5), (.35, .9), (1, 0)), .05, 1.7))
def sob(): return many(*[(tone(.16, 520 - 40 * i, 430 - 40 * i, 0, .05), i * .24, .3) for i in range(3)])
def splash(): return (band(noise(.8), 500, 6000) * env(.8, (0, 0), (.04, 1), (.3, .45), (1, 0)) * .9).astype(np.float32)
def engine(d=1.3): t = T(d); return (band(np.sign(np.sin(2 * np.pi * np.cumsum(52 + 40 * t) / SR)).astype(np.float32) + .4 * noise(d), 50, 900) * env(d, (0, 0), (.1, 1), (.8, 1), (1, 0)) * .7).astype(np.float32)
def beep(): return many((tone(.10, 1760, 1760), 0, .4), (tone(.10, 1760, 1760), .16, .4))
def shush(d=.8): return (band(noise(d), 2300, 8200) * env(d, (0, 0), (.16, 1), (.7, .85), (1, 0)) * .8).astype(np.float32)
def windy(d=1.8): t = T(d); return (band(noise(d), 220, 900) * (.6 + .4 * np.sin(2 * np.pi * .9 * t)) * env(d, (0, 0), (.3, 1), (.7, 1), (1, 0))).astype(np.float32)
N = {"knock": knocks, "door": lambda: many((creak(.75, 62), 0, .8), (thud(.2, 120, .8), .72, .5)), "slam": lambda: many((thud(.45, 95, 1.4), 0, 1.5), (band(noise(.2), 200, 2400) * np.exp(-T(.2) * 24), 0, .8)), "creak": lambda: creak(.9, 58), "step": lambda: step(95), "steps": lambda: many(*[(step(90 + 8 * (i % 2)), i * .34, 1.0) for i in range(4)]),
     "scream": lambda: far(scream(), .5), "roar": roar, "growl": lambda: growl(1.0, 60), "laugh": laughter, "evil laugh": evil, "bell": lambda: bell(hz(62), 2.6) * .7, "ding": lambda: bell(hz(86), 1.4) * .6, "boom": boom, "explosion": boom, "crash": lambda: many((glass(), .03, .8), (boom(), 0, .7)), "glass": glass, "whoosh": lambda: whoosh(.42, 300, 2400, .55) * .9, "swish": lambda: swish(.24), "splash": splash, "thunder": thunder, "heartbeat": beat,
     "pop": lambda: tone(.10, 380, 900, 18) * 1.0, "poof": lambda: (band(noise(.4), 300, 3000) * np.exp(-T(.4) * 9)).astype(np.float32), "magic": lambda: rises((74, 78, 81, 86, 90), .06, 1.5), "click": lambda: click(500, 3400, 90) * 1.2, "phone": phone, "alarm": lambda: ringing(1.0) * .7, "siren": siren, "wind": windy, "rain": lambda: rain(2.6), "fire": lambda: fire(2.4), "crunch": lambda: many(*[(click(900, 5200, 90), i * .035, .9 - .2 * i) for i in range(4)]), "eat": lambda: many(*[(click(900, 5200, 90), i * .19 + j * .03, .8 - .2 * j) for i in range(3) for j in range(3)]),
     "coin": lambda: many((coin(1.0), 0, .8), (coin(1.12), .09, .8)), "coins": lambda: many(*[(coin(.9 + .07 * (i * 3 % 5)), i * .07, .6) for i in range(8)]), "purr": lambda: purr(1.4), "cheer": claps, "clap": claps, "engine": engine, "car": engine, "beep": beep, "shush": shush, "sob": sob, "cry": sob, "punch": lambda: many((thud(.25, 110, 1.6), 0, 1.4), (band(noise(.1), 400, 3200) * np.exp(-T(.1) * 40), 0, .8)), "thump": lambda: thud(.5, 60, .10), "land": lambda: thud(.4, 80, .7), "fall": lambda: tone(.45, 900, 260, 1.5) * .5, "jump": lambda: tone(.22, 260, 620, 5) * .8, "tick": lambda: tick(1500), "scratch": lambda: many(*[(scratch(.2), i * .22, .7) for i in range(3)]), "ghost": lambda: far(tone(1.4, 420, 300, .6, .03) * .5, .6), "drum": lambda: many((thud(.4, 70, .6), 0, 1), (thud(.4, 70, .6), .16, .8), (thud(.8, 55, .6), .32, 1.4)), "sting": lambda: many(*[(rises((m,), 0, 1.6, pluck), 0, .7) for m in (50, 56, 61)], (thud(.8, 50, .3), 0, 1.0)), "sad trombone": lambda: many(*[(tone(.32 if i < 3 else .9, f, f * .97, 0, .02) + .4 * tone(.32 if i < 3 else .9, 2 * f, 2 * f * .97), i * .33, .4) for i, f in enumerate((311, 294, 277, 262))])}
OTHER = {"footsteps": "steps", "walking": "steps", "running": "steps", "door creak": "creak", "door slam": "slam", "door opens": "door", "bang": "slam", "gunshot": "slam", "shot": "slam", "ring": "phone", "phone ring": "phone", "ringing": "alarm", "church bell": "bell", "doorbell": "ding", "elevator": "ding", "notification": "beep", "glass break": "glass", "break": "crash", "water": "splash", "drip": "pop", "lightning": "thunder", "storm": "thunder", "heart": "heartbeat", "whisper": "shush", "silence": "tick", "clock": "tick", "sparkle": "magic", "spell": "magic", "applause": "cheer", "money": "coins", "chewing": "eat", "monster": "growl", "cat": "purr", "police": "siren", "fight": "punch", "hit": "punch", "impact": "boom", "suspense": "sting", "dramatic": "sting", "scare": "sting", "jumpscare": "sting", "fail": "sad trombone", "robot": "beep", "computer": "beep", "wings": "swish", "throw": "swish", "zap": "magic"}
def noise_of(q):
    q = str(q or "").lower().strip().replace("_", " ")
    if q in N: return q
    if q in OTHER: return OTHER[q]
    return next((n for n in sorted(N, key=len, reverse=True) if n in q), None) or next((OTHER[o] for o in sorted(OTHER, key=len, reverse=True) if o in q), None)
_made = {}
def made(n):
    if n not in _made: x = np.asarray(N[n](), np.float32); _made[n] = x / max(1e-6, np.sqrt(np.mean(np.sort(np.abs(x))[-max(1, len(x) // 5):] ** 2))) * .32          # every noise is equally loud, the film says how much of it
    return _made[n]
# ---------------------------------------------------------------- music: (root notes and chords, seconds per beat, which instruments)
STYLES = {"mystery": (((50, (62, 65, 69, 74)), (46, (62, 65, 70, 74)), (43, (62, 67, 70, 74)), (45, (61, 64, 69, 73))), .60, "pluck"),
          "horror": (((45, (57, 60, 64, 69)), (41, (57, 60, 65, 69)), (44, (56, 59, 62, 68)), (45, (57, 60, 64, 68))), .74, "box"),
          "funny": (((48, (60, 64, 67, 72)), (45, (60, 64, 69, 72)), (50, (62, 65, 69, 74)), (43, (59, 62, 67, 71))), .46, "pluck"),
          "adventure": (((52, (64, 67, 71, 76)), (48, (64, 67, 72, 76)), (55, (62, 67, 71, 74)), (50, (62, 66, 69, 74))), .52, "pluck"),
          "sad": (((45, (60, 64, 69, 72)), (41, (60, 65, 69, 72)), (48, (60, 64, 67, 72)), (43, (59, 62, 67, 71))), .80, "box"),
          "epic": (((50, (62, 65, 69, 74)), (53, (60, 65, 69, 72)), (48, (60, 64, 67, 72)), (43, (62, 67, 70, 74))), .50, "both")}
#        pad   pizz  bass  perc  box   tick  drone
MIX = {"hook": (.65, .85, .85, .75, .25, 0, .5), "rules": (.50, 1.0, 1.0, .95, .20, 0, .1), "calm": (.70, .75, .65, .45, .85, 0, .3), "sad": (1.05, .50, .50, .22, .75, .10, .25), "funny": (.45, 1.0, 1.0, .9, .35, 0, 0), "happy": (.85, .9, .9, .8, .6, 0, 0), "fear": (.80, .45, .65, .30, .25, .8, 1.0), "epic": (1.15, .8, 1.0, .9, .35, .1, .4), "choice": (.80, .90, 1.0, .85, .30, .7, .5), "action": (.80, 1.0, 1.0, 1.15, .1, .3, .6)}
def music(n, sections, style="mystery", level=.09):
    bars, B, lead = STYLES.get(style, STYLES["mystery"]); tl = np.arange(n) / SR; st = {k: np.zeros((n, 2), np.float32) for k in ("pad", "pizz", "bass", "perc", "box", "tick", "drone")}; XF = .7
    def put(buf, x, t, g=1.0, pan=0.0): i = int(max(0, t) * SR); x = x[:max(0, n - i)]; buf[i:i + len(x), 0] += x * g * min(1, 1 - pan); buf[i:i + len(x), 1] += x * g * min(1, 1 + pan)
    kick, hat, sn, tk = thud(.28, 58, .12), band(noise(.05), 6000, 11500) * np.exp(-T(.05) * 90), band(noise(.12), 1800, 7000) * np.exp(-T(.12) * 38) * .5, (tick(1500), tick(1150)); pl = {}; bx = {}
    for b_ in range(int(n / SR / (4 * B)) + 2):
        t0 = b_ * 4 * B; root, ch = bars[b_ % 4]; d = 4 * B + XF; t = T(d); en = np.where(t < XF, np.sin(np.pi / 2 * np.minimum(1, t / XF)), np.where(t > d - XF, np.cos(np.pi / 2 * np.clip((t - d + XF) / XF, 0, 1)), 1.0))
        for i, m in enumerate((root, ch[0], ch[1], ch[2])): f = hz(m); v = (np.sin(2 * np.pi * f * t + .7 * i + b_) + .30 * np.sin(4 * np.pi * f * t + .7 * i) + .12 * np.sin(6 * np.pi * f * t)) * (1 + .10 * np.sin(2 * np.pi * (.31 + .07 * i) * (t + t0))); put(st["pad"], (v * en).astype(np.float32), t0, .082, (-.4, -.15, .15, .4)[i])
        pat = (0, 2, 1, 3, 2, 1, 3, 2) if style != "funny" else (0, 3, 1, 3, 2, 3, 1, 3)
        for q in range(8): m = ch[pat[q]]; pl.setdefault(m, pluck(hz(m), 1.1)); put(st["pizz"], pl[m], t0 + q * B / 2, (.24, .15, .19, .15)[q % 4], (-.35, .35)[q % 2])
        for q, m in ((0, root), (1.5, root + 7), (2, root), (3, root + 12)): pl.setdefault(m, pluck(hz(m), 1.0)); put(st["bass"], pl[m], t0 + q * B, .42)
        for q in range(4): put(st["perc"], kick if q % 2 == 0 else sn, t0 + q * B, .42); put(st["perc"], hat, t0 + (q + .5) * B, .16); put(st["tick"], tk[q % 2], t0 + q * B, .30)
        for i, q in enumerate((0, 3, 5, 6)): m = ch[(3, 2, 3, 1)[i]] + 12; bx.setdefault(m, box(hz(m), 2.2)); put(st["box"], bx[m], t0 + q * B / 2, .16 if lead == "pluck" else .24, (.3, -.3)[i % 2])
    r0 = hz(bars[0][0] - 12); st["drone"] += (np.sin(2 * np.pi * r0 * tl) * (.7 + .3 * np.sin(tl * .9)) + .6 * np.sin(2 * np.pi * r0 * 1.502 * tl) * (.5 + .5 * np.sin(tl * .63 + 1)))[:, None].astype(np.float32) * .16
    sec = list(sections) + [(n / SR, sections[-1][1])]; mus = np.zeros((n, 2), np.float32); M_ = lambda k: MIX.get(k, MIX["calm"])
    for i, k in enumerate(st):
        pts = [(0, M_(sec[0][1])[i])]
        for (a, n0), (b, n1) in zip(sec, sec[1:]): pts += [(max(pts[-1][0] + .001, b - .8), M_(n0)[i]), (max(pts[-1][0] + .002, b + .8), M_(n1)[i])]
        mus += st[k] * np.interp(tl, [p[0] for p in pts], [p[1] for p in pts])[:, None].astype(np.float32)
    return mus * level
def mix(film, path, style="mystery", level=.09, voice=True):
    """voices, noises and music of a film -> a wav"""
    n = int((film.end + .5) * SR); tl = np.arange(n) / SR; V = np.zeros(n, np.float32); F = np.zeros((n, 2), np.float32)
    for i, x in (film.VO.items() if isinstance(film.VO, dict) else enumerate(film.VO)):
        if x is None or not len(x): continue
        x = x + .22 * band(x, 1900, 5600); a = np.abs(x) > .03; x = x * .125 / np.sqrt((x[a] ** 2).mean() + 1e-9); j = int(film.T0[i] * SR); V[j:j + len(x)] += x[:max(0, n - j)]
    for t, nm, g, p in film.ev:
        k = noise_of(nm)
        if not k: continue
        x = made(k); j = int(max(0, t) * SR); x = x[:max(0, n - j)]; F[j:j + len(x), 0] += x * g * min(1, 1 - p); F[j:j + len(x), 1] += x * g * min(1, 1 + p)
    mus = music(n, film.sec, style, level); L = int(.9 * SR); ir = (rng.standard_normal((L, 2)) * np.exp(-np.arange(L) / SR * 5.5)[:, None]).astype(np.float32); ir /= np.sqrt((ir ** 2).sum(0)); wet = np.stack([fftconvolve((mus * 1.33 + F * .5)[:, k], ir[:, k])[:n] for k in (0, 1)], 1).astype(np.float32)
    e = np.sqrt(np.convolve(V ** 2, np.ones(2400) / 2400, "same")); e = np.convolve(np.minimum(1, e / .07), np.hanning(12000) / np.hanning(12000).sum(), "same"); fade = np.interp(tl, [0, .03, film.end - .10, film.end + .02], [0, 1, 1, 0])[:, None].astype(np.float32)
    m = V[:, None] + (mus + wet * .15) * (1 - .34 * e)[:, None].astype(np.float32) * fade + F * .50 * (1 - .50 * e)[:, None].astype(np.float32); m = np.tanh(m * 1.15) / 1.12
    w = wave.open(path, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(m, -1, 1) * 32000).astype(np.int16).tobytes()); w.close()
