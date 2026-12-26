"""Check the wheel outside the checkout, including the CLI's Python -S tests."""
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import adaptive_ocr_lite as lite

HERE = Path(__file__).resolve().parent
PACKAGE = Path(lite.__file__).resolve().parent
assert lite.__version__ == "1.0.0" and PACKAGE.is_relative_to(Path(sys.prefix).resolve())


def identifiers(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from identifiers(item)
        else:
            yield item.id()


def run(folder):
    for attempt in ("first", "reopen"):
        subprocess.run([sys.executable, "-I", str(HERE / "window.py"), attempt],
                       cwd=folder, check=True, timeout=60)
    # test_cli puts the tests' parent on PYTHONPATH for its -S subprocesses.
    tests = folder / "tests"
    shutil.copytree(HERE.parents[1] / "tests", tests)
    shutil.copytree(PACKAGE, folder / PACKAGE.name)
    cases = list(identifiers(unittest.defaultTestLoader.discover(str(tests))))
    assert len(cases) == len(set(cases)) >= 56, cases
    groups = [cases]
    if sys.platform == "darwin":
        # Each Aqua process gets a single Tk interpreter.
        groups = [[c for c in cases if not c.startswith("test_gui.")]]
        groups.extend([c] for c in cases if c.startswith("test_gui."))
    for group in groups:
        subprocess.run([sys.executable, "-I", str(HERE / "check.py"), *group],
                       cwd=folder, check=True, timeout=180)
    print("All cases accounted for:", len(cases))


if len(sys.argv) == 1:
    with TemporaryDirectory() as temp:
        run(Path(temp))
else:
    sys.path.insert(0, str(Path.cwd() / "tests"))
    suite = unittest.defaultTestLoader.loadTestsFromNames(sys.argv[1:])
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    assert result.wasSuccessful() and result.testsRun == len(sys.argv) - 1
    assert all(case.id() == "test_reader.Readers.test_windows" for case, _ in result.skipped)
