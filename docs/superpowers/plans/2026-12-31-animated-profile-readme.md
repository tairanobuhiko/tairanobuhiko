# アニメーション入り GitHub プロフィール README 実装計画

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** README を、ポートフォリオサイトと同じ色・字体の自作アニメーション SVG で組み直し、毎日 Actions で作り直す。

**Architecture:** 字の形は手元で 1 回だけ `profile/glyphs.json` に抜き出す。`scripts/` の標準ライブラリだけの Python が、GitHub の GraphQL から数字を読む。そこから `assets/` の SVG を一時フォルダーに作り、確認が通ってから入れ替える。最後に README の目印の間（`BUILD:TOP` と `BUILD:BOTTOM`）を書き換える。

**Tech Stack:** Python 3（標準ライブラリ、unittest）、fonttools と uharfbuzz（字の抜き出しだけ。`uv run --with` で使う）、GitHub Actions、ヘッドレス Chrome（目で確かめる用）

**Spec:** `docs/superpowers/specs/2026-12-31-animated-profile-readme-design.md`

## Global Constraints

- 画像の幅は 880。字の大きさは 26 以上。1 枚 80KB 以下
- 色: ライトは背景 `#f4f1ea`・文字 `#111111`・差し色 `#ff4d2e`・弱い文字 `#6b675f`。ダークは背景 `#111111`・文字 `#f4f1ea`・差し色 `#ff4d2e`。線は文字色の 22%
- ダークの弱い文字は、背景との明るさの差を 4.5:1 以上にする
- 字体: 名前と見出しは Archivo Black、本文と数字は Inter の 500 と 700
- 動きはすべて `@media (prefers-reduced-motion: no-preference)` の中に書く。外側は完成した絵にする
- 動きは 1 回だけでループしない。ヒーローは 4 秒以内、ほかは 2 秒以内に止まる
- 動かすのは opacity、transform、stroke-dashoffset（と塗りの濃さ）だけ
- 画像の中の字は英語。日本語は README の本文と alt に書く
- 生成スクリプト（`scripts/build_profile.py` とその部品）は標準ライブラリだけで書く
- データは `GITHUB_TOKEN` で読める公開データだけを使う
- 除く言語の初期値は `["Visual Basic 6.0"]`
- コミットとプッシュはユーザーが行う。各タスクの終わりには、コミットせずにコミット案を書き残す
- テストの中身と結果は `~/.claude/test_result/` に残す

## Review Focus

- 作品の説明や技術の札が長くて 1 行に入らない → 折り返し、カードの高さを伸ばす。どの字も幅 880 からはみ出さない（Task 4 のテスト `test_長い説明でも幅からはみ出さない`）
- 数字の桁が増える（例: 貢献が 12,345 件）→ 見出し横の字が枠に収まる（Task 4 `test_大きな数でも見出しに収まる`）
- 年明けなどで貢献が全部 0、言語が 0〜4 個 → 0 で割らずに描ける（Task 3 `test_貢献も言語もないときも集計できる`、Task 4 `test_空のデータでも描ける`）
- `content.json` に字の形がない字（日本語、`é` など）が入る → どの字が足りないかを書いたエラーで止まり、何も書き換えない（Task 2 `test_ない字はその字を書いて止まる`）
- GraphQL が HTTP 200 で `errors` を返す、リポジトリが 100 を超える → エラーで止まる、続きのページも読む（Task 3 `test_GraphQLのエラーで止まる`、`test_続きのページも読む`）

---

### Task 1: フォントから字の形を抜き出す

**Files:**
- Create: `scripts/extract_glyphs.py`（手元専用。fonttools と uharfbuzz を使う）
- Create: `profile/glyphs.json`、`profile/OFL-ArchivoBlack.txt`、`profile/OFL-Inter.txt`
- Test: `tests/test_glyphs.py`

**Interfaces:**
- Produces: `profile/glyphs.json` の形
  `{"display"|"sans500"|"sans700": {"upm": int, "ascent": int, "glyphs": {字: {"d": str, "w": int}}, "kern": {"AV": int}}}`
  - `d` は SVG の向き（y を反転済み、基準線が y=0）、整数に丸める
  - `kern` は 0 でない組だけ入れる

- [ ] **Step 1: フォントを取ってくる** — `https://raw.githubusercontent.com/google/fonts/main/ofl/archivoblack/ArchivoBlack-Regular.ttf` と `ofl/inter/Inter[opsz,wght].ttf`、それぞれの `OFL.txt` を、作業用フォルダーに curl で取る。ライセンスの文面は `profile/` に置く
- [ ] **Step 2: 失敗するテストを書く** — `tests/test_glyphs.py`
  - `test_3つの字体がある`: キーが `display`、`sans500`、`sans700`
  - `test_英数字と記号がそろっている`: どの字体にも `chr(0x20)〜chr(0x7e)` がある。`sans500` と `sans700` には `·`、`—`、`↗`、`’` もある
  - `test_形は数字とコマンドだけ`: `d` が正規表現 `^[MLQCZ0-9 \-]*$` に合う
- [ ] **Step 3: テストが失敗するのを確かめる** — `python3 -m unittest tests.test_glyphs -v` → FAIL（ファイルがない）
- [ ] **Step 4: `extract_glyphs.py` を書く** — 使い方は `uv run --with fonttools --with uharfbuzz python3 scripts/extract_glyphs.py --display FILE --sans FILE --out profile/glyphs.json`
  - Inter は `fontTools.varLib.instancer.instantiateVariableFont` で `wght=500` と `700`、`opsz=14` に固定する
  - 形は `SVGPathPen` と `TransformPen((1,0,0,-1,0,0))` で取る
  - 詰めは、uharfbuzz で 2 字を組んだ幅から、それぞれの幅の和を引いて出す。対象は ASCII の組
- [ ] **Step 5: 抜き出してテストを通す** — 上のコマンドを流す → `python3 -m unittest tests.test_glyphs -v` → PASS。`glyphs.json` は 300KB 以下
- [ ] **Step 6: コミット案を書き残す** — `feat: プロフィール画像用に字の形を抜き出す`

### Task 2: SVG を組む部品（字、色、動き）

**Files:**
- Create: `scripts/svgkit.py`
- Test: `tests/test_svgkit.py`

**Interfaces:**
- Consumes: `profile/glyphs.json`（Task 1）
- Produces:
  - `THEMES: dict[str, dict[str, str]]`。キーは `"light"` と `"dark"`。中のキーは `paper`、`ink`、`accent`、`muted`、`line`
  - `class GlyphError(Exception)`
  - `class Font`: `Font(data: dict)`、`width(text: str, size: float, ls: float = 0) -> float`。字がなければ `GlyphError(f"字の形がありません: {ch!r}")`
  - `load_fonts(path: str) -> dict[str, Font]`
  - `wrap(font: Font, text: str, size: float, max_w: float) -> list[str]`。空白で折り返す
  - `class Canvas`:
    - `Canvas(w: int, h: int, theme: str, label: str, fonts: dict[str, Font])`
    - `text(s, x, y, size, font="sans500", fill="ink", ls=0, anchor="start", cls=None, delay=None) -> float`。描いた幅を返す。`fill` はテーマのキーか色。`cls` と `delay` は動きのクラスと開始秒
    - `type_text(s, x, y, size, font, fill, start: float, per_char: float) -> float`。1 字ずつ現れる。最後の秒を返す
    - `add(*parts: str)`
    - `keyframes(css: str)`
    - `svg() -> str`
  - 動きのクラス: `fade`、`rise`、`grow-x`、`grow-y`、`draw`、`show`（`show` は 1 字ずつ打つとき用）。どれも `@media (prefers-reduced-motion: no-preference)` の中にだけ書く

- [ ] **Step 1: 失敗するテストを書く** — `tests/test_svgkit.py`
  - `test_幅は字の幅と詰めの和`: `width("AV", 100)` == `(w["A"] + w["V"] + kern["AV"]) * 100 / upm`
  - `test_ない字はその字を書いて止まる`: `width("あ", 10)` が `GlyphError` を出し、メッセージに `'あ'` を含む
  - `test_折り返しは幅に収まる`: 長い英文を `wrap(max_w=400)` すると、どの行の幅も 400 以下で、つなぐと元の文になる
  - `test_XMLとして読める`: `ET.fromstring(c.svg())` が通り、`role="img"` と `aria-label` がある
  - `test_動きは条件の中だけ`: `<style>` から `@media (prefers-reduced-motion: no-preference){...}` を取り除くと、`animation` という語が残らない
  - `test_使った字だけを埋め込む`: `"AB"` を描くと、`<path id=` で始まる定義がちょうど 2 つになる
  - `test_ダークの弱い文字は明るさの差が4.5以上`: `THEMES["dark"]["muted"]` と `paper` の明るさの比（WCAG の式）が 4.5 以上
- [ ] **Step 2: テストが失敗するのを確かめる** — `python3 -m unittest tests.test_svgkit -v` → FAIL（`svgkit` がない）
- [ ] **Step 3: `svgkit.py` を書く**
  - 字は `<defs>` に `<path id="{font}-{コード}">` を 1 回だけ置く
  - 1 回の描画は `<g transform="translate(x,y) scale(size/upm)">` の中に `<use href="#..." x="字送り"/>` を並べる
  - `type_text` は字ごとに `class="show" style="animation-delay:..s"` を付ける
- [ ] **Step 4: テストを通す** — `python3 -m unittest tests.test_svgkit -v` → PASS
- [ ] **Step 5: コミット案を書き残す** — `feat: 字の形で SVG を組む部品を追加`

### Task 3: GitHub の数字を読んで集計する

**Files:**
- Create: `scripts/profile_data.py`
- Create: `tests/fixtures/github_pages.json`（作り物のデータ。GraphQL の応答 2 ページぶん）
- Test: `tests/test_profile_data.py`

**Interfaces:**
- Produces:
  - `class Stop(Exception)`
  - `fetch(login: str, token: str) -> list[dict]`。GraphQL の `data` をページごとに並べて返す
    - `user.contributionsCollection { totalCommitContributions totalPullRequestContributions contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } } }`
    - `user.repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100, after: $after) { totalCount pageInfo { hasNextPage endCursor } nodes { stargazerCount languages(first: 20) { edges { size node { name } } } } }`
    - `urllib.request` で送る。`errors` があれば `Stop`
  - `summarize(pages: list[dict], exclude: list[str]) -> dict`
    - 返すキー: `total`、`weeks`（週ごとの合計の `list[int]`）、`week_starts`（`list[str]`）、`commits`、`prs`、`repos`、`stars`、`langs`
    - `langs` は `[{"name": str, "share": float}]`。上位 5 つで、割合の合計は 1

- [ ] **Step 1: 失敗するテストを書く** — `tests/test_profile_data.py`（通信はしない。`fetch` は `urllib.request.urlopen` を差し替えて試す）
  - `test_除く言語を外して上位5つの割合を出す`: 作り物のデータには言語が 7 つあり、`Visual Basic 6.0` が 1 位
    - これを除いて上位 5 つになる
    - 割合の合計が 1（小数 6 桁で比べる）
    - 大きい順に並ぶ
  - `test_2ページ分のstarとリポジトリを足す`: `repos` と `stars` が 2 ページの和
  - `test_週ごとの合計`: `len(weeks) == 53`、`sum(weeks) == total`
  - `test_貢献も言語もないときも集計できる`: 0 件のデータで、`langs == []`、`total == 0`
  - `test_GraphQLのエラーで止まる`: 応答 `{"errors":[{"message":"x"}]}` で `Stop`
  - `test_続きのページも読む`: 1 ページ目が `hasNextPage: true` なら、2 回目の問い合わせに `after` が付く
- [ ] **Step 2: テストが失敗するのを確かめる** — `python3 -m unittest tests.test_profile_data -v` → FAIL
- [ ] **Step 3: `profile_data.py` を書く** — トークンがなければ `Stop("GITHUB_TOKEN がありません（手元では --data を使う）")`
- [ ] **Step 4: テストを通す** — `python3 -m unittest tests.test_profile_data -v` → PASS
- [ ] **Step 5: コミット案を書き残す** — `feat: GitHub の公開データを読んで集計する`

### Task 4: 画像を描く（ヒーロー、数字、見出し、作品カード、技術、ボタン、フッター）

**Files:**
- Create: `scripts/profile_cards.py`
- Create: `profile/content.json`
- Test: `tests/test_profile_cards.py`

**Interfaces:**
- Consumes: `Canvas`、`Font`、`wrap`、`THEMES`（Task 2）。`summarize` の戻り値（Task 3）
- Produces: どれも `-> str`（SVG）。`theme` は `"light"` か `"dark"`
  - `hero(theme, content, fonts)`
  - `github(theme, stats, fonts)`
  - `section_head(theme, title: str, meta: str, fonts)`
  - `project_tile(theme, project: dict, index: int, fonts)`
  - `skills(theme, rows: list, fonts)`
  - `button(theme, label: str, fonts)`
  - `footer(theme, content, fonts)`
- `profile/content.json` のキー
  - `login`、`name`（`["NOBUHIKO", "TAIRA"]`）、`role`（`"Web Engineer"`）、`tagline`、`stack`、`location`、`hero_alt`
  - `links`（`portfolio`、`zenn`、`x`）、`exclude_languages`、`projects`、`skills`、`footer`
  - `projects` の 1 件のキーは `name`、`url`、`category`、`status`、`description`、`tech`、`app_url`（任意）
  - 文言は設計書の「README の並び」の表と文をそのまま使う

- [ ] **Step 1: 失敗するテストを書く** — `tests/test_profile_cards.py`
  - `test_全部の画像がXMLで80KB以下`: 作り物の stats と `content.json` で、7 種類 × 2 テーマを描く。どれも `ET.fromstring` が通り、`len(svg.encode()) <= 80_000`
  - `test_字は26以上`: 描いた `scale(...)` から字の大きさを出し、どれも 26 以上
  - `test_長い説明でも幅からはみ出さない`: 説明が 300 字、札が 12 個の作品を描く。`<g transform="translate(x,` の x と描いた幅の和が 880 以下で、高さが普通のカードより大きい
  - `test_大きな数でも見出しに収まる`: `total=12345` で、見出し横の字の右端が 880 − 余白以下
  - `test_空のデータでも描ける`: 週が全部 0、`langs=[]` で `github()` が例外を出さない
  - `test_ダークとライトで色が違う`: 同じ画像の 2 つのテーマで、背景の色が `#f4f1ea` と `#111111`
- [ ] **Step 2: テストが失敗するのを確かめる** — `python3 -m unittest tests.test_profile_cards -v` → FAIL
- [ ] **Step 3: `content.json` と `profile_cards.py` を書く**
  - ヒーロー
    - 上に、差し色の短い線と、`HELLO, I'M` の小さな字を置く
    - 名前は 2 行で、2 行目の後ろに差し色の `.` を付ける。輪郭を描いてから塗る
    - その下に横線が伸び、`WEB ENGINEER` と一言が 1 字ずつ打たれる。カーソルは打つ位置について動き、最後に数回点滅して消える
    - 下の行の左に技術、右に `Based in Japan` を置く
  - 数字: 週の棒は下から順に伸びる。言語の帯は左から広がる。その下に 4 つの数を並べる
  - 作品カード: 1.5 の線の枠で、番号は差し色にする。状態が `Live` か `In use` なら、差し色の点を付ける。技術の札は丸い枠で、入らなければ折り返す
  - 技術: 行の見出しの右に札を並べ、入らなければ折り返す
  - ボタン: 丸い枠の中に、名前と `↗` を入れる
  - フッター: `Let's build` と `something.` を大きく描き、URL を添える
- [ ] **Step 4: テストを通す** — `python3 -m unittest tests.test_profile_cards -v` → PASS
- [ ] **Step 5: 目で確かめる** — 作業用フォルダーに、全部の画像を `<img>` で並べた HTML を作る
  - Chrome で `--headless --screenshot --virtual-time-budget=6000` を使い、ライトとダークの両方を撮る。動きが終わった状態になる
  - 動きの途中（`--virtual-time-budget=800`）も撮る
  - はみ出し、重なり、読みにくい色がないかを見る
- [ ] **Step 6: コミット案を書き残す** — `feat: プロフィールの各画像を描く`

### Task 5: 全部を作って入れ替え、README を書き換える

**Files:**
- Create: `scripts/build_profile.py`
- Modify: `README.md`（新しい並びにして、目印 `<!-- BUILD:TOP:START -->`、`<!-- BUILD:TOP:END -->`、`<!-- BUILD:BOTTOM:START -->`、`<!-- BUILD:BOTTOM:END -->` を置く。`ZENN` の目印はそのまま）
- Create: `assets/*.svg`（作った物）
- Test: `tests/test_build_profile.py`

**Interfaces:**
- Consumes: Task 2〜4 の全部
- Produces:
  - `render_all(content, stats, fonts) -> dict[str, str]`。ファイル名から SVG
    - 名前は `hero-`、`github-`、`projects-`、`project-01-` など、`writing-`、`skills-`、`button-portfolio-`、`button-zenn-`、`button-x-`、`footer-` の後に `{dark,light}.svg`
  - `readme_blocks(content, stats) -> dict[str, str]`。`"TOP"` と `"BOTTOM"` の Markdown
    - 画像は `<picture>` でダークとライトを出し分ける
    - GitHub の数字の alt には数を全部書く
    - アプリのある作品は、カードの下に `アプリを開く` のリンクを置く
  - `replace_block(readme: str, name: str, body: str) -> str`。目印がなければ `ValueError`
  - `publish(files: dict[str, str], assets_dir: str) -> None`。一時フォルダーに全部書いてから入れ替え、もう作らない古い生成物を消す
  - `main(argv)`。`--data FILE` があれば、取得の代わりにそのファイルを読む

- [ ] **Step 1: 失敗するテストを書く** — `tests/test_build_profile.py`
  - `test_目印の間だけを書き換える`: TOP と BOTTOM を書き換える。ZENN の間と、目印の外の日本語の一言は変わらない
  - `test_目印がなければエラー`: `ValueError`
  - `test_データが欠けたら何も書き換えない`: 一時の `assets/` と README を置く。壊れた `--data` で `main` を動かすとエラーになり、ファイルの中身と更新時刻が変わらない
  - `test_古い生成物を消す`: `project-04-light.svg` があり、作品が 3 件のときに消える。`icon` のような手で置いた物は残る
  - `test_READMEは両方のテーマを指す`: TOP の中で、どの画像も `-dark.svg` と `-light.svg` の対で出てくる
- [ ] **Step 2: テストが失敗するのを確かめる** — `python3 -m unittest tests.test_build_profile -v` → FAIL
- [ ] **Step 3: `build_profile.py` を書き、README を新しい並びに書き換える**
  - README の目印の外には、日本語の一言「お仕事のご相談や技術の雑談は、X の DM からお気軽にどうぞ。」と閲覧数カウンターを残す
- [ ] **Step 4: テストを通す** — `python3 -m unittest discover -s tests -v` → 全部 PASS
- [ ] **Step 5: 作り物のデータで assets を作る** — `python3 scripts/build_profile.py --data tests/fixtures/github_pages.json`
  - 手元の個人トークンは使わない（非公開の言語が混ざるため）
  - 本物の数字は、push で動く初回の Actions が入れ直す
- [ ] **Step 6: コミット案を書き残す** — `feat: プロフィール画像を作って README を組み直す`

### Task 6: 毎日の更新を 1 本のワークフローにまとめる

**Files:**
- Create: `.github/workflows/profile.yml`
- Delete: `.github/workflows/zenn.yml`

- [ ] **Step 1: `profile.yml` を書く**
  - 起動: `cron: "17 0 * * *"`、`workflow_dispatch`、main への push（パスは `profile/**`、`scripts/**`、`.github/workflows/profile.yml`）
  - `permissions: contents: write`、`concurrency: group: profile-update`
  - checkout は今と同じ `actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1`
  - 順番: テスト → `python3 scripts/update_zenn.py` → `python3 scripts/build_profile.py`（`GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}`）→ `git status --porcelain -- README.md assets` が空でなければ、bot でコミットし、`git pull --rebase` してから push
- [ ] **Step 2: 書き方を確かめる** — `ruby -ryaml -e 'YAML.load_file(".github/workflows/profile.yml")'` がエラーなしで終わる
- [ ] **Step 3: テスト結果を残す** — `~/.claude/test_result/` に、テストの一覧と `unittest` の出力を保存する
- [ ] **Step 4: コミット案を書き残す** — `ci: Zenn の更新と画像の作り直しを 1 本のワークフローにまとめる`
- [ ] **Step 5: 初回の確認をユーザーに頼む** — push 後、Actions を手動で動かす。できた画像の貢献数が、プロフィールの表示（2026-12-31 時点で 1,117）と同じかを見る
