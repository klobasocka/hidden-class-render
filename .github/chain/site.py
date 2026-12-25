"""A stand-in for the Hidden Class site, for the test of the whole production (chain.yml): it gives the job, takes the reports and
answers as the writer - and it misbehaves on purpose, as real networks and models do: the first calls fail, the first plan comes cut in
the middle, the story comes wrapped in talk, with faults and with words the kit does not know. Nothing here is anyone's series.

    python site.py PORT LOG.jsonl [ok|limit]
"""
import base64, collections, http.server, json, sys, threading

PORT, LOG, MODE = int(sys.argv[1]), sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else "ok")
JOB = {"video_id": "chaintest", "token": "chain-test-token", "site": f"http://127.0.0.1:{PORT}", "title": "Test", "idea": "a lighthouse that calls a storm every night", "episode": 1, "episodes": 3, "bible": None, "previous": [],
       "settings": {"length": 30, "language": "English", "voice": "am_puck", "music": "epic", "hero_name": "Tom", "hero_spec": {"age": "kid", "hair_style": "spiky", "hair": "#5a3420", "top": "#3f8f3c", "pants": "#4a3a2c", "boots": "#3a2a1e", "skin": "#f1c7a1"}}}
CAST = [{"id": "Tom", "is": "boy", "about": "keeps the light"}, {"id": "Foghorn", "is": "living lantern", "teeth": "small", "about": "a lamp that is afraid of the dark"}, {"id": "Mara", "is": "old sea captain", "hair": "grey", "about": "she never sleeps"}]
PLAN = {"title": "The Last Lantern", "rule": "The light must never go out.", "wish": "to see his dad again", "music": "a mystery one", "cast": CAST}
L = [("narrator", "The light in our town must never go out."), ("narrator", "Because something in the sea can see us."), ("narrator", "My lamp is called Foghorn."), ("Foghorn", "I am afraid of the dark."), ("narrator", "So every night I hold his hand."), ("narrator", "But tonight somebody knocked."),
     ("Mara", "Give me the key, Tom."), ("narrator", "Her shoes were wet."), ("narrator", "I ran up the stairs."), ("narrator", "And I looked down at the sea."), ("narrator", "Her ship was still there. With her on it."), ("narrator", "So who is at my door?")]
SHOTS = [{"key": "never", "place": "beach", "light": "night", "on": [{"id": "Tom", "do": "point", "with": "lantern", "face": "calm"}], "cam": "wide", "mood": "hook"}, {"key": "sea", "place": "ocean", "light": "night", "on": [{"id": "giant eye", "do": "appear"}], "cam": "very wide", "mood": "fear"},
         {"key": "Foghorn", "place": "tower room", "light": "night", "on": [{"id": "Foghorn", "do": "waves happily", "face": "happy"}], "big": "FOGHORN", "mood": "funny"}, {"key": "dark", "on": [{"id": "Foghorn", "do": "trembles", "face": "very scared"}], "cam": "close"}, {"key": "hand", "on": [{"id": "Tom", "do": "hug", "to": "Foghorn"}, "Foghorn"], "mood": "happy"},
         {"key": "knocked", "place": "hallway", "light": "dark", "on": [{"id": "door", "do": "shake"}, {"id": "Tom", "do": "wake up", "face": "shock"}], "sound": "loud knocking", "mood": "fear"}, {"key": "key", "on": [{"id": "Mara", "do": "beg", "with": "a golden key", "face": "evil"}], "cam": "medium"}, {"key": "wet", "on": [{"id": "wet shoes", "do": "still"}], "cam": "thing"},
         {"key": "ran", "place": "stairs", "on": [{"id": "Tom", "do": "running", "face": "scared"}], "sound": "footsteps", "mood": "action"}, {"key": "sea", "place": "rooftop", "light": "night", "on": [{"id": "Tom", "do": "look down", "face": "shock"}]}, {"key": "still", "place": "sea", "on": [{"id": "Mara", "do": "ride", "with": "boat"}], "cam": "full", "sound": "boom"}, 7]
calls, lock = collections.Counter(), threading.Lock()


def note(**x):
    with lock, open(LOG, "a") as f:
        f.write(json.dumps(x, ensure_ascii=False) + "\n")


def model(prompt):
    if "invent series" in prompt[:200]:
        calls["plan"] += 1
        t = json.dumps(PLAN, indent=1)
        return t[:int(len(t) * 0.4)] if calls["plan"] == 1 else "Sure! Here is the plan:\n```json\n" + t + "\n```\nEnjoy."
    story = {"title": "Who is at the door?", "lines": [{"who": a, "say": b} for a, b in L], "a": "Open the door", "b": "Put the light out", "summary": "Tom keeps the light. Somebody who looks like Mara wants his key.", "clue": "The wet shoes.", "new": []}
    if "director of a 2D cartoon" in prompt[:200]:
        return "Here:\n" + json.dumps({"shots": [{**s, "n": i + 1} if isinstance(s, dict) else s for i, s in enumerate(SHOTS)], "a": {"thing": "door"}, "b": {"thing": "lantern"}, "cover": {"id": "Tom", "face": "shock", "with": "Mara", "words": "Who is it?"}}, indent=1) + "\n// end"
    if "strict editor" in prompt:
        return "I would keep it. " + json.dumps({k: story[k] for k in ("lines", "a", "b", "summary")})
    if "Repair them" in prompt:
        return json.dumps(story)
    calls["story"] += 1
    bad = json.loads(json.dumps(story))
    bad["lines"][3]["say"] = "Suddenly an ancient echo whispered through the enigmatic corridors of the forgotten lighthouse tonight."
    return "Thinking about five stories...\n" + json.dumps(bad, indent=1)


class Site(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def answer(self, code, text):
        b = text.encode()
        self.send_response(code)
        self.send_header("content-length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        self.answer(200, '{"value": "a-token"}')

    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("content-length") or 0))
        with lock:
            calls[self.path] += 1
            k = calls[self.path]
        if self.path == "/api/render/job":
            who = (self.headers.get("authorization") or "")[:7]
            note(path="job", call=k, token=who == "Bearer ")
            if k <= 2:
                return self.answer(503, "the site is away for a moment")
            line = "import base64 as _b64, json as _json\nJOB = _json.loads(_b64.b64decode('%s').decode('utf-8'))\n" % base64.b64encode(json.dumps(JOB).encode()).decode()
            return self.answer(200, line + "# Hidden Class studio – the site's own, old copy\nraise SystemExit('the old engine')\n")
        if (self.headers.get("x-job-token") or "") != JOB["token"]:
            return self.answer(403, "bad job token")
        if self.path == "/api/worker/ai":
            p = json.loads(raw)["prompt"]
            if MODE == "limit" and k > 2:
                note(path="ai", call=k, used_up=True)
                return self.answer(502, json.dumps({"error": "shared @cf/openai/gpt-oss-120b: 4006: you have used up your daily free allocation of 10,000 neurons"}))
            if k <= 1:
                note(path="ai", call=k, failed=True)
                return self.answer(502, json.dumps({"error": "shared @cf/openai/gpt-oss-120b: capacity"}))
            t = model(p)
            note(path="ai", call=k, asked=p[:60], length=len(t))
            return self.answer(200, json.dumps({"text": t, "usage": {"prompt_tokens": len(p) // 4, "completion_tokens": len(t) // 4}, "left": 9000}))
        if self.path == "/api/worker/progress":
            d = json.loads(raw)
            with lock:
                if d.get("status") in ("done", "failed"):
                    calls["last"] += 1
                away = k <= 1 or (d.get("status") == "done" and calls["last"] <= 3)
            brief = {a: b for a, b in d.items() if a not in ("bible", "frame")} | ({"bible": len(json.dumps(d["bible"]))} if "bible" in d else {}) | ({"frame": d["frame"]["i"]} if "frame" in d else {})
            note(path="progress", refused=away, **{("said" if a == "path" else a): b for a, b in brief.items()})
            return self.answer(500, "overloaded") if away else self.answer(200, '{"ok": true}')
        self.answer(404, "no")


http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Site).serve_forever()
