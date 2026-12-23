#!/usr/bin/env python3
"""A small stand-in for ffprobe (only what the check of an episode asks: how long, which streams), made of what ffmpeg says about a file."""
import json, re, subprocess, sys
f = sys.argv[-1]
t = subprocess.run(["ffmpeg", "-hide_banner", "-i", f], capture_output=True, text=True).stderr
d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", t)
sec = int(d.group(1)) * 3600 + int(d.group(2)) * 60 + float(d.group(3)) if d else 0
streams = []
for kind, rest in re.findall(r"Stream #\d+:\d+.*?: (Video|Audio): (.*)", t):
    s = {"codec_type": kind.lower()}
    m = re.search(r"\b(\d{3,5})x(\d{3,5})\b", rest)
    if m:
        s.update(width=int(m.group(1)), height=int(m.group(2)))
    streams.append(s)
print(json.dumps({"streams": streams, "format": {"duration": f"{sec:.6f}"}}))
sys.exit(0 if d else 1)
