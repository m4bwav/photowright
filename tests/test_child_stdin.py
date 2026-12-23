"""Every program that the scripts start gets its own standard input.

ffmpeg reads key presses from an inherited one: in `while read f; do python tool.py "$f"; done` it eats file names, and a `q`
in there ends a file early with exit code 0.
"""
import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STARTERS = {"run", "Popen", "call", "check_call", "check_output"}


def loose_calls(source):
    for node in ast.walk(ast.parse(source)):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in STARTERS
                and getattr(node.func.value, "id", "") == "subprocess"
                and not {k.arg for k in node.keywords} & {"stdin", "input"}):
            yield node.lineno


class ChildStdin(unittest.TestCase):
    def test_no_program_shares_the_callers_input(self):
        loose = []
        for top in ("scripts",):
            for path in sorted((ROOT / top).rglob("*.py")):
                source = path.read_text(encoding="utf-8")
                if "ffmpeg" in source:
                    loose += ["%s:%d" % (path.relative_to(ROOT).as_posix(), line) for line in loose_calls(source)]
        self.assertEqual(loose, [], "add stdin=subprocess.DEVNULL")


if __name__ == "__main__":
    unittest.main()
