import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from update_zenn import parse_feed, render, replace_section  # noqa: E402

FEED = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel>
<title><![CDATA[no215さんのフィード]]></title>
<link>https://zenn.dev/no215</link>
<item><title><![CDATA[新しい記事]]></title><link>https://zenn.dev/no215/articles/new</link></item>
<item><title><![CDATA[[速報] 角かっこ入りの記事]]></title><link>https://zenn.dev/no215/articles/bracket</link></item>
<item><title><![CDATA[3本目]]></title><link>https://zenn.dev/no215/articles/c</link></item>
</channel></rss>"""

README = """# 見出し

## Recent Articles on Zenn

<!-- ZENN:START -->
- [古い記事](https://zenn.dev/no215/articles/old)
<!-- ZENN:END -->

## 次の見出し
"""


class ParseFeedTest(unittest.TestCase):
    def test_記事のタイトルとURLを新しい順に読む(self):
        items = parse_feed(FEED)
        self.assertEqual(items[0], ("新しい記事", "https://zenn.dev/no215/articles/new"))
        self.assertEqual(len(items), 3)

    def test_フィード全体のタイトルは記事に含めない(self):
        titles = [t for t, _ in parse_feed(FEED)]
        self.assertNotIn("no215さんのフィード", titles)


class RenderTest(unittest.TestCase):
    def test_指定した本数だけリストにする(self):
        text = render(parse_feed(FEED), limit=2)
        self.assertEqual(text.count("\n- "), 1)  # 2 行目以降の行頭
        self.assertTrue(text.startswith("- [新しい記事](https://zenn.dev/no215/articles/new)"))

    def test_タイトルの角かっこでリンクが壊れない(self):
        text = render(parse_feed(FEED))
        self.assertIn(r"- [\[速報\] 角かっこ入りの記事](https://zenn.dev/no215/articles/bracket)", text)


class ReplaceSectionTest(unittest.TestCase):
    def test_目印の間だけを書き換える(self):
        result = replace_section(README, "- [新](https://zenn.dev/no215/articles/new)")
        self.assertIn("<!-- ZENN:START -->\n- [新](https://zenn.dev/no215/articles/new)\n<!-- ZENN:END -->", result)
        self.assertNotIn("古い記事", result)
        self.assertTrue(result.startswith("# 見出し"))
        self.assertTrue(result.endswith("## 次の見出し\n"))

    def test_目印がなければエラーにする(self):
        with self.assertRaises(ValueError):
            replace_section("# 目印なし\n", "- [a](b)")

    def test_同じ内容なら変化しない(self):
        block = "- [古い記事](https://zenn.dev/no215/articles/old)"
        self.assertEqual(replace_section(README, block), README)


if __name__ == "__main__":
    unittest.main()
