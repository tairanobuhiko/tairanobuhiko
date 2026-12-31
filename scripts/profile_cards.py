"""プロフィールの各画像（SVG）を描く。どの関数も SVG の文字列を返す。

幅は 880。スマホでは約 0.39 倍に縮むので、字は 26 以上にする。
動きは 1 回だけで、ヒーローは 4 秒以内、ほかは 2 秒以内に止まる。
"""
from svgkit import Canvas, mix, n, wrap

W = 880
PAD = 48
INNER = W - 2 * PAD
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
PILL_H = 46
PILL_PAD = 18
GAP = 10


def cap(font, size):
    """大文字の高さ（px）"""
    return font.cap * size / font.upm


def fit(font, text, max_w, size, min_size=26):
    """max_w に入るまで字を小さくする（min_size より小さくはしない）"""
    w = font.width(text, size)
    return size if w <= max_w else max(min_size, size * max_w / w)


def rule(c, x, y, w, color="ink", cls="grow-x", delay=0.0, h=1.5):
    c.add(f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{h}" fill="{c.color(color)}"'
          f'{Canvas.motion(cls, delay)}/>')


def head(c, title, meta, y, delay=0.0):
    """見出し（題と差し色の点、右に添え書き、下に線）。線の y を返す"""
    tw = c.text(title, PAD, y, 56, font="display", cls="rise", delay=delay)
    tw += c.text(".", PAD + tw, y, 56, font="display", fill="accent", cls="rise", delay=delay)
    if meta:
        mw = c.fonts["sans500"].width(meta, 26)
        if PAD + tw + 24 + mw <= W - PAD:
            c.text(meta, W - PAD, y, 26, fill="muted", anchor="end", cls="fade", delay=delay + 0.3)
        else:  # 同じ行に入らなければ次の行へ
            y += 44
            c.text(meta, PAD, y, 26, fill="muted", cls="fade", delay=delay + 0.3)
    rule(c, PAD, y + 28, INNER, delay=delay + 0.15)
    return y + 28


def pills(c, labels, x0, top, max_x, delay0=None, step=0.05, size=26):
    """丸い枠の札を並べ、入らなければ折り返す。最後の行の下端を返す"""
    f = c.fonts["sans500"]
    x = x0
    for i, label in enumerate(labels):
        w = f.width(label, size) + 2 * PILL_PAD
        if x > x0 and x + w > max_x:
            x, top = x0, top + PILL_H + GAP
        d = None if delay0 is None else delay0 + i * step
        cls = "fade" if d is not None else None
        c.add(f'<rect x="{n(x)}" y="{n(top)}" width="{n(w)}" height="{PILL_H}" rx="{PILL_H / 2}" fill="none" '
              f'stroke="{c.color("line")}" stroke-width="1.5"{Canvas.motion(cls, d)}/>')
        c.text(label, x + w / 2, top + (PILL_H + cap(f, size)) / 2, size, anchor="middle", cls=cls, delay=d)
        x += w + GAP
    return top + PILL_H


def frame(c):
    c.add(f'<rect x=".75" y=".75" width="{c.w - 1.5}" height="{c.h - 1.5}" rx="{c.rx - 0.75}" fill="none" '
          f'stroke="{c.color("ink")}" stroke-width="1.5"/>')


# ---- ヒーロー ----
def _cursor_points(font, text, x, y, size, start, per_char, ls=0):
    """1 字ずつ打つときの、カーソルの (秒, x, 上端の y)"""
    xs, width = font.advances(text, size, ls)
    rights = [xs[i + 1] - ls for i in range(len(text) - 1)] + [width]
    top = y - cap(font, size) - 4
    return [(start, x, top)] + [(start + i * per_char, x + r + 3, top) for i, r in enumerate(rights)]


def _cursor(c, points, h=34, blink=0.6):
    t0, t_end = points[0][0], points[-1][0]
    dur = t_end + blink - t0
    last = points[-1]

    def pct(t):
        return f"{(t - t0) / dur * 100:.2f}%"

    frames = [f"{pct(t)}{{transform:translate({n(x)}px,{n(y)}px);opacity:1}}" for t, x, y in points]
    frames += [f"{pct(t_end + blink * k / 4)}{{opacity:{k % 2}}}" for k in (1, 2, 3)]
    frames.append(f"100%{{transform:translate({n(last[1])}px,{n(last[2])}px);opacity:0}}")
    c.keyframes(f"@keyframes cursor{{{''.join(frames)}}}"
                f".cur{{animation:cursor {dur:.2f}s step-end {t0:.2f}s forwards}}")
    c.add(f'<rect class="cur" width="3" height="{h}" fill="{c.color("accent")}" opacity="0"/>')


def hero(theme, content, fonts):
    disp, s5, s7 = fonts["display"], fonts["sans500"], fonts["sans700"]
    c = Canvas(W, 0, theme, content["hero_alt"], fonts)

    y = 76
    rule(c, PAD, y - 11, 44, color="accent", h=3)
    c.text(content["kicker"], PAD + 60, y, 26, font="sans700", fill="muted", ls=3, cls="fade", delay=0.1)
    c.text(content["location"], W - PAD, y, 26, fill="muted", anchor="end", cls="fade", delay=0.2)

    # 名前: 輪郭を描いてから塗る。最後の行の後ろに差し色の点
    lines = content["name"]
    dot = disp.width(".", 1)
    size = min(150, *(INNER / (disp.width(line, 1) + (dot if i == len(lines) - 1 else 0))
                      for i, line in enumerate(lines)))
    y += 44 + cap(disp, size)
    t = 0.15
    for i, line in enumerate(lines):
        w = c.draw_text(line, PAD, y, size, start=t, stagger=0.06)
        t += len(line) * 0.06
        if i < len(lines) - 1:
            y += size * 0.92
    c.text(".", PAD + w, y, size, font="display", fill="accent", cls="fade", delay=2.0)

    y += 44
    rule(c, PAD, y, INNER, delay=1.3)

    # 肩書きと一言: 1 字ずつ打つ。カーソルは打つ位置について動き、最後に点滅して消える
    y += 70
    role = content["role"].upper()
    points = _cursor_points(s7, role, PAD, y, 30, 1.6, 0.05, ls=2)
    t = c.type_text(role, PAD, y, 30, font="sans700", start=1.6, per_char=0.05, ls=2) + 0.1
    for line in wrap(s5, content["tagline"], 28, INNER):
        y += 46
        points += _cursor_points(s5, line, PAD, y, 28, t, 0.01)
        t = c.type_text(line, PAD, y, 28, start=t, per_char=0.01)
    _cursor(c, points)

    y += 70
    c.text(" · ".join(content["stack"]), PAD, y, 26, fill="muted", cls="fade", delay=3.1)
    c.h = round(y + 52)
    return c.svg()


# ---- GitHub の数字 ----
def _tones(c):
    t = c.t
    return [t["accent"], t["ink"], t["muted"], mix(t["accent"], t["paper"], 0.5), mix(t["ink"], t["paper"], 0.7)]


def contributions_meta(stats):
    return f"{stats['total']:,} contributions in the last year"


def github_label(stats):
    """GitHub の数字の画像の説明（README の alt にも使う）"""
    langs = ", ".join(f"{x['name']} {x['share'] * 100:.1f}%" for x in stats["langs"])
    return (f"GitHub — {contributions_meta(stats)} / Top languages: {langs or 'none'} / "
            f"Commits in the last year {stats['commits']:,}, Pull requests in the last year {stats['prs']:,}, "
            f"Public repos {stats['repos']:,}, Stars {stats['stars']:,}")


def github(theme, stats, fonts):
    s5 = fonts["sans500"]
    meta = contributions_meta(stats)
    c = Canvas(W, 0, theme, github_label(stats), fonts)
    y = head(c, "GitHub", meta, 96)

    # 週ごとの棒（下から順に伸びる）
    top, chart_h = y + 40, 170
    base = top + chart_h
    weeks = stats["weeks"]
    gap = 4
    bw = (INNER - gap * (len(weeks) - 1)) / max(len(weeks), 1)
    peak = max(weeks, default=0)
    for i, v in enumerate(weeks):
        h = max(3, chart_h * v / peak if peak else 0)
        color = c.color("accent") if v else c.color("line")
        c.add(f'<rect x="{n(PAD + i * (bw + gap))}" y="{n(base - h)}" width="{bw:.2f}" height="{n(h)}" rx="1.5" '
              f'fill="{color}"{Canvas.motion("grow-y", 0.2 + i * 0.012)}/>')

    # 月の名前（その月の最初の週の下。前の名前と重なるときは出さない）
    next_x = PAD
    for i, d in enumerate(stats["week_starts"]):
        m, day = int(d[5:7]), int(d[8:10])
        x = PAD + i * (bw + gap)
        name = MONTHS[m - 1]
        w = s5.width(name, 26)
        if day <= 7 and x >= next_x and x + w <= W - PAD:
            c.text(name, x, base + 40, 26, fill="muted", cls="fade", delay=0.5)
            next_x = x + w + 8
    y = base + 40

    # 言語の割合（帯は左から広がる）
    if stats["langs"]:
        y += 44
        tones = _tones(c)
        x, parts = PAD, []
        for i, lang in enumerate(stats["langs"]):
            w = INNER * lang["share"]
            parts.append(f'<rect x="{n(x)}" y="{n(y)}" width="{max(w - 3, 1):.1f}" height="18" rx="2" '
                         f'fill="{tones[i]}"/>')
            x += w
        c.add(f'<g{Canvas.motion("grow-x", 0.7)}>{"".join(parts)}</g>')
        y += 18 + 52
        x = PAD
        for i, lang in enumerate(stats["langs"]):
            text = f"{lang['name']} {lang['share'] * 100:.1f}%"
            w = 22 + s5.width(text, 26)
            if x > PAD and x + w > W - PAD:
                x, y = PAD, y + 42
            c.add(f'<circle cx="{n(x + 7)}" cy="{n(y - 9)}" r="7" fill="{tones[i]}"{Canvas.motion("fade", 0.9)}/>')
            c.text(text, x + 22, y, 26, cls="fade", delay=0.9)
            x += w + 32

    # 4 つの数
    y += 84
    cols = [("Commits (1y)", stats["commits"]), ("PRs (1y)", stats["prs"]),
            ("Public repos", stats["repos"]), ("Stars", stats["stars"])]
    colw = INNER / len(cols)
    for i, (name, value) in enumerate(cols):
        x = PAD + i * colw
        text = f"{value:,}"
        c.text(text, x, y, fit(fonts["display"], text, colw - 16, 44), font="display", cls="rise", delay=1.0 + i * 0.08)
        c.text(name, x, y + 40, 26, fill="muted", cls="fade", delay=1.1 + i * 0.08)
    c.h = round(y + 40 + 44)
    return c.svg()


# ---- 見出し・作品・技術・ボタン・フッター ----
def section_head(theme, title, meta, fonts):
    c = Canvas(W, 0, theme, f"{title} — {meta}" if meta else title, fonts)
    c.h = round(head(c, title, meta, 92) + 30)
    return c.svg()


def project_tile(theme, project, index, fonts):
    s5, s7 = fonts["sans500"], fonts["sans700"]
    c = Canvas(W, 0, theme, project.get("alt") or f"{project['name']} — {project['description']}", fonts)

    y = 76
    num_w = c.text(f"{index:02d}", PAD, y, 30, font="display", fill="accent", cls="fade", delay=0)
    right = W - PAD
    status = project.get("status")
    if status:
        text = status.upper()
        tw = s7.width(text, 26, ls=1.5)
        pw = tw + 2 * PILL_PAD + 20
        px, top = W - PAD - pw, y - 33
        c.add(f'<g{Canvas.motion("fade", 0.3)}><rect x="{n(px)}" y="{n(top)}" width="{n(pw)}" height="{PILL_H}" '
              f'rx="{PILL_H / 2}" fill="none" stroke="{c.color("ink")}" stroke-width="1.5"/>'
              f'<circle cx="{n(px + PILL_PAD + 6)}" cy="{n(top + PILL_H / 2)}" r="6" fill="{c.color("accent")}"/></g>')
        c.text(text, px + PILL_PAD + 20, top + (PILL_H + cap(s7, 26)) / 2, 26, font="sans700", ls=1.5,
               cls="fade", delay=0.3)
        right = px
    lx = PAD + num_w + 20
    rule(c, lx, y - 11, right - 20 - lx, color="line", delay=0.1)

    y += 66
    c.text(project["name"], PAD, y, fit(s7, project["name"], INNER, 40), font="sans700", cls="rise", delay=0.15)
    y += 42
    c.text(project["category"], PAD, y, 26, fill="muted", cls="fade", delay=0.3)
    y += 14
    for line in wrap(s5, project["description"], 28, INNER):
        y += 40
        c.text(line, PAD, y, 28, cls="fade", delay=0.4)
    bottom = pills(c, project["tech"], PAD, y + 30, W - PAD, delay0=0.55, step=0.06)
    c.h = round(bottom + 44)
    frame(c)
    return c.svg()


def skills_label(rows):
    return "Tech Stack — " + " / ".join(f"{name}: {', '.join(items)}" for name, items in rows)


def skills(theme, rows, fonts):
    c = Canvas(W, 0, theme, skills_label(rows), fonts)
    y = head(c, "Tech Stack", "", 92) + 36
    k = 0
    for name, items in rows:
        c.text(name, PAD, y + (PILL_H + cap(fonts["display"], 30)) / 2, 30, font="display",
               cls="fade", delay=0.2 + k * 0.04)
        y = pills(c, items, PAD + 150, y, W - PAD, delay0=0.25 + k * 0.04, step=0.04) + 22
        k += len(items)
    c.h = round(y + 26)
    return c.svg()


def button(theme, label, fonts):
    s7 = fonts["sans700"]
    text, size, h = f"{label} ↗", 30, 88
    w = round(s7.width(text, size) + 2 * 40)
    c = Canvas(w, h, theme, label, fonts, rx=h // 2)
    frame(c)
    c.text(text, w / 2, (h + cap(s7, size)) / 2, size, font="sans700", anchor="middle")
    return c.svg()


def footer(theme, content, fonts):
    disp = fonts["display"]
    lines, url = content["footer"]["lines"], content["footer"]["url"]
    c = Canvas(W, 0, theme, f"{' '.join(lines)} — {url}", fonts)
    size = min(110, *(INNER / disp.width(line, 1) for line in lines))
    y = 64 + cap(disp, size)
    for i, line in enumerate(lines):
        body, dot = (line[:-1], ".") if line.endswith(".") else (line, "")
        w = c.text(body, PAD, y, size, font="display", cls="rise", delay=i * 0.12)
        if dot:
            c.text(dot, PAD + w, y, size, font="display", fill="accent", cls="rise", delay=i * 0.12)
        y += size * 0.95
    rule(c, PAD, y, INNER, delay=0.3)
    y += 60
    c.text(f"{url} ↗", W - PAD, y, 26, font="sans700", anchor="end", cls="fade", delay=0.5)
    c.h = round(y + 44)
    return c.svg()
