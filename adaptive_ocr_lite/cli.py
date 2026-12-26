"""Small UTF-8 command line frontend. No implicit writes or downloads."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys

from . import __version__


def parser():
    from .imaging import TARGETS
    root = argparse.ArgumentParser(prog="adaptive-ocr-lite", description="Local OCR enhancement and text review")
    root.add_argument("--version", action="version", version=__version__)
    commands = root.add_subparsers(dest="action", required=True)
    commands.add_parser("gui", help="open the desktop app")
    commands.add_parser("languages", help="list installed Windows OCR language tags")
    prepare = commands.add_parser("prepare", help="enhance an image, without OCR")
    prepare.add_argument("image")
    prepare.add_argument("output", help="new PNG file")
    prepare.add_argument("--engine", choices=TARGETS, default="other",
                         help="target for the PNG preset only; no OCR runs")
    read = commands.add_parser("read", help="read with an installed OCR engine")
    read.add_argument("image")
    for command in (prepare, read):
        command.add_argument("--mode", choices=("auto", "standard", "original", "sharp", "large", "light"),
                             default="auto", help="auto fits the preset to the image (default), or choose a fixed mode")
    read.add_argument("--engine", choices=("windows", "rapidocr"), default="windows")
    read.add_argument("--language", default="en-US", help="installed Windows language tag")
    read.add_argument("--python", help="absolute path to a trusted RapidOCR Python executable")
    read.add_argument("--module", help="optional trusted rapidocr/__init__.py path")
    read.add_argument("--compare", action="store_true", help="emit both readings as JSON")
    read.add_argument("-o", "--output", help="new UTF-8 output file")
    review = commands.add_parser("review", help="suggest corrections to TXT or exported OCR text")
    review.add_argument("input", nargs="?", default="-", help="TXT, TSV, JSON or - for stdin")
    review.add_argument("--format", choices=("txt","tsv","json"), default="txt", help="format for stdin")
    review.add_argument("--dictionary", type=Path, help="existing user TSV")
    review.add_argument("--no-basic", action="store_true", help="disable built-in suggestions")
    review.add_argument("--apply", action="store_true", help="explicitly accept all returned suggestions and output text")
    review.add_argument("-o", "--output", help="new UTF-8 output file")
    for verb in ("remember", "forget"):
        cmd = commands.add_parser(verb, help=verb+" a local dictionary entry")
        cmd.add_argument("--dictionary", type=Path, required=True)
        cmd.add_argument("source")
        if verb == "remember":
            cmd.add_argument("target")
            cmd.add_argument("--replace", action="store_true", help="allow changing an existing entry")
    return root


def _out(value, target=None):
    if not isinstance(value, str):
        value = json.dumps(value, ensure_ascii=False)
    if target:
        with open(target, "x", encoding="utf8", newline="") as f:
            f.write(value)
    else:
        sys.stdout.write(value)
        if not value.endswith("\n"):
            sys.stdout.write("\n")


def run(opt):
    if opt.action == "gui":
        from .launch import main
        return main()
    if opt.action == "languages":
        from . import windows_languages
        _out(windows_languages())
        return
    if opt.action in ("read","prepare"):
        from . import load_image, enhance, save_png, read_images, resolve_mode, windows_max_dimension
        source = load_image(opt.image)
        limit = windows_max_dimension() if opt.action == "read" and opt.engine == "windows" else None
        mode = resolve_mode(source.size, opt.engine, opt.mode, max_side=limit)
        view = source if mode == "original" else enhance(source, mode)
        if opt.action == "prepare":
            save_png(view,opt.output)
            return
        if opt.engine != "rapidocr" and (opt.python or opt.module):
            raise ValueError("--python and --module apply only to RapidOCR")
        pair = [source,view] if opt.compare and view is not source else [view]
        result = read_images(pair, opt.engine, opt.language, opt.python, opt.module)
        _out({"engine":opt.engine, "mode":mode, "original":result[0], "result":result[-1]}
             if opt.compare else result[0], opt.output)
        return
    from . import Words, apply, extract_text, read_text
    if opt.action != "remember" and opt.dictionary is not None and not opt.dictionary.is_file():
        raise FileNotFoundError(str(opt.dictionary))
    words = Words(opt.dictionary)
    if opt.action == "review":
        if opt.input == "-":
            raw = sys.stdin.buffer.read(4_000_001)
            if len(raw) > 4_000_000:
                raise ValueError("Input exceeds 4 MB")
            text = extract_text(raw.decode("utf-8-sig"),opt.format)
        else:
            text = read_text(opt.input)
        changes = words.find(text, basic=not opt.no_basic)
        _out(apply(text,changes) if opt.apply else
             {"text":text,"suggestions":[asdict(row) for row in changes]}, opt.output)
        return
    if opt.action == "forget":
        if not words.forget(opt.source):
            raise ValueError("No such entry")
    else:
        if not opt.replace and opt.source in words.pairs and words.pairs[opt.source] != opt.target:
            raise ValueError("Entry exists. Use --replace to change it.")
        words.add(opt.source, opt.target)
    words.save()
    _out({"entries": len(words.pairs)})


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream,"reconfigure"):
            stream.reconfigure(encoding="utf-8",errors="replace",newline="")
    args = parser().parse_args(argv)
    try:
        return run(args) or 0
    except (OSError,ValueError,RuntimeError,ImportError) as exc:
        print("adaptive-ocr-lite: " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
