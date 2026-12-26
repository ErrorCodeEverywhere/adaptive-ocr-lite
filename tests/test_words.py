import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from adaptive_ocr_lite.words import BUILTIN_COUNT, Suggestion, Words, _BUILTIN, apply


class SuggestionTests(unittest.TestCase):
    def test_full_lite_dictionary(self):
        # Digest of the 0.2 C# map, sorted ordinally with CRLF and no BOM.
        table = "".join(f"{k}\t{v}\r\n" for k, v in sorted(_BUILTIN.items()))
        self.assertEqual(BUILTIN_COUNT, 2441)
        self.assertEqual(
            hashlib.sha256(table.encode()).hexdigest(),
            "47983d8f06587466c284b6af413c86c81f0bcf6b6ea293c7952591f14b6a90ca",
        )
        words = Words()
        for key, target in _BUILTIN.items():
            hits = words.find(key)
            self.assertEqual(hits, [Suggestion(0, key, target, key, False)])

    def test_review_only_selected_spans_in_original_coordinates(self):
        words = Words()
        source = "🙂 teh docurnent teh"
        first, second, last = words.find(source)
        self.assertEqual(first.start, 2)
        self.assertEqual(first.context, source)
        self.assertEqual(apply(source, []), source)
        self.assertEqual(apply(source, [last, second]), "🙂 teh document the")
        self.assertEqual(Words.apply(source, [first]), "🙂 the docurnent teh")
        self.assertEqual(words.pairs, {})
        for stale in ([first, first], [Suggestion(-1, "h", "a", "", False)], [second]):
            with self.assertRaises(ValueError):
                apply(source.replace("docurnent", "document"), stale)

    def test_chinese_spacing_longest_match_and_line_boundaries(self):
        words = Words()
        source = "设 备 检 査 记 录\r\n文件夹名　祢\n检\n査"
        first, second = words.find(source)
        self.assertEqual(first.source, "检 査")
        self.assertEqual(first.context, "设 备 检 査 记 录")
        self.assertEqual(second.source, "文件夹名　祢")
        self.assertEqual(apply(source, [first]), "设 备 检查 记 录\r\n文件夹名　祢\n检\n査")
        words.add("检杳", "检查")
        self.assertEqual(words.find("先检　 杳一下", basic=False)[0].source, "检　 杳")
        self.assertEqual(words.find("检\t杳\n检\r\n杳", basic=False), [])

    def test_protected_lines_and_word_boundaries(self):
        words = Words()
        protected = [
            "teh_123 AX-123 -12.38 mV 10.4 °C", "x-teh teh-c teh_ id_teh teh/abc /teh",
            "teh3 8teh identifiers.teh teh.log Teh TEH", "alpha/teh", "teh@x.com",
            "   ```python\nteh\n  ```", "int teh = 1;", "  # teh", "teh `x`",
            "https://example.org teh", "teh {}", "teh (ok)", "teh <x>", r"C:\dir teh",
        ]
        self.assertEqual(words.find("\r\n".join(protected)), [])
        self.assertEqual(words.find("teh.", basic=False), [])
        self.assertEqual(words.find("teh.")[0].target, "the")
        self.assertFalse(words.find("Equipment document system 名称 管理"))
        original = "Equiprnent docurnent systern 名祢 管埋"
        self.assertEqual(apply(original, words.find(original)), "Equipment document system 名称 管理")

    def test_personal_overrides_and_case(self):
        words = Words()
        words.add("teh", "tea")
        words.add("teh cup", "the cup")
        words.add("I", "eye")
        words.add("a名祢", "a名称")
        source = "teh cup, teh! Teh I a名　祢"
        hits = words.find(source)
        self.assertTrue(all(h.personal for h in hits))
        self.assertEqual(hits, words.find(source, False))
        self.assertEqual(apply(source, hits), "the cup, tea! Teh eye a名称")
        self.assertTrue(words.forget("teh"))
        self.assertFalse(words.forget("teh"))
        self.assertEqual(words.find("teh")[0].target, "the")
        self.assertEqual(words.find("teh", False), [])

    def test_suggestions_are_capped(self):
        hits = Words().find("teh " * 205)
        self.assertEqual(len(hits), 200)
        self.assertEqual(hits[-1].start, 199 * 4)


class DictionaryTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / "user" / "terms.tsv"

    def test_roundtrip_clone_forget_and_export(self):
        words = Words(self.path)
        words.add("检杳", "检查")
        words.add("Onty", "Only")
        self.assertFalse(self.path.exists())
        words.save()
        self.assertEqual(self.path.read_bytes(), "Onty\tOnly\r\n检杳\t检查\r\n".encode("utf-8-sig"))
        copy = words.clone()
        copy.forget("Onty")
        self.assertEqual(words.pairs, Words(self.path).pairs)
        copy.save(self.root / "backup.tsv")
        self.assertEqual(copy.path, self.path)
        source = "Onty In Permission Set"
        self.assertFalse(Words().find(source))
        hits = Words(self.path).find(source)
        self.assertEqual(apply(source, []), source)
        self.assertEqual(apply(source, hits), "Only In Permission Set")
        copy.save()
        self.assertEqual(Words(self.path).pairs, {"检杳": "检查"})
        with self.assertRaises(ValueError):
            Words().save()

    def test_invalid_terms_and_utf16_limit(self):
        words = Words()
        words.add("e\u0301", "é")
        words.add("a" * 48, "b")
        words.add("𠀀" * 24, "c")
        words.add("two words", "a phrase")
        for key in ("", "x", " x", "a ", "teh\n", "1.21", "tab\tx", "bad-key",
                    "a　b", "𠀀" * 25, "a" * 49, "\u0301x", "A0", "e\0e"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                words.add(key, "x")
        with self.assertRaises(ValueError):
            words.add("word", "1.23")

    def test_atomic_strict_import(self):
        words = Words()
        words.add("teh", "the")
        file = self.root / "input.tsv"
        for payload in (b"broken", b"a\tb\tc", b"teh\ttea", b"frst\tfirst", b"\xff",
                        b"0\tO", b"a\ta", b" " * 524289):
            file.write_bytes(b"frst\tfirst\n" + payload)
            with self.assertRaises(ValueError):
                words.import_tsv(file)
            self.assertEqual(words.pairs, {"teh": "the"})
        file.write_bytes("\n\tteh\tthe\n".encode())
        with self.assertRaises(ValueError):
            words.import_tsv(file)
        file.write_bytes("\r\nteh\tthe\rfrst\tfirst\n".encode("utf-8-sig"))
        words.import_tsv(file)
        self.assertEqual(words.pairs, {"teh": "the", "frst": "first"})

    def test_combined_limit_and_edit_existing(self):
        words = Words()
        for i in range(1000):
            words.add(chr(0x4E00 + i), "letter")
        words.add("一", "one")
        self.assertEqual(words.pairs["一"], "one")
        with self.assertRaises(ValueError):
            words.add("new", "entry")
        extra = self.root / "more.tsv"
        extra.write_bytes(b"new\tentry\n")
        with self.assertRaises(ValueError):
            words.import_tsv(extra)
        self.assertEqual(len(words.pairs), 1000)

    def test_failed_replace_keeps_original_and_cleans_temp(self):
        words = Words(self.path)
        words.add("one", "two")
        words.save()
        words.add("one", "three")
        with patch("adaptive_ocr_lite.words.os.replace", side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                words.save()
        self.assertEqual(Words(self.path).pairs, {"one": "two"})
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])
