"""make.py story.json out/ [stills n] - the whole way from a story to the finished reel."""
import json, os, re, subprocess, sys, time, multiprocessing as mp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from film import *
import sound as SO, voice as VC
F = None
def build(story, out, narrator="am_puck", log=print):
    global F
    st = Story(story); os.makedirs(out, exist_ok=True); key = json.dumps([[q["say"], q["who"].id if q["who"] else ""] for q in st.shots] + [str(st.a), str(st.b), narrator]); f = f"{out}/voice.npz"
    if os.path.exists(f) and str(np.load(f, allow_pickle=True)["key"]) == key: z = np.load(f, allow_pickle=True); LN, VO = z["LN"].item(), z["VO"].item()
    else: LN, VO = VC.voices(st, narrator, log=log); np.savez(f, key=key, LN=np.array(LN, object), VO=np.array(VO, object))
    F = Film(st, LN, VO); return F
def part(a):
    n, i0, i1, out = a; F.surf = None; p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", "-threads", "1", f"{out}/part{n}.mp4"], stdin=subprocess.PIPE)
    for i in range(i0, i1): p.stdin.write(F.frame(i / FPS).tobytes())
    p.stdin.close(); p.wait(); return n
def render(out, log=print, tick=None):
    N = round(F.end * FPS); cpu = os.cpu_count() or 2; k = max(8, min(48, cpu * 8)); b = [N * i // k for i in range(k + 1)]; t = time.time()
    with mp.get_context("fork").Pool(cpu) as pool:
        for j, _ in enumerate(pool.imap_unordered(part, [(i, b[i], b[i + 1], out) for i in range(k)], 1)): tick and tick((j + 1) / k)
    open(f"{out}/parts.txt", "w").write("".join(f"file 'part{i}.mp4'\n" for i in range(k))); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{out}/parts.txt", "-c", "copy", f"{out}/silent.mp4"], check=True); [os.remove(f"{out}/part{i}.mp4") for i in range(k)]; log("frames", N, "in", round(time.time() - t), "s"); return N
def join(out, name="final.mp4", first=None):
    """picture + sound at one loudness; first: a thumbnail that is the very first picture (1/30 s), the networks take their cover from there"""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", f"{out}/mix.wav", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr; gain = -14 - float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])
    v = ["-i", first, "-filter_complex", "[2:v]scale=1080:1920,setsar=1,format=yuv420p[c];[0:v][c]overlay=0:0:enable='eq(n,0)':eof_action=repeat[v]", "-map", "[v]"] if first else ["-map", "0:v"]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{out}/silent.mp4", "-i", f"{out}/mix.wav", *v, "-map", "1:a", "-c:v", "libx264", "-preset", "fast", "-crf", "22", "-maxrate", "6500k", "-bufsize", "13000k", "-pix_fmt", "yuv420p", "-af", f"aresample=48000,volume={gain:.2f}dB,alimiter=limit=0.84:attack=3:release=80:level=disabled", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", f"{out}/{name}"], check=True)
def sheet(fn, times, cols=6, size=(300, 533)):
    ims = [cv2.resize(F.frame(T), size, interpolation=cv2.INTER_AREA) for T in times]; ims += [np.zeros_like(ims[0])] * (-len(ims) % cols); cv2.imwrite(fn, cv2.cvtColor(np.vstack([np.hstack(ims[i:i + cols]) for i in range(0, len(ims), cols)]), cv2.COLOR_RGB2BGR), [1, 87])
if __name__ == "__main__":
    d = json.load(open(sys.argv[1])); out = sys.argv[2]; cmd = sys.argv[3] if len(sys.argv) > 3 else "film"; build(d, out)
    print(round(F.end, 1), "s,", len(F.st.shots), "sentences,", len(F.cuts), "cuts")
    if cmd == "cuts": [print(round(t, 2), i, C["kind"], (C["z"]["a"].id if C["z"]["kind"] == "a" else C["z"]["t"]) if C["z"] else "", C["mv"], "|", F.st.shots[i]["say"][:60]) for t, i, C in F.cuts]
    elif cmd == "stills": u = float(sys.argv[4]) if len(sys.argv) > 4 else .6; E_ = [x[0] for x in F.cuts[1:]] + [F.card or F.end]; sheet(f"{out}/stills.jpg", [a[0] + u * (b - a[0]) for a, b in zip(F.cuts, E_)] + ([F.card + 1.6] if F.card else []), 8, (270, 480))
    else: render(out); SO.mix(F, f"{out}/mix.wav", d.get("music", "mystery")); join(out); print(subprocess.run(["ls", "-la", out], capture_output=True, text=True).stdout)
