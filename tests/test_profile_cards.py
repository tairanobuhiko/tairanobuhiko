import collections
import copy
import json
import os
import re
import sys
import unittest
import xml.etree.ElementTree as ET
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import svgkit  # noqa: E402
from profile_cards import PAD, W, button, footer, github, hero, project_tile, section_head, skills  # noqa: E402
from profile_data import summarize  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
FONTS = svgkit.load_fonts(os.path.join(ROOT, "profile", "glyphs.json"))
with open(os.path.join(ROOT, "profile", "content.json"), encoding="utf-8") as f:
    CONTENT = json.load(f)
with open(os.path.join(ROOT, "tests", "fixtures", "github_pages.json"), encoding="utf-8") as f:
    STATS = summarize(json.load(f), CONTENT["exclude_languages"])


def all_images(theme):
    p = CONTENT["projects"][0]
    return {
        "hero": hero(theme, CONTENT, FONTS),
        "github": github(theme, STATS, FONTS),
        "head": section_head(theme, "Projects", "3 works", FONTS),
        "tile": project_tile(theme, p, 1, FONTS),
        "skills": skills(theme, CONTENT["skills"], FONTS),
        "button": button(theme, "Portfolio", FONTS),
        "footer": footer(theme, CONTENT, FONTS),
    }


Run = collections.namedtuple("Run", "cw lo hi size s y")


class Recorder:
    """描いた字の左端・右端・大きさを、キャンバスの幅と一緒に記録する"""

    def __init__(self):
        self.runs = []
        orig_text, orig_type, orig_draw = svgkit.Canvas.text, svgkit.Canvas.type_text, svgkit.Canvas.draw_text
        rec = self

        def text(c, s, x, y, size, font="sans500", fill="ink", ls=0, anchor="start", **kw):
            w = orig_text(c, s, x, y, size, font, fill, ls, anchor, **kw)
            left = x - {"start": 0, "middle": w / 2, "end": w}[anchor]
            rec.runs.append(Run(c.w, left, left + w, size, s, y))
            return w

        def type_text(c, s, x, y, size, font="sans500", fill="ink", start=0.0, per_char=0.04, ls=0):
            end = orig_type(c, s, x, y, size, font, fill, start, per_char, ls)
            rec.runs.append(Run(c.w, x, x + FONTS[font].width(s, size, ls), size, s, y))
            return end

        def draw_text(c, s, x, y, size, *a, **kw):
            w = orig_draw(c, s, x, y, size, *a, **kw)
            rec.runs.append(Run(c.w, x, x + w, size, s, y))
            return w

        self.patches = [mock.patch.object(svgkit.Canvas, "text", text),
                        mock.patch.object(svgkit.Canvas, "type_text", type_text),
                        mock.patch.object(svgkit.Canvas, "draw_text", draw_text)]

    def __enter__(self):
        for p in self.patches:
            p.start()
        return self

    def __exit__(self, *exc):
        for p in self.patches:
            p.stop()


def height(svg):
    return float(ET.fromstring(svg).get("height"))


class CardsTest(unittest.TestCase):
    def test_全部の画像がXMLで80KB以下(self):
        for theme in ("light", "dark"):
            for name, svg in all_images(theme).items():
                with self.subTest(theme=theme, image=name):
                    ET.fromstring(svg)
                    self.assertLessEqual(len(svg.encode("utf-8")), 80_000)

    def test_字は26以上(self):
        with Recorder() as r:
            all_images("light")
        self.assertGreater(len(r.runs), 20)
        small = [(x.s, x.size) for x in r.runs if x.size < 26]
        self.assertEqual(small, [])

    def test_どの字もキャンバスの中に収まる(self):
        with Recorder() as r:
            all_images("dark")
        out = [(x.s, round(x.lo), round(x.hi), x.cw) for x in r.runs if x.lo < -0.5 or x.hi > x.cw + 0.5]
        self.assertEqual(out, [])

    def test_長い説明でも幅からはみ出さない(self):
        long = copy.deepcopy(CONTENT["projects"][0])
        long["description"] = " ".join(["Long description words for wrapping"] * 9)
        long["tech"] = [f"Technology {i}" for i in range(12)]
        with Recorder() as r:
            svg = project_tile("light", long, 2, FONTS)
        normal = project_tile("light", CONTENT["projects"][0], 1, FONTS)
        out = [(x.s, round(x.hi)) for x in r.runs if x.lo < PAD - 0.5 or x.hi > W - PAD + 0.5]
        self.assertEqual(out, [])
        self.assertGreater(height(svg), height(normal))

    def test_大きな数でも見出しに収まる(self):
        stats = dict(STATS, total=12345, commits=98765, prs=43210, repos=1234, stars=56789)
        with Recorder() as r:
            github("light", stats, FONTS)
        meta = [x for x in r.runs if "12,345" in x.s]
        self.assertEqual(len(meta), 1)
        title = [x for x in r.runs if x.s == "GitHub"][0]
        self.assertLessEqual(meta[0].hi, W - PAD + 0.5)
        if meta[0].y == title.y:  # 同じ行なら重ならない（入らなければ次の行へ下ろす）
            self.assertGreaterEqual(meta[0].lo, title.hi + 8)

    def test_月の名前は12か月ぶん並ぶ(self):
        with Recorder() as r:
            github("light", STATS, FONTS)
        months = [x.s for x in r.runs if x.s in "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()]
        self.assertEqual(months, "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())

    def test_空のデータでも描ける(self):
        stats = dict(STATS, total=0, weeks=[0] * 53, langs=[], commits=0, prs=0, repos=0, stars=0)
        ET.fromstring(github("dark", stats, FONTS))

    def test_ダークとライトで色が違う(self):
        light, dark = all_images("light")["hero"], all_images("dark")["hero"]
        bg = r'<rect width="\d+" height="\d+" rx="\d+" fill="(#[0-9a-f]{6})"/>'
        self.assertEqual(re.search(bg, light).group(1), "#f4f1ea")
        self.assertEqual(re.search(bg, dark).group(1), "#111111")

    def test_動きは時間内に止まる(self):
        # 動きの長さは svgkit の CSS から読む（例: .fade{animation:fade .6s ...}、1ms は 0.001 秒）
        durations = {cls: float(v[:-2]) / 1000 if v.endswith("ms") else float(v[:-1])
                     for cls, v in re.findall(r"\.([\w-]+)\{[^}]*?animation:[\w-]+ ([\d.]+m?s)", svgkit.MOTION)}
        self.assertEqual(sorted(durations), ["draw", "fade", "grow-x", "grow-y", "rise", "show"])
        limits = {"hero": 4.0}
        for name, svg in all_images("light").items():
            ends = [float(d) + durations[cls] for cls, d in re.findall(r'class="([\w-]+)" style="--d:([\d.]+)s', svg)]
            ends += [float(a) + float(b) for a, b in re.findall(r"animation:cursor ([\d.]+)s step-end ([\d.]+)s", svg)]
            with self.subTest(image=name):
                self.assertLessEqual(max(ends, default=0), limits.get(name, 2.0))

    def test_ヒーローの名前は輪郭を描いてから塗る(self):
        svg = all_images("light")["hero"]
        self.assertGreaterEqual(svg.count('class="draw"'), len("NOBUHIKOTAIRA"))
        self.assertEqual(ET.fromstring(svg).get("aria-label"), CONTENT["hero_alt"])


if __name__ == "__main__":
    unittest.main()
