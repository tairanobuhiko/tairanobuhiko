"""字の形（profile/glyphs.json）を使って SVG を組む部品。標準ライブラリだけで動く。

README の画像は <img> として出るので、外部のフォントを読めない。字は形ごと埋め込む。
動きはすべて prefers-reduced-motion の条件の中に書き、外側は完成した絵にする。
"""
import html
import json


def mix(a, b, t):
    """色 a に色 b を t の割合で混ぜる（#rrggbb）"""
    pa = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    pb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(pa, pb))


PAPER, INK, ACCENT = "#f4f1ea", "#111111", "#ff4d2e"
THEMES = {
    "light": dict(paper=PAPER, ink=INK, accent=ACCENT, muted="#6b675f", line=mix(PAPER, INK, 0.22)),
    "dark": dict(paper=INK, ink=PAPER, accent=ACCENT, muted="#9a958b", line=mix(INK, PAPER, 0.22)),
}

MEDIA = "@media (prefers-reduced-motion: no-preference){"
EASE = "cubic-bezier(.16,1,.3,1)"
MOTION = (
    "@keyframes fade{from{opacity:0}}"
    "@keyframes rise{from{opacity:0;transform:translateY(14px)}}"
    "@keyframes gx{from{transform:scaleX(0)}}"
    "@keyframes gy{from{transform:scaleY(0)}}"
    "@keyframes show{from{opacity:0}to{opacity:1}}"
    "@keyframes ink{0%{fill-opacity:0;stroke-dashoffset:1;stroke-opacity:1}"
    "70%{fill-opacity:0;stroke-dashoffset:0;stroke-opacity:1}"
    "100%{fill-opacity:1;stroke-dashoffset:0;stroke-opacity:0}}"
    ".fade{animation:fade .6s ease-out var(--d,0s) both}"
    f".rise{{animation:rise .7s {EASE} var(--d,0s) both}}"
    f".grow-x{{transform-box:fill-box;transform-origin:0 50%;animation:gx .8s {EASE} var(--d,0s) both}}"
    f".grow-y{{transform-box:fill-box;transform-origin:50% 100%;animation:gy .5s {EASE} var(--d,0s) both}}"
    ".show{animation:show 1ms steps(1) var(--d,0s) both}"
    ".draw{stroke-dasharray:1 1;animation:ink 1.5s cubic-bezier(.6,0,.2,1) var(--d,0s) both}"
)


class GlyphError(Exception):
    """字の形がない"""


class Font:
    def __init__(self, data):
        self.upm = data["upm"]
        self.ascent = data["ascent"]
        self.cap = data["cap"]
        self.glyphs = data["glyphs"]
        self.kern = data["kern"]

    def check(self, text):
        for ch in text:
            if ch not in self.glyphs:
                raise GlyphError(f"字の形がありません: {ch!r}（{text!r} の中）")

    def advances(self, text, size, ls=0):
        """字ごとの左端の位置（px）と、全体の幅"""
        self.check(text)
        scale = size / self.upm
        xs, x = [], 0.0
        for i, ch in enumerate(text):
            xs.append(x)
            x += self.glyphs[ch]["w"] * scale
            if i + 1 < len(text):
                x += self.kern.get(ch + text[i + 1], 0) * scale + ls
        return xs, x

    def width(self, text, size, ls=0):
        return self.advances(text, size, ls)[1]


def load_fonts(path):
    with open(path, encoding="utf-8") as f:
        return {name: Font(data) for name, data in json.load(f).items()}


def wrap(font, text, size, max_w, ls=0):
    """空白で折り返す。1 語で幅を超えるときは、その語だけで 1 行にする"""
    lines = []
    for word in text.split(" "):
        if lines and font.width(lines[-1] + " " + word, size, ls) <= max_w:
            lines[-1] += " " + word
        else:
            lines.append(word)
    return lines


def n(v):
    """座標を短く書く"""
    s = f"{v:.1f}"
    return s[:-2] if s.endswith(".0") else s


class Canvas:
    def __init__(self, w, h, theme, label, fonts, rx=24):
        self.w, self.h, self.rx = w, h, rx
        self.t = THEMES[theme]
        self.label = label
        self.fonts = fonts
        self.defs = {}
        self.body = []
        self.css = []

    def color(self, key):
        return self.t.get(key, key)

    def _glyph(self, font, ch):
        gid = f"{font}-{ord(ch):x}"
        if gid not in self.defs:
            self.defs[gid] = f'<path id="{gid}" d="{self.fonts[font].glyphs[ch]["d"]}"/>'
        return gid

    @staticmethod
    def motion(cls, delay):
        """動きのクラスと開始秒の属性。開始秒は CSS 変数で渡し、条件の外では何もしない"""
        attrs = f' class="{cls}"' if cls else ""
        if delay is not None:
            attrs += f' style="--d:{delay:.2f}s"'
        return attrs

    def _uses(self, text, size, font, ls, each=None):
        f = self.fonts[font]
        xs, width = f.advances(text, size, ls)
        scale = size / f.upm
        parts = []
        for i, (ch, x) in enumerate(zip(text, xs)):
            if not f.glyphs[ch]["d"]:
                continue  # 空白
            extra = each(i) if each else ""
            parts.append(f'<use href="#{self._glyph(font, ch)}" x="{round(x / scale)}"{extra}/>')
        return "".join(parts), width, scale

    def _place(self, x, width, anchor):
        return x - {"start": 0, "middle": width / 2, "end": width}[anchor]

    def text(self, s, x, y, size, font="sans500", fill="ink", ls=0, anchor="start", cls=None, delay=None):
        """字を描き、描いた幅を返す"""
        uses, width, scale = self._uses(s, size, font, ls)
        x = self._place(x, width, anchor)
        inner = f'<g transform="translate({n(x)} {n(y)}) scale({scale:.5f})" fill="{self.color(fill)}">{uses}</g>'
        self.body.append(f"<g{self.motion(cls, delay)}>{inner}</g>" if cls or delay is not None else inner)
        return width

    def type_text(self, s, x, y, size, font="sans500", fill="ink", start=0.0, per_char=0.04, ls=0):
        """1 字ずつ現れる字を描き、打ち終わる秒を返す"""
        uses, width, scale = self._uses(s, size, font, ls,
                                        each=lambda i: self.motion("show", start + i * per_char))
        self.body.append(f'<g transform="translate({n(x)} {n(y)}) scale({scale:.5f})" '
                         f'fill="{self.color(fill)}">{uses}</g>')
        return start + len(s) * per_char

    def draw_text(self, s, x, y, size, font="display", fill="ink", stroke="accent", start=0.0, stagger=0.08,
                  ls=0, stroke_px=1.6):
        """輪郭の線を描いてから塗る字を描き、描いた幅を返す"""
        f = self.fonts[font]
        xs, width = f.advances(s, size, ls)
        scale = size / f.upm
        parts = []
        for i, (ch, cx) in enumerate(zip(s, xs)):
            d = f.glyphs[ch]["d"]
            if not d:
                continue
            parts.append(f'<path pathLength="1" d="{d}" transform="translate({n(x + cx)} {n(y)}) scale({scale:.5f})" '
                         f'class="draw" style="--d:{start + i * stagger:.2f}s;stroke-width:{stroke_px / scale:.0f}"/>')
        self.css.append(f".draw{{stroke:{self.color(stroke)}}}")
        self.body.append(f'<g fill="{self.color(fill)}">{"".join(parts)}</g>')
        return width

    def add(self, *parts):
        self.body.extend(parts)

    def keyframes(self, css):
        self.css.append(css)

    def svg(self):
        label = html.escape(self.label, quote=True)
        style = f"<style>{MEDIA}{MOTION}{''.join(self.css)}}}</style>"
        bg = f'<rect width="{self.w}" height="{self.h}" rx="{self.rx}" fill="{self.t["paper"]}"/>'
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{label}">'
                f'{style}<defs>{"".join(self.defs.values())}</defs>{bg}{"".join(self.body)}</svg>')
