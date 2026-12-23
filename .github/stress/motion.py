"""How people move: motion.py shots.json "0-60". For every shot, without drawing anything:
  in place   legs walk but the person stays where they are ("he runs on the spot")
  slides     the person moves over the floor but the legs do not
  floats     no foot, knee, body or seat touches anything (not during a jump)
  sunk       feet go into the floor
  through    the body goes through furniture or a wall
  jumps      somebody or something is suddenly somewhere else between two frames
  in         a head, a hand or the body of one person is inside another person
"""
import json, math, os, sys, traceback
os.environ.setdefault("HC3D_ASSETS", f"/tmp/hc3d_assets_{os.getpid()}"); os.makedirs(os.environ["HC3D_ASSETS"], exist_ok=True)
sys.path.insert(0, os.environ.get("ENG", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "engine3d")))
import bpy
from mathutils import Vector
import actions as AC
import director2 as D

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]        # in Blender or with plain python
data = json.load(open(a[0])); idx = []
for part in (a[1] if len(a) > 1 else "0-99").split(","):
    x, _, y = part.partition("-")
    idx += list(range(int(x), min(len(data["shots"]) - 1, int(y)) + 1)) if y else [int(x)]
seen = {}


def no_look(cam, place, cast, items, shot, kind, nf, night, report):
    seen.update(place=place, cast=cast, items=items, nf=nf)
    return cam


D.last_look = no_look
D.G.light = lambda *a, **k: ""


def low(objs):
    return min((min((o.matrix_world @ Vector(c)).z for c in o.bound_box) for o in objs), default=0.0)


def box(objs, own):
    """The box around some meshes in the frame of a joint: (middle, half sizes)."""
    inv = own.matrix_world.inverted()
    pts = [inv @ (o.matrix_world @ Vector(c)) for o in objs for c in o.bound_box]
    lo, hi = (Vector([g(p[k] for p in pts) for k in range(3)]) for g in (min, max))
    return (lo + hi) / 2, (hi - lo) / 2


def inside(a, b):
    """How deep parts of a are in the head or the body of b (metres), and which."""
    worst = (0.0, "")
    for bn, (bj, bm, bh) in b.items():
        if bn == "hand":
            continue
        inv = bj.matrix_world.inverted()
        for an, (aj, am, ah) in a.items():
            for sx in (-0.9, 0, 0.9):
                for sy in (-0.9, 0, 0.9):
                    for sz in (-0.9, 0, 0.9):
                        q = inv @ (aj.matrix_world @ (am + Vector((ah.x * sx, ah.y * sy, ah.z * sz)))) - bm
                        d = min(bh.x - abs(q.x), bh.y - abs(q.y), bh.z - abs(q.z))
                        if d > worst[0]:
                            worst = (d, f"{an.rstrip('LR')} in the {bn}")
    return worst


total = {}
for i in [i for i in idx if i < len(data["shots"])]:
    sh = data["shots"][i]
    try:
        D.shoot(sh, data["world"], f"/tmp/motion_{os.getpid()}", 1, 0.1, None, dry=True)
    except Exception:
        print(f"M{i:03d} failed {traceback.format_exc()[-300:]}"); continue
    place, cast, items, nf = seen["place"], seen["cast"], seen["items"], seen["nf"]
    sc = bpy.context.scene
    acts = {c: [d for d in sh.get("do", []) if d.get("who") == c] for c in cast}
    feet = {c: [o for o in sc.objects if o.name.startswith((f"{c}.boot", f"{c}.toe"))] for c in cast}
    body = {c: [o for o in sc.objects if o.name.startswith((f"{c}.boot", f"{c}.toe", f"{c}.thighm", f"{c}.shinm", f"{c}.torsom", f"{c}.headm"))] for c in cast}
    prev, rows, things = {}, {c: [] for c in cast}, {}
    found = {}
    parts = {}
    for c, ch in cast.items():
        ms = {k: [o for o in sc.objects if o.name.startswith(f"{c}.{m}")] for k, m in (("head", "headm"), ("body", "torsom"), ("handL", "handmL"), ("handR", "handmR"))}
        js = {"head": ch.j["head"], "body": ch.j["torso"], "handL": ch.j["handL"], "handR": ch.j["handR"]}
        parts[c] = {k: (js[k], *box(v, js[k])) for k, v in ms.items() if v}
    for f in range(1, nf + 1, 2):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        for c, ch in cast.items():
            if ch.root.hide_render:
                continue
            m = ch.root.matrix_world.translation
            leg = ch.j["thighL"].rotation_euler.x - ch.j["thighR"].rotation_euler.x
            fz = low(feet[c]) - place.floor_z(m.x, m.y)
            bz = low(body[c]) - place.floor_z(m.x, m.y)
            rows[c].append((f, m.x, m.y, m.z, leg, fz, bz))
        if (f - 1) % 4 == 0:
            for c in cast:
                for e in cast:
                    if c != e and not cast[c].root.hide_render and not cast[e].root.hide_render and (cast[c].root.matrix_world.translation - cast[e].root.matrix_world.translation).length < 3.0:
                        d_, what_ = inside(parts[c], {k: v for k, v in parts[e].items() if k in ("head", "body")})
                        if d_ > 0.07:
                            found.setdefault(f"{c} in {e}: {what_}", []).append((f, round(d_, 2)))
        for n, o in items.items():
            p = o.matrix_world.translation.copy()
            if n in things and (p - things[n][1]).length > 1.0:
                found.setdefault(f"{n} jumps", []).append((f, round((p - things[n][1]).length, 2)))
            things[n] = (f, p)
    for c, r in rows.items():
        jump = [(frames_ := (D.frames(d["t0"]) - 2, D.frames(d["t1"]) + 4)) for d in acts[c] if d["act"] in ("jump", "fall", "dodge", "climb", "get_up", "wake_up", "sit", "lie", "kneel", "swing", "punch", "cheer", "shocked", "cast", "block")]
        free = lambda f: not any(a <= f <= b for a, b in jump)
        for k in range(1, len(r)):
            d = math.hypot(r[k][1] - r[k - 1][1], r[k][2] - r[k - 1][2])
            if d > 0.9:
                found.setdefault(f"{c} jumps", []).append((r[k][0], round(d, 2)))
        w = 6                       # half a second
        for k in range(0, len(r) - w):
            seg = r[k:k + w + 1]
            way = math.hypot(seg[-1][1] - seg[0][1], seg[-1][2] - seg[0][2])
            swing = max(s[4] for s in seg) - min(s[4] for s in seg)
            if swing > 0.7 and way < 0.12 and free(seg[0][0]) and free(seg[-1][0]):
                found.setdefault(f"{c} walks in place", []).append((seg[0][0], round(swing, 2), round(way, 2)))
            if way > 0.55 and swing < 0.12 and free(seg[0][0]) and free(seg[-1][0]):
                found.setdefault(f"{c} slides", []).append((seg[0][0], round(swing, 2), round(way, 2)))
        for s in r:
            if s[5] < -0.09 and free(s[0]):
                found.setdefault(f"{c} feet in the floor", []).append((s[0], round(s[5], 2)))
            if s[6] > 0.14 and free(s[0]) and place.floor_z(s[1], s[2]) is not None and cast[c]._state.get("posture") not in ("sit", "lie"):
                found.setdefault(f"{c} floats", []).append((s[0], round(s[6], 2)))
    for k, v in found.items():
        key = k.split(" ", 1)[1] if " in " not in k.split(":")[0] else "somebody in somebody: " + k.split(": ")[1]
        total[key] = total.get(key, 0) + 1
        print(f"M{i:03d} {sh.get('place')}/{sh.get('room') or ''} {k}: {len(v)}x first {v[0]} last {v[-1]} do={[d['who'] + ':' + d['act'] for d in sh.get('do', [])]}", flush=True)
print("MOTION", len(idx), "shots:", total or "nothing wrong")
