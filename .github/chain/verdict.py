"""What the stand-in site heard from the machine that finished the episode: is it all there?  verdict.py LOG.jsonl final.mp4"""
import json, os, subprocess, sys
rows = [json.loads(x) for x in open(sys.argv[1])]
said = [r for r in rows if r["path"] == "progress" and not r["refused"]]
for r in said:
    if r.get("event") or r.get("status"):
        print("  site:", r.get("status", ""), r.get("event", ""), "|", r.get("message", ""))
done = [r for r in said if r.get("status") == "done"]
bad = []
if len(done) != 1:
    bad.append(f"{len(done)} reports that the video is done")
else:
    r = done[0]["result"]
    if not (r.get("asset") and r.get("size") and r["size"] == os.path.getsize(sys.argv[2])):
        bad.append(f"the stored file does not fit: {r}")
    if not r.get("cover"):
        bad.append("no thumbnail was stored")
    if not 15 < r["duration"] < 100:
        bad.append(f"a strange length: {r['duration']}")
if any(r.get("status") == "failed" for r in said):
    bad.append("somebody said that it failed")
info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height", "-of", "json", sys.argv[2]], capture_output=True, text=True).stdout or "{}")
print("video:", info)
if len(info.get("streams", [])) != 2:
    bad.append("no picture or no sound")
print("CHAIN", "OK" if not bad else "BAD: " + "; ".join(bad))
sys.exit(1 if bad else 0)
