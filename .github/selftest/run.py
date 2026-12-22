"""One stage of the 3D pipeline for the self-test: a fixed sample story (not anyone's series), no site, nothing published."""
import glob, os, sys
stage = sys.argv[1]
os.environ["HC_STAGE"] = stage
src = open(os.path.join(os.environ["GITHUB_WORKSPACE"], "pipeline/produce3d.py"), encoding="utf-8").read()
g = {"__name__": "pipeline"}
exec(compile(src, "produce3d.py", "exec"), g)
if stage == "prepare":
    g["gh_prepare"]()
    print(open(os.path.join(g["OUT"], "shards.json")).read())
elif stage == "render":
    g["gh_render"](int(sys.argv[2]))
else:
    bible, ep = g["state_load"]()
    n = len(ep["shots"])
    missing = [i for i in range(n) if not glob.glob(f"/tmp/frames/shot_{i:03d}/f_*.jpg")]
    print("missing shots:", missing)
    total = g["edit3d"](ep, missing)
    print("check:", g["check"](total))
