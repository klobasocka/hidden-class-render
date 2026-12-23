"""One try: does a strong open video model (LTX-2.5) answer a program for free, how long does it take, what does it look like."""
import json, os, re, subprocess, time, traceback
import random, sys
src = open("ai/draw.py").read(); a = src.index("def push("); exec(src[a:src.index("for n, p in enumerate")])
from gradio_client import Client
log = []
def say(*x):
    s = " ".join(str(y) for y in x); print(s, flush=True); log.append(s[:3000])
P = ("Vertical video. A young woman in a red rain jacket runs along a wet city street at dusk, her steps splash in the puddles, she stops, turns around to the camera, out of breath, and smiles. "
     "Natural body movement, correct hands and legs, cinematic light, handheld camera follows her.")
for space in ("Lightricks/LTX-2.5", "hugging-apps/lightricks-ltx-2-5", "jmcdowell87/ltx-2-5"):
    try:
        t = time.time(); c = Client(space, verbose=False); api = c.view_api(return_format="dict"); say("SPACE", space, round(time.time() - t), "s")
        for name, e in api["named_endpoints"].items():
            say(name, json.dumps([{k: p.get(k) for k in ("parameter_name", "label", "component", "parameter_default", "parameter_has_default")} | {"type": str((p.get("python_type") or {}).get("type"))[:60]} for p in e["parameters"]])[:2600], "->", [r.get("component") for r in e["returns"]])
        best = None
        for name, e in api["named_endpoints"].items():
            if any("prompt" in str(p.get("parameter_name")) for p in e["parameters"]) and any("ideo" in str(r.get("component")) for r in e["returns"]):
                best = best or (name, e)
        if not best: continue
        kw = {}
        for p in best[1]["parameters"]:
            n = p["parameter_name"]
            if n == "prompt": kw[n] = P
            elif "width" in n: kw[n] = 576
            elif "height" in n: kw[n] = 1024
            elif "duration" in n: kw[n] = 5
            elif not p.get("parameter_has_default"): kw[n] = None if "mage" in str(p.get("component")) or "udio" in str(p.get("component")) or "ile" in str(p.get("component")) else 7 if "seed" in n else "" if "ext" in str(p.get("component")) else False
        say("CALL", best[0], json.dumps(kw)[:600]); t = time.time(); r = c.predict(api_name=best[0], **kw); say("ANSWER after", round(time.time() - t), "s", str(r)[:500])
        m = re.search(r"(/[^'\"\s]+\.mp4)", str(r))
        if m:
            subprocess.run(["cp", m.group(1), "/tmp/t-ltx.mp4"]); break
    except Exception as e:
        say("FAILED", space, repr(e)[:900])
open("/tmp/t-ltx.txt", "w").write("\n".join(log))
push([f for f in ("/tmp/t-ltx.txt", "/tmp/t-ltx.mp4") if os.path.exists(f)], "probe")
