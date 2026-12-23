"""fuzz_writer.py [N] [SEED]: what if the writer model answers badly? A good screenplay and a good plan of a series are broken at
random - missing keys, wrong types, other words, names instead of ids - and go the whole way to the shots. Nothing may fall, nobody
may appear who is not a person, and nothing may be read aloud that is not language. No Blender needed."""
import collections, copy, json, os, random, re, sys, traceback
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path.insert(0, os.environ.get("ENG") or os.path.join(ROOT, "engine3d"))
import numpy as np
import writer2 as W2, planner as PN, retention as R, truth, writer as W1, doors
SR = 24000


def say(text, voice, speed=1.05):
    n = max(1, len(text.split()))
    t = np.arange(int((0.31 * n + 0.1) / speed * SR)) / SR
    return (np.sin(2 * np.pi * 180 * t) * (0.35 + 0.3 * np.sin(2 * np.pi * 3.1 * t))).astype("float32"), []


LOOK = {"age": "adult", "build": "normal", "hair_style": "spiky", "hair": "#5a3420", "shirt": "tunic", "top": "#3f8f3c", "top2": "#316f2e", "pants": "#4a3a2c", "boots": "#3a2a1e", "skin": "#f1c7a1", "eyes": "#4a3020"}
PLAN = {"title": "The Last Lantern", "logline": "A man wakes without yesterday.", "world_rule": "Everyone has a Memory Level from 0 to 100.",
        "hidden_class": {"name": "Lantern Keeper", "rule": "He forgets every night and glows when he lies."},
        "cast": [{"id": "tom", "name": "Tom", "role": "hero", "gender": "m", "want": "his memory", "home": "home", "look": LOOK},
                 {"id": "mara", "name": "Mara", "role": "ally", "gender": "f", "want": "the truth", "home": "mug", "look": {**LOOK, "hair_style": "ponytail", "top": "#f4f1ea"}},
                 {"id": "karn", "name": "Lord Karn", "role": "villain", "gender": "m", "want": "the ring", "home": "square", "look": {**LOOK, "hat": "hood", "beard": "#1e1a18"}},
                 {"id": "elric", "name": "Old Elric", "role": "mentor", "gender": "m", "want": "peace", "home": "home", "look": {**LOOK, "beard": "#e8e4dc"}}],
        "places": [{"id": "home", "name": "Tom's house", "rooms": ["bedroom", "kitchen"]}, {"id": "mug", "name": "The Rusty Mug", "kind": "tavern"}, {"id": "square", "name": "Lantern Square", "kind": "town_square"}],
        "things": [{"id": "count_ring", "name": "the ring", "kind": "ring", "color": "#1a1420", "gem": "#9a4cff", "glow": True, "owner": "tom", "worn": True},
                   {"id": "note", "name": "a note", "kind": "note", "color": "#e8dcc0", "text": "Do not trust the man in the hood."}, {"id": "lamp", "name": "lantern", "kind": "torch", "color": "#c89a3a", "glow": True, "owner": "karn"}],
        "episodes": [{"n": i + 1, "title": f"Ep {i + 1}", "hook": "Every morning Tom forgot yesterday.", "summary": "Tom wakes, reads a note and meets the hooded man on the square.", "places": ["home", "square"], "cliffhanger": "The hooded man knows his name."} for i in range(3)]}
PLAY = {"title": "The Note", "summary": "Tom wakes with no memory; his note warns him; the hooded man waits.", "scenes": [
    {"place": "home", "room": "bedroom", "time": "day", "people": {"tom": {"at": "bed", "pose": "lie", "mood": "asleep"}}, "things": {"note": {"at": "bedroom/nightstand", "text": "Do not trust the man in the hood."}}, "crowd": 0, "beats": [
        {"say": "Every morning Tom forgot yesterday. This morning, someone was counting on it.", "shot": {"type": "establishing", "move": "push_in"}},
        {"do": [{"who": "tom", "act": "wake_up"}], "line": {"who": "tom", "text": "Mmm... morning again? Wait. What happened yesterday?", "mood": "worried"}, "shot": {"type": "closeup", "on": "tom"}},
        {"say": "On his finger the ring was counting down.", "do": [{"who": "tom", "act": "look_at_hand"}], "fx": [{"kind": "glow", "on": "count_ring"}], "shot": {"type": "insert", "on": "count_ring"}, "card": {"title": "Memory", "value": "3 -> 2", "kind": "bad"}},
        {"say": "He got up and took the note.", "do": [{"who": "tom", "act": "get_up"}, {"who": "tom", "act": "take", "item": "note"}, {"who": "tom", "act": "examine", "item": "note"}], "shot": {"type": "follow", "on": "tom"}},
        {"line": {"who": "tom", "text": "That is my own handwriting!", "mood": "shocked"}, "mood": {"tom": "shocked"}, "shot": {"type": "closeup", "on": "tom"}},
        {"say": "Three knocks came from the door.", "shot": {"type": "medium", "on": "tom"}},
        {"say": "Tom slipped out into the cold.", "do": [{"who": "tom", "act": "go", "to": "door"}], "shot": {"type": "follow", "on": "tom"}}]},
    {"place": "mug", "time": "night", "people": {"tom": {"at": "center", "pose": "stand", "mood": "worried"}, "elric": {"at": "bar", "pose": "stand", "mood": "neutral"}, "mara": {"at": "door", "pose": "stand", "mood": "scared"}}, "things": {}, "crowd": 5, "beats": [
        {"say": "Tom pushed open the tavern door.", "shot": {"type": "establishing", "move": "push_in"}},
        {"say": "The old clock struck midnight, and the floor trembled.", "shot": {"type": "medium", "on": "elric"}},
        {"line": {"who": "elric", "text": "You are late. Again.", "mood": "angry"}, "shot": {"type": "closeup", "on": "elric"}},
        {"say": "The door burst open and Mara stormed in.", "do": [{"who": "mara", "act": "run", "to": "center"}], "shot": {"type": "wide", "on": "mara"}},
        {"line": {"who": "mara", "text": "He is here!", "mood": "scared"}, "shot": {"type": "closeup", "on": "mara"}}]},
    {"place": "square", "time": "night", "people": {"tom": {"at": "left", "pose": "stand", "mood": "scared"}, "mara": {"at": "fountain", "pose": "stand", "mood": "worried"}, "karn": {"at": "back", "pose": "stand", "mood": "evil"}}, "things": {"lamp": "karn"}, "crowd": 6, "beats": [
        {"say": "But on the square a hooded man was already waiting.", "crowd": "scared", "shot": {"type": "wide", "on": "karn"}},
        {"do": [{"who": "tom", "act": "go", "to": "mara"}], "line": {"who": "tom", "text": "Mara? ... Who is the man in the hood?", "mood": "worried"}, "shot": {"type": "two", "on": "tom"}},
        {"line": {"who": "mara", "text": "Run. Now!", "mood": "scared"}, "do": [{"who": "mara", "act": "point", "target": "karn"}], "shot": {"type": "over_shoulder", "on": "mara"}},
        {"say": "The guard blocked the way.", "do": [{"who": "guard", "act": "block", "target": "tom"}], "shot": {"type": "medium", "on": "guard"}},
        {"do": [{"who": "karn", "act": "give", "item": "lamp", "target": "mara"}], "say": "Karn handed her the lantern and smiled.", "shot": {"type": "two", "on": "karn"}},
        {"line": {"who": "karn", "text": "Good morning, Tom. Again.", "mood": "evil"}, "shot": {"type": "closeup", "on": "karn", "move": "push_in"}, "say": None}]}]}
WORDS = ["", " ", "None", "null", "unknown", "nobody", "everyone", "narrator", "the narrator", "tom", "Tom", "TOM ", "Lord Karn", "the hooded man", "a guard", "guard #2", "old woman", "kitchen", "kitchen/table", "kitchen table", "the bed", "north gate",
         "Tom's house", "forest", "castle", "ring", "count_ring", "sword", "a cup of tea", "walk", "looks at the ring", "whispers", "closeup", "close-up", "Wide Shot", "zoom in", "happy", "confused", "night", "Late evening", "x" * 300, "\U0001f642", "...", "?!", "10", "3 -> 2",
         "He ran. (gasps) [door slams] *thud*", "Hello.", "Tom: Hello there.", "\"Hello.\""]
OTHER = [None, 0, 1, -3, 2.5, 99999, True, False, [], {}, ["tom"], [None], {"id": "tom"}, {"name": "Tom"}, {"text": "Hello."}, ["Hello.", "There."], {"kind": "glow"}, {"at": "bed"}, [{"who": "tom", "act": "go", "to": "door"}], {"who": "tom", "act": "nod"}, [[]], {"a": {"b": 1}}]
KEYS = {"who": ["name", "speaker", "id", "person"], "act": ["action", "verb"], "say": ["narration", "voiceover", "narrator"], "line": ["dialogue", "dialog"], "do": ["actions", "action"], "people": ["characters", "cast"], "things": ["items", "props"], "place": ["location", "setting"],
        "beats": ["moments", "shots"], "shot": ["camera"], "type": ["kind", "shot"], "at": ["spot", "position", "where"], "to": ["target", "destination"], "item": ["thing", "object"], "text": ["line", "says"], "kind": ["type"], "rooms": ["room"], "scenes": ["scene"], "id": ["name"]}


def nodes(x, path=()):
    out = []
    for k, v in (x.items() if isinstance(x, dict) else enumerate(x) if isinstance(x, list) else ()):
        out.append((x, k))
        out += nodes(v)
    return out


def spoil(raw, rnd, n):
    did = []
    for _ in range(n):
        ns = nodes(raw)
        if not ns:
            break
        box, k = rnd.choice(ns)
        op = rnd.choice(["del", "word", "word", "other", "other", "list", "dict", "unwrap", "key", "dup", "aslist", "labels", "labels"])
        v = box[k]
        did.append(f"{op} {k}={str(v)[:40]}")
        if op == "del":
            del box[k]
        elif op == "word":
            box[k] = rnd.choice(WORDS)
        elif op == "other":
            box[k] = copy.deepcopy(rnd.choice(OTHER))
        elif op == "list":
            box[k] = [v]
        elif op == "dict":
            box[k] = {rnd.choice(["value", "id", "name", "text", "at"]): v}
        elif op == "unwrap":
            if isinstance(v, list) and v:
                box[k] = v[0]
            elif isinstance(v, dict) and v:
                box[k] = next(iter(v.values()))
        elif op == "key" and isinstance(box, dict) and k in KEYS:
            box[rnd.choice(KEYS[k])] = box.pop(k)
        elif op == "dup" and isinstance(box, list):
            box.insert(k, copy.deepcopy(v))
        elif op == "labels" and isinstance(raw, dict) and isinstance(raw.get("scenes"), list):     # the labels of the editor among the beats (a real model did that)
            for si, sc in enumerate(raw["scenes"]):
                if not (isinstance(sc, dict) and isinstance(sc.get("beats"), list)):
                    continue
                bs, how = sc["beats"], rnd.choice(["between", "wrapped", "dict", "text"])
                if how == "between":
                    sc["beats"] = [x for i, b in enumerate(bs) for x in (f"s{si + 1}b{i + 1}", b)]
                elif how == "wrapped":
                    sc["beats"] = [{f"s{si + 1}b{i + 1}": b} for i, b in enumerate(bs)]
                elif how == "dict":
                    sc["beats"] = {f"s{si + 1}b{i + 1}": b for i, b in enumerate(bs)}
                else:
                    sc["beats"] = [f"s{si + 1}b{i + 1} " + (f"N: {b.get('say')} " if isinstance(b, dict) and b.get("say") else "") + (f"{b['line'].get('who')} ({b['line'].get('mood')}): {b['line'].get('text')}" if isinstance(b, dict) and isinstance(b.get("line"), dict) else "") for i, b in enumerate(bs)]
        elif op == "aslist" and isinstance(v, dict):
            box[k] = [({"id": a, **b} if isinstance(b, dict) else {"id": a, "at": b}) for a, b in v.items()]
    return did


NOT_WORDS = re.compile(r"\bs\d+b\d+\b|[\[\]{}]|\bNone\b|\bnull\b|\bTrue\b|\bFalse\b|'text'|\bx{20,}")
NOT_PEOPLE = {"none", "null", "true", "false", "unknown", "narrator", "the_narrator", "nobody", "everyone", "voice", "system", "camera", "x", "tom_s_house", "kitchen", "bed", "bedroom", "forest", "castle", "ring", "night", "door", "happy", "wide_shot"}


def check(bible, ep, shots):
    bad = []
    w = bible["world"]
    for cid in w["characters"]:
        if cid in NOT_PEOPLE or re.fullmatch(r"\d+|x{20,}", cid):
            bad.append(f"a person called {cid}")
    for sc in ep["scenes"]:
        for b in sc["beats"]:
            for who, t in (("narrator", b.get("say")), ("line", (b.get("line") or {}).get("text"))):
                if t and (NOT_WORDS.search(t) or not re.search(r"\w", t)):
                    bad.append(f"{who} reads aloud: {t[:60]}")
    for s in shots:
        json.dumps({k: v for k, v in s.items() if not k.startswith("_") and k != "words"})
        if not s["start"]:
            bad.append("a shot without people")
        if not 0.4 <= s["dur"] <= 16:
            bad.append(f"a shot of {s['dur']:.1f} s")
        for d in s["do"]:
            if d["who"] not in w["characters"]:
                bad.append(f"unknown person {d['who']}")
            if d.get("item") and d["item"] not in w["items"]:
                bad.append(f"unknown thing {d['item']}")
        for i in w["items"].values():
            if i["kind"] not in W2.ITEM_KINDS:
                bad.append(f"a thing of kind {i['kind']}")
    return bad


def where(e):
    tb = [f for f in traceback.extract_tb(e.__traceback__) if "engine3d" in f.filename]
    f = tb[-1] if tb else traceback.extract_tb(e.__traceback__)[-1]
    return f"{type(e).__name__} {os.path.basename(f.filename)}:{f.lineno} {f.name}: {f.line[:110]} | {str(e)[:80]}"


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 400
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    falls, odd, again = collections.Counter(), collections.Counter(), collections.Counter()
    example = {}
    for i in range(n):
        rnd = random.Random(seed * 100003 + i)
        plan = copy.deepcopy(PLAN)
        did = []
        if i % 3 == 0:                      # the plan of the series
            did = spoil(plan, rnd, rnd.randint(1, 5))
        try:
            bible = W2.clean_bible2(plan, 3)
        except Exception as e:  # noqa: BLE001
            k = "PLAN " + where(e); falls[k] += 1; example.setdefault(k, did); continue
        if not bible:
            again["plan"] += 1
            example.setdefault("plan", did)
            continue
        play = copy.deepcopy(PLAY)
        did += spoil(play, rnd, rnd.randint(1, 7))
        step = "clean"
        try:
            W2.episode2_prompt(bible, 1 + i % 3, None, 60)
            ep = W2.clean_episode2(play, bible)
            if not ep:
                again["screenplay"] += 1
                example.setdefault("screenplay", did)
                continue
            step = "truth"
            truth.mend(ep, bible, lambda *a: None)
            step = "checks"
            iss = R.screenplay_checks(ep, bible, 1, 60)
            R.review_prompt(bible, 1, ep, iss, 60, None, W2.vocab_text(bible))
            step = "plan"
            doors.mend(ep, bible)
            shots, items = PN.plan_episode(bible, ep, say, SR, log=lambda *a: None)
            if any(not s["start"] for s in shots):
                raise RuntimeError("a shot without people")
            step = "look"
            for b in check(bible, ep, shots):
                odd[b] += 1; example.setdefault(b, did)
        except Exception as e:  # noqa: BLE001
            k = step.upper() + " " + where(e); falls[k] += 1; example.setdefault(k, did)
    print(f"{n} broken replies: {sum(falls.values())} fell, {sum(odd.values())} odd things, asked again: {dict(again)}")
    for name, c in (("fell", falls), ("odd", odd)):
        for k, m in c.most_common(40):
            print(f"  {name} {m}x {k}\n        after: {'; '.join(example.get(k, []))[:260]}")
    for k in again:
        print("  again", k, "after:", "; ".join(example[k])[:300])
    return 1 if falls or odd else 0


if __name__ == "__main__":
    sys.exit(main())
