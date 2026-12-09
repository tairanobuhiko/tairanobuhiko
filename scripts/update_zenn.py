"""Zenn の RSS から新しい記事を読み、README の目印の間を書き換える。

使い方: python3 scripts/update_zenn.py
"""
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

FEED_URL = "https://zenn.dev/no215/feed"
README_PATH = "README.md"
LIMIT = 5
START = "<!-- ZENN:START -->"
END = "<!-- ZENN:END -->"


def parse_feed(xml_text):
    root = ET.fromstring(xml_text)
    return [
        (item.findtext("title", "").strip(), item.findtext("link", "").strip())
        for item in root.iter("item")
    ]


def render(items, limit=LIMIT):
    lines = []
    for title, link in items[:limit]:
        safe = title.replace("[", r"\[").replace("]", r"\]")
        lines.append(f"- [{safe}]({link})")
    return "\n".join(lines)


def replace_section(readme, block):
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
    if not pattern.search(readme):
        raise ValueError("README に目印（ZENN:START と ZENN:END）が見つかりません")
    return pattern.sub(lambda _: f"{START}\n{block}\n{END}", readme, count=1)


def main():
    req = urllib.request.Request(FEED_URL, headers={"User-Agent": "zenn-readme-updater"})
    with urllib.request.urlopen(req, timeout=30) as res:
        items = parse_feed(res.read().decode("utf-8"))
    if not items:
        sys.exit("記事が 1 本も読めなかったので、README は書き換えません")

    with open(README_PATH, encoding="utf-8") as f:
        readme = f.read()
    updated = replace_section(readme, render(items))
    if updated != readme:
        with open(README_PATH, "w", encoding="utf-8") as f:
            f.write(updated)
        print("README の記事一覧を更新しました")
    else:
        print("記事一覧に変更はありません")


if __name__ == "__main__":
    main()
