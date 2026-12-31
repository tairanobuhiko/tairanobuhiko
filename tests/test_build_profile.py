import json
import os
import re
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import build_profile  # noqa: E402
from build_profile import main, publish, readme_blocks, render_all, replace_block  # noqa: E402
from profile_data import summarize  # noqa: E402

FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "github_pages.json")

README = """<!-- BUILD:TOP:START -->
old top
<!-- BUILD:TOP:END -->

<!-- ZENN:START -->
- [記事](https://zenn.dev/no215/articles/a)
<!-- ZENN:END -->

<!-- BUILD:BOTTOM:START -->
old bottom
<!-- BUILD:BOTTOM:END -->

お仕事のご相談や技術の雑談は、X の DM からお気軽にどうぞ。
"""


def stats():
    with open(FIXTURE, encoding="utf-8") as f:
        return summarize(json.load(f), build_profile.CONTENT["exclude_languages"])


class ReplaceBlockTest(unittest.TestCase):
    def test_目印の間だけを書き換える(self):
        out = replace_block(README, "TOP", "new top")
        out = replace_block(out, "BOTTOM", "new bottom")
        self.assertIn("<!-- BUILD:TOP:START -->\nnew top\n<!-- BUILD:TOP:END -->", out)
        self.assertIn("<!-- BUILD:BOTTOM:START -->\nnew bottom\n<!-- BUILD:BOTTOM:END -->", out)
        self.assertIn("<!-- ZENN:START -->\n- [記事](https://zenn.dev/no215/articles/a)\n<!-- ZENN:END -->", out)
        self.assertTrue(out.endswith("お仕事のご相談や技術の雑談は、X の DM からお気軽にどうぞ。\n"))
        self.assertNotIn("old", out)

    def test_目印がなければエラー(self):
        with self.assertRaises(ValueError):
            replace_block("# 目印なし\n", "TOP", "x")


class BuildTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        self.assets = os.path.join(self.root, "assets")
        os.mkdir(self.assets)
        self.readme = os.path.join(self.root, "README.md")
        with open(self.readme, "w", encoding="utf-8") as f:
            f.write(README)

    def snapshot(self):
        files = {}
        for base, _, names in os.walk(self.root):
            for name in names:
                path = os.path.join(base, name)
                with open(path, "rb") as f:
                    files[path] = (f.read(), os.stat(path).st_mtime_ns)
        return files

    def test_データが欠けたら何も書き換えない(self):
        with open(os.path.join(self.assets, "hero-light.svg"), "w") as f:
            f.write("<svg/>")
        broken = os.path.join(self.root, "broken.json")
        with open(broken, "w") as f:
            json.dump([{"user": {}}], f)
        before = self.snapshot()
        with self.assertRaises(Exception):
            main(["--data", broken], root=self.root)
        self.assertEqual(self.snapshot(), before)

    def test_作り物のデータで全部を作る(self):
        main(["--data", FIXTURE], root=self.root)
        names = sorted(os.listdir(self.assets))
        self.assertIn("hero-dark.svg", names)
        self.assertIn("project-03-light.svg", names)
        self.assertEqual(len(names), 2 * (6 + len(build_profile.CONTENT["projects"]) + 3))
        with open(self.readme, encoding="utf-8") as f:
            text = f.read()
        self.assertIn("assets/github-dark.svg", text)
        self.assertIn("<!-- ZENN:START -->\n- [記事]", text)

    def test_古い生成物を消す(self):
        for name in ("project-04-light.svg", "project-04-dark.svg", "icon-x.svg"):
            with open(os.path.join(self.assets, name), "w") as f:
                f.write("<svg/>")
        publish({"project-01-light.svg": "<svg/>"}, self.assets)
        names = sorted(os.listdir(self.assets))
        self.assertEqual(names, ["icon-x.svg", "project-01-light.svg"])

    def test_READMEは両方のテーマを指す(self):
        blocks = readme_blocks(build_profile.CONTENT, stats())
        for name, body in blocks.items():
            dark = re.findall(r"assets/([\w-]+)-dark\.svg", body)
            light = re.findall(r"assets/([\w-]+)-light\.svg", body)
            self.assertEqual(dark, light, name)
            self.assertGreater(len(dark), 0, name)

    def test_READMEの画像はすべて作られる(self):
        files = render_all(build_profile.CONTENT, stats(), build_profile.FONTS)
        blocks = readme_blocks(build_profile.CONTENT, stats())
        used = set(re.findall(r"assets/([\w-]+\.svg)", "".join(blocks.values())))
        self.assertEqual(used, set(files))

    def test_altの記号はエスケープする(self):
        content = dict(build_profile.CONTENT, hero_alt='名前 "引用" & <記号>')
        top = readme_blocks(content, stats())["TOP"]
        self.assertIn('alt="名前 &quot;引用&quot; &amp; &lt;記号&gt;"', top)


if __name__ == "__main__":
    unittest.main()
