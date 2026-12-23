"""A stand-in for the Hidden Class site, for the test of the whole production chain (chain.yml): it gives the job, takes the reports
and answers as the writer model - and it misbehaves on purpose, as real networks and models do: the first calls fail, the first
plan of the series comes cut in the middle, the screenplay comes wrapped in talk and with wrong words. Nothing here is anyone's series.

    python site.py PORT LOG.jsonl
"""
import base64, collections, http.server, json, os, sys, threading

PORT, LOG = int(sys.argv[1]), sys.argv[2]
JOB = {"video_id": "chaintest", "token": "chain-test-token", "site": f"http://127.0.0.1:{PORT}", "title": "Test", "idea": "", "engine": 2, "episode": 1, "episodes": 3,
       "settings": {"length": 30, "language": "English", "voice": "am_puck", "voice_id": "am_puck", "captions": "word", "music": "epic"},
       "cpu_scale": 0.25, "cpu_samples": 2}
LOOK = {"age": "adult", "build": "normal", "hair_style": "spiky", "hair": "#5a3420", "shirt": "tunic", "top": "#3f8f3c", "pants": "#4a3a2c", "boots": "#3a2a1e", "skin": "#f1c7a1", "eyes": "#4a3020"}
PLAN = {"title": "The Last Lantern", "logline": "A man wakes without yesterday.", "world_rule": "Everyone wears a glowing number on the wrist: the days that are left.",
        "hidden_class": {"name": "Lantern Keeper", "rule": "He forgets every night and glows when he lies."},
        "cast": [{"id": "tom", "name": "Tom", "role": "hero", "gender": "m", "want": "his memory", "home": "mug", "look": LOOK},
                 {"id": "mara", "name": "Mara", "role": "ally", "gender": "f", "want": "the truth", "home": "mug", "look": {**LOOK, "hair_style": "ponytail", "top": "#f4f1ea"}},
                 {"id": "karn", "name": "Lord Karn", "role": "villain", "gender": "m", "want": "the ring", "home": "square", "look": {**LOOK, "hat": "hood", "beard": "#1e1a18"}}],
        "places": [{"id": "mug", "name": "The Rusty Mug", "kind": "tavern"}, {"id": "square", "name": "Lantern Square", "kind": "town_square"}],
        "things": [{"id": "count_ring", "name": "the ring", "kind": "ring", "color": "#1a1420", "gem": "#9a4cff", "glow": True, "owner": "tom", "worn": True},
                   {"id": "crystal", "name": "a crystal ornament", "kind": "crystal", "color": "#7fd8ff", "glow": True}],
        "episodes": [{"n": i + 1, "title": f"Ep {i + 1}", "hook": "The number on Tom's wrist fell to three.", "summary": "Tom's number falls; the lanterns turn blue; Lord Karn waits.", "places": ["mug", "square"], "cliffhanger": "The number stops."} for i in range(3)]}
PLAY = {"title": "Three", "summary": "Tom's number falls to three, the lanterns turn blue and Lord Karn is already waiting.", "scenes": [
    {"place": "mug", "time": "night", "people": {"tom": {"at": "center", "pose": "stand", "mood": "worried"}, "mara": {"at": "bar", "pose": "stand", "mood": "neutral"}}, "things": {"crystal": {"at": "table"}}, "crowd": 2, "beats": [
        {"say": "The number on Tom's wrist fell to three.", "shot": {"type": "closeup", "on": "tom"}},
        {"say": "Mara saw it and stepped back.", "do": [{"who": "mara", "act": "shocked"}], "mood": {"mara": "shocked"}, "shot": {"type": "medium", "on": "mara"}},
        {"say": "Suddenly every lantern in the tavern turned blue.", "shot": {"type": "wide"}},
        {"say": "The crystal cracked and burst into pieces.", "shot": {"type": "medium", "on": "tom"}},
        {"say": "Tom grabbed his ring and ran.", "do": [{"who": "tom", "act": "run", "to": "door"}], "shot": {"type": "follow", "on": "tom"}}]},
    {"place": "square", "time": "night", "people": {"tom": {"at": "left", "pose": "stand", "mood": "scared"}, "karn": {"at": "back", "pose": "stand", "mood": "evil"}}, "crowd": 3, "beats": [
        {"say": "But on the square a hooded man was already waiting.", "crowd": "scared", "shot": {"type": "wide", "on": "karn"}},
        {"say": "He raised his hand, and the number stopped.", "do": [{"who": "karn", "act": "cast", "target": "tom"}], "shot": {"type": "medium", "on": "karn"}},
        {"line": {"who": "karn", "text": "Good evening, Tom. Again.", "mood": "evil"}, "shot": {"type": "closeup", "on": "karn"}}]}]}
LINES = {"lines": [{"beat": "s1b2", "who": "mara", "text": "Tom... your wrist!", "mood": "scared", "keep": ""}, {"beat": "s1b3", "who": "tom", "text": "What is happening?!", "mood": "shocked", "keep": "Every lantern turned blue."},
                   {"beat": "s2b1", "who": "tom", "text": "You? ... Who are you?", "mood": "worried", "keep": "But a hooded man was already waiting."}]}
HERE = os.path.dirname(os.path.abspath(__file__))
if os.path.exists(os.path.join(HERE, "again.on")):         # an old series that starts again from its first episode (the plan is there, the world is worn)
    JOB["bible"] = json.load(open(os.path.join(HERE, "again.json"), encoding="utf-8"))
calls, lock = collections.Counter(), threading.Lock()


def note(**x):
    with lock, open(LOG, "a") as f:
        f.write(json.dumps(x, ensure_ascii=False) + "\n")


def model(prompt):
    if "word ok" in prompt[:80]:
        return "ok"
    if "head writer" in prompt[:200]:
        calls["plan"] += 1
        t = json.dumps(PLAN, indent=1)
        return t[:int(len(t) * 0.4)] if calls["plan"] == 1 else "Sure! Here is the plan:\n```json\n" + t + "\n```\nEnjoy."
    if "You are writing episode" in prompt[:200]:
        p = json.loads(json.dumps(PLAY))
        p["scenes"][0]["beats"][1]["do"][0]["act"] = "gasps in horror"        # a word that is not in the list
        p["scenes"][1]["people"]["karn"]["mood"] = "menacing"
        return "Here it is:\n" + json.dumps(p, indent=1) + "\n// end"
    if "story editor" in prompt[:200]:
        calls["review"] += 1
        p = json.loads(json.dumps(PLAY))
        p["scenes"][0]["beats"][0]["say"] = "The number on Tom's wrist fell to three."
        p["scenes"][0]["beats"][4]["say"] = "But the door was locked from outside."
        for si, sc in enumerate(p["scenes"]):           # as a real model did: the labels of the editor stand among the beats, and the narrator speaks in headlines
            sc["beats"] = [x for bi, b in enumerate(sc["beats"]) for x in (f"s{si + 1}b{bi + 1}", b)]
        p["scenes"][1]["beats"][1]["say"] = "But a hooded man waits on the square."
        p["scenes"][1]["beats"].append({"do": [{"who": "tom", "act": "go", "to": "right"}], "card": {"title": "Cliffhanger", "value": "What now?", "kind": "mystery"}})
        return json.dumps({"review": [{"where": "s1b5", "rule": "but", "why": "no obstacle"}], "screenplay": p})
    if "episode is too short" in prompt[:300]:
        return json.dumps({"beats": [{"after": "s1b3", "line": {"who": "tom", "text": "Who is there? ... Say something!", "mood": "scared"}, "shot": {"type": "closeup", "on": "tom"}},
                                     {"after": "s2b2", "say": "Somebody had been there before him.", "shot": {"type": "wide"}}, {"after": "s7b1", "say": "There is no such place."}, 7]})
    if "too hard" in prompt[:200] and "The plan (JSON):" in prompt:              # an older plan told again in simple English
        plan = json.loads(prompt[prompt.index("The plan (JSON):") + 16:prompt.rindex("Reply with only JSON")])
        return json.dumps({**{k: plan.get(k) for k in ("logline", "world_rule", "hidden_rule")},
                           "episodes": [{**e, "summary": str(e.get("summary") or "")[:300] + " Then the bell rings."} for e in plan["episodes"]]})
    if "spoken lines" in prompt[:200]:
        return json.dumps(LINES)
    return "I cannot help with that."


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
            return self.answer(200, line + "# Hidden Class studio – one 3D episode of a series (the site's own, old copy)\nraise SystemExit('the old engine')\n")
        if (self.headers.get("x-job-token") or "") != JOB["token"]:
            return self.answer(403, "bad job token")
        if self.path == "/api/worker/ai":
            p = json.loads(raw)["prompt"]
            if k <= 2:
                note(path="ai", call=k, failed=True)
                return self.answer(502, json.dumps({"error": "shared @cf/openai/gpt-oss-120b: capacity"}))
            t = model(p)
            note(path="ai", call=k, asked=p[:60], length=len(t))
            return self.answer(200, json.dumps({"text": t, "usage": {"prompt_tokens": len(p) // 4, "completion_tokens": len(t) // 4}, "left": max(0, 9000 - 1200 * k)}))        # the share of today runs out while the editor works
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
