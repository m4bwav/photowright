"""The version in the header of SKILL.md is the plugin's: raise both at a release."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Version(unittest.TestCase):
    def test_the_header_carries_the_plugins_version(self):
        plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
        header = (ROOT / "skills" / "photowright" / "SKILL.md").read_text(encoding="utf-8").split("\n---", 1)[0]
        self.assertEqual(plugin, re.search(r"(?m)^  version: \"?([0-9.]+)", header).group(1))


if __name__ == "__main__":
    unittest.main()
