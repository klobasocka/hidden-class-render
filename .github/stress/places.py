"""Every place, seed by seed: nothing flickers (two surfaces in one plane where a camera can see them) and every spot can be
walked to. places.py [name...]; exits with 1 when something is wrong."""
import os, sys
sys.path.insert(0, os.environ.get("ENG") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "engine3d"))
import bpy  # noqa: F401
import hc3d as H, pathing as PA, places as PL, qa as Q
a = sys.argv[1:] if "--" not in sys.argv else sys.argv[sys.argv.index("--") + 1:]
R = lambda n: {"name": n, "template": n, "opts": {}}
specs = [(t, {"template": t, "seed": s}) for t in ("bedroom", "tavern", "kitchen", "study", "town_square", "forest", "dungeon", "prison", "throne_room") for s in (1, 2, 3)]
for combo in (("bedroom", "kitchen"), ("bedroom", "kitchen", "study"), ("study", "bedroom"), ("kitchen", "study"), ("study", "kitchen", "bedroom")):
    specs += [("+".join(combo), {"rooms": [R(r) for r in combo], "seed": s}) for s in (1, 2, 3)]
bad = 0
for name, spec in specs:
    if a and not any(x in name for x in a):
        continue
    H.reset()
    p = PL.build_any(spec, "day", spec["seed"])
    flick = Q.coplanar(views=Q.view_points(p))
    g = PA.grid(p)
    m = g.main()
    far = []
    for k, q in p.anchors.items():
        c = g.cell(q.pos)
        d = 0.0 if c in m else min(((x - c[0]) ** 2 + (y - c[1]) ** 2) ** 0.5 for x, y in m) * PA.CELL if m else 99
        if d > (0.55 if q.kind == "stand" else 2.05):
            far.append((k, round(d, 2)))
    ok = not flick and not far
    bad += 0 if ok else 1
    print("ok " if ok else "BAD", name, spec["seed"], "" if ok else f"flicker {flick[:4]} unreachable {far[:6]}", flush=True)
print("places with a fault:", bad)
sys.exit(1 if bad else 0)
