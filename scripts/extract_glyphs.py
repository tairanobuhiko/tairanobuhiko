"""フォントから字の形・字の幅・字詰めを抜き出し、profile/glyphs.json に書く。

手元で 1 回だけ使う（Actions では使わない）。fonttools と uharfbuzz が要る。
使い方:
  uv run --with fonttools --with uharfbuzz python3 scripts/extract_glyphs.py \
    --display ArchivoBlack-Regular.ttf --sans "Inter[opsz,wght].ttf" --out profile/glyphs.json
"""
import argparse
import io
import itertools
import json

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

CHARS = [chr(c) for c in range(0x20, 0x7F)] + ["·", "—", "↗", "’"]
# 字詰めだけを見る。ほかの置き換え（合字や文脈による字の入れ替え）は切る
FEATURES = {"kern": True, "liga": False, "calt": False, "clig": False, "dlig": False}


def outline(font, name):
    glyphset = font.getGlyphSet()
    pen = SVGPathPen(glyphset, ntos=lambda n: str(round(n)))
    glyphset[name].draw(TransformPen(pen, (1, 0, 0, -1, 0, 0)))  # SVG の向き（下が正）にする
    return pen.getCommands()


def kerning(font_bytes, font, chars):
    """2 字を組んだときの字送りの差（0 でない組だけ）"""
    hb_font = hb.Font(hb.Face(hb.Blob(font_bytes)))
    cmap = font.getBestCmap()
    gid = {ch: font.getGlyphID(cmap[ord(ch)]) for ch in chars}
    adv = {ch: font["hmtx"][cmap[ord(ch)]][0] for ch in chars}
    pairs = {}
    for a, b in itertools.product(chars, repeat=2):
        buf = hb.Buffer()
        buf.add_str(a + b)
        buf.guess_segment_properties()
        hb.shape(hb_font, buf, FEATURES)
        infos = buf.glyph_infos
        if [i.codepoint for i in infos] != [gid[a], gid[b]]:
            continue  # 字が置き換わった組は使わない
        diff = buf.glyph_positions[0].x_advance - adv[a]
        if diff:
            pairs[a + b] = diff
    return pairs


def extract(font):
    buf = io.BytesIO()
    font.save(buf)
    cmap = font.getBestCmap()
    chars = [ch for ch in CHARS if ord(ch) in cmap]
    return {
        "upm": font["head"].unitsPerEm,
        "ascent": font["hhea"].ascent,
        "cap": font["OS/2"].sCapHeight,
        "glyphs": {
            ch: {"d": outline(font, cmap[ord(ch)]), "w": font["hmtx"][cmap[ord(ch)]][0]} for ch in chars
        },
        "kern": kerning(buf.getvalue(), font, chars),
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--display", required=True)
    p.add_argument("--sans", required=True)
    p.add_argument("--out", required=True)
    args = p.parse_args()

    data = {"display": extract(TTFont(args.display))}
    for weight in (500, 700):
        inst = instantiateVariableFont(TTFont(args.sans), {"wght": weight, "opsz": 14})
        data[f"sans{weight}"] = extract(inst)

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    print(f"{args.out} に書きました")


if __name__ == "__main__":
    main()
