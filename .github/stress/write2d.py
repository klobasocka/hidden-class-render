"""write2d.py URL IDEA_NO out_dir [episodes]: the writer of the 2D engine with a real open model on GitHub's own machine, then the drawing.
For reading by a person: story, pictures of every shot and the film itself."""
import json, os, sys, time, traceback, urllib.request
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."); sys.path.insert(0, os.path.join(ROOT, "engine2d"))
import writer as W
IDEAS = ["A girl works in a shop that sells memories. She must never open the last jar.",
         "Chlapec najde vo svojej skrini vytah, ktory ide na miesta, ktore neexistuju",
         "In this school everybody has a shadow that talks. My shadow is afraid of something.",
         "funny series about a very lazy dragon who has to guard a castle and a tiny princess who is braver than him",
         "A town where it is forbidden to say the word tomorrow",
         "strasidelne pravidla pre nocneho straznika v muzeu",
         "A boy wakes up in the same bus every day and one passenger is always missing",
         "My new neighbour is a skeleton and he only wants to make friends",
         'A bakery where the bread talks at night. The baker is afraid of it, but the bread only wants to be eaten. Start with exactly these words: "Our bread talks when we sleep." End with exactly these words: "Do not close the oven. Somebody is inside."']
URL, NO, OUT = sys.argv[1].rstrip("/"), int(sys.argv[2]), sys.argv[3]; EPS = int(sys.argv[4]) if len(sys.argv) > 4 else 1
os.makedirs(OUT, exist_ok=True); book = open(f"{OUT}/story_{NO}.txt", "w"); T0 = time.time()
def out(*a): s = f"[{(time.time() - T0) / 60:5.1f}] " + " ".join(str(x) for x in a); print(s, flush=True); book.write(s + "\n"); book.flush()
def ask(prompt, max_new=3000, temp=.7, effort="medium"):
    t = time.time(); data = {"messages": [{"role": "user", "content": prompt}], "max_tokens": min(12000, max_new + (1500 if effort == "low" else 3500)), "temperature": temp, "chat_template_kwargs": {"reasoning_effort": os.environ.get("EFFORT", effort)}}
    r = json.loads(urllib.request.urlopen(urllib.request.Request(URL + "/v1/chat/completions", data=json.dumps(data).encode(), headers={"content-type": "application/json"}), timeout=5400).read()); m = r["choices"][0]; text = m["message"].get("content") or ""
    out(f"   (model: {r['usage']['prompt_tokens']} read, {r['usage']['completion_tokens']} written, {m['finish_reason']}, {time.time() - t:.0f} s)"); open(f"{OUT}/raw_{NO}.txt", "a").write(f"\n\n######## {prompt[-900:]}\n-------- thinking\n{str(m['message'].get('reasoning_content') or '')[:3000]}\n-------- answer\n{text}\n"); return text
idea = IDEAS[NO % len(IDEAS)]; out("IDEA:", idea)
try:
    b = W.make_plan(ask, idea, log=out); out("PLAN:", json.dumps(b, ensure_ascii=False))
    for n in range(1, EPS + 1):
        st, b, ep = W.write_episode(ask, b, n, 14, int(os.environ.get("LENGTH", 60)), log=out, asked=idea); json.dump(st, open(f"{OUT}/s{NO}_{n}.json", "w"), ensure_ascii=False, indent=1)
        out(f"EPISODE {n}: {ep['title']}"); [out(f"  {i + 1:2d}. [{x['who']}] {x['say']}") for i, x in enumerate(ep["lines"])]; out("   A:", ep["a"], "| B:", ep["b"]); out("   summary:", ep["summary"]); b["past"][-1]["won"] = "b" if n % 2 else "a"
except Exception: out(traceback.format_exc())
