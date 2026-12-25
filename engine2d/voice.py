"""voice.py - every line gets a voice and the time of every word. Kokoro (free, runs on a normal processor)."""
import os, re, json, sys, urllib.request, numpy as np
SR = 24000; BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"; _k = {}
def engine():
    if not _k:
        from kokoro_onnx import Kokoro
        d = os.environ.get("HC_VOICES", "/tmp"); fs = [f"{d}/kokoro-v1.0.onnx", f"{d}/voices-v1.0.bin"]
        for f in fs:
            if not os.path.exists(f) or os.path.getsize(f) < 1e6: urllib.request.urlretrieve(BASE + os.path.basename(f), f + ".part"); os.replace(f + ".part", f)
        _k["k"] = Kokoro(*fs)
    return _k["k"]
NARR = {"puck": "am_puck", "michael": "am_michael", "deep": "am_onyx", "george": "bm_george", "heart": "af_heart", "bella": "af_bella", "emma": "bf_emma"}
MEN, WOMEN = ("am_onyx", "am_michael", "am_eric", "am_fenrir", "bm_george"), ("af_bella", "af_sarah", "bf_emma", "af_nova")
def cast_voice(a, narrator="am_puck"):
    """(voice, speed, pitch by reading faster or slower, melody, colour) for a person or a creature"""
    k = str(a.d.get("is", "")).lower(); i = a.i; pick = lambda L: next((v for v in L[i % len(L):] + L[:i % len(L)] if v != narrator), L[0])
    if a.who:
        top = a.who.get("top"); kid = a.h < 520 and "baby" not in k
        if "baby" in k: return "af_heart", .85, 1.32, 1.25, ""
        if kid: return ("af_heart" if a.who.get("dress") or i % 2 else "af_nova"), .86, 1.17 if a.who.get("dress") else 1.09, 1.18, ""
        if re.search("grandma|old woman|witch", k): return "bf_isabella" if "witch" not in k else "bf_emma", .88, .97 if "witch" not in k else 1.06, 1.3, ""
        if re.search("grandpa|old|wizard|santa", k): return "bm_lewis" if "santa" not in k else "am_santa", .86, .94, 1.15, ""
        if a.who.get("dress") or re.search("woman|girl|queen|mom|mother|princess|lady", k): return pick(WOMEN), .98, 1.0, 1.15, ""
        if re.search("king|boss|landlord|knight|pirate|zombie|vampire|clown", k): return "bm_george" if "clown" not in k else "am_fenrir", .92, .95 if "clown" not in k else 1.15, 1.2, ""
        return pick(MEN), .96, 1.0, 1.12, ""
    b = a.beast["kind"]; big = a.h > 640
    if b == "robot": return "am_echo", .92, 1.0, .35, "robot"
    if b in ("ghost",): return "af_nicole", .92, 1.03, 1.2, "echo"
    if b in ("shadow", "tree", "skeleton"): return "am_onyx", .84, .84, 1.0, "echo"
    if b in ("blob", "bird", "spider", "eye") and not big: return "af_bella", .86, 1.30, 1.35, ""
    if b in ("cat", "dog", "snake", "alien"): return ("af_nicole" if b == "snake" else "af_sky" if b == "cat" else "am_puck" if narrator != "am_puck" else "am_fenrir"), .92, 1.10 if b != "alien" else 1.22, 1.25, "robot" if b == "alien" else ""
    if b == "thing": return "bm_fable", .92, .90 if big else 1.12, 1.2, "echo" if big else ""
    return "am_onyx", .88, .80 if big else .90, 1.1, ""
def trim(a): l = np.where(np.abs(a) > .012)[0]; return a[max(0, l[0] - 300):l[-1] + 900] if len(l) else a
def lively(a, k, up=0.0):
    """The melody of the voice is made livelier (k > 1) or flatter."""
    if abs(k - 1) < .02 and not up: return a
    try:
        import parselmouth; from parselmouth.praat import call
        s = parselmouth.Sound(a.astype(float), SR); m = call(s, "To Manipulation", .01, 70, 400); p = call(m, "Extract pitch tier"); f = s.to_pitch(.01, 70, 400).selected_array["frequency"]; f = f[f > 0]; med = float(np.median(f)); call(p, "Formula", f"{med}*(self/{med})^{k}*{2 ** (up / 12)}"); call([p, m], "Replace pitch tier"); return call(m, "Get resynthesis (overlap-add)").values[0].astype(np.float32)
    except Exception: return a
def colour_(a, how):
    if how == "robot": t = np.arange(len(a)) / SR; b = a * (.55 + .45 * np.sign(np.sin(2 * np.pi * 62 * t))); d = int(.012 * SR); b[d:] += .5 * b[:-d]; return b.astype(np.float32)
    if how == "echo": n = int(.42 * SR); o = np.concatenate([a, np.zeros(n, np.float32)]); [o.__setitem__(slice(d, d + len(a)), o[d:d + len(a)] + g * a) for d, g in ((int(.11 * SR), .30), (int(.23 * SR), .18), (int(.36 * SR), .10))]; return o
    return a
def quiet(a):
    n = 240; e = np.sqrt(np.array([np.mean(a[i:i + n] ** 2) for i in range(0, len(a) - n, n)])); th = .045 * e.max(); g, s = [], None
    for i, x in enumerate(e):
        if x < th: s = i if s is None else s
        else:
            if s is not None and s > 3 and i - s >= 4: g.append((s * .01, i * .01))
            s = None
    return g
def settle(e, ws, a):
    """The commas are moved to the real little silences of the voice, the words in between follow."""
    g = quiet(a); pins = [(0.0, 0.0)]
    for i, w in enumerate(ws[:-1]):
        if w[-1] in ",.!?;:":
            c = [q for q in g if abs(q[0] - e[i + 1]) < .42 and q[0] > pins[-1][1] + .12]
            if c: q = min(c, key=lambda q: abs(q[0] - e[i + 1] - .08) - 1.5 * (q[1] - q[0])); pins.append((float(e[i + 1]), q[1] - .02))
    pins.append((float(e[-1]), float(e[-1]))); return np.interp(e, [p[0] for p in pins], [p[1] for p in pins])
ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(); TENS = "x x twenty thirty forty fifty sixty seventy eighty ninety".split()
def num(n):
    if n < 20: return ONES[n]
    if n < 100: return TENS[n // 10] + ("" if n % 10 == 0 else " " + ONES[n % 10])
    if n < 1000: return ONES[n // 100] + " hundred" + ("" if n % 100 == 0 else " " + num(n % 100))
    return (num(n // 1000) + " thousand" + ("" if n % 1000 == 0 else " " + num(n % 1000))) if n < 1000000 else str(n)
def weight(w): z = re.sub(r"\d+", lambda m: num(int(m[0])), w); v = len(re.findall(r"[aeiouy]+", z.lower())); return .7 * max(1, v) + .09 * len(z) + (.55 if w[-1] in ",.!?;:" else 0)
def say(text, v):
    """-> samples and the words with their times"""
    voice, sp, pit, mel, col = v; t = text.replace("...", ","); t = re.sub(r",\s*([.!?])", r"\1", t); a, sr = engine().create(t, voice=voice, speed=sp, lang="en-gb" if voice[0] == "b" else "en-us"); a = trim(np.asarray(a, np.float32)); a = lively(a, mel); a = np.interp(np.arange(0, len(a) - 1, pit), np.arange(len(a)), a).astype(np.float32) if abs(pit - 1) > .005 else a; a = a / max(1e-6, np.abs(a).max()) * .9; d = len(a) / SR
    ws = text.replace("...", ",").split(); w = np.array([weight(z) for z in ws]); e = settle(np.concatenate([[0], np.cumsum(w) / w.sum()]) * (d - .06), ws, a)
    return colour_(a, col), dict(dur=round(d, 3), words=[[re.sub(r"[^\w'$%&+-]", "", z) or z, round(float(e[i]), 3), round(float(e[i + 1]), 3), z[-1] in ",.!?;:"] for i, z in enumerate(ws)])
def silent(text):
    """The times of the words without a voice (for looking at the pictures only)."""
    ws = text.replace("...", ",").split(); w = np.array([weight(z) for z in ws]); d = max(.7, float(w.sum()) * .114 + .5); e = np.concatenate([[0], np.cumsum(w) / w.sum()]) * d; return np.zeros(int(d * SR), np.float32), dict(dur=round(d, 3), words=[[re.sub(r"[^\w'$%&+-]", "", z) or z, round(float(e[i]), 3), round(float(e[i + 1]), 3), z[-1] in ",.!?;:"] for i, z in enumerate(ws)])
def voices(st, narrator="am_puck", speed=1.0, log=print):
    """All lines of a story (and of the choice at the end)."""
    LN, VO = {}, {}; nv = (NARR.get(narrator, narrator), speed, 1.0, 1.22, ""); say = (lambda t, v: silent(t)) if os.environ.get("HC_NOVOICE") else globals()["say"]
    for i, q in enumerate(st.shots):
        LN[i] = VO[i] = None
        if q["say"]: VO[i], LN[i] = say(q["say"], cast_voice(q["who"], nv[0]) if q["who"] is not None else nv)
    if st.a and st.b: n = len(st.shots); VO[n], LN[n] = say(st.d.get("ask") or f"A, {short(st.a['text'])}? Or B, {short(st.b['text'])}?", nv)
    return LN, VO
def short(q): q = re.sub(r"[.!?]+$", "", str(q)).strip(); return q[:1].lower() + q[1:] if q[:2] not in ("I ", "I'") else q
