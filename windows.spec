# Build in a new Windows venv with the optional desktop and windows dependencies.
from pathlib import Path
import sys

base = Path(SPECPATH)
analysis = Analysis([str(base / "desktop_entry.py"), str(base / "cli_entry.py")],
    pathex=[str(base)], binaries=[], datas=[],
    hiddenimports=["adaptive_ocr_lite."+mod for mod in ("words","formats","imaging","readers","gui","gui_helpers","launch","cli")],
    hookspath=[], runtime_hooks=[], excludes=["pytest","unittest","pydoc","tkinter.test","numpy.testing"],
    noarchive=False, optimize=0)
# Windows 10+ provides the UCRT. Never collect copies supplied by other apps.
def local_runtime(item):
    filename = Path(item[0]).name.lower()
    if filename == "ucrtbase.dll" or filename.startswith("api-ms-win-"):
        return False
    if filename.endswith((".dll", ".pyd")):
        path = Path(item[1]).resolve()
        if not any(root == path or root in path.parents
                   for root in (Path(sys.prefix).resolve(), Path(sys.base_prefix).resolve())):
            raise ValueError("Unexpected build dependency: " + filename)
    return True

analysis.binaries = [entry for entry in analysis.binaries if local_runtime(entry)]
pyz = PYZ(analysis.pure)

def entry(script, name, console):
    scripts = [x for x in analysis.scripts if x[0] not in ("cli_entry","desktop_entry") or x[0] == script]
    assert sum(x[0] in ("cli_entry","desktop_entry") for x in scripts)==1, scripts
    return EXE(pyz, scripts, [], name=name, exclude_binaries=True, debug=False, strip=False,
               upx=False, console=console, disable_windowed_traceback=False)

desktop = entry("desktop_entry","Adaptive OCR Corrector Lite",False)
command = entry("cli_entry","adaptive-ocr-lite",True)
dist = COLLECT(desktop, command, analysis.binaries, analysis.datas, strip=False, upx=False,
               name="Adaptive-OCR-Corrector-Lite")
