import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class Commands(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.path = Path(home.name)

    def call(self, *args, data="", success=True, pure=True):
        source = Path(__file__).resolve().parents[1]
        prog = [sys.executable,"-B"] + (["-S"] if pure else []) + ["-m","adaptive_ocr_lite"]
        result = subprocess.run(prog+list(map(str,args)), input=data.encode(), cwd=self.path,
                                env=dict(os.environ, PYTHONPATH=str(source)),capture_output=True)
        self.assertEqual(success,result.returncode==0, result.stderr.decode(errors="replace"))
        return result.stdout.decode() if success else result.stderr.decode()

    def test_no_third_party(self):
        info = json.loads(self.call("review",data="docurnent 检 査 -21.13 cm"))
        self.assertEqual([s["target"] for s in info["suggestions"]],["document","检查"])
        self.assertEqual(self.call("review","--apply",data="teh\r\n检查"),"the\r\n检查\n")
        self.assertEqual(list(self.path.iterdir()), [])

    def test_personal(self):
        file=self.path/"中文词库.tsv"
        self.call("remember","ABCo","ABC","--dictionary",file)
        self.call("remember","ABCo","ZZZ","--dictionary",file,success=False)
        self.assertEqual(self.call("review","--no-basic","--apply","--dictionary",file,data="ABCo"),"ABC\n")
        self.call("forget","ABCo","--dictionary",file)
        self.call("forget","ABCo","--dictionary",file,success=False)

    def test_export(self):
        dest=self.path/"out.txt"
        self.call("review","--apply","--format","json","-o",dest,data='{"txts":["文仵"]}')
        self.assertEqual(dest.read_text(encoding="utf8"),"文件")
        self.call("review","-o",dest,success=False)
        self.call("review","--format","json",data="{",success=False)

    def test_image_cli(self):
        try:
            from PIL import Image
            import numpy
        except ImportError:
            self.skipTest("image extra required")
        f=self.path/"a b.png"
        Image.new("RGB",(15,17),"white").save(f)
        self.call("prepare",f,f,success=False,pure=False)
        output=self.path/"result.png"
        self.call("prepare",f,output,pure=False)
        with Image.open(output) as view:
            self.assertEqual(view.size,(109,115))
        for engine, mode, dims in (("tesseract","auto",(124,132)), ("tesseract","standard",(109,115)),
                                   ("paddleocr","auto",(109,115)), ("other","original",(15,17))):
            dest = self.path/(engine + mode + ".png")
            self.call("prepare", f, dest, "--mode", mode, "--engine", engine, pure=False)
            with Image.open(dest) as view:
                self.assertEqual(view.size, dims)
        self.call("read", f, "--engine", "tesseract", success=False, pure=False)
        self.call("read",f,"--module","x",success=False,pure=False)
