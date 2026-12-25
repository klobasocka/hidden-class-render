"""fuzz2d.py [stories] [seed]: random stories, half of them broken as real models break them. Nothing may fall, everybody must be in the picture."""
import json, os, random, sys, time, traceback
os.environ["HC_NOVOICE"] = "1"; os.environ["HC_STRICT"] = "1"; ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."); sys.path.insert(0, os.path.join(ROOT, "engine2d")); sys.argv, A = ["x"], sys.argv
import make as M, cover as CO, things as TH, stage as ST, cast as CA, acts as AC, sound as SO, film as FI
N, seed = int(A[1]) if len(A) > 1 else 40, int(A[2]) if len(A) > 2 else 1; bad = 0; t0 = time.time(); W = "the a my your old red door monster never opened light and but so he she it me we ran fell key soup night cold alone behind under again".split()
PL, TG, PE, BE, VB = list(ST.PLACES), list(TH.THINGS), list(CA.PEOPLE), list(CA.BEASTS) + ["living door", "talking pizza", "evil teddy bear", "giant spider", "wolf", "an old sea captain", "shadow man", "???", ""], list(AC.WORD)
for k in range(N):
    r = random.Random(seed * 1000 + k); mess = r.random() < .5; ch = lambda L: r.choice(L); junk = lambda x: ch([x, x, x, x, None, 7, "", [], {}, "🙂 weird", ["a", 2]]) if mess else x
    cast = [{"id": f"N{i}" if i else "Leo", "is": junk(ch(PE if r.random() < .6 else BE)), "color": junk(ch(["red", "#00ff00", "teal", "rainbow"])), "size": ch(["", "", "", "tiny", "big", "huge", "giant"]), "eyes": junk(ch([None, 1, 3, "2"])), "teeth": ch(["", "big", "none"]), "hat": ch(["", "", "crown", "astro", "hat"]), "horns": r.random() < .2} for i in range(r.randint(1, 5))]
    ids = [c["id"] for c in cast]; shots = []
    for i in range(r.randint(4, 12)):
        ws = [ch(W) for _ in range(r.randint(1, 11))]; r.random() < .8 and ws.__setitem__(r.randrange(len(ws)), "*" + ch(W) + "*"); on = []
        for _ in range(r.randint(0, 4)):
            if r.random() < .65: on.append({"id": junk(ch(ids + ["I", "Somebody"])), "do": junk(ch(VB)), "face": junk(ch(["happy", "scared", "shock", "angry", ""])), "with": junk(ch([None, None] + TG + ids)), "to": junk(ch([None] + ids))})
            else: on.append({"id": ch(TG + ["unicorn horn"]), "do": junk(ch(sorted(FI.BIGWORD))), "many": junk(ch([1, 1, 3, 9])), "text": "NO"} if r.random() < .8 else ch(TG))
        shots.append({"say": junk(" ".join(ws).capitalize() + ch([".", "!", "?", "...", ""])), "who": junk(ch(["narrator", "narrator", None] + ids + ["Dad (off)"])), "place": junk(ch(PL + [None] * 30)), "light": junk(ch(["day", "night", "dark", "sunset", "red", "purple"])), "on": junk(on), "cam": junk(ch(["", "", "wide", "full", "medium", "close", "huge", "thing", "drone"])), "sound": junk(ch(["", "", ""] + list(SO.N))), "big": junk(ch(["", "", "STOP"])), "mood": junk(ch(list(FI.MOOD))), "fx": junk(ch(["", "", "rain", "lightning", "confetti", "sparkle"]))})
    d = {"title": f"Fuzz {k}", "cast": junk(cast) or cast, "shots": shots, "a": ch([None, "Run", {"text": "Hide", "thing": "bed"}, {"text": "Trust N1", "id": "N1"}]), "b": ch([None, {"text": "Fight"}]), "cover": junk({"id": ch(ids), "face": "shock", "with": ch(ids + TG), "words": "What is it?"}) or {}, "music": ch(list(SO.STYLES))}
    try:
        F = M.build(d, f"/tmp/fuzz/{k}"); T = [a + u * (b - a) for (a, _, _), b in zip(F.cuts, [x[0] for x in F.cuts[1:]] + [F.card or F.end]) for u in (.02, .55)] + ([F.card + .2, F.card + 1.5] if F.card else [])
        for t in T: F.frame(t)
        CO.cover(F.st, f"/tmp/fuzz/{k}.jpg", k)
        if k % 5 == 0: SO.mix(F, f"/tmp/fuzz/{k}.wav", d["music"])
    except Exception: bad += 1; print("story", k, "seed", seed, "mess", mess); print("".join(traceback.format_exc().splitlines(True)[-6:])); json.dump(d, open(f"/tmp/fuzz/bad{k}.json", "w"))
print(f"{N} stories, {bad} fell, {time.time() - t0:.0f} s"); sys.exit(1 if bad else 0)
