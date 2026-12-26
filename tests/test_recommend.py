"""Public preset selection uses dimensions only. No OCR engine is needed."""
import unittest
import importlib.util
import io
import json
from contextlib import redirect_stdout
from unittest.mock import patch
from adaptive_ocr_lite import preferred_mode, resolve_mode
from adaptive_ocr_lite.cli import parser, run


class Recommendations(unittest.TestCase):
    def test_targets(self):
        for engine in ("windows", "rapidocr", "paddleocr", "other"):
            self.assertEqual(preferred_mode(engine), "standard")
            self.assertEqual(resolve_mode((816, 484), engine), "standard")
        self.assertEqual(resolve_mode((816, 484), "tesseract"), "light")

    def test_limits_include_padding_and_restore(self):
        self.assertEqual(resolve_mode((984, 984), "tesseract"), "light")
        self.assertEqual(resolve_mode((985, 985), "tesseract"), "standard")
        self.assertEqual(resolve_mode((1920, 1080), "windows"), "large")
        self.assertEqual(resolve_mode((3840, 2160), "tesseract"), "original")
        self.assertEqual(resolve_mode((984, 984), "tesseract"), "light")
        self.assertEqual(resolve_mode((3312, 1)), "standard")
        self.assertEqual(resolve_mode((1, 3313)), "large")

    def test_reader_budget(self):
        self.assertEqual(resolve_mode((1312, 100), "paddleocr"), "standard")
        self.assertEqual(resolve_mode((1313, 100), "paddleocr"), "large")
        self.assertEqual(resolve_mode((1313, 100), "rapidocr"), "standard")
        self.assertEqual(resolve_mode((1313, 100), "windows", max_side=4000), "large")
        self.assertEqual(resolve_mode((1313, 100), "windows", max_side=1300), "original")
        self.assertEqual(resolve_mode((1313, 100), "paddleocr", "sharp"), "sharp")

    def test_explicit_choice(self):
        for mode in ("original", "standard", "sharp", "light", "large"):
            self.assertEqual(resolve_mode((500, 300), "tesseract", mode), mode)
        with self.assertRaises(ValueError):
            resolve_mode((1920, 1080), "other", "sharp")
        self.assertEqual(resolve_mode((1920, 1080), "other", "sharp", fallback=True), "large")
        self.assertEqual(resolve_mode((1920, 1080), "other", "original", fallback=True), "original")

    def test_invalid(self):
        for bad in [(0, 1), (-1, 1), (16385, 3), (4001, 4000), (12.0, 30), (True, 7)]:
            with self.assertRaises(ValueError):
                resolve_mode(bad)
        with self.assertRaises(ValueError):
            resolve_mode((100, 100), "unknown")
        with self.assertRaises(ValueError):
            resolve_mode((100, 100), "windows", "invalid")
        with self.assertRaises(ValueError):
            resolve_mode((100, 100), "windows", max_side=0)

    def test_cli_default_and_manual(self):
        for verb in (["read", "sample.png"], ["prepare", "sample.png", "out.png"]):
            self.assertEqual(parser().parse_args(verb).mode, "auto")
            self.assertEqual(parser().parse_args(verb + ["--mode", "original"]).mode, "original")

    @unittest.skipUnless(importlib.util.find_spec("PIL") and importlib.util.find_spec("numpy"),
                         "Image extras required")
    def test_auto_matches_selected_public_pixels(self):
        from PIL import Image
        from adaptive_ocr_lite import enhance
        pic = Image.new("RGB", (73, 49), "white")
        pic.putpixel((35, 40), (0, 0, 0))
        for target, preset in (("windows", "standard"), ("rapidocr", "standard"),
                               ("tesseract", "light"), ("paddleocr", "standard")):
            expected = enhance(pic, preset)
            result = enhance(pic, engine=target)
            self.assertEqual(result.size, expected.size)
            self.assertEqual(result.tobytes(), expected.tobytes())

    @unittest.skipUnless(importlib.util.find_spec("PIL") and importlib.util.find_spec("numpy"),
                         "Image extras required")
    def test_compare_reports_actual_mode_and_never_reads_an_original_twice(self):
        from PIL import Image
        pic = Image.new("RGB", (100, 70), "white")
        for limit, actual, count in ((10000, "standard", 2), (265, "large", 2), (200, "original", 1)):
            buf = io.StringIO()
            with patch("adaptive_ocr_lite.load_image", return_value=pic), \
                    patch("adaptive_ocr_lite.windows_max_dimension", return_value=limit), \
                    patch("adaptive_ocr_lite.read_images", return_value=["text"] * count) as read, \
                    redirect_stdout(buf):
                run(parser().parse_args(["read", "pic.png", "--compare"]))
            read.assert_called_once()
            self.assertEqual(len(read.call_args.args[0]), count)
            self.assertEqual(json.loads(buf.getvalue())["mode"], actual)
