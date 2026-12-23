---
name: add-spacecraft
description: 機体名を指定して図鑑データを1機分つくる。公式ページから基本情報を取得し、文章を下書きし、進化系統の候補・note 記事・書籍・映画を集めて database/spacecraft/<id>.yaml に下書きとして保存する。「〇〇を図鑑に追加して」と言われたら使う。
---

# add-spacecraft — 図鑑に1機追加する

引数：機体名（例：`カッシーニ`）。複数指定されたら1機ずつ順に行う。

作業の前に `docs/schema.md`（データ構造と書き方の規則）と `docs/sources.md`（機関別の公式出典）を読む。実物の例は `database/spacecraft/opportunity.yaml`。

## 手順

### 1. ID を決め、既存を確認する
- ID は英小文字とハイフン（例：`cassini`, `new-horizons`）。
- `database/spacecraft/<id>.yaml` が既にあれば新規作成せず、「再生成するとき」の節に従う。

### 2. 公式ページを取得する
- `docs/sources.md` の「基本情報の出典」から、運用機関の個別ページの URL を決める。
- `python3 scripts/fetch_official.py <URL>` で取得し、`outputs/pages/` に保存された本文を読む。
- 諸元が足りなければ、同じ機関のページ（プロジェクトサイト、ファクトシート）を追加で取得する。1機につき数ページまで。
- 運用機関の公式で取れない項目だけ、NASA Science など他機関の公式ページで補い、`official: false` にする。
- Wikipedia / Wikidata は値の出典に使わない。

### 3. `facts`・`events`・`sources` を書く
- 取得した本文に書かれている値だけを書く。記憶で補わない。確認できない項目は書かない。
- 日付は公式の表記どおり。時刻・時間帯・質量の内訳は `note` に書く。
- 到着・着陸・フライバイなどは `events` に書く。
- `launch_vehicle` と `launch_site` には `id` を付ける。`database/rockets.yaml` と `database/launch_sites.yaml` に該当が無ければ、系列・射場の単位で1行追加する（`docs/schema.md` の「ロケットと打ち上げ場所」参照）。

### 4. `copy` を下書きする
- `style/copy.md`（文章の書き方）を読んで従う。
- 文中の日付・数値・固有名詞は、手順2で取得した本文にあるものだけを使う。
- 「初めて」「世界初」は、公式ページがそう書いている業績の文中にだけ書く。
- 分量：`summary` 60字以内、`skills` 1〜3個、`onepoint` 200〜400字。
- 公式ページの文章を写さない。自分の言葉で書く。

### 5. `lineage` の候補を出す
- 先代、技術を受け継いだ機体、同型機、関連機を挙げる。後継は相手側のファイルに書く。相手がまだ図鑑になく、公式ページに根拠がある後継だけ、この機体の `lineage.passes_to` に書く。
- 追加する機体が、ほかの機体の `passes_to` に挙がっていたら（`grep -rn "to: <id>" database/spacecraft/`）、その内容をこの機体の `inherits` に移し、相手の `passes_to` から消す。
- 母船に運ばれた子機は、`docs/schema.md` の「親機と子機の分け方」に従う。独立させる子機には `relation: carried` で母船を書く。
- 公式ページに根拠があれば `source` を付ける。なければ `note` に「公式ページに記述なし」と書く。
- すべて `confirmed: false` で登録する。確定はよーんが行う。

### 5b. 探査のバトン（`science.follows`）の候補を出す
- 公式ページに「前の探査機の成果・残した謎を受けている」と読める記述があれば、`docs/schema.md` の「探査の系譜」に従って登録する（答えた側＝この機体のファイルに書く）。
- 公式ページが未解決と書いている謎があれば、`science.open` に登録する。出典は必須。
- 既存の機体の `science.open` にある謎を、この機体が解いている場合は、この機体の `follows` に書き、相手の `open` から外すことを報告で提案する（相手のファイルは勝手に変えない）。
- 根拠の記述が無ければ書かない。すべて `confirmed: false`。

### 6. note 記事を照合する
- 記事一覧を取得する：
  `gws sheets spreadsheets values get --params '{"spreadsheetId":"1_0317hOqbgGfcSZQ9D9-JlwgqvKxzQuRaw08U-5nw0c","range":"note投稿一覧!A1:E200"}' 2>/dev/null`
- タイトルとハッシュタグに機体名（和名・英名・別名）や計画名が含まれる記事を `links.note` に `matched: auto` で登録する。
- `excluded_links` にある URL は登録しない。

### 7. 書籍・映画を探す
- Web 検索で候補を探す。記憶にある書名でも、検索で実在を確認できなければ登録しない。
- リンク先は出版社・公式サイト・配信サービスの作品ページを優先する。
- 邦題が確認できない映画は原題で登録し、「邦題は未確認」と添える。
- 見つからなければ空のままでよい。
- `links.articles` には一般の読者向けの公式記事だけを載せる。プレスキットなど報道・専門家向けの資料は載せない（値の根拠に使ったなら `sources` に書く）。
- 探査のバトンが複数の話題にまたがる機体は、`science.follows` と `science.open` に `topic` を付けて話題ごとに分ける（`docs/schema.md`「探査の系譜」参照）。

### 8. 保存して検査する
- `status: draft`、`image.main: null`、`locked: []`、`excluded_links: []` で保存する。`zukan_no` は書かない。
- `python3 scripts/validate_spacecraft.py <id>` を実行し、エラーが無くなるまで直す。
- `python3 scripts/check_links.py <id>` を実行し、リンク切れを外すか差し替える。

### 9. 報告する
次を簡潔に伝える：キャッチコピー、空欄になった項目、系統の候補（確定待ち）、一致した note 記事、登録した書籍・映画、判断に迷った点。

## 再生成するとき

既存ファイルを更新する場合は、次を変更しない。

- `locked` に載っているパスの値
- 既存の `events` の `label` と `note`（出来事の追加はしてよいが、書いてある文は直さない）
- `excluded_links` にある URL（再登録しない）
- `lineage.inherits` のうち `confirmed: true` のもの
- `status`、`zukan_no`、`image`

## やらないこと

- `status: reviewed` への変更と `zukan_no` の採番（よーんの確認後に行う）
- 画像の登録（ライセンス確認が必要なため別作業）
- git の commit / push（指示があったときだけ）
