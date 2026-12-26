"""Exercise the README command in a fresh directory outside the checkout."""
from pathlib import Path
import importlib.metadata
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile

repo = Path(__file__).resolve().parents[2]
wheel = "https://github.com/ErrorCodeEverywhere/adaptive-ocr-lite/releases/download/v0.3.0/adaptive_ocr_lite-0.3.0-py3-none-any.whl"
digest = "40339dbb81a266c05d58fe175d7e3bfebdef6afbd1af989e62730335f4e3bc0b"
dist = importlib.metadata.distribution("adaptive-ocr-lite")
direct = json.loads(dist.read_text("direct_url.json"))
assert dist.version == "0.3.0" and direct["url"] == wheel, direct
assert direct["archive_info"]["hash"] == "sha256=" + digest
windows = os.name == "nt"
system = {"win32":"Windows", "darwin":"macOS", "linux":"Linux"}[sys.platform]
target = Path(sys.prefix)
assert target.name == "ocr-lite-env"
assert Path(dist.locate_file("")).is_relative_to(target)
wf = (repo/".github/workflows/readme-check.yml").read_text("utf8")
for path in ("README.md", "README.zh-CN.md"):
    doc = (repo/path).read_text("utf8")
    section = doc.split("### " + system + "\n", 1)[1].split("\n#", 1)[0]
    commands = re.findall(r"^```(?:powershell|sh)\n(.+)\n```", section, re.M)
    assert len(commands) == 3 and all(line in wf for line in commands[:2]), commands
    start = (r'& "$HOME\ocr-lite-env\Scripts\python.exe"' if windows else '"$HOME/ocr-lite-env/bin/python"')
    assert commands[-1] == start + " -m adaptive_ocr_lite gui"
    again = r'"%USERPROFILE%\ocr-lite-env\Scripts\adaptive-ocr-lite-gui.exe"' if windows else commands[-1]
    assert again in doc.split("\n## Open it again" if path == "README.md" else "\n## 以后怎么打开",1)[1]
print("README installation verified", system, platform.machine(), sys.version.split()[0], digest, flush=True)
with tempfile.TemporaryDirectory() as work:
    temp = Path(work)
    # A test-only observer in this temporary directory schedules checks after
    # Desktop is constructed. The installed files and the main loop are untouched.
    shutil.copyfile(Path(__file__).with_name("observe.py"), temp/"sitecustomize.py")
    for attempt in (1, 2):
        command = [sys.executable,"-m","adaptive_ocr_lite","gui"]
        if windows and attempt == 2:
            command = [str(target/"Scripts"/"adaptive-ocr-lite-gui.exe")]
        marker = temp/f"{attempt}.json"
        env = dict(os.environ, PYTHONPATH=work, LITE_RESULT=str(marker), LITE_PASS=str(attempt))
        proc = subprocess.run(command, cwd=work, env=env, timeout=60)
        report = json.loads(marker.read_text("utf8")) if marker.exists() else {}
        print("Desktop launch",attempt,report,flush=True)
        if proc.returncode or not report.get("success"):
            raise RuntimeError(f"Desktop failed with exit code {proc.returncode}")
        with open(os.environ["GITHUB_STEP_SUMMARY"],"a",encoding="utf8") as stream:
            print(f"- {system} {platform.machine()} / Python {platform.python_version()} / Tk {report['tk']} ({report['backend']}): launch {attempt} visible {report['size']}, {report['check']}",file=stream)
