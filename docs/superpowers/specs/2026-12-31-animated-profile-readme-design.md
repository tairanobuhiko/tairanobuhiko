# アニメーション入りの GitHub プロフィール README 設計

## 目的

- プロフィールを見に来た人（採用の担当者、仕事を相談したい人、エンジニア仲間）に、最初の数秒で「この人は作れる」と伝える
- 色と字体をポートフォリオサイト（tairanobuhiko.com）とそろえ、同じ人のページだと分かるようにする
- 外部の統計サービスに頼るのをやめ、相手のサービスが止まっても画像が欠けないようにする

参考にしたのは https://github.com/4ltena のプロフィール。自作の SVG 画像を縦に並べ、画像の中の CSS アニメーションで動きを付け、毎日 GitHub Actions で作り直している。

## やること

- README を、自作の SVG 画像で組み直す。Zenn の記事リスト本体と閲覧数カウンターだけは、今の形のまま残す
- 画像はダークモード用とライトモード用の 2 枚ずつ作り、`<picture>` で出し分ける
- 画像は毎日 GitHub Actions で作り直す。今の Zenn の記事一覧の更新も、同じワークフローにまとめる

## やらないこと

- 画像の中に日本語を描くこと（ユーザーが「英語中心」を選んだ）。日本語の説明は README の本文と画像の alt に残す
- 閲覧数を自前で数えること（数えるサーバーが要る）
- 参考プロフィールのコード、並べ方、色、字体を写すこと（参考のリポジトリにはライセンスがない）

## 失敗とみなすこと（動いていても失敗）

- スマホで字が小さすぎて読めない
- 動きがうるさい。ずっとループする、終わるまで長い
- 動きを減らす設定にしている人に、途中の状態や空の画像が見える
- 毎日の自動更新が途中で失敗して、壊れた画像や空の欄が README に出る
- 画像が重くて表示が遅い

## 決まっている条件

- GitHub は README の SVG を `<img>` として表示する。中の JavaScript は動かず、外部のフォントや画像も読めない。CSS アニメーションは動く
  - 根拠: MDN「SVG as an image」の「Restrictions」 https://developer.mozilla.org/en-US/docs/Web/SVG/Guides/SVG_as_an_image#restrictions
  - このため、字は文字の形（アウトライン）を SVG に埋め込んで描く
- ダークとライトの出し分けは `<picture>` と `prefers-color-scheme` で行う
  - 根拠: GitHub Docs「Basic writing and formatting syntax」の「The picture element」 https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax#the-picture-element
- データは Actions の `GITHUB_TOKEN` で読める公開データだけを使う。個人のトークンは使わない（非公開リポジトリの名前や言語が混ざるため）
- 生成スクリプトは Python の標準ライブラリだけで書く（今の `scripts/update_zenn.py` と同じ）。フォントから字の形を抜き出す作業だけは、手元で 1 回 fonttools を使う
- コミットとプッシュはユーザーが自分で行う。Claude はコミットの分け方とメッセージを示す

## 作り方の比較

| 案 | 中身 | 良い点 | 弱い点 |
|---|---|---|---|
| A（採用） | Python の標準ライブラリで SVG を組み立てる。字の形は前もって JSON に抜き出す | 今の Zenn 更新と同じ書き方で、Actions に道具を足さない。字の幅を測れるので、数字の桁が増えても並びを合わせられる | 並べる位置を自分で計算する手間がある |
| B | Node.js の satori で HTML と CSS から SVG を作る | 並べ方が楽 | できる SVG の中身を細かく指定しにくく、1 文字ずつ打つ動きや線で書く動きを足しにくい。npm の依存が増える |
| C | デザインツールで描いた SVG に数字だけ差し込む | 見た目を自由に描ける | 直すたびにツールが要る。数字の幅に合わせて並びを変えられない |

ユーザーは作り方を任せてくれたので、Claude が A を選んだ。

## 見た目

### 色（ポートフォリオサイトの `css/style.css` と同じ）

| 役 | ライト | ダーク |
|---|---|---|
| 背景 | `#f4f1ea`（生成り） | `#111111` |
| 文字 | `#111111` | `#f4f1ea` |
| 差し色 | `#ff4d2e`（朱色） | `#ff4d2e` |
| 弱い文字 | `#6b675f` | 作る人が決める（背景との明るさの差 4.5:1 以上） |
| 線 | 文字色を 22% の濃さ | 文字色を 22% の濃さ |

### 字体

- 名前と見出し: Archivo Black（OFL）
- 本文と数字: Inter の太さ 500 と 700（OFL）
- 入手先は Google Fonts のリポジトリ（https://github.com/google/fonts の `ofl/archivoblack` と `ofl/inter`）。ライセンスの文面もリポジトリに入れる

### 大きさ

- 画像の幅は 880。スマホでは README の幅が約 340px なので、約 0.39 倍に縮む
- 縮んでも 10px 以上で読めるよう、字は 26 以上にする
- 1 枚 80KB 以下

## README の並び（上から）

1. **ヒーロー**: 押すとポートフォリオサイトが開く
2. **GitHub の数字**
3. **Projects**: 見出しの画像と、作品カード 3 枚
4. **Writing**: 見出しの画像（押すと Zenn が開く）と、今の Zenn 記事リスト（`<!-- ZENN:START -->` と `<!-- ZENN:END -->` の間、文字のまま）
5. **Tech Stack**
6. **連絡先**: ボタン画像 3 つ（Portfolio、Zenn、X）、日本語の一言「お仕事のご相談や技術の雑談は、X の DM からお気軽にどうぞ。」（本文の文字）、閲覧数カウンター（今のまま）

外す物は、About Me のコード、外部の統計カード 3 枚、skillicons の画像、shields のバッジ、Zenn のバッジ、波の画像。

### 1. ヒーロー

- 名前「NOBUHIKO TAIRA」を Archivo Black で大きく描く。まず輪郭の線が書かれていき、そのあと塗りが現れる
- 名前の下に、差し色の線が左から伸びる
- 「Web Engineer」が 1 文字ずつ打ち出される。カーソルは数回点滅して止まる
- 一言を打ち出す: 「I build web apps with Rails and TypeScript that solve everyday problems for the people around me.」
- 最後に、よく使う技術の行（Rails · TypeScript · Hono · Cloudflare Workers）と「Japan」が現れる
- alt は日本語にする: 「平 伸彦 / Nobuhiko Taira — Web エンジニア。Rails と TypeScript で、身近な人の「困った」を解決する Web アプリを作っています。」

### 2. GitHub の数字

- 見出し「GitHub」の横に「N contributions in the last year」
- 1 年分の貢献を週ごとの棒グラフ（約 53 本）にする。棒は左から順に下から伸びる
- 言語の割合: 上位 5 つを 1 本の帯にする。帯は左から広がる。言語名と割合（%）を並べる
- 数字の行: Commits（この 1 年）、Pull requests（この 1 年）、Public repos、Stars
- alt に数字を全部書く

### 3. Projects

- 見出しの画像「Projects」
- 作品カードは 1 作品 1 枚の画像で、全幅に縦に並べる。押すとリポジトリが開く
- カードに描く物: 番号（01 など）、名前、種類、英語の一行説明、状態（In use や Live）、技術の札
- 動いているアプリがある作品は、カードのすぐ下に文字のリンク「アプリを開く」を置く
- 動きは、名前の下の線が伸び、技術の札が順に現れる
- 中身（今の README の 3 作品）:

| 番号 | 名前 | 種類 | 一行説明（英語） | 状態 | 技術 | リンク |
|---|---|---|---|---|---|---|
| 01 | minibasket-team-manager | Web system | Team manager used by a youth basketball club: duty rosters, absence notices, attendance and push notifications | In use | TypeScript, Hono, Cloudflare Workers, Cloudflare D1, Vitest | リポジトリ |
| 02 | word_chain_image_generator | Web app | Type shiritori words in romaji and get an image for each one | Live | Ruby, Rails 8, Tailwind CSS, PostgreSQL | リポジトリ、アプリ |
| 03 | portfolio-site | Website | Works and career, built with plain HTML, CSS and JavaScript | Live | HTML, CSS, JavaScript | リポジトリ、サイト |

- 英語の説明は Claude の訳。ユーザーが見て直す

### 4. Writing

- 見出しの画像「Writing」と「zenn.dev/no215」
- その下は、今の Zenn の記事リスト（毎日更新）をそのまま使う

### 5. Tech Stack

- 3 行。各行の見出しと、技術名の札を並べる。札は順に現れる
  - Daily: TypeScript, React, Next.js, Ruby, Rails, Tailwind CSS, Cloudflare Workers
  - Used: Angular, C#, .NET, Python, MySQL, PostgreSQL, Docker, Vercel
  - Tools: Git, GitHub, GitHub Actions, Vitest, VS Code, Claude Code
- 札が 1 行に入らなければ折り返す

### 6. 連絡先

- ボタン画像 3 つ（Portfolio、Zenn、X）。ポートフォリオサイトのボタンと同じく、丸い角の枠に字を入れる。ロゴは使わない
- フッターの画像: 「Let's build something.」と、サイトの URL

## 動きの決まり

- 動きはすべて `@media (prefers-reduced-motion: no-preference)` の中に書く。設定がなければ、完成した絵がそのまま見える
  - 根拠: MDN「prefers-reduced-motion」 https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-reduced-motion
- 動きは読み込んだときに 1 回だけで、ループしない。ヒーローは 4 秒以内、ほかは 2 秒以内に止まる
- 動かすのは、濃さ（opacity）、伸び縮み（transform）、線の描き（stroke-dashoffset）だけにする

## データ

- GitHub の GraphQL API に `GITHUB_TOKEN` を付けて読む
  - 1 年の貢献: `user.contributionsCollection.contributionCalendar`（週ごと・日ごとの数と合計）
  - この 1 年のコミット数と PR 数: `totalCommitContributions`、`totalPullRequestContributions`
  - リポジトリ: `repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC)` の数、star の合計、言語ごとの大きさ
- 言語の割合は、全リポジトリの言語ごとの大きさを足し、除く言語を引いてから上位 5 つで割合を出す
  - 除く言語は `profile/content.json` に書く。はじめは「Visual Basic 6.0」（Docker のリポジトリが誤判定されている）
- 2026-12-31 に手元で確かめた値: 1 年の貢献 1,117（公開プロフィールの表示と同じ）
  - 非公開の分も件数だけ入っている
  - Actions の `GITHUB_TOKEN` でも同じ数になるかは、初回の実行で確かめる
- どれか 1 つでも読めなければ、何も書き換えずに止まる（前日の画像が残る）

## ファイル

| 場所 | 中身 |
|---|---|
| `scripts/build_profile.py` | 画像と README の生成部分を作る（標準ライブラリだけ） |
| `scripts/extract_glyphs.py` | フォントから字の形を抜き出す（手元で 1 回、`uv run --with fonttools` で動かす） |
| `profile/content.json` | 名前、一言、作品、技術、リンク、除く言語 |
| `profile/glyphs.json` | 字の形（英数字と使う記号。Archivo Black、Inter 500、Inter 700） |
| `profile/OFL-ArchivoBlack.txt`、`profile/OFL-Inter.txt` | フォントのライセンス |
| `assets/*-dark.svg`、`assets/*-light.svg` | 作った画像 |
| `tests/test_build_profile.py` | テスト |
| `.github/workflows/profile.yml` | 毎日の更新（今の `zenn.yml` を置き換える） |

- README の作品カードの部分は、`profile/content.json` から作る（`<!-- PROJECTS:START -->` と `<!-- PROJECTS:END -->` の間）。作品を足すときは JSON を直すだけで済む
- 画像はいったん別のフォルダーに全部作り、確認が全部通ってから入れ替える

## 毎日の更新

- 起動するとき: 毎日 日本時間 9:17、手動、`profile/` か `scripts/` を直して main に push したとき
- 順番: テスト → Zenn の記事一覧 → 画像の作り直し → 変化があればコミットしてプッシュ
- コミットするのは github-actions[bot] なので、ユーザーの貢献数は増えない

## テスト

- unittest で確かめる:
  - 字の幅の計算と折り返し
  - SVG が XML として正しい
  - どの SVG も動きが reduced-motion の条件の中にある
  - 1 枚 80KB 以下
  - 言語の集計（除く言語、上位 5 つ、割合の合計が 100%）
  - README の目印の間だけを書き換える
  - データが欠けたら何も書き換えない
- 見た目は、手元の Chrome でダークとライトの画面写真を撮り、動きが終わった状態と途中の状態を目で確かめる
- テストの中身と結果は `~/.claude/test_result/` に残す

## 作る人に任せること

- 細かい位置、余白、字の大きさ（26 以上）、動きの時間
- ダークモードの弱い文字と線の色（明るさの差を確かめて決める）
- 字詰め: 字の形を抜き出すときに、ペアごとの詰めも取れれば使う
