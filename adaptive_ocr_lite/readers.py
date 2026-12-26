"""Optional local OCR integrations. No model discovery outside the chosen environment."""
import asyncio
import base64
import concurrent.futures
import io
import os
from pathlib import Path
import subprocess
import sys


def windows_max_dimension():
    """Query the installed reader's size limit without loading or starting a model."""
    if sys.platform == "win32":
        try:
            from winrt.windows.media.ocr import OcrEngine
            return OcrEngine.max_image_dimension
        except (ImportError, OSError, RuntimeError):
            pass
    return None


def windows_languages():
    """Return installed language tags, or [] when Windows OCR is unavailable."""
    if sys.platform != "win32":
        return []
    try:
        from winrt.windows.media.ocr import OcrEngine
        return [x.language_tag for x in OcrEngine.available_recognizer_languages]
    except (ImportError, OSError, RuntimeError):
        return []


async def _windows(images, tag):
    from winrt.windows.globalization import Language
    from winrt.windows.graphics.imaging import BitmapPixelFormat, BitmapAlphaMode, SoftwareBitmap
    from winrt.windows.media.ocr import OcrEngine
    from winrt.windows.storage.streams import Buffer

    if not tag or tag.lower() not in {s.lower() for s in windows_languages()}:
        raise ValueError("Missing Windows OCR language: " + str(tag))
    engine = OcrEngine.try_create_from_language(Language(tag))
    if engine is None:
        raise RuntimeError("Windows OCR is not available for " + tag)
    results = []
    for im in images:
        if max(im.size) > OcrEngine.max_image_dimension:
            raise ValueError("Image too large for Windows OCR. Crop or reduce the scale.")
        pixels = im.convert("RGBA").tobytes("raw", "BGRA")
        buffer = Buffer(len(pixels))
        buffer.length = len(pixels)
        memoryview(buffer)[:] = pixels
        bitmap = SoftwareBitmap(BitmapPixelFormat.BGRA8, im.width, im.height, BitmapAlphaMode.IGNORE)
        try:
            bitmap.copy_from_buffer(buffer)
            result = await engine.recognize_async(bitmap)
            results.append("\n".join(line.text for line in result.lines))
        finally:
            bitmap.close()
    return results


def _win_sync(images, tag, allow_worker=True):
    try:
        from winrt.runtime import ApartmentType, init_apartment, uninit_apartment
        try:
            init_apartment(ApartmentType.MULTI_THREADED)
        except OSError as exc:
            # A host GUI may already own this thread's single-threaded COM apartment.
            # Leave it alone and balance initialization only on the fresh worker.
            if not allow_worker or getattr(exc, "winerror", None) != -2147417850:
                raise
            with concurrent.futures.ThreadPoolExecutor(1) as pool:
                return pool.submit(_win_sync, images, tag, False).result()
        try:
            return asyncio.run(_windows(images, tag))
        finally:
            uninit_apartment()
    except ImportError as exc:
        raise RuntimeError("Install adaptive-ocr-lite[windows] for Windows OCR.") from exc


# A fixed, isolated Python command accepts data only through stdin. A fresh
# process is used per batch so the selected model package stays external.
_RAPID = r"""
import sys, base64, pathlib
def local(event, args):
    if event in ('socket.connect', 'socket.getaddrinfo'):
        raise RuntimeError('Network disabled for this reader')
sys.addaudithook(local)
if sys.platform=='win32':
    import ctypes
    ctypes.windll.kernel32.SetDllDirectoryW(None)
root=base64.b64decode(sys.stdin.buffer.readline()).decode('utf8')
if root:
    sys.path.insert(0,root)
import rapidocr
models=pathlib.Path(rapidocr.__file__).parent / 'models'
config={'Global.log_level':'error','EngineConfig.onnxruntime.intra_op_num_threads':2,
        'EngineConfig.onnxruntime.inter_op_num_threads':1}
for key in ['Det','Cls','Rec']:
    files=list(models.glob('*'+key.lower()+'*.onnx'))
    if len(files)!=1 or not files[0].is_file():
        raise RuntimeError('Expected one local ONNX model per det/cls/rec in rapidocr/models')
    config[key+'.model_path']=str(files[0])
ocr=rapidocr.RapidOCR(params=config)
for data in sys.stdin.buffer:
    value=ocr(base64.b64decode(data))
    words=getattr(value,'txts',None)
    text='' if words is None else '\n'.join(words)
    print('LITE='+base64.b64encode(text.encode('utf8')).decode('ascii'),flush=True)
"""


def _trusted_file(value, names):
    path = Path(value).expanduser()
    if not path.is_absolute() or path.drive.startswith("\\\\") or path.name.lower() not in names or not path.is_file():
        raise ValueError("Choose an existing local file: " + ", ".join(sorted(names)))
    # Preserve venv symlinks so Python can find its pyvenv.cfg.
    return path


def _rapid(images, python, module):
    if not python and getattr(sys, "frozen", False):
        raise ValueError("Select the Python interpreter containing RapidOCR first.")
    names = {"python.exe"} if sys.platform == "win32" else {"python", "python3"} | {
        "python3." + str(n) for n in range(9, 16)}
    interpreter = _trusted_file(python or sys.executable, names)
    root = ""
    if module:
        package = _trusted_file(module, {"__init__.py"})
        if package.parent.name != "rapidocr":
            raise ValueError("Expected rapidocr/__init__.py")
        root = str(package.parent.parent)
    data = [base64.b64encode(root.encode("utf8"))]
    for im in images:
        with io.BytesIO() as buf:
            im.save(buf, "PNG", compress_level=1)
            data.append(base64.b64encode(buf.getvalue()))
    env = {k:v for k,v in os.environ.items() if not k.startswith(("_PYI_", "PYTHON", "TCL_LIBRARY", "TK_LIBRARY"))}
    if getattr(sys, "frozen", False) and sys.platform != "win32":
        env["LD_LIBRARY_PATH"] = env.get("LD_LIBRARY_PATH_ORIG", "")
    try:
        proc = subprocess.run([str(interpreter), "-I", "-B", "-X", "utf8", "-c", _RAPID],
                              input=b"\n".join(data)+b"\n", cwd=str(interpreter.parent),
                              capture_output=True, timeout=90, env=env,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("RapidOCR exceeded 90 seconds.") from exc
    lines = [line[5:] for line in proc.stdout.splitlines() if line.startswith(b"LITE=")]
    if proc.returncode or len(lines) != len(images):
        detail = proc.stderr.decode("utf8", "replace").strip().splitlines()
        raise RuntimeError("Check local RapidOCR 3.x and models. " + (detail[-1][:250] if detail else ""))
    return [base64.b64decode(line, validate=True).decode("utf8") for line in lines]


def read_images(images, engine="windows", language="en-US", python=None, module=None):
    """Recognise one image or an original/enhanced pair. Never switch engines."""
    from .imaging import load_image
    if engine not in ("windows", "rapidocr"):
        raise ValueError("Unknown reader: " + str(engine))
    if engine == "windows" and sys.platform != "win32":
        raise RuntimeError("Windows OCR is Windows-only. Use RapidOCR or import text.")
    if not isinstance(images, (tuple, list)) or len(images) not in (1, 2):
        raise ValueError("Pass a list of one image or an original/enhanced pair.")
    frames = [load_image(im) for im in images]
    if engine == "rapidocr":
        return _rapid(frames, python, module)
    # A synchronous public API should also work from a GUI/async notebook.
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return _win_sync(frames, language)
    with concurrent.futures.ThreadPoolExecutor(1) as pool:
        return pool.submit(_win_sync, frames, language, False).result()


def copy_image(image):
    """Copy an opaque bitmap on Windows. PNG export works on all platforms."""
    if sys.platform != "win32":
        raise RuntimeError("Use Export PNG on this platform.")
    import ctypes as c
    from ctypes import wintypes as wt
    from .imaging import load_image
    with io.BytesIO() as stream:
        load_image(image).save(stream, format="BMP")
        dib = stream.getvalue()[14:]
    kernel = c.WinDLL("kernel32", use_last_error=True)
    user = c.WinDLL("user32", use_last_error=True)
    kernel.GlobalAlloc.argtypes = [wt.UINT, c.c_size_t]
    kernel.GlobalAlloc.restype = wt.HGLOBAL
    kernel.GlobalLock.argtypes = [wt.HGLOBAL]
    kernel.GlobalLock.restype = c.c_void_p
    kernel.GlobalUnlock.argtypes = [wt.HGLOBAL]
    kernel.GlobalFree.argtypes = [wt.HGLOBAL]
    user.GetActiveWindow.restype = wt.HWND
    user.OpenClipboard.argtypes = [wt.HWND]
    user.SetClipboardData.argtypes = [wt.UINT, wt.HANDLE]
    user.SetClipboardData.restype = wt.HANDLE
    handle = kernel.GlobalAlloc(2, len(dib))
    if not handle:
        raise c.WinError(c.get_last_error())
    try:
        ptr = kernel.GlobalLock(handle)
        if not ptr:
            raise c.WinError(c.get_last_error())
        c.memmove(ptr, dib, len(dib))
        kernel.GlobalUnlock(handle)
        owner = user.GetActiveWindow()
        if not owner or not user.OpenClipboard(owner):
            raise RuntimeError("Clipboard unavailable. Try again or export PNG.")
        try:
            if not user.EmptyClipboard() or not user.SetClipboardData(8, handle):
                raise c.WinError(c.get_last_error())
            handle = None
        finally:
            user.CloseClipboard()
    finally:
        if handle:
            kernel.GlobalFree(handle)
