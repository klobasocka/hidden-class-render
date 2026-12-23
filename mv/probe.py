"""The same short action in three simple looks: is the behaviour believable when the figure is only a stickman?"""
import os, re, subprocess, time, random
src = open("ai/draw.py").read(); a = src.index("def push("); exec(src[a:src.index("for n, p in enumerate")])
from gradio_client import Client
ACT = ("tiptoes to a closed door, stops, leans forward and listens with one ear on the door, slowly opens it a little and peeks inside, then jumps back in fright with both arms in the air and runs away as fast as possible. "
       "Believable human body language and timing: weight, balance, anticipation, reaction. One continuous shot, static camera, whole body visible, no text.")
LOOK = {"stickman": "Simple hand-drawn 2D animation on plain white paper. The only character is a black stickman: a round white head with two dot eyes and a small mouth, thin black lines for body, arms and legs. The stickman ",
        "kresleny": "Simple flat 2D cartoon animation, few soft colors, thick clean outlines, very simple shapes, plain light background. The only character is a small boy with a big round head, dot eyes, yellow shirt and blue trousers. The boy ",
        "figurka": "Simple 3D animation, a smooth matte clay figure with a round head, two dot eyes, no other details, soft studio light, plain pastel background with a simple wooden door. The figure "}
c = Client("Lightricks/LTX-2.5", verbose=False); out = []; log = []
for k, look in LOOK.items():
    t = time.time()
    try:
        r = c.predict(prompt=look + ACT, image_path=None, height=1024, width=576, duration_s=7, seed=11, randomize_seed=False, do_enhance=False, api_name="/run"); m = re.search(r"(/[^'\"\s]+\.mp4)", str(r))
        subprocess.run(["cp", m.group(1), f"/tmp/u-{k}.mp4"], check=True); out.append(f"/tmp/u-{k}.mp4"); log.append(f"{k}: {time.time() - t:.0f} s")
    except Exception as e:
        log.append(f"{k}: FAILED {repr(e)[:400]}")
    print(log[-1], flush=True)
open("/tmp/u-log.txt", "w").write("\n".join(log)); push(out + ["/tmp/u-log.txt"], "three looks")
