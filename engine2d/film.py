"""film.py - from a story (json) to pictures. The story says what happens; this file decides how it is shown: who stands where, what the camera does, when it cuts.
story: {"title", "cast": [{"id", "is", "color", "hair", "hat", "size", "eyes", "teeth"}], "shots": [{"say", "who", "place", "light", "on": [{"id", "do", "face", "with", "to"}], "cam", "big", "sound", "mood", "fx"}], "a", "b", "cover"}
A word between stars in "say" is the most important one: the action happens on it and it is coloured."""
import json, sys, os, re, subprocess, traceback, multiprocessing as mp
from ink import *
import ink, things as TH, cast as CA, stage as ST, acts as AC
P = 640.0; G = ST.GROUND; X0, Y0, BW, BH = ST.X0, ST.Y0, ST.BW, ST.BH
YEL, REDH, GRN, BLU, ORG, VIO = "#ffe27a", "#ff7a6a", "#8af08a", "#8fd3ff", "#ffb04a", "#d8a8ff"
HOT = {"fear": REDH, "funny": YEL, "happy": GRN, "sad": BLU, "hook": YEL, "rules": ORG, "action": ORG, "calm": YEL, "choice": YEL, "epic": VIO}
MOOD = {"fear": "fear scary scared dark creepy tense horror danger suspense mystery", "funny": "funny fun joke silly laugh", "happy": "happy joy win love warm hope", "sad": "sad lonely cry loss", "action": "action chase fast fight run panic", "calm": "calm quiet talk normal", "epic": "epic magic wonder big brave", "hook": "hook", "rules": "rules rule", "choice": "choice"}
def moodof(q, d="calm"): w = re.findall(r"[a-z]+", str(q or "").lower()); return next((k for k, v in MOOD.items() for x in w if x == k or x in v.split()), d)
SIZE = {"tiny": .38, "small": .66, "big": 1.45, "huge": 2.1, "giant": 2.7}
HELD = {"key", "book", "phone", "apple", "bread", "cup", "note", "coin", "gem", "knife", "sword", "torch", "potion", "ball", "flower", "gift", "wand", "candle", "camera", "umbrella", "bucket", "money", "mask", "hat", "icecream", "pizza", "bone", "alarm", "remote", "magnet", "trophy", "teddy", "balloon", "bowl", "shield", "guitar", "broom", "feather", "egg", "star", "heart", "bomb", "map", "hammer", "axe", "pencil", "ring", "bell", "mushroom", "skull", "shoe", "flag", "lantern_small"}
DEF = {"eat": "apple", "drink": "cup", "read": "book", "phone": "phone", "throw": "ball", "give": "gift", "hold": None, "carry": "box"}
BIGWORD = {"open", "break", "burn", "ring", "fall", "drop", "fly", "float", "appear", "vanish", "disappear", "shake", "move", "grow", "shrink", "roll", "glow", "explode", "spin", "close", "still"}
SEAT = {"bed": 300, "chair": 330, "throne": 420, "couch": 300, "bench": 300, "bathtub": 130, "swing": 260, "box": 270, "rock": 190, "table": 340, "car": 150, "boat": 120, "bike": 330}
#        in front of it?, everything under this part of its height is inside and is not seen, how high he sits (thousandths)
INTO = {"rocket": (1, None, 0), "boat": (1, .27, 60), "car": (0, .42, 90), "ufo": (0, .55, 130), "plane": (0, .55, 150), "bathtub": (0, .60, 40), "cauldron": (0, .80, 60), "trash": (0, .85, 120), "box": (0, .80, 20), "suitcase": (0, .75, 20), "bucket": (0, .8, 20), "chest": (0, .55, 20), "well": (0, .40, 60), "bus": (0, .98, 700), "hole": (0, .5, -200)}
RIDE = {"boat": 250, "car": 250, "bus": 560, "plane": 260, "bike": 170, "rocket": 420, "ufo": 330, "bathtub": 200, "bed": 300, "cauldron": 260, "balloon": 100, "broom": 420, "suitcase": 260, "chair": 330, "trash": 330, "box": 200}
# ---------------------------------------------------------------- reading the story
class Actor:
    def __init__(s, d, i):
        s.id = str(d.get("id") or d.get("name") or f"p{i}"); s.d = d; s.who = CA.person_of(d) if not re.search(r"\b(living|talking|alive)\b", str(d.get("is", "")).lower()) else None; s.beast = None if s.who else CA.beast_of(d); sz = str(d.get("size") or "").lower()
        if s.who: s.h = P * CA.tallness(d); s.w = s.h * .40 * s.who.get("wide", 1) ** .5; s.col = s.who["shirt"]
        else: s.k = SIZE.get(sz, 1.0) * (P / 1000); s.h = s.beast["nat"] * s.k; s.w = (min(s.beast.get("wide", 640), 1300) if s.beast["kind"] == "thing" else {"dragon": 700, "snake": 620, "spider": 860, "bird": 600}.get(s.beast["kind"], 600)) * s.k; s.col = s.beast["f"] if s.beast["kind"] != "thing" else "#c08aff"
        s.i = i
def tint(h):                                                # a bright caption colour for a person's words
    r, g, b = [int(h[i:i + 2], 16) for i in (1, 3, 5)]; m = max(r, g, b, 1); return mix("#%02x%02x%02x" % tuple(min(255, int(v * 235 / m)) for v in (r, g, b)), "#ffffff", .42)
def clean(q): return re.sub(r"\s+", " ", re.sub(r"[*_\[\]{}<>\"“”]", "", str(q or "")).replace("—", ", ").replace("–", ", ").replace("’", "'").replace("…", "...")).strip()
def star(say):
    """'And the *door* opens.' -> (the words, index of the first starred one, how many)"""
    ws, k, n, on = [], None, 0, False
    for w in str(say or "").replace("**", "*").split():
        a = w.count("*"); beg = "*" in w[:2]
        if beg and not on: on = True; k = len(ws) if k is None else k
        c = clean(w)
        if on and c and (k is not None and len(ws) - k < 3): n = len(ws) - k + 1
        if a and (not beg or a > 1 or w.rstrip(".,!?").endswith("*")) and on: on = False
        if c: ws.append(c)
    return " ".join(ws), k, n
def word_(v): v = v[0] if isinstance(v, (list, tuple)) and v else v; return str(v) if isinstance(v, (str, int, float)) and not isinstance(v, bool) else ""
def tidy(d):
    """Whatever a model wrote, everything has the kind it should have."""
    D_ = lambda q, keys, flags=(): {**{k: word_(q.get(k)) for k in keys if word_(q.get(k))}, **{k: True for k in flags if q.get(k) and str(q[k]).lower() not in ("false", "no", "none", "0")}}; L_ = lambda v: v if isinstance(v, list) else [v] if v else []; o = {k: word_(v) for k, v in d.items() if k not in ("cast", "shots", "a", "b", "cover", "things")}
    o["cast"] = [D_(c, ("id", "name", "is", "color", "hair", "top", "shirt", "pants", "shoe", "skin", "hat", "size", "eyes", "teeth", "about"), ("glasses", "horns", "beard")) if isinstance(c, dict) else {"id": word_(c), "is": word_(c)} for c in L_(d.get("cast")) if isinstance(c, dict) or word_(c)]; o["shots"] = []
    for q in L_(d.get("shots")):
        if not isinstance(q, dict): word_(q) and o["shots"].append({"say": word_(q)}); continue
        z = D_(q, ("say", "who", "place", "light", "cam", "big", "sound", "mood", "fx", "sign", "text", "secs", "voice")); z["on"] = [D_(e, ("id", "name", "thing", "do", "face", "mood", "with", "holds", "to", "at", "text", "words", "many")) if isinstance(e, dict) else word_(e) for e in L_(q.get("on"))]; z["on"] = [e for e in z["on"] if e]; (z.get("say") or z["on"]) and o["shots"].append(z)
    for k in ("a", "b"): v = d.get(k); o[k] = D_(v, ("text", "thing", "id", "words", "do")) if isinstance(v, dict) else {"text": word_(v)} if word_(v) else None; o[k] = o[k] if o[k] and o[k].get("text") else None
    o["cover"] = D_(d["cover"], ("id", "face", "with", "words")) if isinstance(d.get("cover"), dict) else {}; o["things"] = d.get("things") if isinstance(d.get("things"), dict) else {}; return o
class Story:
    def __init__(s, d):
        d = tidy(d); s.d = d; s.title = clean(d.get("title") or "Story"); [TH.learn(k, v) for k, v in list((d.get("things") if isinstance(d.get("things"), dict) else {}).items())[:12]]; s.actors = [Actor(x, i) for i, x in enumerate(d["cast"])]; s.by = {a.id.lower(): a for a in s.actors}; s.seed = sum(map(ord, s.title + str(d.get("seed", "")))) % 997; s.shots = []; place, light, on, mood = "street", "day", [], "hook"; r = random.Random(s.seed)
        for i, q in enumerate(d.get("shots") or []):
            q = q if isinstance(q, dict) else {"say": q}; say, k, n = star(q.get("say")); p = ST.name_of(q.get("place")); li = str(q.get("light") or "").lower(); li = next((x for x in ST.SKY if x in li), "night" if "moon" in li or "dusk" in li else "sunset" if "dawn" in li or "evening" in li else None); new = bool(p and p != place) or i == 0
            place = p or place; light = li or (light if not new else ("dark" if place in ST.DARKP else "day")); m = moodof(q.get("mood"), None); mood = m or ("hook" if i < 2 else mood if mood != "hook" else "calm")
            o = [s.entry(e, i) for e in (q.get("on") if isinstance(q.get("on"), list) else [q["on"]] if q.get("on") else [])]; o = [e for e in o if e]; wq = str(q.get("who") or ""); off = bool(re.search(r"\b(off|offscreen|outside|behind)\b", wq.lower())); sp = s.find(re.sub(r"\(.*?\)|\b(off|offscreen|outside)\b", "", wq))
            if not o and not q.get("on") and on and not new: o = [dict(e, do="stand", thing_do="still") if e["a"] else dict(e, thing_do="still") for e in on]
            if sp and not off and not any(e["a"] is sp for e in o) and str(q.get("cam", "")).lower() not in ("thing",): o.insert(0, s.entry({"id": sp.id, "do": "talk"}, i))
            seen = set(); o = [e for e in o if not ((e["a"] or e["t"]) in seen or seen.add(e["a"] or e["t"]))]; ac = [e for e in o if e["a"]][:4]; o = ac + [e for e in o if e["t"]][:3]; on = o or on
            s.shots.append(dict(i=i, say=say, star=k, stars=n, who=sp, place=place, light=light, new=new, on=o, cam=str(q.get("cam") or "").lower().strip(), big=clean(q.get("big"))[:22], sound=str(q.get("sound") or "").lower().strip(), mood=mood, fx=str(q.get("fx") or "").lower().strip(), secs=float(q.get("secs") or 0) if str(q.get("secs") or 0).replace(".", "").isdigit() else 0, words=clean(q.get("sign") or q.get("text"))[:26], voice=q.get("voice")))
        ab = lambda z: (lambda v: v if isinstance(v, dict) else {"text": v} if v else None)(d.get(z)); s.a, s.b = ab("a"), ab("b")
    def find(s, q):
        q = str(q or "").lower().strip()
        if not q or q in ("narrator", "none", "voice"): return None
        return s.by.get(q) or next((a for a in s.actors if a.id.lower() in q or q in a.id.lower()), None) or next((a for a in s.actors if q == str(a.d.get("is", "")).lower()), None)
    def entry(s, e, i):
        e = e if isinstance(e, dict) else {"id": str(e)}; nm = str(e.get("id") or e.get("name") or e.get("thing") or ""); do = str(e.get("do") or ""); a = s.find(nm); t = None if a else TH.name_of(nm); w = e.get("with") or e.get("holds") or ""; to = e.get("to") or ""; w = w[0] if isinstance(w, list) and w else w; to = to[0] if isinstance(to, list) and to else to
        if not a and not t:
            low = nm.lower().strip()
            if not low: return None
            if low in ("i", "me", "hero", "the hero", "narrator", "myself"): a = next((x for x in s.actors if x.who), s.actors[0] if s.actors else None)
            else: b_ = Actor({"id": nm, "is": nm if CA.person_of({"is": nm}) or any(w in CA.BEASTS or w in CA.KIN for w in low.split()) else "girl" if low.endswith("a") else "boy" if nm[:1].isupper() else ""}, len(s.actors)); a = b_ if b_.d["is"] else None; a and (s.actors.append(a), s.by.update({low: a}))
            if not a: return None
        vb = AC.verb(do); hand = vb in ("eat", "drink", "read", "hold", "carry", "throw", "give", "take", "phone", "ride", "open", "sit", "sleep") and TH.name_of(w); A, W_ = s.find(to) or (None if hand else s.find(w)), TH.name_of(w) if hand or not s.find(w) else None; W_ = W_ or (TH.name_of(to) if not s.find(to) else None)
        if a and not (A or W_):
            for z in re.findall(r"[A-Za-z']+", do)[1:]:
                A = A or (s.by.get(z.lower()) if s.by.get(z.lower()) is not a else None); W_ = W_ or (TH.name_of(z) if len(z) > 2 and z.lower() not in ("the", "out", "his", "her", "away", "down", "off") else None)
        v = AC.verb(do) if a else "stand"; W_ = W_ or (DEF.get(v) if v != "throw" or W_ else DEF["throw"] if not A else None)
        return dict(a=a, t=t, do=v, raw=do.lower(), face=AC.mood(e.get("face") or e.get("mood"), None), at=str(e.get("at") or "").lower(), to=A if A is not a else None, w=W_ if a else None, thing_do=next((z for z in re.findall(r"[a-z]+", do.lower().replace("falls", "fall").replace("opens", "open").replace("shakes", "shake").replace("breaks", "break")) if z in BIGWORD), "still"), words=clean(e.get("text") or e.get("words"))[:26], many=max(1, min(9, int(e.get("many") or 1))) if str(e.get("many") or 1).isdigit() else 1)
# ---------------------------------------------------------------- where everybody stands
FACE = {"scream": "shock", "cry": "sad", "laugh": "happy", "dance": "happy", "cheer": "happy", "hug": "happy", "hit": "angry", "hide": "scared", "shake": "scared", "run": "scared", "fall": "shock", "beg": "sad", "sleep": "calm", "wave": "happy", "smile": "happy", "sneak": "grit", "push": "grit", "pull": "grit", "climb": "grit"}
MF = {"fear": "scared", "funny": "happy", "happy": "happy", "sad": "sad", "action": "scared", "epic": "shock", "hook": "calm", "rules": "calm", "calm": "calm", "choice": "calm"}
def tsize(n): h, w = TH.height(n); k = {"key": 1.9, "coin": 1.9, "ring": 2.2, "gem": 1.3, "egg": 1.3}.get(n, 1.0); return h * P / 1000 * k, w * P / 1000 * k, P / 1000 * k
def layout(st, q, side):
    """gives every one in the shot x, y, the direction and the size; returns the list in drawing order"""
    ac = [e for e in q["on"] if e["a"]]; th = [e for e in q["on"] if e["t"]]; used = {e["w"] for e in ac if e["w"]}; th = [e for e in th if e["t"] not in used or e["thing_do"] != "still" and not used]; els = []; r = random.Random(st.seed * 31 + q["i"])
    chase = [e for e in ac if e["do"] == "run"]; n = len(ac)
    if len(chase) > 1: ac.sort(key=lambda e: 0 if re.search("chas|follow|hunt", e["raw"]) or (e["a"].beast is not None and not re.search("chas", " ".join(z["raw"] for z in ac))) else 1)
    elif n > 1:
        for e in ac: e["_s"] = {"left": -1, "right": 1, "middle": 0}.get(e["at"], side.get(e["a"].id, None))
        if ac[0]["_s"] is None: ac[0]["_s"] = -1
        for e in ac[1:]: e["_s"] = e["_s"] if e["_s"] is not None else -ac[0]["_s"] if all(z.get("_s") != -ac[0]["_s"] for z in ac) else 0
        if n == 2 and ac[0]["_s"] == ac[1]["_s"]: ac[1]["_s"] = -ac[0]["_s"] or 1
        ac.sort(key=lambda e: e["_s"])
    back = [e for e in th if tsize(e["t"])[0] > 330 or e["thing_do"] in ("fly", "float")]; small = [e for e in th if e not in back]
    near = lambda e: (e["w"] and e["w"] not in HELD) or (e["w"] and e["do"] in ("open", "press", "push", "pull", "knock", "climb", "hide", "sit", "sleep", "ride", "hit", "lookup", "point", "cook"))
    # from left to right: everyone needs his width; a thing that is used stands in front of the one who uses it
    row = []
    for i, e in enumerate(ac): a = e["a"]; lie = a.who is not None and e["do"] in ("sleep", "fall", "swim", "fly", "run"); row.append(dict(e=e, a=a, w=a.w * (1.7 if lie else 1.0), h=a.h * (.42 if e["do"] == "sleep" and a.who else .82 if e["do"] in ("sit", "hide", "beg", "ride") else 1.0)))
    gap = 34 if q["cam"] in ("wide", "") else 18; tight = {"hug": -110, "give": 16, "take": 24, "hit": 10, "phone": 60}; reach = {"push": 62, "pull": 50, "press": 34, "open": 20, "knock": 40, "hit": 44, "cook": 0}
    for z in row: z["thing"] = None
    for z in list(row):
        e = z["e"]
        if near(e): h, w, k = tsize(e["w"]); z["thing"] = dict(t=e["w"], w=w, h=h, k=k, own=True, e=dict(thing_do="still", words=e["words"], many=1), y=G - 26)
    x = 0; seq = []
    for i, z in enumerate(row):
        dr = 1 if (i < (len(row) + 1) / 2 or len(chase) > 1) else -1
        if len(row) == 1: dr = {"left": 1, "right": -1}.get(z["e"]["at"], -1 if side.get(z["a"].id, -1) > 0 else 1)
        if z["e"]["do"] == "leave": dr = -dr if len(row) > 1 else dr
        z["dir"] = dr; t = z["thing"]
        if t and z["e"]["do"] in ("hide", "sit", "sleep", "climb", "ride"): seq.append(("on", z, t))
        elif t: seq += [("a", z, None), ("t", z, t)] if dr > 0 else [("t", z, t), ("a", z, None)]
        else: seq.append(("a", z, None))
    for b in back[:2]: h, w, k = tsize(b["t"]); d_ = dict(t=b["t"], w=w * (1 if b["many"] < 2 else 1.6), h=h, k=k, own=False, e=b, y=G - 46); seq.insert(0 if b["at"] == "left" else len(seq), ("t", None, d_))
    for b in small[:2]: h, w, k = tsize(b["t"]); seq.insert(0 if b["at"] == "left" else len(seq) if len(seq) < 2 or b["at"] == "right" else 1, ("t", None, dict(t=b["t"], w=w * min(3, b["many"]), h=h, k=k, own=False, e=b, y=G + 12)))
    for j, (kind, z, t) in enumerate(seq):
        w = max(z["w"], t["w"]) if kind == "on" else z["w"] if kind == "a" else t["w"]
        if j: pz = seq[j - 1]; g = gap + (tight.get(z["e"]["do"], 0) if kind == "a" and z else 0) + (min(0, tight.get(pz[1]["e"]["do"], 0)) if pz[1] and pz[0] == "a" else 0); g = -26 + reach.get((z or pz[1])["e"]["do"], 0) if (kind == "t" and z is pz[1] and z) or (pz[0] == "t" and pz[1] is z and z) else g; x += g if len(chase) < 2 else 170
        cx = x + w / 2; x += w
        if kind != "t": z["x"] = cx
        if kind != "a": t["x"] = cx
    tot = x or 1; off = 540 - tot / 2
    if tot < 420 and len(seq) == 1: off += r.choice((-60, 0, 60))
    for kind, z, t in seq:
        if kind != "t": z["x"] += off; e = z["e"]; els.append(dict(kind="a", e=e, a=z["a"], x=z["x"], y=G + (0 if z["a"].who else -6), dir=z["dir"], h=z["h"], w=z["w"], seat=0, on=t["t"] if kind == "on" else None)); side[z["a"].id] = -1 if z["x"] < 540 else 1
        if kind != "a": t["x"] += off; els.append(dict(kind="t", e=t["e"], t=t["t"], x=t["x"], y=t["y"], h=t["h"], w=t["w"], k=t["k"], own=z["a"] if z else None, flip=bool(z and z["dir"] > 0 and kind == "t")))
        if kind == "on": els[-2]["into"] = INTO.get(t["t"]) if e["do"] in ("ride", "sit", "hide", "sleep") and not (e["do"] == "hide" and t["t"] in ("box", "suitcase")) else None; els[-2]["seat"] = (RIDE.get(t["t"], t["h"] / P * 1000 * .45) if e["do"] == "ride" else SEAT.get(t["t"], t["h"] / P * 1000 * .5)) * P / 1000 if e["do"] in ("sit", "sleep", "ride") else 0; els[-2]["x"] += {"boat": -70, "car": -20, "bus": 60, "plane": 60}.get(t["t"], 0) * (1 if z["dir"] > 0 else -1) * P / 1000 if e["do"] == "ride" else 0; els[-2].update(seat=els[-2]["into"][2] * P / 1000, box=(t["x"], t["y"], t["w"], t["h"])) if els[-2]["into"] else None
    for z in els:                                            # who looks at whom
        if z["kind"] != "a": continue
        e = z["e"]; o = next((w for w in els if w["kind"] == "a" and w["a"] is e["to"]), None) if e["to"] else None; o = o or next((w for w in els if w["kind"] == "t" and w.get("own") is z["a"] and not z["on"]), None) or (next((w for w in els if w["kind"] == "a" and w is not z), None) if len(ac) > 1 and len(chase) < 2 else None); z["aim"] = o
        if o and e["do"] not in ("leave", "run") and abs(o["x"] - z["x"]) > 20: z["dir"] = 1 if o["x"] > z["x"] else -1
        if not o and e["do"] not in ("leave", "run", "sleep") and any(w["kind"] == "t" for w in els) and not z["on"]: w = min((w for w in els if w["kind"] == "t"), key=lambda w: abs(w["x"] - z["x"])); z["dir"] = 1 if w["x"] >= z["x"] else -1
    order = lambda z: (0 if z["kind"] == "t" and z["y"] < G and not (z.get("own") and next((w for w in els if w["kind"] == "a" and w["a"] is z["own"] and w["on"] and (w["into"][0] == 0 if w.get("into") else w["e"]["do"] == "hide" or w["e"]["do"] == "ride" and w["on"] != "bike")), None)) else 1 if z["kind"] == "a" and (z["into"][0] == 0 if z.get("into") else z["e"]["do"] == "hide" or z["e"]["do"] == "ride" and z["on"] != "bike") else 2 if z["kind"] == "t" and z.get("own") and z["y"] < G else 3 if z["kind"] == "a" and z["a"].beast else 4 if z["kind"] == "a" else 5)
    return sorted(els, key=order)
# ---------------------------------------------------------------- drawing one of them
def blinked(t, s): return .04 if (t + s * 1.37) % 3.1 < .10 else 1.0
def popk(t, t0, d=.22): return back((t - t0) / d) if t > t0 else 0.0
def burst(c, x, y, r, t, f=YEL):                           # a star of a hit, .3 s
    if 0 <= t < .30: k = .4 + .6 * out(t / .10); a = 1 - clamp((t - .18) / .12); pts = [((1 if i % 2 else .52) * r * k * math.cos(i * PI / 9 + .2), (1 if i % 2 else .52) * r * k * math.sin(i * PI / 9 + .2)) for i in range(18)]; c.save(); c.translate(x, y); c.drawPath(poly(pts), fill(INK, a)); c.scale(.84, .84); c.drawPath(poly(pts), fill(f, a)); c.scale(.55, .55); c.drawPath(poly(pts), fill("#ffffff", a)); c.restore()
def mark(c, kind, x, y, s, t):
    if kind == "zzz": [text(c, "Z", x + s * (.25 + .34 * i) + 6 * math.sin(t * 2 + i), y - s * (.2 + .42 * i) - s * .10 * ((t * .8) % 1), s * (.42 + .16 * i), "#ffffff", s * .07, rot=-8) for i in range(3) if t * 1.6 % 4 > i]
    elif kind == "love": [heart_(c, x + s * (.5 * math.sin(i * 2.4 + t)), y - s * .3 - s * 1.4 * ((t * .6 + i / 4) % 1), s * .20 * (1 - ((t * .6 + i / 4) % 1) * .5)) for i in range(4)]
    elif kind == "angry": c.save(); c.translate(x + s * .55, y - s * .05); k = .9 + .12 * math.sin(t * 14); c.scale(k, k); [c.drawPath(poly([(a * s * .07, b * s * .24), (a * s * .09, b * s * .09), (a * s * .24, b * s * .07)], False, s * .05), line(INK, s * .13)) for a in (-1, 1) for b in (-1, 1)]; [c.drawPath(poly([(a * s * .07, b * s * .24), (a * s * .09, b * s * .09), (a * s * .24, b * s * .07)], False, s * .05), line("#ff5a4a", s * .075)) for a in (-1, 1) for b in (-1, 1)]; c.restore()
    elif kind == "lines": [c.drawLine(x + s * .98 * math.cos(q), y + s * .55 + s * .98 * math.sin(q), x + s * (1.24 + .06 * math.sin(t * 20)) * math.cos(q), y + s * .55 + s * (1.24 + .06 * math.sin(t * 20)) * math.sin(q), line("#ffffff", s * .08)) for q in (-2.45, -2.0, -1.57, -1.14, -.69)]
    elif kind in ("?", "!"): k = popk(t, .12); k > 0 and text(c, kind, x + s * .62, y + s * .10, s * 1.05 * k, YEL, s * .13, rot=10 + 4 * math.sin(t * 3))
def heart_(c, x, y, s): p = skia.Path(); p.moveTo(x, y + s); p.cubicTo(x - s * 1.7, y - s * .1, x - s * .9, y - s * 1.3, x, y - s * .45); p.cubicTo(x + s * .9, y - s * 1.3, x + s * 1.7, y - s * .1, x, y + s); c.drawPath(p, line(INK, s * .5)); c.drawPath(p, fill("#ff5a7a"))
def walkin(z, q, solo):
    """how a walk is shown: 'scroll' when only the walker matters (the world slides), else he comes and stops"""
    return z["e"]["do"] in ("walk", "sneak", "run") and solo
class Take:
    """One shot of the story: who is where, and how all of it looks at the time t."""
    def __init__(s, st, q, side): s.st, s.q = st, q; s.els = layout(st, q, side); s.ac = [z for z in s.els if z["kind"] == "a"]; s.th = [z for z in s.els if z["kind"] == "t"]; s.go = {z["e"]["do"] for z in s.ac}; s.solo = bool(s.ac) and s.go <= {"walk", "run", "sneak"} and not [z for z in s.th if not z.get("own")]; s.k = .5; s.d = 2.0; s.zmax = 9.0; s.hero = next((z for e in q["on"] if e["a"] for z in s.ac if z["a"] is e["a"]), None)
    def speed(s): return 0.0 if not s.solo else max({"run": 1.45, "walk": .52, "sneak": .26}[g] for g in s.go) * P * (s.hero["dir"] if s.hero else 1)
    def mood(s, z, t):
        e = z["e"]; m = e["face"] or FACE.get(e["do"]) or MF.get(s.q["mood"], "calm"); w = next((o for o in s.ac if o["e"]["do"] == "hit" and o["aim"] is z), None)
        if z["a"].beast and not e["face"]: m = FACE.get(e["do"]) if e["do"] in ("cry", "laugh", "cheer", "dance", "hug", "hide") else "smug" if s.q["mood"] in ("fear", "action", "hook") else "happy"
        return "shock" if w and t > s.k else m
    def actor(s, c, z, t, talk):
        e, a, dr, k, d, q = z["e"], z["a"], z["dir"], s.k, s.d, s.q; v = e["do"]; x, y = z["x"], z["y"]; m = s.mood(z, t); th = z["on"]; near = [w for w in s.th if w.get("own") is a and not z["on"]]; held = e["w"] if e["w"] and not near and not th else None; stop = min(max(k, .55 * d), d - .2) if not s.solo else 1e9; flip = dr < 0
        if v in ("walk", "sneak", "leave") and not s.solo:
            sp = {"walk": .68, "sneak": .38, "leave": .75}[v] * a.h
            if v == "leave": x += dr * sp * t
            elif t < stop: x -= dr * min(sp * (stop - t), 700)
            else: v = "stand"
        if a.who:
            r = AC.act(v, t, d, k, a.h, has=held or (th and v == "ride"), talk=talk); L = {"mood": m, "turn": .62, "open": blinked(t, a.i)} | r["look"]; lk = r["look"].get("mood"); L["mood"] = e["face"] if e["face"] and (v not in ("cry", "laugh", "scream") or v == "scream" and e["face"] == "angry") else (lk or m); L["mood"] = "shock" if m == "shock" and z["e"]["do"] != "hit" else L["mood"]
            if talk > 0 and L["mood"] == "happy" and v != "laugh": L["mood"] = "calm"
            if v in ("walk", "sneak", "leave") and (s.solo or v == "leave" or t < stop): pass
            aim = z["aim"]; dy = 0
            if aim and v in ("stand", "talk", "hold", "take", "give", "beg", "smile", "wave") and "ly" not in r["look"]: ty = aim["y"] - aim["h"] * (.75 if aim["kind"] == "a" else .5); L["ly"] = clamp((ty - (y - a.h * .85)) / 260, -1, 1); L["lx"] = max(.35, L.get("lx", 0)) if abs(aim["x"] - x) > 60 else 0
            if z["seat"]: S = z["seat"]; dy = -S if v == "sleep" else -S + (.44 - r["p"]["y"]) * a.h - .03 * a.h if v == "ride" else -max(0, S - (.44 - r["p"]["y"]) * a.h)
            if v == "climb" and th: x += -dr * a.h * .10; dy = 0
            hitby = next((o for o in s.ac if o["e"]["do"] == "hit" and o["aim"] is z and o is not z), None); u = clamp((t - k) / .22) * (1 - clamp((t - k - .5) / .5)) if hitby and t > k else 0; x += (hitby["dir"] if hitby else 1) * 90 * u
            if z.get("into"): bx, by, bw, bh = z["box"]; dy = -z["seat"]; c.save()
            if z.get("into") and z["into"][1] is None: q_ = P / 1000; jh = ink.joints(r["p"], a.who.get("legs", 1.0), a.who.get("arms", 1.0))["head"]; dy = by - 780 * q_ - y - jh[1] * a.h; x = bx - dr * jh[0] * a.h; c.clipPath(skia.Path().addCircle(bx, by - 780 * q_, 96 * q_), True)
            elif z.get("into"): c.clipRect(skia.Rect.MakeLTRB(-3000, -3000, 4000, by - bh * z["into"][1]))
            px, py = x + dr * r["dx"] * a.h * (1 if v == "hit" else 0), y + r["dy"] * a.h + dy; spin = r["spin"] + (-.45 * u if hitby and hitby["dir"] != dr else 0) * (1 if hitby else 0)
            j = person(c, a.who, px, py, a.h, r["p"], L, flip=flip, ground=r["ground"] and not z["seat"], spin=spin); z["pos"] = (px, py); hx, hy = px + dr * j["rh"][0] * a.h, py + j["rh"][1] * a.h; z["hand"] = (hx, hy); top = py + (j["head"][1] - ink.HR * 1.3) * a.h; hxh = px + dr * j["head"][0] * a.h; z.get("into") and c.restore()
            s.item(c, z, held, r["item"], t, hx, hy, px, py)
            kind = "zzz" if v == "sleep" else "love" if v == "hug" else "?" if v == "think" else "lines" if m == "shock" and k <= t < k + .9 and not r["spin"] else "angry" if m == "angry" and v != "hit" else None
            if v == "sleep": hxh, top = px - dr * a.h * .44, py - a.h * .16
            kind and mark(c, kind, hxh + (0 if kind != "lines" else 0), top, a.h * .16, t - (k if kind == "lines" else 0))
        else:
            r = AC.beast_act(v, t, d, k, m, talk); al = z["aim"]; lk = r.get("look") or ((clamp((al["y"] - al["h"] * .8 - y + a.h * .6) / 400, -1, 1) * 0 + .55, clamp((al["y"] - al["h"] * .8 - (y - a.h * .62)) / 420, -1, 1)) if al else (.35 * math.sin(t * .9), .1)); px, py = x + dr * r["dx"] * a.h * (.35 if v == "hit" else 0) + (r["dx"] * a.h if v in ("scream", "shake", "hide") else 0), y + r["dy"] * a.h - (z["seat"] or 0)
            if v in ("walk", "sneak") and (s.solo or t < stop): r["go"], r["ph"] = 1.0, t * 1.5
            b = 1 + .012 * math.sin(t * 2.6 + a.i); c.save(); c.translate(px, py); c.scale(2 - b, b); CA.beast(c, a.beast, 0, 0, a.k, t, r["go"], r["ph"], r["op"], r["up"], r["mood"], lk, flip=flip and a.beast["kind"] not in ("thing", "blob", "ghost", "eye", "alien", "robot", "skeleton", "shadow", "tree"), a=0.0, spin=r["spin"]); c.restore(); z["pos"] = (px, py); z["hand"] = (px + dr * a.w * .45, py - a.h * .45); held and s.item(c, z, held, "hand", t, *z["hand"], px, py); v == "sleep" and mark(c, "zzz", px + a.w * .2, py - a.h, a.h * .16, t); v == "hug" and mark(c, "love", px, py - a.h, a.h * .16, t); v == "think" and mark(c, "?", px, py - a.h, a.h * .2, t)
        if v == "hit" and z["aim"] and 0 <= t - k < .3: o = z["aim"]; burst(c, (z["x"] * .35 + o["x"] * .65), min(o["y"] - o["h"] * .55, G - 60), 150, t - k)
        if z["e"]["do"] in ("walk", "run", "jump") and a.who and s.solo and z["e"]["do"] == "run": [c.drawCircle(px - dr * (50 + 60 * i + 120 * ((t * 3 + i * .4) % 1)), y - 14 - 40 * ((t * 3 + i * .4) % 1), 26 * (1 - (t * 3 + i * .4) % 1) + 6, fill("#ffffff", .35 * (1 - (t * 3 + i * .4) % 1))) for i in range(3)]
    def item(s, c, z, n, how, t, hx, hy, px, py):
        if not n: return
        h, w, k = tsize(n); a, dr, u = z["a"], z["dir"], s.k; words = z["e"]["words"] or s.q["words"]
        if w > 260 and how != "up": k *= 260 / w; h *= 260 / w
        v = z["e"]["do"]
        if v == "take" and t <= u + .15 and a.who: q = ss((t - u) / .14); gx, gy = px + dr * a.h * .46, py - 4; TH.draw(c, n, lerp(gx, hx, q), lerp(gy, hy + h * .3, q), k, t, words=words); return
        if v == "give" and t > u and z["aim"] and z["aim"]["kind"] == "a": q = ss((t - u) / .30); o = z["aim"]; TH.draw(c, n, lerp(hx, o["x"] + o["dir"] * o["a"].h * .22, q), lerp(hy + h * .3, o["y"] - o["a"].h * .46, q) - 60 * math.sin(PI * q), k, t, words=words); return
        if how == "fly": q = t - u; TH.draw(c, n, hx + dr * 1100 * q, hy - 420 * q + 900 * q * q, k * 1.1, t, rot=q * 700 * dr); return
        if how == "up": bob = 5 * math.sin(t * 5); TH.draw(c, n, px, py - a.h * 1.09 + bob, max(k, a.h * .45 / max(w / k, 1)), t, words=words); return
        if how == "both": TH.draw(c, "openbook" if n == "book" else n, px + dr * a.h * .30, py - a.h * .50, k * (1.0 if n == "book" else 1.15), t, words=words); return
        if how == "ear": TH.draw(c, n, hx + dr * 2, hy + h * .30, k * .8, t, rot=dr * 14); return
        if how or a.beast: rot = {"sword": 35, "knife": 60, "torch": 8, "axe": 20, "hammer": 25, "wand": 40, "broom": 10}.get(n, 0) * dr; TH.draw(c, n, hx + dr * (0 if rot else 6), hy + h * (.16 if n in ("sword", "knife", "torch", "wand", "axe", "hammer", "umbrella", "flag", "broom", "flower", "balloon", "candle") else .42), k * (1.12 if h < 240 else 1), t, a=1.0 if n in ("torch", "candle") else 0.0, rot=rot, words=words)
    def thing(s, c, z, t):
        n, e, k = z["t"], z["e"], s.k; do = e["thing_do"]; x, y, sc, rot, a = z["x"], z["y"], z["k"], 0.0, 0.0; h = z["h"]; ow = next((w for w in s.ac if w["a"] is z.get("own")), None); v = ow["e"]["do"] if ow else ""; u = t - k
        if n in ("candle", "torch", "campfire", "lantern", "lamp", "tv", "computer"): a = 1.0
        if v in ("open", "press", "pull", "take") or do == "open": a = ss((u + .06) / .26)
        if v == "push": x += ow["dir"] * 26 * t
        if v in ("hit",) or do in ("shake", "ring", "break", "explode"): rot = 7 * math.sin(t * 62) * (math.exp(-max(0, u) / .28) if u > 0 else 0) if do != "ring" else 5 * math.sin(t * 60) * (1 if u > -.1 else 0)
        if v == "knock": x += 3 * math.sin(t * 50) * (1 if (t * 4) % 1 < .3 and t < 1 else 0)
        if do in ("fall", "drop"): q = max(0, -u); y -= 2400 * q * q + 900 * q; sc *= 1.0; rot = 40 * q
        if do == "appear": sc *= max(.001, popk(t, k - .05))
        if do in ("vanish", "disappear"): sc *= max(.001, 1 - ss(u / .2))
        if do in ("fly", "float"): y -= 380 + 26 * math.sin(t * 1.7); rot = 5 * math.sin(t * 1.3)
        if do == "grow": sc *= 1 + .9 * ss((u + .1) / .5)
        if do == "shrink": sc *= 1 - .62 * ss((u + .1) / .5)
        if do == "spin": rot = t * 260
        if do == "roll": x += 160 * (t - s.d / 2); rot = 200 * (t - s.d / 2)
        if do == "move": x += 60 * math.sin(t * 2.2)
        if do == "glow" or n in ("gem", "star", "treasure", "trophy"): glow(c, x, y - h * .5, max(h, 160) * (.95 + .08 * math.sin(t * 4)), YEL, .55 if do == "glow" else .28)
        many = max(1, min(5, e["many"]))
        if v == "press" and ow["a"].h > 0 and h < ow["a"].h * .5: up = ow["a"].h * .47 - h * .4; rect(c, x - z["w"] * .32, y - up, z["w"] * .64, up, "#7a8698", 8, 10); rect(c, x - z["w"] * .44, y - up - 6, z["w"] * .88, 26, "#9aa6b8", 8, 8); y -= up; z["y0"] = up
        for i in range(many): dx = (i - (many - 1) / 2) * min(z["w"] / many if many > 1 else 0, 260); c.save(); c.translate(x + dx, y); sc_ = sc * (1 - .04 * (i % 2)); hh = 0 if do in ("fly", "spin", "roll") else 0; c.translate(0, -h * .5 if do in ("spin", "roll") else 0); c.rotate(rot); c.translate(0, h * .5 if do in ("spin", "roll") else 0); TH.draw(c, n, 0, 0, sc_, t + i * .7, a, flip=z.get("flip", False) and n in ("lever", "chair", "car", "bus", "boat", "plane", "bike", "bathtub", "bed"), words=e["words"] or s.q["words"] or ("?" if n == "sign" else "")); c.restore()
        if do == "burn": [TH.draw(c, "fire", x + (i - 1) * z["w"] * .30, y - h * .25, P / 1000 * 1.1, t + i * .4, 1.0) for i in range(3)]
        if do in ("break", "explode") or v == "hit": burst(c, x, y - h * .5, 260 if do == "explode" else 170, u)
        z["now"] = (x, y)
    def draw(s, c, t, speak):
        sh = s.speed() * t
        if s.solo:                                          # the world slides under the feet
            st = ST.still(s.q["place"], s.q["light"], s.st.seed % 40); B_ = BW - 60; off = (sh + (s.q["i"] * 377) % B_) % (2 * B_); k = st.width() / BW; src = skia.Rect.MakeXYWH(30 * k, 0, st.width() - 60 * k, st.height())          # (the outer edges carry outlines: they are left out)
            for i in range(-1, 3):
                xx = X0 - off + i * B_
                if xx > 1500 or xx + B_ < -420: continue
                c.save(); c.translate(xx + (B_ if i % 2 else 0), 0); i % 2 and c.scale(-1, 1); c.drawImageRect(st, src, skia.Rect.MakeXYWH(0, Y0, B_ + 1, BH), SMP); c.restore()
        else: ST.place(c, s.q["place"], t, s.q["light"], s.st.seed % 40)
        for z in s.els:
            c.save()
            try: s.actor(c, z, t, speak if s.q["who"] is z["a"] else 0.0) if z["kind"] == "a" else s.thing(c, z, t)
            except Exception as x: os.environ.get("HC_STRICT") and traceback.print_exc()
            c.restore()
# ---------------------------------------------------------------- the camera
BODY = {"walk", "run", "jump", "fall", "dance", "throw", "climb", "fly", "swim", "leave", "sneak", "push", "pull", "hit", "hug", "ride", "sleep", "cheer", "sit", "wake", "beg", "give", "carry", "knock", "open", "press", "cook", "hide"}
CAMS = {"wide": "wide", "full": "full", "far": "wide", "group": "full", "medium": "medium", "mid": "medium", "close": "close", "closeup": "close", "close-up": "close", "face": "close", "huge": "huge", "extreme": "huge", "eyes": "huge", "thing": "thing", "object": "thing", "insert": "thing", "detail": "thing"}
def bound(cx, cy, z, m=1.0, free=False): hw, hh = W / 2 / z * m, H / 2 / z * m; return (cx if free else clamp(cx, X0 + hw, X0 + BW - hw) if 2 * hw < BW else X0 + BW / 2), (clamp(cy, Y0 + hh, Y0 + BH - hh) if 2 * hh < BH else Y0 + BH / 2)
def look_at(T, kind, z, t):
    """the middle of the picture and how near it is: (x, y, zoom)"""
    E_ = T.els
    if kind in ("wide", "full") or z is None:
        if not E_: return 540, 1000, 1.06
        x0 = min(q["x"] - q["w"] / 2 for q in E_); x1 = max(q["x"] + q["w"] / 2 for q in E_); top = min(q["y"] - q["h"] * (.80 if q["kind"] == "t" and q["h"] > 700 and T.ac and kind == "full" else 1) - q.get("seat", 0) - (450 if q["kind"] == "t" and q["e"]["thing_do"] in ("fly", "float") else a_up(q)) for q in E_); bw, bh = x1 - x0 + 90, G + 24 - top
        k = clamp(min(1010 / bw, 940 / bh), .82, 1.18 if kind == "wide" else 2.35); T.zmax = 1120 / bw if T.ac or T.th else 9; return (x0 + x1) / 2, G + 24 - (1262 - 960) / k, k
    if z["kind"] == "t":
        if z["w"] > 900 or z["h"] > 1000: k = clamp(min(980 / z["w"], 940 / z["h"]), .9, 3)
        else: k = clamp(min(720 / max(z["w"], 60), 700 / max(z["h"], 60)), 1.1, 5.2)
        x, y = z.get("now", (z["x"], z["y"])); y = z["y"] if z["e"]["thing_do"] in ("fall", "drop") else y; return x, y - z["h"] * .5 + (0 if z["e"]["thing_do"] not in ("fly", "float") else -380) + 150 / k, k
    a = z["a"]; px, py = z.get("pos", (z["x"], z["y"])); v = z["e"]["do"]; lie = v in ("sleep", "fall", "swim", "fly")
    if kind == "hand" and z.get("hand"): n = z["e"]["w"]; h, w, _ = tsize(n) if n else (120, 120, 1); k = clamp(560 / max(h, w, 90), 1.6, 5.0); return z["hand"][0], z["hand"][1] + 110 / k, k
    if a.who:
        R = ink.HR * a.h * a.who.get("hd", 1.0); hy = py - (.44 + .265) * a.h - R + (.19 * a.h if v in ("sit", "hide", "beg", "ride") else 0); hx = px
        if v == "sleep": hx, hy = px - z["dir"] * a.h * .42, py - a.h * .07
        elif lie: hx, hy = px, py - a.h * .5
        else: hx = px + z["dir"] * a.h * {"run": .16, "push": .20, "sneak": .14, "hide": .12}.get(v, .02)
        if lie and v != "sleep": k = clamp(760 / a.h, 1.0, 3.0); return hx, hy + 120 / k, k
        nt = next((w for w in T.th if w.get("own") is a and w["w"] < 900), None)
        if kind == "medium" and nt: x0, x1 = min(px - a.w * .5, nt["x"] - nt["w"] / 2), max(px + a.w * .5, nt["x"] + nt["w"] / 2); k = clamp(min(980 / (x1 - x0), 900 / max(a.h, nt["h"] * .8)), 1.0, 2.8); return (x0 + x1) / 2, G - max(a.h, nt["h"] * .8) * .5 + 60 / k, k
        if kind == "medium": k = clamp(600 / (a.h * .52), 1.2, 3.2); return hx + z["dir"] * 60 / k, hy + a.h * .10 + 210 / k, k
        k = clamp((235 if kind == "close" else 370) / R, 1.5, 9); return hx, hy + (150 if kind == "close" else 120) / k, k
    hh = a.h; w = a.w; fy = py - hh * .60
    if kind == "medium": k = clamp(min(860 / w, 860 / hh), .9, 3.0); return px, py - hh * .52 + 170 / k, k
    k = clamp((900 if kind == "close" else 1350) / w, 1.2, 6); return px, fy + 130 / k, k
def a_up(q): return q["a"].h * {"jump": .55, "fly": .45, "climb": .35, "cheer": .2, "carry": .35, "scream": .1, "wave": .1, "dance": .1}.get(q["e"]["do"], .04) if q["kind"] == "a" else 0
def direct(T, words, last, r, first):
    """the framings of one shot: [(from, kind, who, move, extra)]"""
    q, d, k = T.q, T.d, T.k; hero = T.hero; sp = next((z for z in T.ac if z["a"] is q["who"]), None); star_ = " ".join(w[0] for w in words[q["star"]:q["star"] + max(1, q["stars"])]).lower() if q["star"] is not None and words else ""; foc = None
    if star_:
        n = TH.name_of(star_); foc = next((z for z in T.th if z["t"] == n), None) or next((z for z in T.ac if z["a"].id.lower() in star_ or star_ in z["a"].id.lower() or star_ in str(z["a"].d.get("is", "")).lower()), None) or next(((z, "hand") for z in T.ac if z["e"]["w"] and z["e"]["w"] == n), None)
    other = next((z for z in T.ac if z is not (sp or hero)), None); main = sp or hero; tm = next((z for z in T.th), None); body = main is not None and main["e"]["do"] in BODY; strong = main is not None and T.mood(main, 0) in ("shock", "scared", "angry", "sad")
    big = {id(z): z for z in T.th if z["w"] > 500 or z["h"] > 700}
    want = CAMS.get(q["cam"]); pick = []
    def F(kind, z=None): return (kind, z)
    if want == "thing": pick.append(F("thing", tm) if tm else F("hand", main) if main and main["e"]["w"] and not main["on"] else F("full"))
    elif want in ("medium", "close", "huge"): pick.append(F(want, main or tm))
    elif want: pick.append(F(want))
    elif first: pick.append(F("full") if T.ac or T.th else F("wide"))
    elif q["new"]: pick.append(F("full") if last[0] == "wide" or body and len(T.ac) > 1 else F("wide"))
    elif body: pick.append(F("full"))
    elif sp: pick.append(F("medium", sp) if last[0] != "medium" or last[1] is not sp["a"] else F("close", sp))
    elif len(T.els) > 1: pick.append(F("full") if last[0] not in ("full", "wide") else F("close" if strong else "medium", main or tm))
    else: pick.append(F("medium", main) if last[0] != "medium" else F("close", main)) if main else pick.append(F("thing", tm) if tm else F("wide"))
    more = []
    if foc: more.append(F("hand", foc[0]) if isinstance(foc, tuple) else F("close" if foc["kind"] == "a" else "thing", foc))
    if main and main["e"]["w"] and main["e"]["w"] in HELD and not main["on"] and main["e"]["do"] not in BODY: more.append(F("hand", main))
    if tm and not foc and tm["e"]["thing_do"] != "still": more.append(F("thing", tm))
    if other: more.append(F("close" if strong or q["mood"] in ("fear", "action") else "medium", other))
    if main and not body: more.append(F("close", main))
    if tm: more.append(F("thing", tm))
    if main: more += [F("medium", main), F("close", main)]
    more.append(F("full")); key = lambda f: (f[0], (f[1]["a"] if f[1]["kind"] == "a" else f[1]["t"]) if f[1] else None)
    near = {"wide": 0, "full": 1, "medium": 2, "hand": 3, "thing": 3, "close": 3, "huge": 4}
    if key(pick[0]) == last and not want and not q["new"] and not (body and len(T.ac) > 1): pick[0] = next((f for f in more if key(f) != last and near[f[0]] != near[last[0]]), pick[0])
    n = 1 if d < 2.05 else 2 if d < 4.1 else 3 if d < 6.4 else 4
    while len(pick) < n:
        c_ = next((f for f in more if key(f) != key(pick[-1]) and (f[1] is not pick[-1][1] or abs(near[f[0]] - near[pick[-1][0]]) > 0) and all(key(f) != key(p) for p in pick)), None) or next((f for f in (F("full"), F("close", main)) if key(f) != key(pick[-1]) and (f[1] or f[0] == "full")), F("full")); more = [m for m in more if m is not c_]; pick.append(c_)
    ts = [0.0] + [d * i / n for i in range(1, n)]
    if n > 1:
        kk = k - .10; j = min(range(1, n), key=lambda i: abs(ts[i] - kk))
        if .75 < kk < d - .65: ts[j] = kk
        starts = [w[1] for w in words]                       # a cut falls between two words
        for i in range(1, n):
            if i != j and starts: ts[i] = min((x - .03 for x in starts if ts[i - 1] + .7 < x), key=lambda x: abs(x - ts[i]), default=ts[i])
        ts = [x for i, x in enumerate(ts) if i == 0 or (x - ts[i - 1] > .55 and d - x > .5)]
    out_ = []
    for i, (t0, f) in enumerate(zip(ts, pick)): fear = q["mood"] in ("fear", "action"); mv = r.choice(("in", "in", "out", "left", "right")) if f[0] in ("wide", "full", "medium") else r.choice(("in", "in", "still")); out_.append(dict(t=t0, kind=f[0], z=f[1], mv=mv, rot=r.choice((-3.6, 3.6)) if fear and f[0] in ("close", "huge") and r.random() < .5 else 0.0, rays=f[0] in ("close", "huge") and f[1] is not None and f[1]["kind"] == "a" and T.mood(f[1], k + .1) in ("shock", "angry") and k <= t0 + .3 and r.random() < .6))
    return out_, key(pick[len(out_) - 1])
# ---------------------------------------------------------------- the film
class Film:
    def __init__(s, story, lines, audio):
        """lines[i]: {"dur", "words": [[word, from, to, stop]]} or None; audio[i]: samples at 24 kHz"""
        s.st = story if isinstance(story, Story) else Story(story); s.LN, s.VO = lines, audio; s.T0 = {}; s.takes = []; s.cuts = []; s.ev = []; s.bad = set(); side = {}; t = .10; last = (None, None); r = random.Random(s.st.seed); s.surf = None; n = len(s.st.shots); s.sec = []
        for i, q in enumerate(s.st.shots):
            L = lines[i]; T = Take(s.st, q, side); a = t; loud = q["sound"] or next((x for x in (T.loud(e) for e in q["on"]) if x), None); say = L["dur"] if L else 0; wd = L["words"] if L else []; before = q["sound"] in ("knock", "phone", "bell", "alarm", "ding") and i > 0 and say; lead = .06 if i == 0 else .55 if before else .05
            s.T0[i] = a + lead; e = a + lead + say; tail = (.20 if wd and wd[-1][3] else .10) + (.10 if q["mood"] in ("fear", "sad") else 0); k = None
            if wd and q["star"] is not None: k = lead + wd[min(q["star"], len(wd) - 1)][1]
            late = loud and not before and (k is None or q["star"] >= len(wd) - 2)
            if late: k = lead + say + .04; tail = max(tail, .62)
            if k is None: k = lead + max(.35, say * .45)
            d = max(lead + say + tail, q["secs"], 1.0 if not say else 0); T.k, T.d, T.lead = k, d, lead; cs, last = direct(T, [[w[0], w[1] + lead, w[2] + lead, w[3]] for w in wd], last, r, i == 0); T.cuts = cs; s.takes.append((a, T)); s.cuts += [(a + c_["t"], i, c_) for c_ in cs]; s.sec.append((a, q["mood"])); s.events(a, T, loud, before, i); t = a + d
        s.end = t; s.card = None
        if s.st.a and s.st.b: s.card = t; s.end = t + (lines[n]["dur"] + 1.0 if n in lines and lines[n] else 3.6); s.T0[n] = t + .25; s.sec.append((t, "choice")); s.ev += [(t - .02, "whoosh", .5, 0), (t + .30, "pop", .5, -.4), (t + .75, "pop", .5, .4)]
        s.words = {i: [[w[0], s.T0[i] + w[1], s.T0[i] + w[2], w[3]] for w in L["words"]] for i, L in (lines.items() if isinstance(lines, dict) else enumerate(lines)) if L}; s.env = {}
        for i, a in (audio.items() if isinstance(audio, dict) else enumerate(audio)):
            if a is not None and len(a): m = 800; z = np.sqrt(np.array([np.mean(a[j:j + m] ** 2) for j in range(0, len(a), m)]) + 1e-9); s.env[i] = np.clip(z / (np.percentile(z, 92) + 1e-6), 0, 1)
    def events(s, a, T, loud, before, i):
        q, k, d = T.q, T.k, T.d; add = lambda t, n, g=1.0, p=0.0: s.ev.append((t, n, g, p))
        if q["new"] and i: add(a - .10, "whoosh", .38)
        if before: add(a + .04, q["sound"], .9)
        elif q["sound"]: add(a + k, q["sound"], .9)
        for z in T.ac:
            v = z["e"]["do"]; pan = clamp((z["x"] - 540) / 900, -.5, .5)
            if v in ("walk", "sneak", "leave", "run"): hz_ = {"walk": 3.8 if not T.solo else 3.0, "leave": 3.8, "sneak": 2.3, "run": 5.4}[v]; [add(a + j / hz_ + .05, "step", .15 if v != "sneak" else .09, pan) for j in range(int((d if T.solo or v == "leave" else max(k, .55 * d)) * hz_))]
            if v == "jump": add(a + k - .28, "jump", .35, pan); add(a + k + .28, "land", .4, pan)
            if v == "eat": [add(a + j / 1.5 + .2, "crunch", .16, pan) for j in range(int(d * 1.5))]
            if v == "throw": add(a + k, "swish", .5, pan)
            if v == "hit": add(a + k, "punch", .8, pan)
            if v in ("take", "give"): add(a + k, "swish", .22, pan)
            if v == "open" and not loud: add(a + k, "door" if z["e"]["w"] in ("door", "irondoor", "elevator", "fridge", "window", None) else "click", .35, pan)
            if v == "press": add(a + k, "click", .7, pan)
            if v == "cry" and not loud: add(a + .1, "sob", .12, pan)
        for z in T.th:
            do = z["e"]["thing_do"]
            if do in ("fall", "drop"): add(a + k - .30, "fall", .3); add(a + k, "land", .9)
            if do in ("appear",): add(a + k, "pop", .6)
            if do in ("vanish", "disappear"): add(a + k, "poof", .5)
            if do in ("glow", "grow"): add(a + k - .1, "magic", .35)
            if do == "burn": add(a, "fire", .25)
        if q["star"] is not None and not (loud and abs(k - T.lead) < 9 and q["sound"]): add(a + k - .02, "thump", .55 if q["mood"] in ("fear", "hook", "action") else .32)
        if q["big"]: add(a + max(.1, k - .05), "pop", .4)
        for c_ in T.cuts[1:]: add(a + c_["t"] - .06, "tick", .10)
        if "lightning" in q["fx"] or "thunder" in q["fx"]: add(a + .1, "thunder", .5)
        if "rain" in q["fx"]: add(a, "rain", .2)
        if "confetti" in q["fx"]: add(a + k, "cheer", .3)
    def at(s, T): return max(j for j in range(len(s.cuts)) if s.cuts[j][0] <= max(T, s.cuts[0][0]) + 1e-6)
    def shot(s, c, T, j):
        t0, i, C = s.cuts[j]; a, K = s.takes[i]; t = T - a; q = K.q; end = s.cuts[j + 1][0] if j + 1 < len(s.cuts) else (s.card or s.end); d = end - t0; u = clamp((T - t0) / d); talk = 0.0
        if q["who"] is not None and i in s.env: m = int((T - s.T0[i]) * 30); talk = float(s.env[i][m]) if 0 <= m < len(s.env[i]) else 0.0
        if K.hero is None or "pos" not in K.hero:            # the first time everybody is drawn once, so that the camera knows where they are
            sf = skia.Surface(8, 8); K.draw(sf.getCanvas(), t, 0)
        cx, cy, z = look_at(K, C["kind"], C["z"], t); hit_ = T - a - K.k; hitk = q["star"] is not None or q["sound"]; mv = C["mv"]
        z *= {"in": 1 + .075 * u, "out": 1.085 - .075 * u, "still": 1.03, "left": 1.05, "right": 1.05}[mv]; cx += {"left": 1, "right": -1}.get(mv, 0) * (u - .5) * 60 / z
        if hitk and hit_ > -.04: z *= 1 + .085 * ss((hit_ + .04) / .09)
        z = min(z, max(K.zmax, .82)) if C["kind"] in ("wide", "full") else z
        rot = C["rot"] * (.75 + .25 * u); sh = 0
        if hitk and 0 <= hit_ < .5 and (q["mood"] in ("fear", "action", "hook", "epic") or q["sound"] in LOUD): sh = 20 * math.exp(-hit_ / .13)
        if "run" in K.go: sh = max(sh, 4)
        cx, cy = bound(cx, cy, z, 1.0 + abs(rot) * .022, K.solo); ox, oy = sh * (math.sin(t * 71) + math.sin(t * 97)) * .5, sh * (math.sin(t * 83 + 1) + math.sin(t * 61)) * .5; c.save(); c.translate(W / 2 + ox, H / 2 + oy); c.rotate(rot); kk = 1 + sh * .0016; c.scale(z * kk, z * kk); c.translate(-cx, -cy); K.draw(c, t, talk)
        c.restore()
        if C["rays"] and 0 <= hit_ < 9 and C["z"].get("pos"):  # the shock: rays behind a single face
            pass
        s.over(c, K, t, T)
    def safe(s, c, T, j):
        """one picture that cannot be drawn must not cost the film: then the place and the people are shown simply"""
        try: s.shot(c, T, j)
        except Exception:
            if os.environ.get("HC_STRICT"): raise
            a, K = s.takes[s.cuts[j][1]]; j in s.bad or (s.bad.add(j), print("a shot is shown simply:", j, traceback.format_exc()[-300:], flush=True)); c.restoreToCount(1); c.resetMatrix(); c.clear(0xFF000000); c.save(); c.translate(0, -230)
            try: K.draw(c, T - a, 0.0)
            except Exception: pass
            c.restoreToCount(1); c.resetMatrix()
    def over(s, c, K, t, T):
        q, k = K.q, K.k; fx = q["fx"]; r = random.Random(q["i"])
        if q["light"] == "dark" and q["place"] not in ("space", "moon"): put(c, gloom(), 0, 0, W, H)
        if "rain" in fx: [c.drawLine(x, y, x - 14, y + 70, line("#c8e0f4", 5, .55)) for x, y in (((r.uniform(0, 1200) - T * 220) % 1200 - 60, (r.uniform(0, 2100) + T * 2300) % 2100 - 100) for _ in range(70))]
        if "snow" in fx: [c.drawCircle((r.uniform(0, 1200) + 40 * math.sin(T + i)) % 1200 - 60, (r.uniform(0, 2000) + T * r.uniform(140, 300)) % 2000 - 40, r.uniform(5, 13), fill("#ffffff", .9)) for i in range(60)]
        if "confetti" in fx and t > k: [(c.save(), c.translate(r.uniform(0, 1080) + 50 * math.sin(T * 3 + i), (r.uniform(-1500, 300) + (t - k) * r.uniform(700, 1100))), c.rotate(T * 300 + i * 40), rect(c, -11, -18, 22, 36, r.choice((YEL, REDH, GRN, BLU, VIO)), 0), c.restore()) for i in range(80)]
        if "lightning" in fx or "thunder" in fx: u = t - .1; u > 0 and (u < .07 or .13 < u < .20) and c.drawRect(skia.Rect.MakeWH(W, H), fill("#ffffff", .75))
        if "smoke" in fx: [c.drawCircle(r.uniform(0, 1080), 1700 - (r.uniform(0, 1500) + T * 260) % 1500, r.uniform(60, 150), fill("#c8ccd8", .16)) for _ in range(16)]
        if "sparkle" in fx or "magic" in fx: [spark(c, r.uniform(60, 1020), r.uniform(300, 1250), 34 * max(0, math.sin(T * 4 + i * 1.7)), YEL) for i in range(16)]
        if "speed" in fx or "run" in K.go: [c.drawLine(x, y, x + 220, y, line("#ffffff", 7, .30)) for x, y in ((((r.uniform(0, 1500) - T * 2600 * (1 if K.speed() >= 0 else -1)) % 1500) - 220, r.uniform(120, 1240)) for _ in range(12))]
        if q["big"]:
            u = t - max(.08, k - .06); z = popk(t, max(.08, k - .06), .20)
            if u > 0: w = font(150).measureText(q["big"].upper()); g = min(1, 900 / w); c.save(); c.translate(540, 440); c.rotate(-3.5 + .6 * math.sin(T * 2)); c.scale(z * g, z * g); text(c, q["big"].upper(), 0, 60, 150, HOT.get(q["mood"], YEL), 30); c.restore()
    def frame(s, T):
        s.surf = s.surf or skia.Surface(W, H); c = s.surf.getCanvas(); c.restoreToCount(1); c.resetMatrix(); c.clear(0xFF000000)
        if s.card and T >= s.card:
            if T - s.card < .62: s.safe(c, s.card - .02, s.at(s.card - .02)); c.restoreToCount(1); c.resetMatrix()
            s.choice(c, T - s.card, s.end - s.card)
        else:
            j = s.at(T); s.safe(c, T, j); i = s.cuts[j][1]; near = min((abs(T - x[0] - .0) for x in s.cuts if s.takes[x[1]][1].q["new"] and x[2]["t"] == 0 and x[1] > 0), default=9)
            if near < .07: a = s.surf.toarray(colorType=skia.kBGRA_8888_ColorType); a = cv2.blur(a, (int(150 * (1 - near / .07)) | 1, 1)); c.restoreToCount(1); c.resetMatrix(); c.drawImage(skia.Image.fromarray(a.copy(), colorType=skia.kBGRA_8888_ColorType), 0, 0)
        c.restoreToCount(1); c.resetMatrix(); put(c, edge(), 0, 0, W, H); ks = sorted(k for k in s.words if k < len(s.st.shots))
        for n_, i in enumerate(ks):
            if s.T0[i] - .02 <= T < min(s.T0[i] + s.LN[i]["dur"] + .26, s.T0[ks[n_ + 1]] - .03 if n_ + 1 < len(ks) else 1e9):
                q = s.st.shots[i] if i < len(s.st.shots) else None; wd = s.words[i]; hot = {}
                if q and q["who"] is not None: hot = {w[0].upper().strip("'"): tint(q["who"].col) for w in wd}
                if q and q["star"] is not None: hot = hot | {w[0].upper().strip("'"): HOT.get(q["mood"], YEL) for w in wd[q["star"]:q["star"] + max(1, q["stars"])]}
                caption(c, wd, T, {k_.lower(): v for k_, v in hot.items()})
        f = cv2.cvtColor(s.surf.toarray(colorType=skia.kRGBA_8888_ColorType), cv2.COLOR_RGBA2RGB); return cv2.addWeighted(cv2.add(f, grain()[int(T * 12) % 4]), 1.0, f, 0.0, -4)
    def choice(s, c, t, d):
        """the end: two ways, the viewers choose"""
        F_ = (("a", "#3a7ac0", 0, s.st.a), ("b", "#c8503a", 1, s.st.b)); L = s.st.shots[-1]; hero = next((a for a in s.st.actors if a.who), s.st.actors[0] if s.st.actors else None)
        for n, f, i, v in F_:
            k = out((t - .05 - .18 * i) / .28); y0 = i * 960; c.save(); c.clipRect(skia.Rect.MakeXYWH(0, y0, W, 960)); c.translate((1 - k) * (1100 if i else -1100), 0); c.clipRect(skia.Rect.MakeXYWH(0, y0, W, 960)); c.drawRect(skia.Rect.MakeXYWH(0, y0, W, 960), fill(f)); [c.drawPath(poly([(540, y0 + 480), (540 + 1500 * math.cos(q + t * .12), y0 + 480 + 1500 * math.sin(q + t * .12)), (540 + 1500 * math.cos(q + .16 + t * .12), y0 + 480 + 1500 * math.sin(q + .16 + t * .12))]), fill(mix(f, "#ffffff", .14))) for q in [z * PI / 9 for z in range(18)]]
            n_ = TH.name_of(v.get("thing") or v.get("text")); a = s.st.find(v.get("id") or v.get("thing") or "") if not n_ else None; cx, by = 700, y0 + 690
            if n_: h, w, _ = tsize(n_); z = min(470 / h, 560 / w) * P / 1000 * (h / (TH.height(n_)[0] * P / 1000)); b = 1 + .02 * math.sin(t * 5 + i); TH.draw(c, n_, cx, by, z * b, t, .5 + .5 * math.sin(t * 2), words=v.get("words", "?"))
            elif a and a.beast: CA.beast(c, a.beast, cx, by, min(500 / a.beast["nat"], 640 / max(640, a.beast.get("wide", 0))), t, 0, 0, .4 + .3 * math.sin(t * 3), .5, "smug", (0, 0))
            elif a or hero: h_ = a or hero; h_.who and person(c, h_.who, cx, by + 90, 600, AC.act(AC.verb(v.get("do") or v.get("text")), t, d, .8, 600)["p"], {"mood": "grit"})
            p = popk(t, .22 + .2 * i); c.save(); c.translate(215, y0 + (470 if i else 520)); c.scale(p, p); E_ = 150; oval(c, 0, 0, E_, E_, "#fffaf0", 16); text(c, n.upper(), 0, 82, 230, f, 0); c.restore(); tx = clean(v.get("text")).upper(); w = font(92).measureText(tx); g = min(1, 960 / w); c.save(); c.translate(540, y0 + (840 if i else 850)); c.scale(g, g); text(c, tx, 0, 0, 92, "#ffffff", 24); c.restore(); c.restore()
        k = out((t - .05) / .28); c.drawRect(skia.Rect.MakeXYWH(0, 950, W * k, 20), fill(INK))
LOUD = {"boom", "crash", "scream", "thunder", "explosion", "glass", "roar", "punch", "slam", "bang", "growl"}
SND = {"scream": "scream", "hit": "punch", "fall": "fall", "knock": "knock", "laugh": None}
def _loud(T, e): return (SND.get(e["do"]) if e["a"] else {"break": "glass", "explode": "explosion", "fall": None}.get(e["thing_do"]))
Take.loud = _loud
def spark(c, x, y, r, f): r > 1 and c.drawPath(poly([(x, y - r), (x + r * .22, y - r * .22), (x + r, y), (x + r * .22, y + r * .22), (x, y + r), (x - r * .22, y + r * .22), (x - r, y), (x - r * .22, y - r * .22)]), fill(f))
@functools.lru_cache(None)
def gloom(): return picture(W, H, lambda c: c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Shader=skia.GradientShader.MakeRadial((W / 2, 860), 1000, [col("#05060f", 0), col("#05060f", .12), col("#05060f", .72)], [0, .45, 1]))), k=.25)
