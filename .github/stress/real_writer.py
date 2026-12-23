"""real_writer.py URL IDEA_NO out_dir [episodes]: the writer of the engine with a REAL model (an open one behind an OpenAI-like server, e.g.
llama.cpp with gpt-oss-20b: the small sister of the model on the site). It writes a whole new series and its first episode(s) from an
idea as a member would type it, the story editor and the voices included, and prints what comes out: the screenplay as it was first
written, what was repaired, and how the finished timeline looks. For reading by a person. No Blender, tones instead of voices."""
import json, os, re, sys, time, urllib.request
sys.path.insert(0, os.environ.get("ENG") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "engine3d"))
import numpy as np
import writer2 as W2, writer as W1, planner as PN, retention as R
IDEAS = ["", "Everyone is born with a countdown on the wrist. The weakest boy in the village has one that stopped.",
         "chlapec s najslabsou triedou v dedine, vsetci sa mu smeju, ale v skutocnosti je najsilnejsi a nikto to nevie",
         "A kitchen boy in a royal castle can stop time for three seconds", "a prisoner wakes up every day in another cell and somebody leaves him a letter",
         "In a world where every lie leaves a mark on the skin, a girl without any marks", "A boy buys a cursed sword at the market for one coin", "The last candle maker: when a candle goes out, somebody is forgotten"]
SR = 24000
URL, NO, OUT = sys.argv[1].rstrip("/"), int(sys.argv[2]), sys.argv[3]
OLD = {90: "old_plan_4.json", 91: "old_plan_15.json"}.get(NO)        # an older plan (of a sample story) that starts again: told again in simple English first
EPS = int(sys.argv[4]) if len(sys.argv) > 4 else 1
LENGTH = int(os.environ.get("LENGTH", 60))
os.makedirs(OUT, exist_ok=True)
book = open(f"{OUT}/story_{NO}.txt", "w")


def out(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True); book.write(s + "\n"); book.flush()


def ask(prompt, max_new=3000, temp=0.7, effort="medium"):
    """As the site asks: the same limits; low effort thinks less."""
    t = time.time()
    data = {"messages": [{"role": "user", "content": prompt}], "max_tokens": min(12000, max_new + (1000 if effort == "low" else 2500)), "temperature": temp,
            "chat_template_kwargs": {"reasoning_effort": os.environ.get("EFFORT", "low")}}
    req = urllib.request.Request(URL + "/v1/chat/completions", data=json.dumps(data).encode(), headers={"content-type": "application/json"})
    r = json.loads(urllib.request.urlopen(req, timeout=5400).read())
    m = r["choices"][0]
    text = m["message"].get("content") or ""
    out(f"   [model: {len(prompt)} characters asked, {r['usage']['completion_tokens']} tokens written, {m['finish_reason']}, {time.time() - t:.0f} s]")
    open(f"{OUT}/raw_{NO}.txt", "a").write(f"\n\n######## {prompt[:120]!r}\n{text}\n")
    return text


def say(text, voice, speed=1.05):
    n = max(1, len(text.split()))
    t = np.arange(int((0.27 * n + 0.1) / speed * SR)) / SR
    return (np.sin(2 * np.pi * 180 * t) * (0.35 + 0.3 * np.sin(2 * np.pi * 3.1 * t))).astype("float32"), []


def show(ep, bible):
    for si, sc in enumerate(ep["scenes"]):
        out(f"  SCENE {si + 1}: {sc['place']} {sc.get('room') or ''} {sc.get('time')} | " + ", ".join(f"{c}@{(st or {}).get('at')}{'/' + st['pose'] if (st or {}).get('pose') not in (None, 'stand') else ''}({(st or {}).get('mood')})" for c, st in sc["people"].items()) + f" | crowd {sc.get('crowd')} | things {sc.get('things')}")
        for bi, b in enumerate(sc["beats"]):
            ln = b.get("line")
            st = b.get("shot") or {}
            out(f"    s{si + 1}b{bi + 1} " + (f"N: {b['say']} " if b.get("say") else "") + (f"| {ln['who'].upper()} ({ln.get('mood')}): {ln['text']} " if ln else "")
                + f"  <{st.get('type')} {st.get('on')}>" + (" do " + "; ".join(f"{d['who']} {d['act']} {d.get('item') or ''} {d.get('to') or d.get('target') or ''}".strip() for d in b["do"]) if b.get("do") else "")
                + (" fx " + ", ".join(f"{f['kind']}:{f.get('on')}" for f in b["fx"]) if b.get("fx") else "") + (f" card {b['card'].get('title')}={b['card'].get('value')}" if b.get("card") else "")
                + (f" marks {b['marks']}" if b.get("marks") else "") + (f" drops {b['drops']}" if b.get("drops") else ""))


logs = []
first = {}
clean = W2.clean_episode2


def keep(raw, bible, *a, **k):
    e = clean(raw, bible, *a, **k)
    if e and "ep" not in first:
        first["ep"] = json.loads(json.dumps(e))
        first["bible"] = json.loads(json.dumps(bible))
    return e


W2.clean_episode2 = keep
bible, before = None, []
if OLD:
    bible = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), OLD), encoding="utf-8"))
t0 = time.time()
for ep_no in range(1, EPS + 1):
    first.clear()
    job = {"episode": ep_no, "episodes": 14, "idea": IDEAS[NO % len(IDEAS)], "bible": bible, "previous": before}
    out(f"================ story {NO}, episode {ep_no}, idea: {job['idea']!r}")
    try:
        bible, ep = W2.write_series_episode2(ask, job, {"length": LENGTH, "voice_id": "am_puck"}, LENGTH, "English", report=lambda **k: None, log=lambda *a: logs.append(" ".join(str(x) for x in a)[:900]), fallback=None)
    except Exception as e:  # noqa: BLE001
        import traceback
        out("FELL", traceback.format_exc()[-1500:])
        out("LOG", "\n".join(logs)[-3000:])
        sys.exit(0)
    if ep_no == 1:
        out("SERIES:", bible["title"], "|", bible.get("logline"), "| rule:", bible.get("world_rule"), "| class:", json.dumps(bible.get("hidden_class"), ensure_ascii=False))
        for c in bible["cast"]:
            out("  ", c["id"], c["role"], c.get("gender"), c.get("voice"), "|", c.get("want"), "|", json.dumps(c.get("look"), ensure_ascii=False)[:200])
        out("  places", {k: (v.get("template") or [r["name"] for r in v.get("rooms", [])]) for k, v in bible["world"]["places"].items()})
        out("  things", {k: (v["kind"], v.get("name")) for k, v in bible["world"]["items"].items()})
        for e in bible["episodes"][:4]:
            out("  plan", e.get("n"), e.get("title"), "|", e.get("hook"), "|", e.get("summary"), "| cliff:", e.get("cliffhanger"))
    if first:
        w = R.screenplay_checks(first["ep"], first["bible"], ep_no, LENGTH)
        out(f"--- AS FIRST WRITTEN (after cleaning), weight {R.issue_weight(w)}: " + "; ".join(f"{i['where']} {i['rule']}" for i in w))
        show(first["ep"], first["bible"])
    w = R.screenplay_checks(ep, bible, ep_no, LENGTH)
    import plain
    names = plain.names_of(bible)
    spoken_ = [t for s in ep["scenes"] for b in s["beats"] for t in (b.get("say"), (b.get("line") or {}).get("text")) if t]
    count = [(len(re.findall(r"[A-Za-z']+", x)), plain.longest(x)) for t in spoken_ for x in plain.sentences(t)]
    out(f"--- WORDS: {sum(n for n, _l in count)} in {len(count)} sentences, {sum(n for n, _l in count) / max(1, len(count)):.1f} a sentence, the longest {max(l for _n, l in count)}; hard: {sorted({w_ for t in spoken_ for w_ in plain.hard_words(t, names)})}")
    if first:
        raw_ = [t for s in first["ep"]["scenes"] for b in s["beats"] for t in (b.get("say"), (b.get("line") or {}).get("text")) if t]
        out(f"    as first written (after the dictionary): hard {sorted({w_ for t in raw_ for w_ in plain.hard_words(t, names)})}")
    out(f"--- FINISHED, weight {R.issue_weight(w)}: " + "; ".join(f"{i['where']} {i['rule']}: {i.get('problem', '')[:110]}" for i in w))
    show(ep, bible)
    out("LOG:")
    for x in logs:
        out("   ", x[:400])
    logs.clear()
    try:
        import doors
        logs += ["doors: " + x for x in doors.mend(ep, bible)]
    except Exception as e:  # noqa: BLE001
        logs.append("doors failed: " + repr(e)[:200])
    shots, items = PN.plan_episode(bible, ep, say, SR, log=lambda *a: None)
    m = R.timeline_metrics(shots, SR)
    out("TIMELINE", R.scorecard(m, (ep.get("review") or {}).get("left") or []), json.dumps({k: v for k, v in m.items() if not isinstance(v, (list, dict))}))
    out("SHOTS", " ".join(f"{s['camera'].get('type')}:{str(s['camera'].get('on')).replace('item:', '*')}/{s['dur']:.1f}" for s in shots))
    spoken = sum(1 for s in ep["scenes"] for b in s["beats"] if b.get("line"))
    out(f"MINUTES {(time.time() - t0) / 60:.0f}; lines of people in {spoken} of {sum(len(s['beats']) for s in ep['scenes'])} beats; places {len({(s['place'], s.get('room')) for s in ep['scenes']})}")
    bible["world"]["state"] = items
    bible["world_episode"] = ep_no
    before.append(ep["summary"])
    json.dump({"world": bible["world"], "shots": [{k: v for k, v in s.items() if not k.startswith("_") and k != "words"} for s in shots]}, open(f"{OUT}/shots_{NO}_{ep_no}.json", "w"), ensure_ascii=False)
    json.dump({"bible": bible, "ep": ep, "first": first}, open(f"{OUT}/story_{NO}_{ep_no}.json", "w"), ensure_ascii=False, indent=1)
