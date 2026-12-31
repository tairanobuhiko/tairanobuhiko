import json
import os
import re
import unittest

GLYPHS = os.path.join(os.path.dirname(__file__), "..", "profile", "glyphs.json")
ASCII = [chr(c) for c in range(0x20, 0x7F)]
SYMBOLS = ["·", "—", "↗", "’"]


def load():
    with open(GLYPHS, encoding="utf-8") as f:
        return json.load(f)


class GlyphsTest(unittest.TestCase):
    def test_3つの字体がある(self):
        self.assertEqual(sorted(load()), ["display", "sans500", "sans700"])

    def test_英数字と記号がそろっている(self):
        data = load()
        for name, font in data.items():
            missing = [ch for ch in ASCII if ch not in font["glyphs"]]
            self.assertEqual(missing, [], name)
        for name in ("sans500", "sans700"):
            missing = [ch for ch in SYMBOLS if ch not in data[name]["glyphs"]]
            self.assertEqual(missing, [], name)

    def test_形は数字とコマンドだけ(self):
        for name, font in load().items():
            for ch, g in font["glyphs"].items():
                self.assertRegex(g["d"], r"^[MLHVQCZ0-9 \-]*$", f"{name} {ch!r}")
                self.assertIsInstance(g["w"], int)

    def test_ファイルは300KB以下(self):
        self.assertLessEqual(os.path.getsize(GLYPHS), 300_000)


if __name__ == "__main__":
    unittest.main()
