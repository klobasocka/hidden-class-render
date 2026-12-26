"""reel.py - one drawn reel for the Hidden Class site, on one ordinary machine: story, voices, drawing, sound, thumbnail, check, storing.
The site gives the job (JOB: who asks, the idea, the series so far). python run.py write | film
Steps on the site: 0 story, 1 voices, 2 drawing, 3 sound, 4 thumbnail, 5 check, 6 done."""
import base64, json, os, re, subprocess, sys, time, traceback, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); T0 = time.time(); JOB = {}; OUT = os.environ.get("OUT_DIR", "/tmp/reel"); AI_USED_UP = 75
def log(*a): print(time.strftime("%H:%M:%S"), *[str(x)[:600] for x in a], flush=True)
def sh(cmd): r = subprocess.run(cmd, shell=True, capture_output=True, text=True); return (r.stdout + r.stderr).strip()
def post(path, data, timeout): return urllib.request.urlopen(urllib.request.Request(JOB["site"].rstrip("/") + path, data=json.dumps(data).encode(), method="POST", headers={"content-type": "application/json", "x-job-id": JOB["video_id"], "x-job-token": JOB["token"], "user-agent": "HiddenClassStudio/2.0 (+github)"}), timeout=timeout).read()
def report(step=None, progress=None, message=None, event=None, frame=None, result=None, status=None, **extra):
    """Tells the site what is happening. What must not get lost (the video is done, it failed, the plan of the series) is said again and again
    for a quarter of an hour; a percentage only three times. A network problem never stops the film."""
    if not JOB.get("site"): return
    if isinstance(result, dict) and len(json.dumps(result)) > 9000: result = {k: (v[:600] if isinstance(v, str) else v) for k, v in result.items() if k != "script"}
    vital = status in ("done", "failed") or "bible" in extra; data = {k: v for k, v in dict(step=step, progress=progress, message=message, event=event, frame=frame, result=result, status=status, **extra).items() if v is not None}
    pauses = [float(x) for x in os.environ.get("HC_PAUSES", "3 6 10 20 40 60 90 120 180 240" if vital else "3 6").split()]
    for pause in [*pauses, None]:
        try:
            r = json.loads(post("/api/worker/progress", data, 60 if vital else 20) or b"{}")
            if r.get("cancel"): log("the member cancelled it"); os._exit(0)
            return True
        except Exception as e:
            log("report failed:", repr(e)[:200])
            if pause is None or getattr(e, "code", 0) in (400, 401, 403, 404): return False
            time.sleep(pause)
class UsedUp(Exception): pass
def site_ask():
    """The AI of the site (the free share of the member or of the studio)."""
    def ask(prompt, max_new=3000, temp=.7, effort="medium"):
        for i, pause in enumerate((5, 20, 60, None)):
            said = ""
            try: r = json.loads(post("/api/worker/ai", {"prompt": prompt, "max_tokens": max_new + (1500 if effort == "low" else 3500), "temperature": temp, "effort": effort}, 300)); log(f"ai ({effort}): {r.get('usage') or ''} left for today: {r.get('left')}"); return r["text"]
            except Exception as e:
                try: said = e.read()[:500].decode("utf8", "replace")
                except Exception: pass
                log("site ai failed:", repr(e)[:200], said[:300]); c = getattr(e, "code", 0)
                if c in (401, 403, 404, 429) or re.search(r"quota|neurons|daily|exceeded", said, re.I) or pause is None: raise UsedUp(said[:200] or repr(e)[:200])
                time.sleep(pause)
    return ask
def local_ask(url):
    """A smaller open model on this very machine: slow, but free and without a limit."""
    def ask(prompt, max_new=3000, temp=.7, effort="medium"):
        t = time.time(); r = json.loads(urllib.request.urlopen(urllib.request.Request(url + "/v1/chat/completions", data=json.dumps({"messages": [{"role": "user", "content": prompt}], "max_tokens": min(12000, max_new + (1500 if effort == "low" else 3500)), "temperature": temp, "chat_template_kwargs": {"reasoning_effort": effort}}).encode(), headers={"content-type": "application/json"}), timeout=5400).read()); log(f"own model: {r['usage']['prompt_tokens']} read, {r['usage']['completion_tokens']} written, {time.time() - t:.0f} s"); return r["choices"][0]["message"].get("content") or ""
    return ask
# ---------------------------------------------------------------- what the site knows -> what the kit knows
def hero_of(S):
    """The hero from the member's profile, drawn by the kit."""
    h = S.get("hero_spec") or {}; n = re.sub(r"[^\w '-]", "", str(S.get("hero_name") or "")).strip().split(" ")[0][:14]; sex = h.get("sex") or ("girl" if h.get("hair_style") == "ponytail" else "boy")
    if not h: return ({"id": n, "is": "boy"} if n else None)
    who = {"boy": "boy", "girl": "girl", "man": "man", "woman": "woman"}.get(sex, "boy"); who = {"boy": "man", "girl": "woman"}.get(who, who) if h.get("age") == "adult" else who
    top = {"spiky": "mop", "slick": "slick", "long": "long", "ponytail": "pig", "curly": "mop", "mohawk": "mop", "bald": "bald", "bun": "bun", "mop": "mop", "pig": "pig"}.get(h.get("hair_style"), ""); d = {"id": n or "Sam", "is": who, "hair": h.get("hair") or "", "top": top, "color": h.get("top") or "", "pants": h.get("pants") or "", "shoe": h.get("boots") or "", "skin": h.get("skin") or "", "hat": {"crown": "crown", "helmet": "knight", "wizard": "wizard", "hood": "", "bandana": ""}.get(h.get("hat"), h.get("hat") or ""), "glasses": bool(h.get("glasses")), "beard": bool(h.get("beard")), "about": "the hero"}
    return {k: v for k, v in d.items() if v}
def old_plan(b, prev):
    """A series that began in the old look (3D) goes on in the new one."""
    L = [f"The series is called {b.get('title')}. {b.get('logline') or ''} {b.get('world_rule') or ''}", "Characters: " + "; ".join(f"{c.get('name')} ({c.get('role') or ''}): {c.get('look') or c.get('want') or ''}"[:160] for c in (b.get("cast") or [])[:6])]
    return " ".join(L)[:2200]
def hook_of(L):
    """the first sentences, as many as fit into a title"""
    o = ""
    for x in L[:3]:
        if len(o) + len(x["say"]) + 1 > 86 or x["who"].lower() != "narrator" and o: break
        o = (o + " " + x["say"]).strip()
    return o or L[0]["say"][:86]
MUSIC = {"epic": "epic", "mystery": "mystery", "tension": "horror", "calm": "sad", "funny": "funny", "adventure": "adventure", "horror": "horror", "sad": "sad"}
def write():
    """The plan of the series (once) and the story of this episode -> OUT/story.json"""
    import writer as W
    os.makedirs(OUT, exist_ok=True); S = JOB.get("settings") or {}; n = int(JOB.get("episode") or 1); N = int(JOB.get("episodes") or 1); L = int(S.get("length") or 60); own = os.environ.get("HC_MODEL"); ask = local_ask(own) if own else site_ask()
    if isinstance(S.get("story"), dict): return ready_story(S["story"], n)
    report(status="running", step=0, progress=.05, message="Píše sa príbeh", event="Začala výroba – vymýšľa sa príbeh" if not own else "Príbeh píše vlastná AI v štúdiu (trvá asi 25 minút)")
    b = JOB.get("bible") if isinstance(JOB.get("bible"), dict) else None; keep = f"{OUT}/plan.json"; b = json.load(open(keep)) if os.path.exists(keep) else b; hero = hero_of(S); prev = JOB.get("previous") or []
    if not b or b.get("kind") != "2d":
        idea = str(JOB.get("idea") or "").strip() or "a strange small town with one frightening rule"; idea += "" if not b else "\nThe series already exists, keep its title, people and world: " + old_plan(b, prev); extra = [x for x in (f"The channel is about: {S['niche']}" if S.get("niche") else "", f"It is for: {S['audience']}" if S.get("audience") else "") if x]
        nb = W.make_plan(ask, "\n".join([idea[:4000], *extra]), N, json.dumps({k: v for k, v in hero.items() if k in ("id", "is")}) + (" (keep this name; he or she is first in the cast)" if hero else "") if hero else "", log)
        if hero:                                            # the hero looks as in the profile, whatever the AI said
            c0 = nb["cast"][0] if nb["cast"] else {}; c0 = {**{k: v for k, v in c0.items() if k in ("about", "size")}, **hero, "about": c0.get("about", "")}; nb["cast"] = [c0] + [c for c in nb["cast"][1:] if c["id"].lower() != c0["id"].lower()]
        mu = S.get("music"); nb["music"] = MUSIC.get(mu, nb["music"]) if mu not in (None, "", "auto") and not (mu == "epic" and S.get("style") != "2d") else nb["music"]
        if b and prev: nb["title"] = b.get("title") or nb["title"]; nb["past"] = [{"n": i + 1, "title": "", "summary": str(x)[:400], "a": "", "b": "", "won": ""} for i, x in enumerate(prev)]
        nb["world_episode"] = n - 1; b = nb; json.dump(b, open(keep, "w"), ensure_ascii=False); report(event=f"Plán: „{b['title']}“, {len(b['cast'])} postáv", progress=.3, message="Píše sa príbeh")
    st, b, ep = W.write_episode(ask, b, n, N if N > 1 else 99, L, log, keep=f"{OUT}/words.json", asked=str(JOB.get("idea") or "").strip()); report(step=0, progress=.95, message="Príbeh je hotový")
    json.dump(st, open(f"{OUT}/story.json", "w"), ensure_ascii=False); json.dump(b, open(f"{OUT}/bible.json", "w"), ensure_ascii=False); json.dump(ep, open(f"{OUT}/episode.json", "w"), ensure_ascii=False)
def ready_story(d, n):
    """The member brought a finished story (Claude wrote it with our file): nothing is asked, it is only looked over."""
    import writer as W
    from film import clean, star
    report(status="running", step=0, progress=.3, message="Číta sa príbeh", event="Príbeh od Clauda prijatý")
    shots = [q if isinstance(q, dict) else {"say": str(q)} for q in d.get("shots") or []][:60]; L = [{"who": str(q.get("who") or "narrator"), "say": star(q.get("say"))[0]} for q in shots if q.get("say")]
    if len(L) < 3: raise RuntimeError("v príbehu chýbajú vety")
    ab = lambda z: clean(d[z].get("text") if isinstance(d.get(z), dict) else d.get(z) or "")[:44]; t = clean(d.get("episode_title") or d.get("title"))[:60] or "Story"; d = {**d, "shots": shots, "cast": [c for c in d.get("cast") or [] if isinstance(c, dict)][:12]}
    ep = {"title": t, "lines": L, "a": ab("a"), "b": ab("b"), "summary": clean(d.get("summary"))[:420], "new": []}; b = {"version": 2, "kind": "2d", "title": clean(d.get("title"))[:60] or t, "rule": clean(d.get("rule"))[:160], "music": d.get("music") if d.get("music") in ("mystery", "horror", "funny", "adventure", "sad", "epic") else "mystery", "cast": d["cast"], "past": [{"n": n, "title": t, "summary": ep["summary"], "a": ep["a"], "b": ep["b"], "won": ""}], "world_episode": n, "episodes": [{"title": t}]}
    for f, x in (("story", d), ("bible", b), ("episode", ep)): json.dump(x, open(f"{OUT}/{f}.json", "w"), ensure_ascii=False)
def thumb(img, w=270, h=480):
    import cv2; ok, j = cv2.imencode(".jpg", cv2.cvtColor(cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2BGR), [1, 72]); return base64.b64encode(j.tobytes()).decode()
def film():
    import make as M, sound as SO, cv2, cover as CO
    d = json.load(open(f"{OUT}/story.json")); b = json.load(open(f"{OUT}/bible.json")); ep = json.load(open(f"{OUT}/episode.json")); S = JOB.get("settings") or {}; n = int(JOB.get("episode") or 1); N = int(JOB.get("episodes") or 1)
    title = f"{b['title']} – {n}. {ep['title']}" if N > 1 else ep["title"] if ep.get("title") else b["title"]; script = [x["say"] for x in ep["lines"]] + ([f"A: {ep['a']} / B: {ep['b']}"] if ep.get("a") and ep.get("b") else [])
    report(step=0, progress=1, message="Príbeh je hotový", event=f"Príbeh „{ep['title']}“ – {len(ep['lines'])} viet", bible=b, result={"title": title[:120], "script": script, "summary": ep["summary"], "series_title": b["title"], "episode": n, "a": ep.get("a"), "b": ep.get("b"), "hook": hook_of(ep["lines"])})
    report(step=1, progress=.1, message="Postavy sa učia hovoriť"); F = M.build(d, OUT, S.get("voice") or "am_puck", log); report(step=1, progress=1, message="Hlasy sú hotové", event=f"Hlasy hotové – {round(F.end)} s, {len(F.cuts)} záberov")
    ts = [x[0] for x in F.cuts[1:]] + [F.card or F.end]; seen = set()
    for (t0, i, C), t1 in zip(F.cuts, ts):                  # the storyboard: one picture of every sentence
        if i in seen: continue
        seen.add(i); report(step=2, progress=.02, message="Kreslia sa zábery", frame={"i": i, "jpg": thumb(F.frame(t0 + .62 * (t1 - t0))), "say": F.st.shots[i]["say"]})
    last = [0.0]
    def tick(p):
        if p - last[0] >= .12 or p >= 1: last[0] = p; report(step=2, progress=max(.03, p), message="Kreslia sa zábery")
    frames = M.render(OUT, log, tick); report(step=2, progress=1, message="Zábery sú nakreslené", event=f"Nakreslených {frames} obrázkov"); report(step=3, progress=.3, message="Pridávajú sa zvuky a hudba"); SO.mix(F, f"{OUT}/mix.wav", b.get("music", "mystery")); report(step=4, progress=.3, message="Kreslí sa náhľadovka")
    F.surf = None; im = CO.cover(F.st, f"{OUT}/cover.jpg", n if N > 1 else None); M.join(OUT, "final.mp4", f"{OUT}/cover.jpg"); report(step=4, progress=1, message="Náhľadovka je hotová", event="Zvuky, hudba a náhľadovka hotové"); report(step=5, progress=.3, message="Kontrola kvality"); q = check(F.end)
    j = cv2.imencode(".jpg", cv2.resize(im, (480, 853), interpolation=cv2.INTER_AREA), [1, 76])[1]; report(frame={"i": len(F.st.shots), "jpg": base64.b64encode(j.tobytes()).decode(), "say": "Náhľadovka"})
    result = {"file": "final.mp4", "duration": q["duration"], "title": title[:120], "shots": len(F.cuts), "problems": q["problems"], "summary": ep["summary"], "episode": n, "a": ep.get("a"), "b": ep.get("b"), "engine": "2d"}
    if q["problems"]: report(status="failed", step=5, message="Kontrola našla chyby: " + ", ".join(q["problems"]), result=result); return 1
    repo, tag = os.environ.get("GITHUB_REPOSITORY"), os.environ.get("TAG")
    if repo and tag:
        a = store(repo, tag, [f"{OUT}/final.mp4", f"{OUT}/cover.jpg"])
        if "final.mp4" not in a: raise RuntimeError("hotové video sa nepodarilo uložiť")
        result |= {"store": "github", "repo": repo, "asset": a["final.mp4"]["id"], "size": a["final.mp4"]["size"], "cover": a.get("cover.jpg", {}).get("id")}
    result["minutes"] = max(1, round((time.time() - float(os.environ.get("RUN_T0") or T0)) / 60)); json.dump(result, open(f"{OUT}/result.json", "w"), ensure_ascii=False); report(status="done", step=6, progress=1, message="Video je hotové", event=f"Hotové za {result['minutes']} min", result=result); return 0
def check(total):
    m = json.loads(sh(f"ffprobe -v error -show_entries format=duration:stream=codec_type,width,height -of json {OUT}/final.mp4") or "{}"); dur = float(m.get("format", {}).get("duration", 0)); vol = sh(f"ffmpeg -i {OUT}/final.mp4 -af volumedetect -f null - 2>&1 | grep mean_volume"); p = []
    if abs(dur - total) > 1.5: p.append(f"dĺžka {dur:.1f} s namiesto {total:.1f} s")
    if "mean_volume" not in vol or "-inf" in vol: p.append("chýba zvuk")
    if not any(s.get("codec_type") == "video" for s in m.get("streams", [])): p.append("chýba obraz")
    return {"duration": round(dur, 1), "problems": p}
def store(repo, tag, files):
    """Puts the video and the thumbnail into the run's draft release (not public) and looks whether they are really there, whole."""
    pick = '.[] | select(.tag_name == "%s") | {assets: [.assets[] | {id, name, size}]} | tojson' % tag; sh(f"gh release view {tag} -R {repo} >/dev/null 2>&1 || gh release create {tag} --draft --title {tag} --notes 'one finished video' -R {repo}"); have = {}
    for pause in [*[float(x) for x in os.environ.get("HC_PAUSES", "5 15 30 60 120 240").split()], None]:
        for f in files: os.path.basename(f) in have or log(sh(f"gh release upload {tag} {f} --clobber -R {repo}")[-200:])
        r = subprocess.run(["gh", "api", "--paginate", f"repos/{repo}/releases?per_page=100", "--jq", pick], capture_output=True, text=True); a = []
        for line in r.stdout.splitlines():
            try: a += json.loads(line)["assets"]
            except Exception: pass
        have = {x["name"]: x for x in a if any(os.path.basename(f) == x["name"] and os.path.getsize(f) == x["size"] for f in files)}
        if len(have) == len(files): break
        log("storing: not everything is there yet", r.stderr[-200:])
        if pause is not None: time.sleep(pause)
    return have
def main(job, what):
    global JOB
    JOB = job
    try:
        if what == "sorry": report(status="failed", message="Stroj na kreslenie sa nepodarilo pripraviť – skús to o chvíľu znova", event="Výroba sa nezačala: stroj sa nepodarilo pripraviť"); return 1
        return (write() if what == "write" else film()) or 0
    except UsedUp as e: log("the AI of the site is used up:", e); report(message="Príbeh píše vlastná AI v štúdiu", event="Denný limit AI je minutý alebo účet chýba – príbeh napíše vlastná AI v štúdiu, trvá to asi pol hodiny"); return AI_USED_UP
    except Exception as e: log(traceback.format_exc()); report(status="failed", message=f"Nepodarilo sa: {str(e)[:150]}", event=f"Chyba: {type(e).__name__}: {str(e)[:200]}"); return 1
