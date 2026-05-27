import os
import sys
import json
import subprocess
from celery_app import celery_app

DATA_DIR = os.environ.get("DATA_DIR", "/data")
DATASET_DIR = os.path.join(DATA_DIR, "Dataset-Modified")
REPORTS_DIR = os.path.join(DATA_DIR, "Analysis-Report")
SCRIPTS_DIR = os.path.join(DATA_DIR, "Analysis-Script")
ML_SCRIPTS_DIR = os.path.join(DATA_DIR, "Model-Script")


@celery_app.task(bind=True)
def run_analysis(self, dataset_dir: str | None = None):
    ds_dir = dataset_dir or DATASET_DIR
    out_dir = REPORTS_DIR
    os.makedirs(out_dir, exist_ok=True)

    script_path = os.path.join(SCRIPTS_DIR, "analyze.py")

    env = os.environ.copy()
    env["MPLBACKEND"] = "Agg"
    env["PYTHONUNBUFFERED"] = "1"

    proc = subprocess.Popen(
        [sys.executable, "-u", script_path, ds_dir, out_dir],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
    )

    stdout_lines = []
    for line in iter(proc.stdout.readline, b""):
        text = line.decode("utf-8", errors="replace").strip()
        stdout_lines.append(text)

        import re
        match = re.search(r"\[(\d+\.?\d*)/(\d+)\]", text)
        if match:
            current = float(match.group(1))
            total = int(match.group(2))
            self.update_state(state="PROGRESS", meta={"current": current, "total": total, "message": text})
        elif "Done" in text:
            self.update_state(state="PROGRESS", meta={"current": 9, "total": 9, "message": "Analysis complete!"})

    proc.wait()
    stderr_output = proc.stderr.read().decode("utf-8", errors="replace")

    if proc.returncode == 0:
        last_line = stdout_lines[-1] if stdout_lines else ""
        try:
            result = json.loads(last_line)
            return {"success": True, **result, "output_dir": out_dir}
        except (json.JSONDecodeError, IndexError):
            return {"success": True, "output_dir": out_dir, "stdout": "\n".join(stdout_lines)}
    else:
        return {"success": False, "error": stderr_output or "\n".join(stdout_lines), "exit_code": proc.returncode}


@celery_app.task(bind=True)
def run_ai_summary(self, report_dir: str, api_key: str):
    script_path = os.path.join(ML_SCRIPTS_DIR, "ai_summary.py")

    env = os.environ.copy()
    env["MPLBACKEND"] = "Agg"
    env["PYTHONUNBUFFERED"] = "1"

    proc = subprocess.Popen(
        [sys.executable, "-u", script_path, report_dir, api_key],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
    )

    stdout_lines = []
    for line in iter(proc.stdout.readline, b""):
        text = line.decode("utf-8", errors="replace").strip()
        if not text:
            continue
        stdout_lines.append(text)
        try:
            msg = json.loads(text)
            if "progress" in msg:
                self.update_state(state="PROGRESS", meta=msg)
        except json.JSONDecodeError:
            pass

    proc.wait()
    stderr_output = proc.stderr.read().decode("utf-8", errors="replace")

    for line in reversed(stdout_lines):
        try:
            parsed = json.loads(line)
            if parsed.get("status") == "done":
                return {"success": True, **parsed}
        except json.JSONDecodeError:
            continue

    return {"success": False, "error": stderr_output or "\n".join(stdout_lines)}
