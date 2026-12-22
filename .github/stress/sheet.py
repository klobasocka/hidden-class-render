"""Contact sheet of the filmed frames, with what the last look said under each: sheet.py out_dir sheet.jpg [cols] [cell width]"""
import glob, json, os, re, sys
from PIL import Image, ImageDraw
d, out = sys.argv[1], sys.argv[2]
cols, cw = int(sys.argv[3]) if len(sys.argv) > 3 else 5, int(sys.argv[4]) if len(sys.argv) > 4 else 330
rep = {}
for f in glob.glob(os.path.join(d, "report_*.json")):
    rep.update(json.load(open(f)))
fs = sorted(glob.glob(d + "/shot_*/f_*.jpg"))
ch = cw * 16 // 9
W = Image.new("RGB", (cols * cw, max(1, (len(fs) + cols - 1) // cols) * (ch + 30)), (20, 20, 20))
for i, f in enumerate(fs):
    n = int(re.search(r"shot_(\d+)", f).group(1))
    im = Image.open(f).convert("RGB").resize((cw, ch), Image.LANCZOS)
    x, y = (i % cols) * cw, (i // cols) * (ch + 30)
    W.paste(im, (x, y))
    r = rep.get(str(n), {})
    t = f"{n} {r.get('kind', '')} {','.join(r.get('main') or [])[:22]} {r.get('bad', '')}" + (f">{r.get('bad2')}" if r.get("camera") == "replaced" else "")
    dr = ImageDraw.Draw(W)
    dr.text((x + 3, y + ch + 2), t, fill=(255, 255, 0))
    dr.text((x + 3, y + ch + 14), " ".join((r.get("why2") if r.get("camera") == "replaced" else r.get("why")) or [])[:54], fill=(255, 140, 90))
W.save(out, quality=84)
print(W.size, len(fs))
