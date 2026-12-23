import json, os, random, subprocess, sys, time
i = int(sys.argv[1]); job = json.load(open("ai/jobs.json"))[i]; H = os.path.expanduser("~"); S = open(f"{H}/sd.path").read().strip(); M = f"{H}/m"
env = dict(os.environ, LD_LIBRARY_PATH=os.path.dirname(S)); root = os.getcwd()

def push(files, note):
    for k in range(14):
        try:
            d = f"/tmp/res{k}"; url = f"https://x-access-token:{os.environ['GH_TOKEN']}@github.com/{os.environ['GITHUB_REPOSITORY']}"
            if subprocess.run(["git", "clone", "-q", "--depth", "1", "-b", "ai-results", url, d]).returncode:
                os.makedirs(d); subprocess.run(["git", "init", "-q", "-b", "ai-results", d], check=True); subprocess.run(["git", "-C", d, "remote", "add", "origin", url], check=True)
            for f in files:
                subprocess.run(["cp", f, d], check=True)
            for c in (["config", "user.name", "ai"], ["config", "user.email", "ai@users.noreply.github.com"], ["add", "-A"], ["commit", "-qm", note], ["push", "-q", "origin", "HEAD:ai-results"]):
                subprocess.run(["git", "-C", d] + c, check=True)
            return
        except subprocess.CalledProcessError:
            time.sleep(random.uniform(1, 6))

for n, p in enumerate(job["pics"]):
    out = f"/tmp/{p['id']}.png"; t = time.time()
    cmd = [S, "--diffusion-model", f"{M}/dit.gguf", "--vae", f"{M}/vae.safetensors", "--llm", f"{M}/llm.gguf", "-p", p["prompt"], "--cfg-scale", "1.0", "--steps", str(p.get("steps", 4)), "--sampling-method", "euler",
           "-W", str(p["w"]), "-H", str(p["h"]), "--seed", str(p.get("seed", 7)), "-t", str(os.cpu_count()), "--diffusion-fa", "-o", out]
    for r in p.get("refs", []):
        cmd += ["-r", f"{root}/{r}"]
    r = subprocess.run(cmd + (["--disable-auto-resize-ref-image"] if p.get("refs") else []), env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if r.returncode and p.get("refs"): print(r.stdout[-600:]); r = subprocess.run(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    sec = round(time.time() - t); print("\n".join(r.stdout.splitlines()[-25:])); print("PICTURE", p["id"], r.returncode, sec, "s", flush=True)
    if os.path.exists(out):
        open(f"/tmp/{p['id']}.txt", "w").write(f"{sec} s on {os.uname().machine}, {p['w']}x{p['h']}, {len(p.get('refs', []))} references\n{p['prompt']}\n")
        files = [out, f"/tmp/{p['id']}.txt"]
        if subprocess.run(["python3", "ai/depth.py", out]).returncode == 0: files.append(out[:-4] + "-depth.png")
        push(files, f"{p['id']} {sec} s")
