"""Read local OCR output. Coordinates and confidence values are ignored."""

from __future__ import annotations

import io
import json
import os
from pathlib import Path
from typing import Iterator, Union


MAX_INPUT = 4_000_000
MAX_JSON_DEPTH = 24
_COLUMNS = ("level", "page_num", "block_num", "par_num", "line_num", "text")
_INVALID = "输入含无效字符或过长。 / Invalid or oversized input."
_JSON_ERROR = "不支持此 OCR JSON 结构。 / Unsupported OCR JSON structure."


def read_text(path: Union[str, os.PathLike]) -> str:
    """Read up to 4 MB of UTF-8 by extension. A leading UTF-8 BOM is optional."""
    path = Path(path)
    with path.open("rb") as stream:
        raw = stream.read(MAX_INPUT + 1)
    if len(raw) > MAX_INPUT:
        raise ValueError("文件超过 4 MB。 / File exceeds 4 MB.")
    return extract_text(raw.decode("utf-8-sig"), path.suffix)


def extract_text(text: str, format: str) -> str:
    """Return TXT unchanged or join OCR lines with LF. Raise ValueError on invalid input."""
    if len(text) > MAX_INPUT or "\0" in text or len(text.encode("utf-16-le")) > 2 * MAX_INPUT:
        raise ValueError(_INVALID)
    kind = format.lower().removeprefix(".")
    if kind == "txt":
        return text
    if kind == "json":
        try:
            data = json.loads(text, parse_constant=_reject_constant)
        except RecursionError as exc:
            raise ValueError("JSON 嵌套过深。 / JSON nesting is too deep.") from exc
        _check_depth(data)
        rows = list(_json_lines(data))
    elif kind == "tsv":
        rows = list(_tsv_lines(text))
    else:
        raise ValueError("仅支持 TXT、JSON 和 TSV。 / Expected TXT, JSON or TSV.")
    if not rows:
        raise ValueError("没有读数。 / No text found.")
    result = "\n".join(rows)
    # JSON escape sequences can introduce NULs or unpaired UTF-16 surrogates.
    if "\0" in result:
        raise ValueError(_INVALID)
    result.encode("utf-8")
    return result


def _reject_constant(value: str) -> None:
    raise ValueError("无效的 JSON 数值。 / Invalid JSON number.")


def _check_depth(data, depth: int = 0) -> None:
    if not isinstance(data, (list, dict)):
        return
    if depth >= MAX_JSON_DEPTH:
        raise ValueError("JSON 嵌套过深。 / JSON nesting is too deep.")
    for child in data.values() if isinstance(data, dict) else data:
        _check_depth(child, depth + 1)


def _strings(values) -> bool:
    return isinstance(values, list) and all(isinstance(s, str) for s in values)


def _json_lines(item) -> Iterator[str]:
    if isinstance(item, dict):
        for name in ("rec_texts", "txts"):
            if _strings(item.get(name)):
                yield from item[name]
                return
        if isinstance(item.get("text"), str):
            yield item["text"]
            return
        for name in ("res", "data", "result", "lines"):
            if name in item:
                yield from _json_lines(item[name])
                return
    elif isinstance(item, list):
        if len(item) >= 2 and isinstance(item[0], list):
            # Legacy RapidOCR [box, text, score] or PaddleOCR [box, [text, score]].
            pair = item[1]
            if isinstance(pair, str):
                yield pair
                return
            if (isinstance(pair, list) and len(pair) == 2
                    and isinstance(pair[0], str) and not isinstance(pair[1], str)):
                yield pair[0]
                return
        if _strings(item):
            yield from item
        else:
            for child in item:
                yield from _json_lines(child)
        return
    raise ValueError(_JSON_ERROR)


def _tsv_lines(text: str) -> Iterator[str]:
    stream = io.StringIO(text, newline=None)
    header = stream.readline().rstrip("\n").split("\t")
    if any(header.count(name) != 1 for name in _COLUMNS):
        raise ValueError("请检查 Tesseract TSV 表头。 / Missing or duplicate Tesseract TSV headings.")
    columns = [header.index(name) for name in _COLUMNS]
    last_column = max(columns)
    previous = None
    words = []
    for number, line in enumerate(stream, 2):
        if not line.strip():
            continue
        values = line.rstrip("\n").split("\t")
        if len(values) <= last_column:
            raise ValueError(f"TSV 第 {number} 行缺少列。 / Missing column at TSV line {number}.")
        if values[columns[0]] != "5" or not values[columns[-1]]:
            continue
        group = tuple(values[i] for i in columns[1:-1])
        if words and group != previous:
            yield " ".join(words)
            words = []
        words.append(values[columns[-1]])
        previous = group
    if words:
        yield " ".join(words)
