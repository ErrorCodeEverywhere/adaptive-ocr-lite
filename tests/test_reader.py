import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from adaptive_ocr_lite import read_images, windows_languages
from adaptive_ocr_lite.readers import _trusted_file


class Readers(unittest.TestCase):
    def test_explicit_local_file(self):
        for path in ("python.exe", "file:///a", "https://example.invalid"):
            with self.assertRaises(ValueError):
                _trusted_file(path, {"python.exe"})

    def test_wrong_engine(self):
        with self.assertRaises(ValueError):
            read_images([], "invalid")

    def test_no_windows_available(self):
        with patch.object(sys,"platform","linux"):
            self.assertEqual(windows_languages(),[])
            with self.assertRaises(RuntimeError):
                read_images(["not-read.png"])

    @unittest.skipUnless(sys.platform=="win32","Windows only")
    def test_windows(self):
        if "en-US" not in windows_languages():
            self.skipTest("en-US unavailable")
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("No image support")
        blank=Image.new("RGB",(190,90),"white")
        self.assertEqual(read_images([blank,blank]),["",""])
        with self.assertRaises(ValueError):
            read_images([blank],language="zz")

    def test_no_implicit_engine(self):
        with patch.object(sys,"frozen",True,create=True):
            from adaptive_ocr_lite.readers import _rapid
            with self.assertRaises(ValueError):
                _rapid([],None,None)
