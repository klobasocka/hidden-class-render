"""depth.py file.png -> file-depth.png: how near everything in the picture is (Depth Anything V2 small, Apache-2.0)"""
import sys, numpy as np, onnxruntime as ort, os
from PIL import Image
s = ort.InferenceSession(os.path.expanduser("~/m/depth.onnx"), providers=["CPUExecutionProvider"])
for f in sys.argv[1:]:
    im = Image.open(f).convert("RGB"); w, h = im.size; k = 518 / min(w, h); W, H = round(w * k / 14) * 14, round(h * k / 14) * 14
    a = np.asarray(im.resize((W, H), Image.BICUBIC), np.float32) / 255; a = ((a - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]).astype(np.float32).transpose(2, 0, 1)[None]
    d = s.run(None, {s.get_inputs()[0].name: a})[0].squeeze(); lo, hi = np.percentile(d, 1), np.percentile(d, 99); d = np.clip((d - lo) / max(1e-6, hi - lo), 0, 1)
    Image.fromarray((d * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC).save(f[:-4] + "-depth.png")
