"""Writes the engine files that are packed in pipeline/produce3d.py into a folder: unpack.py dir"""
import ast, os, sys
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "pipeline", "produce3d.py")).read()
for n in ast.parse(src).body:
    if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "ENGINE_FILES" for t in n.targets):
        files = ast.literal_eval(n.value)
        os.makedirs(sys.argv[1], exist_ok=True)
        for k, v in files.items():
            open(os.path.join(sys.argv[1], k), "w").write(v)
        print("engine files:", len(files))
