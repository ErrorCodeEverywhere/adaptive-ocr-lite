"""Run every test with only one Tk interpreter in each macOS process."""
import faulthandler
from pathlib import Path
import subprocess
import sys
import unittest

tests = Path(__file__).resolve().parents[2]/"tests"
sys.path.insert(0,str(tests))


def groups():
    suite = unittest.defaultTestLoader.discover(str(tests))

    def ids(group):
        for item in group:
            if isinstance(item, unittest.TestSuite):
                yield from ids(item)
            else:
                yield item.id()

    all_tests = list(ids(suite))
    assert len(all_tests) == len(set(all_tests)) == 43, all_tests
    yield [case for case in all_tests if not case.startswith("test_gui.")]
    for case in all_tests:
        if case.startswith("test_gui."):
            yield [case]


if __name__ == "__main__":
    if len(sys.argv)>1:
        faulthandler.dump_traceback_later(30,exit=True)
        cases = unittest.defaultTestLoader.loadTestsFromNames(sys.argv[1:])
        result = unittest.TextTestRunner(verbosity=2).run(cases)
        faulthandler.cancel_dump_traceback_later()
        assert result.testsRun == len(sys.argv)-1 and result.wasSuccessful()
        assert all(t.id()=="test_reader.Readers.test_windows" for t,reason in result.skipped)
    else:
        errors = []
        for group in groups():
            print("Running",group[0],len(group),flush=True)
            try:
                p = subprocess.run([sys.executable,"-I","-u",__file__,*group],timeout=45)
                if p.returncode:
                    errors.append(group[0])
            except subprocess.TimeoutExpired:
                errors.append(group[0])
        if errors:
            raise RuntimeError(f"Failed groups: {errors}")
        print("All 43 cases accounted for. Only Windows OCR is not applicable.")
