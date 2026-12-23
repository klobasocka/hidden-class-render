"""Random stories for the stress test: every place, spot, pose, action, thing, look and time of day, several people sent to the
same spot. gen.py seed out.json"""
import copy, json, os, random, sys
sys.path.insert(0, os.environ.get("ENG") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "engine3d"))
import numpy as np
import writer2 as W2, planner as PN
seed = int(sys.argv[1]); R = random.Random(seed)
SR = 24000
def say(text, voice, speed=1.05):
    n = max(1, len(text.split()))
    d = (0.31 * n + 0.1) / speed
    t = np.arange(int(d * SR)) / SR
    a = (np.sin(2 * np.pi * 180 * t) * (0.35 + 0.3 * np.sin(2 * np.pi * 3.1 * t))).astype("float32")
    return a, []
HATS = [None, None, None, "hood", "crown", "helmet", "wizard", "bandana"]
HAIR = ["spiky", "slick", "long", "ponytail", "curly", "bald"]
COL = ["#7a5a3a", "#3a6fc0", "#a8202e", "#2f6e2d", "#6a4fc8", "#c89a3a", "#4a4a5a", "#2a9a8a", "#b85a7a", "#e8e0d0", "#1c1c24"]
def look():
    l = {"age": R.choice(["adult", "adult", "adult", "kid"]), "build": R.choice(["slim", "normal", "normal", "big"]), "hair_style": R.choice(HAIR), "hair": R.choice(["#3a2416", "#1e1a18", "#e8c86a", "#b8402a", "#8a8a8a"]),
         "shirt": R.choice(["tunic", "robe", "noble", "armor", "tunic"]), "top": R.choice(COL), "pants": R.choice(COL), "skin": R.choice(["#f6d8c4", "#f1c7a1", "#c98e66", "#8d5a3c"])}
    h = R.choice(HATS)
    if h: l["hat"] = h
    if l["age"] == "adult" and R.random() < 0.35: l["beard"] = l["hair"]
    if R.random() < 0.3: l["cape"] = R.choice(COL)
    if R.random() < 0.3: l["trim"] = "#d9b24a"
    if R.random() < 0.3: l["lashes"] = True
    return l
names = ["tom", "mara", "karn", "elric"]
cast = [{"id": n, "name": n.title(), "role": r, "gender": g, "look": look()} for n, r, g in zip(names, ["hero", "ally", "villain", "mentor"], "mfmm")]
houses = [["bedroom", "kitchen"], ["bedroom", "kitchen", "study"], ["study", "bedroom"], ["kitchen", "study"]]
kinds = ["town_square", "forest", "dungeon", "prison", "throne_room", "tavern"]
R.shuffle(kinds)
places = [{"id": "home", "name": "Home", "rooms": R.choice(houses)}] + [{"id": k, "name": k, "kind": k} for k in kinds[:3]]
things = []
for k in R.sample(W2.ITEM_KINDS, 9):
    things.append({"id": f"{k}1", "kind": k, "name": k, "color": R.choice(COL), "glow": R.random() < 0.3, "owner": R.choice(names + [None]), **({"text": "Do not trust the man in the hood."} if k in ("note", "map", "scroll") else {})})
bible = {"title": "S", "cast": cast, "narration": "third", "narrator_voice": "am_puck", "version": 2, "episodes": [],
         "world_rule": "Everybody is born with a glowing countdown on the wrist." if R.random() < 0.7 else "Nobody may lie after dark."}
bible["world"] = W2.clean_world({"places": places, "things": things}, bible, seed)
w = bible["world"]
SAY = ["Nobody in the town knew what waited behind the door.", "He counted the days again, and one was missing.", "But the hooded man was already there.", "The ring grew cold in her hand.", "So they ran.", "It was a trap from the start, and only one of them knew it."]
# what happens to things, lamps and guests only because the narrator says so (vision.py)
WONDER = ["The ground trembled.", "Lightning split the sky.", "The old clock struck midnight.", "An hourglass stood on the table.", "The candles went out.", "Every lantern turned blue.", "Suddenly the lanterns exploded in green flame.", "The torches flickered.", "A letter lay on the table.", "Two patrons gasped and stepped back.", "The {item} cracked.", "The {item} hummed.",
          "{Name}'s number fell to seven.", "{Name}'s eyes widened.", "One shard landed at {Name}'s feet.", "Now it rested in {Name}'s hand.", "A black key gleamed in the dust.", "The {item} shattered into pieces.", "The countdown on {Name}'s wrist stopped at forty-two."]
# who comes, who goes, and what the door does (doors.py)
DOORS = ["The door creaked open.", "The door burst open and {Name} stormed in.", "{Name} slipped out into the night.", "{Name} came in without a word.", "A hooded man appeared in the doorway.", "{Name} slammed the door.",
         "Three knocks came from the door.", "A guard burst in.", "The cell door slammed shut.", "{Name} left the room.", "{Name} pushed the door open.", "{Name} appeared.", "The cell door swung open.", "{Name} ran out of the house.",
         "Someone kicked the door open.", "{Name} stood in the doorway.", "The door swung shut."]
LINE = ["Mara? What now?", "Give it back!", "I never told you the truth.", "Run. Now!", "Who sent you... and why tonight?", "Seventy-three days?!"]
scenes = []
def spots(pid, room):
    p = w["places"][pid]
    if p.get("rooms"): return list(W2.ROOMS[room])
    return list(W2.ROOMS.get(p["template"], {})) or list(W2.OUTDOOR[p["template"]])
order = list(w["places"]); R.shuffle(order)
for pid in order[:3]:
    p = w["places"][pid]
    room = R.choice([r["name"] for r in p["rooms"]]) if p.get("rooms") else None
    sp = spots(pid, room)
    n = R.choice([1, 2, 2, 3, 4])
    who = R.sample(names, n)
    same = R.random() < 0.35                      # everybody at one spot
    s0 = R.choice(sp)
    people = {c: {"at": s0 if same else R.choice(sp), "pose": R.choice([None, "stand", "sit", "lie"]), "mood": R.choice(W2.MOODS)} for c in who}
    beats = []
    for b in range(R.randint(5, 8)):
        c = R.choice(who); o = R.choice([x for x in names if x != c])
        do = []
        for _ in range(R.choice([0, 1, 1, 1, 2])):
            act = R.choice(W2.ACTS); x = {"who": R.choice([c, c, R.choice(who)]), "act": act}
            if act in ("go", "run"): x["to"] = R.choice(sp + who + ([r["name"] for r in p["rooms"]] if p.get("rooms") else []))
            if act in ("sit", "lie", "put"): x["at"] = R.choice(sp)
            if act in ("give", "turn_to", "point", "punch", "cast", "swing"): x["target"] = R.choice(who)
            if act in ("take", "put", "give", "drink", "examine", "hold_up", "write", "swing", "cast"): x["item"] = R.choice(list(w["items"]))
            do.append(x)
        if R.random() < 0.18 and n > 1:            # all of them to one spot
            t = R.choice(sp); do = [{"who": x, "act": R.choice(["go", "go", "run"]), "to": t} for x in who]
        bt = {"do": do, "shot": {"type": R.choice(W2.SHOTS), "on": R.choice([c, o if o in who else c]), "move": R.choice(W2.MOVES)}}
        if bt["shot"]["type"] == "insert": bt["shot"]["on"] = R.choice(list(w["items"]))
        if R.random() < 0.25:
            it = R.choice(list(w["items"]))
            bt["say"] = R.choice(WONDER).format(item=w["items"][it]["name"].replace("_", " "), Name=R.choice(who).title())
            if R.random() < 0.6: bt["do"] = []
        elif R.random() < 0.3:
            bt["say"] = R.choice(DOORS).format(Name=R.choice(names).title())
            if R.random() < 0.7: bt["do"] = []
        elif R.random() < 0.5: bt["say"] = R.choice(SAY)
        else: bt["line"] = {"who": c, "text": R.choice(LINE), "mood": R.choice(W2.MOODS)}
        if R.random() < 0.15: bt["fx"] = [{"kind": R.choice(W2.FX), "on": R.choice(who + list(w["items"]))}]
        beats.append(bt)
    rest = [x for x in names if x not in who]
    if rest and R.random() < 0.55:              # somebody nobody has seen yet comes, and acts from then on
        g_, k_ = R.choice(rest), R.randint(1, len(beats) - 1)
        beats[k_] = {"do": [], "say": R.choice(["The door burst open and {Name} stormed in.", "{Name} came in without a word.", "{Name} stood in the doorway.", "{Name} pushed the door open and stepped inside.", "{Name} appeared.", "{Name} walked through the door."]).format(Name=g_.title()),
                     "shot": {"type": R.choice(W2.SHOTS), "on": R.choice(who), "move": None}}
        for b_ in beats[k_ + 1:]:
            if R.random() < 0.4: b_["line"], b_["say"] = {"who": g_, "text": R.choice(LINE), "mood": R.choice(W2.MOODS)}, None
    if R.random() < 0.4:
        beats.append({"do": [], "say": R.choice(["{Name} slipped out into the night.", "{Name} left the room.", "{Name} ran out of the house.", "{Name} walked out without a word."]).format(Name=R.choice(who).title()), "shot": {"type": R.choice(W2.SHOTS), "on": R.choice(who), "move": None}})
    scenes.append({"place": pid, "room": room, "time": R.choice(["day", "night", "sunset"]), "people": people, "crowd": R.choice([0, 0, 4, 8]),
                   "things": {i: R.choice(sp + who) for i in R.sample(list(w["items"]), 2)}, "beats": beats})
ep = W2.clean_episode2({"title": "T", "summary": "", "scenes": scenes}, bible)
W2.show_what_is_told(ep, bible, None, lambda *a: print(*a) if "-v" in sys.argv else None)
import doors
came = doors.mend(ep, bible, lambda *a: print(*a) if "-v" in sys.argv else None)
shots, items = PN.plan_episode(bible, ep, say, SR, log=lambda *a: None)
json.dump({"world": bible["world"], "ep": ep, "shots": [{k: v for k, v in s.items() if not k.startswith("_") and k != "words"} for s in shots]}, open(sys.argv[2], "w"))
print(seed, "shots", len(shots), "secs", round(sum(s["dur"] for s in shots), 1), [x["place"] for x in ep["scenes"]])
