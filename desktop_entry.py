from adaptive_ocr_lite.launch import main
import sys


if __name__ == "__main__":
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.user32.SetProcessDPIAware()
    try:
        main()
    except Exception as error:
        if sys.platform == "win32":
            ctypes.windll.user32.MessageBoxW(0, str(error), "Adaptive OCR Corrector Lite", 16)
        raise
