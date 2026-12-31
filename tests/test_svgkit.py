import os
import re
import sys
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from svgkit import THEMES, Canvas, GlyphError, load_fonts, wrap  # noqa: E402

GLYPHS = os.path.join(os.path.dirname(__file__), "..", "profile", "glyphs.json")
FONTS = load_fonts(GLYPHS)
MEDIA = "@media (prefers-reduced-motion: no-preference){"


def strip_media(css):
    """reduced-motion の条件の塊を取り除いた残り"""
    start = css.find(MEDIA)
    if start < 0:
        return css
    depth, i = 0, start + len(MEDIA) - 1
    while i < len(css):
        depth += {"{": 1, "}": -1}.get(css[i], 0)
        if depth == 0:
            return strip_media(css[:start] + css[i + 1:])
        i += 1
    raise AssertionError("かっこが閉じていません")


def luminance(hex_color):
    def channel(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4

    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


class FontTest(unittest.TestCase):
    def test_幅は字の幅と詰めの和(self):
        font = FONTS["sans500"]
        g, kern, upm = font.glyphs, font.kern, font.upm
        expected = (g["A"]["w"] + g["V"]["w"] + kern["AV"]) * 100 / upm
        self.assertAlmostEqual(font.width("AV", 100), expected)

    def test_ない字はその字を書いて止まる(self):
        with self.assertRaises(GlyphError) as ctx:
            FONTS["sans500"].width("あ", 10)
        self.assertIn("'あ'", str(ctx.exception))

    def test_折り返しは幅に収まる(self):
        text = ("I build web apps with Rails and TypeScript that solve everyday "
                "problems for the people around me.")
        lines = wrap(FONTS["sans500"], text, 28, 400)
        self.assertGreater(len(lines), 1)
        for line in lines:
            self.assertLessEqual(FONTS["sans500"].width(line, 28), 400)
        self.assertEqual(" ".join(lines), text)


class CanvasTest(unittest.TestCase):
    def make(self, theme="light"):
        c = Canvas(880, 200, theme, "Test & label", FONTS)
        c.text("AB", 40, 100, 40, font="display", cls="fade", delay=0.2)
        c.type_text("Hi there", 40, 160, 30, font="sans500", fill="muted", start=0.5, per_char=0.05)
        c.keyframes("@keyframes blink{50%{opacity:0}}")
        return c.svg()

    def test_XMLとして読める(self):
        root = ET.fromstring(self.make())
        self.assertEqual(root.get("role"), "img")
        self.assertEqual(root.get("aria-label"), "Test & label")

    def test_動きは条件の中だけ(self):
        svg = self.make()
        css = re.search(r"<style>(.*?)</style>", svg, re.S).group(1)
        self.assertIn(MEDIA, css)
        self.assertNotIn("animation", strip_media(css))
        self.assertNotIn("@keyframes", strip_media(css))
        body = svg.replace(re.search(r"<style>.*?</style>", svg, re.S).group(0), "")
        self.assertNotIn("animation", body)

    def test_使った字だけを埋め込む(self):
        c = Canvas(880, 200, "light", "x", FONTS)
        c.text("AB", 0, 50, 40)
        self.assertEqual(len(re.findall(r"<path id=", c.svg())), 2)

    def test_輪郭の線は塗り終わると消える(self):
        # 動き終わりの絵を、動きを減らす設定の人に見える絵（線なし）とそろえる
        from svgkit import MOTION
        ink = re.search(r"@keyframes ink\{(.*?)\}\}", MOTION).group(1)
        self.assertIn("100%{fill-opacity:1;stroke-dashoffset:0;stroke-opacity:0", ink)

    def test_ダークの弱い文字は明るさの差が4_5以上(self):
        for theme in ("light", "dark"):
            t = THEMES[theme]
            hi, lo = sorted([luminance(t["muted"]), luminance(t["paper"])], reverse=True)
            self.assertGreaterEqual((hi + 0.05) / (lo + 0.05), 4.5, theme)


if __name__ == "__main__":
    unittest.main()
