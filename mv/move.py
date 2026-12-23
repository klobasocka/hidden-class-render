import json, os, subprocess, sys, time
sys.argv = ["x", "0"]; j = json.loads(os.environ["J"]); H = os.path.expanduser("~"); S = open(f"{H}/sd.path").read().strip(); M = f"{H}/m"
src = open("ai/draw.py").read(); exec(src[:src.index("for n, p in enumerate")].replace("job = json.load(open(\"ai/jobs.json\"))[i]; ", ""))
out = f"/tmp/{j['id']}.avi"; t = time.time()
cmd = [S, "-M", "vid_gen", "--diffusion-model", f"{M}/fw.gguf", "--t5xxl", f"{M}/t5.gguf", "-i", f"mv/{j['pic']}.png", "-p", j["prompt"], "--sampling-method", "lcm", "--steps", "3", "--cfg-scale", "1", "--sigmas", "1,0.757,0.522,0",
       "-W", "480", "-H", "832", "--video-frames", str(j["n"]), "--fps", "24", "--diffusion-fa", "-t", str(os.cpu_count()), "-s", "1024", "-o", out]
cmd += ["--taesd", f"{M}/tae.safetensors"] if j["vae"] == "tae" else ["--vae", f"{M}/vae.safetensors", "--vae-tiling"]
print(" ".join(cmd), flush=True)
p = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); tail = []
for ln in p.stdout:
    tail.append(ln.rstrip()[-300:]); tail = tail[-60:]
p.wait(); sec = round(time.time() - t); print("\n".join(tail)); print("MOTION", j["id"], p.returncode, sec, "s"); open(f"/tmp/{j['id']}.txt", "w").write(f"{sec} s on {os.uname().machine}, exit {p.returncode}\n{j['prompt']}\n" + "\n".join(tail[-25:]))
files = [f"/tmp/{j['id']}.txt"]
if os.path.exists(out):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", out, "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", out[:-4] + ".mp4"]); files.append(out[:-4] + ".mp4")
push(files, f"{j['id']} {sec} s")
