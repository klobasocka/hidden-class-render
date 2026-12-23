"""Runs shots through the director: run.py shots.json out_dir "0-20,25" [--render mid|3|1,8,16] [--scale .4] [--samples 8]
Prints one line per shot with what the last look found; optionally films a few frames of each."""
import json, os, sys, time, traceback
os.environ.setdefault("HC3D_ASSETS", f"/tmp/hc3d_assets_{os.getpid()}"); os.makedirs(os.environ["HC3D_ASSETS"], exist_ok=True)
sys.path.insert(0, os.environ.get("ENG") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "engine3d"))
import bpy
import director2 as D
a = sys.argv if "--" not in sys.argv else [sys.argv[0]] + sys.argv[sys.argv.index("--") + 1:]        # python with bpy, or blender -b -P run.py -- ...
data = json.load(open(a[1])); out = a[2]
idx = []
for part in a[3].split(","):
    x, _, y = part.partition("-")
    idx += list(range(int(x), min(len(data["shots"]) - 1, int(y)) + 1)) if y else [int(x)]
arg = lambda n, d: a[a.index(n) + 1] if n in a else d
render = arg("--render", ""); scale = float(arg("--scale", 0.4)); samp = int(arg("--samples", 8))
res = {}
for i in idx:
    sh = data["shots"][i]
    nf = max(4, D.frames(sh["dur"], 0))
    only = None
    if render == "mid": only = [max(1, nf // 2)]
    elif "," in render: only = [f for f in map(int, render.split(",")) if 1 <= f <= nf]
    elif render == "3": only = sorted({max(1, nf // 6), max(1, nf // 2), max(1, 5 * nf // 6)})
    t0 = time.time()
    try:
        r = D.shoot(sh, data["world"], os.path.join(out, f"shot_{i:03d}"), samp, scale, only, dry=True)
    except Exception:
        r = {"error": traceback.format_exc()[-600:]}
    res[i] = r
    cam = sh.get("camera", {})
    print(f"S{i:03d} {sh.get('place')}/{sh.get('room') or ''} {cam.get('type')} on={cam.get('on')} do={[d['who']+':'+d['act'] for d in sh.get('do', [])]} -> "
          f"bad={r.get('bad')} {r.get('why')} {('=> ' + r.get('camera', '') + ' ' + str(r.get('bad2')) + ' ' + str(r.get('why2'))) if 'camera' in r else ''} {r.get('notes')} {r.get('error', '')} [{time.time()-t0:.1f}s]", flush=True)
json.dump(res, open(os.path.join(out, f"report_{idx[0]}.json"), "w"))
