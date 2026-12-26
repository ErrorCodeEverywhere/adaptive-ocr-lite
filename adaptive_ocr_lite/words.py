"""Case-sensitive OCR suggestions and an explicitly saved personal dictionary."""

from __future__ import annotations

import os
import tempfile
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional, Union


PathLike = Union[str, os.PathLike]
MAX_SUGGESTIONS = 200
MAX_PAIRS = 1000
MAX_DICTIONARY_BYTES = 524288

# Keep the Lite 0.2 vocabulary and exclusions together. Only generate a single
# letter-shape substitution, and discard ambiguous or known real words.
_TERMS = """
document documents equipment instrument measurement information
computer computers communication component components account connected connection
disconnected disconnect selection selected select access success successful
file files folder folders filter filters field fields directory database server service
settings preferences options advanced security privacy password profile display device
configuration configure completion complete cancelled default location language
application applications package packages permission permissions installation install
details properties download downloads update updates upload operation operations
customer customers product products inventory payment invoice address contact contacts
company report reports recording recorder current status amount account balance summary
email message messages command commands common comments calendar comment name
number numbers reference temperature description parameter parameters dimensions
model models manual manufacturer management manager system systems sample samples
example examples image images format formats column columns minimum maximum
memory material materials method methods module modules remote remove rename
environment network windows window working welcome cancel history
version revision review open close clear click check double available table tables
problem problems error errors warning process processing time minutes
remaining request requests import export automatic automatically control controls
"""
_SWAPS = "m:rn d:cl w:vv h:b l:I i:l n:u u:n r:t t:r c:e e:c o:c a:o b:h s:a"
_EXCEPTIONS = """
lame came same game some summer tile tiles fold older hold field cost fact mount care
bare card car hole class glass mode name names more mute code scan select note device
home need first fine wind link like form site line time save move data item user label
read state place terms spare lens seal sale sold lock test cases step clean clock
chick order book type cents done make team case close model timer times meal dial
fare join pass cold cash click base maker event point fail rate week sort work size
sheet storage door main tool view mode store serve list desk dock date lack disk past
path sender quiet memory
"""
_EXPLICIT = """
rnachine:machine docurnent:document inforrnation:information cornputer:computer
equiprnent:equipment numher:number systern:system rnodel:model rneasurement:measurement
cornplete:complete ernail:email recieve:receive seperate:separate teh:the
temperatnre:temperature 设各:设备 检査:检查 操怍:操作 日朞:日期 数椐:数据 信怠:信息
文档管埋:文档管理 文件夹名祢:文件夹名称 设备编昊:设备编号
设罝:设置 软件版木:软件版本 预览囹:预览图 存储空问:存储空间
系統设罝:系统设置 登录时问:登录时间 注册时问:注册时间 检测结杲:检测结果
曰期:日期 时问:时间 测量佰:测量值 温庋:温度 测试报吿:测试报告 文仵:文件
列表项日:列表项目 保存成攻:保存成功 处理成攻:处理成功 处理失畋:处理失败
客戸:客户 订単:订单 名祢:名称 地扯:地址 报吿:报告 确仞:确认 取淌:取消
系統状杰:系统状态 产晶:产品 选頂:选项 统汁:统计 设定佰:设定值
当前状杰:当前状态 密砢:密码 默仞:默认 显示器设罝:显示器设置 管埋:管理
部冂:部门 用戸:用户 详惰:详情 打卬:打印 下载完戍:下载完成
"""


def _builtins() -> dict[str, str]:
    pairs = dict(pair.split(":") for pair in _EXPLICIT.split())
    terms = dict.fromkeys(_TERMS.split())
    swaps = dict(pair.split(":") for pair in _SWAPS.split())
    excluded = set(_EXCEPTIONS.split())
    candidates = {}
    for word in terms:
        for i, char in enumerate(word):
            if char not in swaps:
                continue
            miss = word[:i] + swaps[char] + word[i + 1:]
            if len(miss) >= 5 and miss.lower() not in terms and miss.lower() not in excluded:
                candidates.setdefault(miss, set()).add(word)
    for miss, alternatives in candidates.items():
        if len(alternatives) == 1:
            word, = alternatives
            pairs.setdefault(miss, word)
            # Preserve any capital I generated inside a word by the l -> I rule.
            title = miss[0].upper() + miss[1:]
            if title != word.capitalize():
                pairs.setdefault(title, word.capitalize())
    return pairs


_BUILTIN = _builtins()
BUILTIN_COUNT = len(_BUILTIN)


@dataclass(frozen=True)
class Suggestion:
    """One reviewable occurrence. Offsets count Python string characters."""

    start: int
    source: str
    target: str
    context: str
    personal: bool


def apply(text: str, selected_suggestions: Iterable[Suggestion]) -> str:
    """Apply only the supplied occurrences. Reject stale or overlapping spans."""
    parts = []
    last = 0
    for item in sorted(selected_suggestions, key=lambda s: s.start):
        if item.start < last or not item.source or not text.startswith(item.source, item.start):
            raise ValueError("原文已更改或建议重叠，请重新检查。 / Text changed or suggestions overlap.")
        parts.extend((text[last:item.start], item.target))
        last = item.start + len(item.source)
    parts.append(text[last:])
    return "".join(parts)


def _valid(term: str) -> bool:
    return (
        isinstance(term, str) and 0 < len(term) <= 48
        and term[0].isalpha() and term[-1] != " "
        and all(c == " " or c.isalpha() or unicodedata.category(c).startswith("M") for c in term)
        and len(term.encode("utf-16-le")) <= 96
    )


def _validate(src: str, dst: str) -> None:
    if src == dst or not _valid(src) or not _valid(dst):
        raise ValueError(
            "请填写两个不同的词或短语，限字母、汉字、组合标记和内部空格，最长 48 个 UTF-16 单元。"
            " / Use different terms with letters, combining marks and internal spaces only "
            "(up to 48 UTF-16 units each)."
        )


def _han(c: str) -> bool:
    return "\u3400" <= c <= "\u9fff"


def _part(c: str) -> bool:
    return c in "_-/@" or ((c.isalpha() or c.isdecimal()) and not _han(c))


def _blocked(text: str, i: int, end: int) -> bool:
    return (
        (end < len(text) and _part(text[end]))
        or (i >= 2 and text[i - 1] == "." and _part(text[i - 2]))
        or (end + 1 < len(text) and text[end] == "." and _part(text[end + 1]))
    )


def _match_end(text: str, pos: int, stop: int, key: str) -> int:
    if text.startswith(key, pos, stop):
        return pos + len(key)
    if key.isascii():
        return -1
    for i, c in enumerate(key):
        if i and _han(key[i - 1]) and _han(c):
            while pos < stop and text[pos] in " \u3000":
                pos += 1
        if pos == stop or text[pos] != c:
            return -1
        pos += 1
    return pos


def _index(terms: dict[str, str]) -> dict[str, tuple[str, ...]]:
    # Most English terms share their first letter. Index three ASCII characters
    # for those terms, but keep a one-character fallback for short terms and Han
    # prefixes whose internal spacing can vary.
    index = {}
    for key in sorted(terms, key=len, reverse=True):
        prefix = key[:3] if len(key) >= 3 and key[:3].isascii() else key[0]
        index.setdefault(prefix, []).append(key)
    return {prefix: tuple(keys) for prefix, keys in index.items()}


_BUILTIN_INDEX = _index(_BUILTIN)
_CODE_CHARS = frozenset("`{}<>=\\@()")
_LIMIT_ERROR = "最多 1000 条。 / The dictionary holds up to 1,000 entries."


class Words:
    """Review built-ins and personal pairs. Edits persist only when save is called."""

    apply = staticmethod(apply)

    def __init__(self, path: Optional[PathLike] = None):
        self.path = Path(path) if path is not None else None
        self.pairs: dict[str, str] = {}
        if self.path is not None and self.path.exists():
            self.import_tsv(self.path)

    def clone(self) -> Words:
        copy = Words()
        copy.path = self.path
        copy.pairs = self.pairs.copy()
        return copy

    def add(self, src: str, dst: str) -> None:
        _validate(src, dst)
        if len(self.pairs) >= MAX_PAIRS and src not in self.pairs:
            raise ValueError(_LIMIT_ERROR)
        self.pairs[src] = dst

    def forget(self, src: str) -> bool:
        return self.pairs.pop(src, None) is not None

    def import_tsv(self, path: PathLike) -> None:
        """Merge UTF-8 pairs only after every row and the combined size pass."""
        with open(path, "rb") as stream:
            raw = stream.read(MAX_DICTIONARY_BYTES + 1)
        if len(raw) > MAX_DICTIONARY_BYTES:
            raise ValueError("词库超过 512 KiB。 / Dictionary exceeds 512 KiB.")
        text = raw.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
        pending = {}
        for number, line in enumerate(text.split("\n"), 1):
            if not line.strip():
                continue
            columns = line.split("\t")
            if len(columns) != 2:
                raise ValueError(f"第 {number} 行需要两列。 / Expected two columns at line {number}.")
            src, dst = columns
            _validate(src, dst)
            if src in pending or self.pairs.get(src, dst) != dst:
                raise ValueError(f"第 {number} 行词条重复或冲突。 / Duplicate or conflicting entry at line {number}.")
            pending[src] = dst
            if len(pending) > MAX_PAIRS:
                raise ValueError(_LIMIT_ERROR)
        if len(self.pairs.keys() | pending.keys()) > MAX_PAIRS:
            raise ValueError(_LIMIT_ERROR)
        self.pairs.update(pending)

    def save(self, path: Optional[PathLike] = None) -> None:
        """Atomically replace a TSV file. An export leaves the default path unchanged."""
        target = Path(path) if path is not None else self.path
        if target is None:
            raise ValueError("请选择词库保存位置。 / Choose a dictionary file.")
        if len(self.pairs) > MAX_PAIRS:
            raise ValueError(_LIMIT_ERROR)
        for src, dst in self.pairs.items():
            _validate(src, dst)
        keys = sorted(self.pairs, key=lambda s: s.encode("utf-16-be"))
        data = "".join(f"{src}\t{self.pairs[src]}\r\n" for src in keys).encode("utf-8-sig")
        target.parent.mkdir(parents=True, exist_ok=True)
        stream = tempfile.NamedTemporaryFile(dir=target.parent, delete=False)
        temp = Path(stream.name)
        try:
            with stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp, target)
        finally:
            temp.unlink(missing_ok=True)

    def find(self, text: str, basic: bool = True) -> list[Suggestion]:
        """Return at most 200 suggestions in reading order without changing text."""
        if not basic and not self.pairs:
            return []
        terms = _BUILTIN if basic else {}
        index = _BUILTIN_INDEX
        if self.pairs:
            terms = {**terms, **self.pairs}
            index = _index(terms)
        result = []
        fenced = False
        offset = 0
        while offset < len(text):
            start = offset
            stop = text.find("\n", start)
            if stop < 0:
                stop = len(text)
            offset = stop + 1
            line = text[start:stop]
            stripped = line.lstrip()
            if stripped.startswith("```"):
                fenced = not fenced
                continue
            if fenced or stripped.startswith("#") or "://" in line or not _CODE_CHARS.isdisjoint(line):
                continue
            i = start
            while i < stop:
                if i > start and _part(text[i - 1]):
                    i += 1
                    continue
                keys = index.get(text[i], ())
                if i + 3 <= stop:
                    keys = index.get(text[i:i + 3], ()) + keys
                for key in keys:
                    end = _match_end(text, i, stop, key)
                    if end < 0 or _blocked(text, i, end):
                        continue
                    source = text[i:end]
                    if source == terms[key]:
                        continue
                    context = text[max(start, i - 16):min(stop, end + 18)].strip()
                    result.append(Suggestion(i, source, terms[key], context, key in self.pairs))
                    if len(result) == MAX_SUGGESTIONS:
                        return result
                    i = end
                    break
                else:
                    i += 1
        return result
