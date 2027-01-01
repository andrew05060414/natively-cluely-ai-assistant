"""After the main screening queue exits: re-run configs listed in runs/main/_retry.txt (read at that
moment, so fixes found while the queue runs can be appended), then Phase D stage 1."""
import os, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
pid = int(sys.argv[1])
while True:
    try:
        os.kill(pid, 0); time.sleep(30)
    except OSError:
        break
env = {**os.environ, "PYTHONPATH": "src"}
retry = ROOT / "runs" / "main" / "_retry.txt"
if retry.exists():
    ids = [l.strip() for l in retry.read_text().splitlines() if l.strip() and not l.startswith("#")]
    if ids:
        with open(ROOT / "runs" / "main" / "_queue_stdout.log", "a") as out:
            subprocess.run([sys.executable, "scripts/drive_queue.py", "--screen", *ids], cwd=ROOT, env=env, stdout=out, stderr=subprocess.STDOUT)
with open(ROOT / "runs" / "main" / "_phase_d_stdout.log", "a") as out:
    subprocess.run([sys.executable, "scripts/phase_d.py"], cwd=ROOT, env=env, stdout=out, stderr=subprocess.STDOUT)
