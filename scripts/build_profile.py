"""プロフィールの画像（assets/）と、README の目印の間を作り直す。

使い方: python3 scripts/build_profile.py [--data FILE]
  --data FILE  GitHub から読む代わりに、GraphQL の応答を並べた JSON を使う（手元での確認用）
Actions では GITHUB_TOKEN を使う。途中で止まったときは何も書き換えない（前の画像が残る）。
"""
import argparse
import html
import json
import os
import re
import shutil
import sys
import tempfile
import xml.etree.ElementTree as ET

import profile_cards as cards
from profile_data import fetch, summarize
from svgkit import load_fonts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROFILE = os.path.join(ROOT, "profile")
with open(os.path.join(PROFILE, "content.json"), encoding="utf-8") as f:
    CONTENT = json.load(f)
FONTS = load_fonts(os.path.join(PROFILE, "glyphs.json"))
THEMES = ("dark", "light")
MAX_BYTES = 80_000
# このスクリプトが作るファイル（手で置いたファイルは消さない）
GENERATED = re.compile(r"^(hero|github|projects|project-\d+|writing|skills|button-[a-z]+|footer)-(dark|light)\.svg$")
BUTTONS = [("portfolio", "Portfolio"), ("zenn", "Zenn"), ("x", "X")]


def render_all(content, stats, fonts):
    files = {}
    for t in THEMES:
        files[f"hero-{t}.svg"] = cards.hero(t, content, fonts)
        files[f"github-{t}.svg"] = cards.github(t, stats, fonts)
        files[f"projects-{t}.svg"] = cards.section_head(t, "Projects", f"{len(content['projects'])} works", fonts)
        for i, p in enumerate(content["projects"], 1):
            files[f"project-{i:02d}-{t}.svg"] = cards.project_tile(t, p, i, fonts)
        files[f"writing-{t}.svg"] = cards.section_head(t, "Writing", content["links"]["zenn"].split("//")[1], fonts)
        files[f"skills-{t}.svg"] = cards.skills(t, content["skills"], fonts)
        for key, label in BUTTONS:
            files[f"button-{key}-{t}.svg"] = cards.button(t, label, fonts)
        files[f"footer-{t}.svg"] = cards.footer(t, content, fonts)
    return files


def pic(base, alt, href=None, attrs='width="100%"'):
    """ダークとライトを出し分ける画像"""
    img = (f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/{base}-dark.svg">'
           f'<img src="assets/{base}-light.svg" {attrs} alt="{html.escape(alt, quote=True)}"></picture>')
    return f'<a href="{href}">{img}</a>' if href else img


def readme_blocks(content, stats):
    links = content["links"]
    top = [pic("hero", content["hero_alt"], links["portfolio"]),
           pic("github", cards.github_label(stats)),
           pic("projects", "Projects")]
    for i, p in enumerate(content["projects"], 1):
        top.append(pic(f"project-{i:02d}", p.get("alt") or p["name"], p["url"]))
        if p.get("app_url"):
            top.append(f'<p align="right"><a href="{p["app_url"]}">{p.get("app_label", "アプリを開く")}</a></p>')
    top.append(pic("writing", "Writing — Zenn の記事", links["zenn"]))

    buttons = "&nbsp;\n".join(pic(f"button-{key}", label, links[key], attrs='height="44"') for key, label in BUTTONS)
    bottom = [pic("skills", cards.skills_label(content["skills"])),
              f"<p>\n{buttons}\n</p>",
              pic("footer", " ".join(content["footer"]["lines"]), links["portfolio"])]
    return {"TOP": "\n\n".join(top), "BOTTOM": "\n\n".join(bottom)}


def replace_block(readme, name, body):
    start, end = f"<!-- BUILD:{name}:START -->", f"<!-- BUILD:{name}:END -->"
    pattern = re.compile(re.escape(start) + r".*?" + re.escape(end), re.S)
    if not pattern.search(readme):
        raise ValueError(f"README に目印（{start} と {end}）が見つかりません")
    return pattern.sub(lambda _: f"{start}\n{body}\n{end}", readme, count=1)


def validate(files):
    for name, svg in files.items():
        ET.fromstring(svg)  # XML として読めなければここで止まる
        size = len(svg.encode("utf-8"))
        if size > MAX_BYTES:
            raise ValueError(f"{name} が {size:,} バイトで、上限 {MAX_BYTES:,} を超えています")


def publish(files, assets_dir):
    """一時フォルダーに全部書いてから入れ替え、もう作らない古い生成物を消す"""
    tmp = tempfile.mkdtemp(dir=os.path.dirname(os.path.abspath(assets_dir)))
    try:
        for name, svg in files.items():
            with open(os.path.join(tmp, name), "w", encoding="utf-8") as f:
                f.write(svg)
        for name in os.listdir(assets_dir):
            if GENERATED.match(name) and name not in files:
                os.remove(os.path.join(assets_dir, name))
        for name in files:
            os.replace(os.path.join(tmp, name), os.path.join(assets_dir, name))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None, root=ROOT):
    p = argparse.ArgumentParser()
    p.add_argument("--data")
    args = p.parse_args(argv)

    if args.data:
        with open(args.data, encoding="utf-8") as f:
            pages = json.load(f)
    else:
        pages = fetch(CONTENT["login"], os.environ.get("GITHUB_TOKEN", ""))
    stats = summarize(pages, CONTENT["exclude_languages"])

    # 書き換える前に全部を作って確かめる
    files = render_all(CONTENT, stats, FONTS)
    validate(files)
    readme_path = os.path.join(root, "README.md")
    with open(readme_path, encoding="utf-8") as f:
        readme = f.read()
    updated = readme
    for name, body in readme_blocks(CONTENT, stats).items():
        updated = replace_block(updated, name, body)

    assets = os.path.join(root, "assets")
    os.makedirs(assets, exist_ok=True)
    publish(files, assets)
    if updated != readme:
        with open(readme_path, "w", encoding="utf-8") as f:
            f.write(updated)
    return f"画像を {len(files)} 枚作りました（1 年の貢献 {stats['total']:,}）"


if __name__ == "__main__":
    try:
        print(main())
    except Exception as e:  # noqa: BLE001  どの失敗でも何も書き換えずに止める
        sys.exit(f"作り直しを止めました（何も書き換えていません）: {type(e).__name__}: {e}")
