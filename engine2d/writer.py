"""writer.py - the story of an episode, written by a free AI and checked by a program. ask(prompt, max_new, temp, effort) -> text.
A series is a "bible": {"title", "rule", "music", "cast", "past": [{"n", "title", "summary", "a", "b", "won"}]}; an episode is a story for film.py."""
import json, os, re, random
import things as TH, cast as CA, stage as ST, acts as AC, sound as SO
from film import star, clean
PLACES = ", ".join(ST.PLACES); PEOPLE = ", ".join(CA.PEOPLE); BEASTS = "slime, monster, ghost, shadow, snake, spider, bird, crow, dragon, robot, alien, giant eye, skeleton, cat, dog, wolf, bear, rabbit, mouse, shark, giant hand, living tree"; THINGS = ", ".join(sorted(TH.THINGS)); ACTS = "stand, walk, leave, run, chase, sneak, jump, fall, sit, sleep, wake up, wave, point, hold, carry, take, give, throw, eat, drink, read, knock, open, press, push, pull, climb, hide, cry, laugh, scream, think, dance, hit, hug, beg, look up, look down, look around, shake, shrug, cheer, phone, shh, swim, fly, cook, ride, talk, nod"
FACES = "happy, sad, angry, scared, shock, evil, brave, calm"; TDO = "still, open, fall, shake, break, burn, appear, vanish, fly, float, grow, shrink, roll, spin, glow, ring, explode"; SOUNDS = ", ".join(SO.N); MOODS = "hook, calm, funny, happy, sad, fear, action, epic, rules"
SECS = {30: (11, 14), 45: (15, 19), 60: (20, 25), 75: (25, 31), 90: (30, 37), 105: (35, 43)}
BAD = r"\b(suddenly|little did|unbeknownst|whispers? of|echo(es|ed)?|ancient|destiny|tapestry|realm|shiver|heart (pounds|races|pounding|racing)|eerie|ominous|enigmatic|shrouded|forever changed|kill(s|ed|ing)?|blood(y)?|murder(s|ed|er)?|suicide|gun(s)?|sex(y)?)\b"
RULES = """HOW A GOOD ONE SOUNDS
- Line 1 is at most 9 words. One strange, clear fact or rule. A stranger who has never seen the series understands it at once. ("There is a monster under my bed." "In my town, birthdays are against the law." "My new teacher has no shadow.")
- Line 2 turns it around or makes it worse. ("And he is scared of me.")
- Every line has 3 to 10 easy words that a 9-year-old knows, and shows ONE thing that can be SEEN: somebody does something, something opens, falls, grows, comes. No thoughts, no feelings without a picture, no explaining.
- One wish, one danger, one rule. The rule is said early and clearly. Later it is broken or used in a clever way.
- Lines hang together by BUT and SO. In every third line something new happens that nobody expected. Something small and funny happens too.
- 3 to 6 lines are spoken by the characters themselves, short, like real people talk.
- Somewhere in lines 3 to 8 there is a small clue. In the last quarter comes the TWIST: the clue was important, and somebody is not what we believed. It is fair and simple to understand.
- The last line leaves the hero in the middle of danger. Then the viewers choose between A and B: two different things to do, 2 to 5 words each, both dangerous, both lead somewhere else.
NOT ALLOWED: "suddenly", "little did I know", "it was all a dream", poetry, long words, blood, killing, guns, brands, real people.

TWO COMPLETE EPISODES THAT WORKED. Learn how one line leads to the next. Never use their story, their names or their twist.
EXAMPLE 1, told by the hero: There is a monster under my bed. And he is scared of me. His name is Gus. Gus eats my shoes. But every night, at midnight, Gus hides. [hero] Gus, what are you afraid of? [Gus] The thing in your closet. I laughed. My closet is empty. So Gus gave me one rule. [Gus] If it knocks, do not open. That night, something knocked. [voice] It's Dad. Open the door. It was my dad's voice. But my dad was behind me. Then the closet opened, all by itself. And out came, me. [other me] Thank you for keeping my bed warm. Gus grabbed my hand. [Gus] Run! -> A: Trust Gus. B: Trust the other me.
EXAMPLE 2, told by somebody else: This dragon has one job. He must eat the princess. But Bob only eats pizza. So the king sent a knight. [king] Kill that lazy dragon! The knight rode for three days. He climbed the tower. And he found this. [Bob] Do you want a slice? [princess] Hey! That is my brother! The knight threw away his sword. But high above them, something fell. A real monster was coming. [princess] Everybody run! They hid in a boat. But the water opened its eyes. [princess] Bob, wake up! He opened one eye. And he smiled. -> A: Trust the dragon. B: Take the sword.
What they share: line 1 is strange, line 2 turns it around, one person wants one thing, every line happens BECAUSE of the line before it, the characters talk to each other about what is happening right now, and the end is a new danger that nobody expected."""
def find_json(t):
    """the first whole json object or list in an answer"""
    t = re.sub(r"```(json)?", "", str(t or "")); best = None
    for i, ch in enumerate(t):
        if ch not in "{[": continue
        d, s, e = 0, False, False
        for j in range(i, len(t)):
            x = t[j]
            if e: e = False
            elif x == "\\": e = True
            elif x == '"': s = not s
            elif not s and x in "{[": d += 1
            elif not s and x in "}]":
                d -= 1
                if d == 0:
                    z = t[i:j + 1]
                    for f in (lambda q: q, lambda q: re.sub(r",\s*([}\]])", r"\1", q), lambda q: re.sub(r",\s*([}\]])", r"\1", q.replace("\n", " ").replace("“", '"').replace("”", '"'))):
                        try: r = json.loads(f(z)); break
                        except Exception: r = None
                    if r is not None and (best is None or len(z) > best[1]): best = (r, len(z))
                    break
        if best and best[1] > .6 * len(t): break
    return best[0] if best else None
def lines_of(d): return [{"who": str(x.get("who") or "narrator").strip(), "say": str(x.get("say") or x.get("text") or "").strip()} if isinstance(x, dict) else {"who": "narrator", "say": str(x)} for x in (d.get("lines") or [])]
def cast_text(b): return "\n".join(f"- {c['id']} ({c.get('is', '')}{', ' + str(c['color']) if c.get('color') else ''}): {c.get('about', '')}" for c in b["cast"])
def past_text(b):
    p = b.get("past") or []
    if not p: return "This is the FIRST episode: show the hero, the strange world and its rule by a story, not by explaining."
    o = [f"Episode {x['n']}: {x['summary']}" for x in p[-5:]]; l = p[-1]; w = l.get("won") or "a"; o.append(f"At the end the viewers chose: {str(l.get(w) or '')!r} (not {str(l.get('b' if w == 'a' else 'a') or '')!r}). This episode begins right there. Line 1 must still be clear to a stranger."); return "\n".join(o)
# ---------------------------------------------------------------- the series
def make_plan(ask, idea, episodes=14, hero="", log=print):
    P = f"""You invent series of 60-second animated shorts for TikTok, Reels and YouTube Shorts. Simple drawn figures play what a narrator says. At the end of every episode the viewers vote A or B, and the next episode follows the winner.

THE AUTHOR WANTS: {idea}
{f'THE HERO: {hero}' if hero else ''}
Make the series out of this wish: his people, his places and his rule, when he names them. Everything in English, in easy words.

title: 2 to 4 words that make people curious.
rule: the one rule or danger of this world, at most 12 words, clear to a 9-year-old.
wish: what the hero wants more than anything, at most 10 words.
music: one of mystery, horror, funny, adventure, sad, epic.
cast: 3 to 5 characters. The hero first. At least one creature with a funny weakness and one human feeling. Somebody who is not what he seems.

THE CHARACTERS ARE DRAWN FROM A KIT. "is" must be one of:
people: {PEOPLE}
creatures: {BEASTS}
or a thing with a face and legs: "living door", "living elevator", "talking pizza" (any of: {THINGS})
Each one: {{"id": a short name of one word, "is": from the kit, "color": red orange yellow green blue purple pink brown black white grey, "hair": brown black blond red white grey (people only), "hat": crown wizard witch police pirate top party cap or "", "size": tiny small normal big huge, "eyes": 1 to 3 (creatures only), "teeth": none small big (creatures only), "about": at most 12 words, what is special about him}}

Think of five different series first and take the one that would stop a stranger from scrolling. Answer with JSON only:
{{"title": "", "rule": "", "wish": "", "music": "", "cast": []}}"""
    for i in range(3):
        d = find_json(ask(P, 2200, .8 if i < 2 else .5, "medium"))
        if isinstance(d, dict) and d.get("title") and isinstance(d.get("cast"), list) and len(d["cast"]) >= 2: break
        log("the plan was not usable, once more")
    else: raise RuntimeError("the plan of the series could not be written")
    cast, seen = [], set()
    for c in d["cast"][:6]:
        if not isinstance(c, dict): continue
        n = clean(c.get("id") or c.get("name")).split(" ")[0][:14] or "Sam"
        if n.lower() in seen or n.lower() in ("narrator", "a", "b"): continue
        seen.add(n.lower()); cast.append({k: v for k, v in {"id": n, "is": clean(c.get("is") or "boy").lower(), "color": clean(c.get("color")).lower(), "hair": clean(c.get("hair")).lower(), "hat": clean(c.get("hat")).lower(), "size": clean(c.get("size")).lower(), "eyes": c.get("eyes"), "teeth": clean(c.get("teeth")).lower(), "about": clean(c.get("about"))[:120]}.items() if v})
    m = str(d.get("music", "")).lower(); return {"version": 2, "kind": "2d", "title": clean(d["title"])[:60], "rule": clean(d.get("rule"))[:160], "wish": clean(d.get("wish"))[:120], "music": next((k for k in SO.STYLES if k in m), "mystery"), "cast": cast, "past": [], "world_episode": 0, "episodes": []}
# ---------------------------------------------------------------- the words of an episode
# What the author wrote is more than an idea for the plan: how it begins, how it ends, sentences he wants word for word.
def wish_text(asked, n=1):
    if not asked: return ""
    return ("THE AUTHOR ASKED FOR THIS, in his own words. Where he says clearly who, what happens, how it begins or how it ends, do exactly that: it is more important than the rules below. "
            "The sentences he put in quotes are said word for word. You write everything in English.\n<<<\n" + asked.strip()[:2000] + "\n>>>" + ("\nThis is not the first episode: go on with the story and do not tell its beginning again." if n > 1 else ""))
plain = lambda s: " ".join(re.sub(r"[^a-z0-9 ]", " ", str(s).lower().replace("'", "").replace("\u2019", "")).split())
def promises(asked, n=1):
    """The sentences in quotes and where the author wants them: "first", "last" or "" (anywhere)."""
    out = []
    for m in re.finditer("[\"\u201c\u201e]([^\"\u201c\u201d\u201e]{8,260})[\"\u201d\u201c]", asked or ""):
        q = clean(m[1]); before = re.split("[\"\u201c\u201d\u201e\n]", asked[max(0, m.start() - 70):m.start()])[-1].lower()
        if len(q.split()) < 3: continue
        where = "last" if re.search(r"\b(last|end|ends|ending|finish|final|finally)\b|posled|kon[c\u010d]", before) else "first" if re.search(r"\b(first|start|starts|begin|begins|beginning|opening)\b|prv|za[c\u010d]n", before) else ""
        if n == 1 or where == "last": out.append((q, where))
    return out
def broken(L, must):
    all_ = plain(" ".join(x["say"] for x in L)); f = []
    for q, w in must:
        p = plain(q)
        if w == "first" and not all_.startswith(p): f.append(f'the author wants the episode to begin with exactly these words: "{q}"')
        elif w == "last" and not all_.endswith(p): f.append(f'the author wants the episode to end with exactly these words: "{q}"')
        elif not w and p not in all_: f.append(f'the author wants exactly these words in the episode: "{q}"')
    return f
def keep_promises(L, must):
    """The last word belongs to the author: what the model forgot is put where he wanted it."""
    for q, w in must:
        if not w or not broken(L, [(q, w)]): continue
        S = [x.strip() for x in re.split(r"(?<=[.!?]) +", q) if x.strip()]; P = {plain(x) for x in S}; rest = [x for x in L if plain(x["say"]) not in P]; mine = [{"who": "narrator", "say": x} for x in S]
        L = mine + rest if w == "first" else rest + mine
    return L
def faults(L, d, b, lo, hi, must=()):
    f = broken(L, must); ids = {c["id"].lower() for c in b["cast"]}
    if len(L) < lo: f.append(f"it has {len(L)} lines, it needs {lo} to {hi}")
    if len(L) > hi + 3: f.append(f"it has {len(L)} lines, at most {hi} are allowed")
    if L and len(L[0]["say"].split()) > 10: f.append("line 1 is too long (at most 9 words)")
    for i, x in enumerate(L):
        n = len(x["say"].split())
        if n > 13: f.append(f"line {i + 1} is too long ({n} words): split it or cut it")
        if re.search(BAD, x["say"], re.I): f.append(f"line {i + 1} uses a forbidden word: {re.search(BAD, x['say'], re.I)[0]!r}")
    for i, x in enumerate(L):        # small models let a character read the narrator's lines
        if x["who"].lower() != "narrator" and re.match(r"(He|She|They|It|The|A|An) ", x["say"]) and not re.search(r"\b(I|I'm|me|my|you|your|we|us|our|this|that|here)\b|[!?]", x["say"], re.I): f.append(f"line {i + 1} is said by {x['who']}, but it sounds like the narrator: let the narrator say it, or let {x['who']} say something to somebody")
    sp = [x for x in L if x["who"].lower() != "narrator"]
    if len(sp) < 2: f.append("the characters never speak: 3 to 6 lines must be said by characters")
    if len(sp) > len(L) * .6: f.append("too many spoken lines: the narrator tells the story")
    for z in ("a", "b"):
        if not clean(d.get(z)): f.append(f"the choice {z.upper()} is missing")
        elif len(clean(d[z]).split()) > 7: f.append(f"the choice {z.upper()} is longer than 5 words")
    return f
def write_words(ask, b, n, last, length=60, log=print, more="", asked=""):
    lo, hi = SECS.get(int(length), (20, 25)); final = n >= last; must = promises(asked, n)
    head = f"""You write 60-second animated shorts that millions of people watch to the end.

SERIES: {b['title']}
THE RULE OF THIS WORLD: {b['rule']}
THE HERO WANTS: {b.get('wish', '')}
CHARACTERS:
{cast_text(b)}
You may use one new character in an episode when the story needs it.
WHAT HAPPENED:
{past_text(b)}
{more}
{wish_text(asked, n)}
{RULES}
"""
    P = head + f"""
Write EPISODE {n}{' - the LAST one: the wish of the hero is decided, everything is explained by one last surprise, and the choice at the end is what he does with his life now' if final else ''}. It has {lo} to {hi} lines. The narrator is the hero himself ("I") or somebody who tells it simply; stay with one of them.
First think of five different stories for this episode, with five different twists. Take the one that is the simplest to understand and the hardest to guess. Then write it.
Answer with JSON only:
{{"title": "2 to 5 words", "lines": [{{"who": "narrator", "say": "..."}}, {{"who": "<name of a character>", "say": "..."}}], "a": "...", "b": "...", "summary": "what happened and what is true now, 2 sentences", "clue": "the clue and the twist, 1 sentence", "new": [{{"id": "", "is": "", "color": "", "about": ""}}]}}"""
    best = None
    for i in range(3):
        d = find_json(ask(P if not best else fix, 2600, .85 if not best else .5, "medium")); L = lines_of(d) if isinstance(d, dict) else []; L = [x for x in L if clean(x["say"])]
        if len(L) < 6: log("no story in the answer, once more"); continue
        f = faults(L, d, b, lo, hi, must)
        if best is None or len(f) <= len(best[2]): best = (d, L, f)
        if not f: break
        log("the story has faults:", "; ".join(f)[:400]); fix = head + "\nThis is a draft of the episode:\n" + json.dumps({"title": best[0].get("title"), "lines": best[1], "a": best[0].get("a"), "b": best[0].get("b"), "summary": best[0].get("summary"), "clue": best[0].get("clue"), "new": best[0].get("new")}, ensure_ascii=False) + "\n\nIt has these faults:\n- " + "\n- ".join(best[2][:9]) + "\nRepair them and keep everything that is good. Answer with the whole JSON in the same form."
    if not best: raise RuntimeError("the story could not be written")
    d, L, f = best
    E = head + f"""
A writer gives you this episode:
{json.dumps({"lines": L, "a": d.get("a"), "b": d.get("b")}, ensure_ascii=False)}
The clue and the twist should be: {clean(d.get('clue'))}

You are the strict editor. Read it as a tired stranger on the phone who hears every line only once.
1. Which line would he not understand? Say it in easier words, or put one short line before it.
2. Where would he scroll away? Cut it, or let something happen there.
3. Is line 1 the strongest strange fact of the whole story? If not, make it so.
4. Does the twist change everything, and is it clear in one sentence? If not, make it so.
5. Does every line show something we can draw?
Keep {lo} to {hi} lines, 3 to 10 words each. Answer with JSON only, in the same form: {{"lines": [...], "a": "", "b": "", "summary": "2 sentences"}}"""
    try:
        e = find_json(ask(E, 2400, .5, "medium")); L2 = [x for x in lines_of(e) if clean(x["say"])] if isinstance(e, dict) else []
        if len(L2) >= lo - 2:
            d2 = {**d, **{k: e[k] for k in ("a", "b", "summary") if clean(e.get(k))}}
            if len(faults(L2, d2, b, lo, hi, must)) <= len(f): d, L = d2, L2; log("the editor's version is used")
    except Exception as x: log("no editor:", repr(x)[:160])
    L = keep_promises(L[:hi + 3], must)
    new = [c for c in (d.get("new") or []) if isinstance(c, dict) and clean(c.get("id")) and clean(c.get("is"))][:2]
    return {"title": clean(d.get("title"))[:60] or f"Episode {n}", "lines": L, "a": clean(d.get("a"))[:44], "b": clean(d.get("b"))[:44], "summary": clean(d.get("summary"))[:420], "new": [{"id": clean(c["id"]).split(" ")[0][:14], "is": clean(c["is"]).lower(), "color": clean(c.get("color")).lower(), "about": clean(c.get("about"))[:120]} for c in new]}
# ---------------------------------------------------------------- the pictures of an episode
def make_shots(ask, b, ep, log=print):
    ids = [c["id"] for c in b["cast"]] + [c["id"] for c in ep["new"]]; L = ep["lines"]; T = "\n".join(f"{i + 1}. [{x['who']}] {x['say']}" for i, x in enumerate(L)); allc = b["cast"] + ep["new"]
    P = f"""You are the director of a 2D cartoon. For every line of the story you say what the picture shows. The pictures are drawn by a program from a kit, so use only the words of the kit.

CHARACTERS (id = what they are): {'; '.join(c['id'] + ' = ' + c['is'] for c in allc)}
THE STORY:
{T}
At the end: A = {ep['a']}, B = {ep['b']}

For every line one object:
{{"n": number of the line,
 "key": the ONE most important word of the line (copied exactly) - the action happens on it,
 "place": one of [{PLACES}],
 "light": day, night, dark, sunset or red,
 "on": who and what is in the picture, 1 to 3 of them, the most important first:
   a character: {{"id": his id, "do": one of [{ACTS}], "face": one of [{FACES}], "with": the thing he uses or holds (from the things), "to": the id of the character he does it to}}
   a thing: {{"id": one of the things, "do": one of [{TDO}], "text": words written on a sign or note}}
 "cam": wide (the place), full (whole bodies), medium, close (a face), huge (the eyes) or thing (the thing fills the picture),
 "sound": one of [{SOUNDS}] or "",
 "big": one or two words written big over the picture, only 2 or 3 times in the whole story, else "",
 "mood": one of [{MOODS}]}}
THINGS: {THINGS}

HOW TO DO IT WELL
- The picture shows exactly what the line says. "He gave me a key" = he, do give, with key, to me. When something happens to the hero, he is in the picture with the right face.
- "I" is the hero when the narrator is the hero.
- The place stays the same until the story goes somewhere else. The one who speaks is in the picture.
- Change the camera all the time: a face when somebody feels something, the thing when a thing is named, wide when we come somewhere.
- People move: they run, hide, open, climb, fall, point, shake. Hardly anybody just stands.
- A sound only when the line has one: a knock, a door, a scream, steps. Not in every line.
Example: {{"n": 7, "key": "knocked", "place": "bedroom", "light": "dark", "on": [{{"id": "door", "do": "shake"}}, {{"id": "Ben", "do": "wake up", "face": "scared"}}], "cam": "full", "sound": "knock", "big": "", "mood": "fear"}}

Answer with JSON only: {{"shots": [{len(L)} objects], "a": {{"thing": a thing or an id that shows A}}, "b": {{"thing": a thing or an id that shows B}}, "cover": {{"id": the one with the strongest face, "face": "", "with": the creature or thing behind him, "words": "2 or 3 words that make people curious"}}}}"""
    for i in range(3):
        d = find_json(ask(P, 5200, .4 if i < 2 else .7, "low")); S = d.get("shots") if isinstance(d, dict) else d if isinstance(d, list) else None
        if isinstance(S, list) and sum(isinstance(x, dict) and bool(x.get("on")) for x in S) >= len(L) * .7: break
        log("the pictures were not usable, once more")
    else: S = S if isinstance(S, list) else []; log("the pictures are made without the AI")
    d = d if isinstance(d, dict) else {}; by = {int(x["n"]): x for x in S if isinstance(x, dict) and str(x.get("n", "")).isdigit()}; by = by if len(by) > len(L) * .5 else {i + 1: x for i, x in enumerate(S) if isinstance(x, dict)}
    out = []
    for i, x in enumerate(L):
        q = dict(by.get(i + 1) or {}); say = x["say"].replace("*", ""); k = clean(q.pop("key", "")); q.pop("n", None)
        if k:
            m = re.search(r"(?<![\w'])" + re.escape(k.split(" ")[0]) + r"(?![\w'])", say, re.I)
            if m: say = say[:m.start()] + "*" + m[0] + "*" + say[m.end():]
        q.update(say=say, who=x["who"]); out.append(q)
    ab = lambda z: {"text": ep[z], **({k: v for k, v in d[z].items() if k in ("thing", "id")} if isinstance(d.get(z), dict) else {})}
    return {"title": b["title"], "episode_title": ep["title"], "music": b.get("music", "mystery"), "seed": b["title"], "cast": allc, "shots": out, "a": ab("a") if ep["a"] else None, "b": ab("b") if ep["b"] else None, "cover": d.get("cover") if isinstance(d.get("cover"), dict) else {}}
def write_episode(ask, b, n, last=14, length=60, log=print, more="", keep=None, asked=""):
    """-> the story for film.py, and the bible with this episode in it"""
    ep = json.load(open(keep)) if keep and os.path.exists(keep) else None          # (the words were ready when the AI ran out)
    if not ep:
        ep = write_words(ask, b, n, last, length, log, more, asked)
        if keep: json.dump(ep, open(keep, "w"), ensure_ascii=False)
    st = make_shots(ask, b, ep, log); st["n"] = n; b = json.loads(json.dumps(b)); have = {c["id"].lower() for c in b["cast"]}; b["cast"] += [c for c in ep["new"] if c["id"].lower() not in have and len(b["cast"]) < 9]; b["past"] = [x for x in b.get("past", []) if x["n"] != n] + [{"n": n, "title": ep["title"], "summary": ep["summary"], "a": ep["a"], "b": ep["b"], "won": ""}]; b["world_episode"] = n; eps = b.setdefault("episodes", [])
    while len(eps) < n: eps.append({"title": f"Episode {len(eps) + 1}"})
    eps[n - 1] = {"title": ep["title"], "summary": ep["summary"]}; return st, b, ep
