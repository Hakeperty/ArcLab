"""Runs a tscircuit design."""
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def render(text):
    """What tscircuit makes of a design: {"problems", "json", "more"}, or {"crash"} when it cannot be run.

    A design is a program. It runs without network, may read only tscircuit and its own folder, and may write nothing."""
    home = Path(os.environ.get("TSCIRCUIT", HERE / "node_modules")).resolve()
    with tempfile.TemporaryDirectory() as d:
        Path(d, "in.tsx").write_text(text)
        Path(d, "render.mjs").write_text((HERE / "render.mjs").read_text())
        Path(d, "node_modules").symlink_to(home)
        r = subprocess.run(["unshare", "-rn", "node", "--permission", f"--allow-fs-read={d}/*", f"--allow-fs-read={home}/*", "--allow-addons", "--allow-worker",
                            "render.mjs", "in.tsx"], cwd=d, capture_output=True, text=True, timeout=60, env={"PATH": os.environ["PATH"], "HOME": d})
    found = re.findall(r"(?m)^RESULT (.*)$", r.stdout)
    if not found and r.returncode == 0:
        return {"crash": "The program ended without a board."}
    if not found:
        raise RuntimeError(f"tscircuit did not answer: {r.stdout[-600:]}{r.stderr[-1500:]}")
    return json.loads(found[-1])
