"""Regression tests for Lite's optional image preparation API."""

import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest

from adaptive_ocr_lite.imaging import enhance, load_image, save_png


@unittest.skipUnless(
    importlib.util.find_spec("PIL") and importlib.util.find_spec("numpy"),
    "Image tests require Pillow and NumPy",
)
class ImageTests(unittest.TestCase):
    def setUp(self):
        from PIL import Image

        self.Image = Image
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.path = Path(work.name) / "sample.png"

    def test_lite_02_rgb_reference(self):
        # SHA-256 of row-major RGB bytes from the Windows x64 Picture.cs output
        # for this synthetic image. The 4x modes span multiple processing strips.
        source = self.Image.frombytes(
            "RGB", (171, 73), bytes((i * 67 + i // 23 + 5) % 256 for i in range(171 * 73 * 3))
        )
        expected = {
            "original": ((171, 73), "23e565ac3ccb3a12f89d2dc370a03e3cfd6646b2e6f6307dcecf8025eb7e3035"),
            "large": ((406, 210), "b2c21150338ecf999fdc6b30002a570f52a65d5270c2724992677a9ae964bbab"),
            "standard": ((577, 283), "7780ff0c6a1e41fd83812d6dc945506bd5f8610705648ad144c508c0fc56db42"),
            "sharp": ((748, 356), "cffe4775bd5c3e49ea0a329f8cfd32a15c6bd477f8938299c835a1dfee8ddea4"),
            "light": ((748, 356), "c7ac2584ab239c239a33765f2191d7a5cfed7b396691064cace3844b54f3251c"),
        }
        for mode, (size, digest) in expected.items():
            with self.subTest(mode=mode):
                result = enhance(source, mode)
                self.assertEqual(result.mode, "RGB")
                self.assertEqual(result.size, size)
                self.assertEqual(hashlib.sha256(result.tobytes()).hexdigest(), digest)

    def test_one_pixel_default_scale_and_white_rim(self):
        source = self.Image.new("RGB", (1, 1), (10, 20, 30))
        source.save(self.path)
        result = enhance(self.path)
        self.assertEqual(result.size, (67, 67))
        self.assertEqual(result.getpixel((31, 32)), (255, 255, 255))
        self.assertEqual(result.getpixel((32, 32)), (10, 20, 30))
        self.assertEqual(result.getpixel((34, 34)), (10, 20, 30))
        self.assertEqual(result.getpixel((35, 34)), (255, 255, 255))

    def test_transparency_and_independent_copy(self):
        source = self.Image.new("RGBA", (2, 1), (0, 0, 0, 0))
        source.putpixel((1, 0), (44, 55, 66, 128))
        result = load_image(source)
        self.assertEqual(result.getpixel((0, 0)), (255, 255, 255))
        self.assertEqual(result.getpixel((1, 0)), (149, 155, 160))
        self.assertEqual(source.getpixel((1, 0)), (44, 55, 66, 128))
        copy = enhance(result, "original")
        copy.putpixel((0, 0), (0, 0, 0))
        self.assertEqual(result.getpixel((0, 0)), (255, 255, 255))

    def test_indexed_transparency(self):
        source = self.Image.new("P", (2, 1))
        source.putpalette([11, 22, 33, 44, 55, 66])
        source.putpixel((1, 0), 1)
        source.save(self.path, transparency=bytes([0, 128]))
        self.assertEqual(load_image(self.path).tobytes(), bytes([255, 255, 255, 149, 155, 160]))

    def test_16_bit_gray_uses_full_range(self):
        source = self.Image.frombytes("I;16", (3, 1), b"\0\0\0\x80\xff\xff")
        source.save(self.path)
        expected = b"\0" * 3 + b"\x80" * 3 + b"\xff" * 3
        self.assertEqual(load_image(self.path).tobytes(), expected)

    def test_first_frame_and_exclusive_png_export(self):
        frame = self.Image.new("RGB", (2, 3), "red")
        second = self.Image.new("RGB", (2, 3), "blue")
        frame.save(self.path, format="TIFF", save_all=True, append_images=[second])
        result = load_image(self.path)
        self.assertEqual(result.tobytes(), frame.tobytes())
        self.path.unlink()
        save_png(result, self.path)
        original = self.path.read_bytes()
        self.assertTrue(original.startswith(b"\x89PNG\r\n\x1a\n"))
        with self.assertRaises(FileExistsError):
            save_png(self.Image.new("RGB", (2, 3), "black"), self.path)
        self.assertEqual(self.path.read_bytes(), original)

    def test_input_limits(self):
        with self.path.open("wb") as stream:
            stream.truncate(64_000_001)
        with self.assertRaisesRegex(ValueError, "64 MB"):
            load_image(self.path)
        for size in ((0, 3), (16_385, 1), (1, 16_385), (4001, 4000)):
            with self.subTest(size=size), self.assertRaises(ValueError):
                load_image(self.Image.new("L", size))
        self.assertEqual(enhance(self.Image.new("L", (16_384, 1)), "original").size, (16_384, 1))

    def test_output_limits_include_the_rim(self):
        self.assertEqual(enhance(self.Image.new("L", (2484, 1)), "sharp").size, (10_000, 68))
        for size, mode in (((2485, 1), "light"), ((1, 3313), "standard"), ((1969, 1969), "large")):
            with self.subTest(size=size, mode=mode), self.assertRaises(ValueError):
                enhance(self.Image.new("L", size), mode)
        with self.assertRaises(ValueError):
            enhance(self.Image.new("RGB", (1, 1)), "unrecognized")


if __name__ == "__main__":
    unittest.main()
