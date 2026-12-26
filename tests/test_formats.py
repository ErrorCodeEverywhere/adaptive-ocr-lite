import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adaptive_ocr_lite.formats import extract_text, read_text


class TextFormatsTests(unittest.TestCase):
    def test_json_field_priority_and_ocr_wrappers(self):
        examples = [
            ({"res": {"rec_texts": ["ABC", "你好"], "rec_scores": [0.8, 1]}}, "ABC\n你好"),
            ({"txts": ["words"], "text": "ignored"}, "words"),
            ({"data": [{"text": "Unit", "score": 0.2}, {"text": "kg"}]}, "Unit\nkg"),
            ({"result": {"lines": [{"text": "one"}, {"text": "two"}]}}, "one\ntwo"),
            (["first", "second"], "first\nsecond"),
            ([["line A", "line B"], ["line C", "line D"]], "line A\nline B\nline C\nline D"),
        ]
        for payload, expected in examples:
            with self.subTest(payload=payload):
                self.assertEqual(extract_text(json.dumps(payload), ".JSON"), expected)

    def test_legacy_paddle_and_rapid_json(self):
        box = [[0, 0], [1, 1]]
        paddle = [[[box, ["一", 0.8]], [box, ["二", 0.9]]]]
        rapid = [[box, "first", 0.1], [box, "last", 0.9]]
        self.assertEqual(extract_text(json.dumps(paddle), "json"), "一\n二")
        self.assertEqual(extract_text(json.dumps(rapid), "json"), "first\nlast")

    def test_json_errors_and_depth(self):
        for payload in ('{"wrong":"bad"}', '{"text":42}', '{"data":[]}', '["one",2]',
                        'null', 'broken', '{"text":"ok","score":NaN}', r'{"text":"\u0000"}',
                        r'{"text":"\ud800"}', "[" * 25 + '"x"' + "]" * 25,
                        "[" * 2000 + '"x"' + "]" * 2000):
            with self.subTest(payload=payload[:60]), self.assertRaises(ValueError):
                extract_text(payload, "json")
        self.assertEqual(extract_text("[" * 24 + '"x"' + "]" * 24, "json"), "x")

    def test_tesseract_rows_keep_input_order_and_group_by_page_block_paragraph_line(self):
        text = (
            "level\tpage_num\tblock_num\tpar_num\tline_num\ttext\r\n"
            "4\t1\t1\t1\t1\tignored\r\n"
            "5\t1\t1\t1\t1\tHello\r\n"
            "5\t1\t1\t1\t1\t\r\n"
            "5\t1\t1\t1\t1\tworld\r\n"
            "5\t1\t1\t1\t2\tTest\r\n"
            "5\t1\t1\t2\t2\tparagraph\r\n"
            "5\t1\t2\t2\t2\tblock\r\n"
            "5\t2\t2\t2\t2\tpage\r\n"
            "5\t1\t1\t1\t1\tend"
        )
        self.assertEqual(extract_text(text, "tsv"), "Hello world\nTest\nparagraph\nblock\npage\nend")
        moved = "text\tconf\tline_num\tpar_num\tblock_num\tpage_num\tlevel\na\t90\t1\t1\t1\t1\t5"
        self.assertEqual(extract_text(moved, ".tsv"), "a")

    def test_tsv_rejects_missing_columns_and_empty_results(self):
        header = "level\tpage_num\tblock_num\tpar_num\tline_num\ttext\n"
        for payload in ("bad", "", header, header + "5\t1", header + "4\t1\t2\t3\t4\tx",
                        "text\t" + header + "a\t5\t1\t2\t3\t4\tx"):
            with self.assertRaises(ValueError):
                extract_text(payload, "tsv")

    def test_txt_preserves_line_breaks_and_rejects_invalid_content(self):
        raw = "  text\r\n🙂\n\r "
        self.assertEqual(extract_text(raw, "txt"), raw)
        self.assertEqual(extract_text("", "txt"), "")
        for text, kind in (("a\0b", "txt"), ("", "csv"), ("a" * 4_000_001, "txt"),
                           ("🙂" * 2_000_001, "txt")):
            with self.assertRaises(ValueError):
                extract_text(text, kind)

    def test_file_encoding_extension_and_byte_limit(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "ocr.TXT"
            with self.assertRaises(FileNotFoundError):
                read_text(path)
            path.write_bytes("你好\r\n".encode("utf-8-sig"))
            self.assertEqual(read_text(path), "你好\r\n")
            path.write_bytes(b"\xff")
            with self.assertRaises(UnicodeDecodeError):
                read_text(path)
            path.write_bytes("甲".encode() * 1_333_334)
            with self.assertRaises(ValueError):
                read_text(path)
            path = path.with_suffix(".JSON")
            path.write_bytes('{"txts":["hello"]}'.encode("utf-8-sig"))
            self.assertEqual(read_text(path), "hello")
