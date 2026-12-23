"""gestures.py: every action alone, three builds of a body: no hand and no forearm goes through the head, none covers the eyes.
Needs Blender (bpy)."""
import os, sys, math
sys.path.insert(0, os.environ.get("ENG") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "engine3d"))
os.environ.setdefault("HC3D_ASSETS", f"/tmp/hc3d_assets_{os.getpid()}"); os.makedirs(os.environ["HC3D_ASSETS"], exist_ok=True)
import bpy
from mathutils import Vector
import hc3d as H, anim as A, qa as Q
LOOK = {"age": "adult", "build": "normal", "hair_style": "bald", "hair": "#5a3420", "shirt": "tunic", "top": "#3f8f3c", "top2": "#316f2e", "pants": "#4a3a2c", "boots": "#3a2a1e", "skin": "#f1c7a1", "eyes": "#4a3020"}
SHIELDS = {"block"}             # an arm before the face is what it means
bad = 0
for build, age in (("normal", "adult"), ("big", "adult"), ("slim", "adult"), ("normal", "kid")):
    H.reset()
    ch = H.Character("tom", {**LOOK, "build": build, "age": age})
    sc = bpy.context.scene
    size = Q._head_size(ch)
    for act, fn in A.ACTIONS.items():
        for ob in list(ch.j.values()) + [ch.root]:
            ob.animation_data_clear()
        for ob in ch.j.values():
            ob.rotation_euler = (0, 0, 0)
        ch.root.rotation_euler, ch.root.location = (0, 0, 0), (0, 0, 0)
        fn(ch, 1, 49, 24, target=None)
        through = hides = n = 0
        worst = 0.0
        for f in range(1, 50, 3):
            sc.frame_set(f); bpy.context.view_layer.update()
            hm = ch.j["head"].matrix_world; inv = hm.inverted(); n += 1
            t = h = False
            for s in "LR":
                hand = inv @ (ch.j["hand" + s].matrix_world @ Vector((0, 0, -0.1))); elb = inv @ ch.j["elbow" + s].matrix_world.translation
                for k in range(5):
                    p = elb.lerp(hand, k / 4)
                    # how deep the middle of the arm is in the head (a box of size x size, from the neck up)
                    d = min(size * 0.5 - abs(p.x), size * 0.47 - abs(p.y), p.z + 0.02, size * 0.95 - p.z)
                    if d > -0.03:
                        t = True; worst = max(worst, d)
                if hand.y < -size * 0.45 and abs(hand.x) < size * 0.42 and size * 0.3 < hand.z < size * 0.85:
                    h = True
            through += t; hides += h
        if through > 0 or (hides > n * 0.25 and act not in SHIELDS):
            bad += 1
            print(f"BAD {build:6} {age:5} {act:12} through the head {through}/{n} (deep {worst:.2f})  before the eyes {hides}/{n}", flush=True)
print("gestures", len(A.ACTIONS), "bad", bad)
sys.exit(1 if bad else 0)
