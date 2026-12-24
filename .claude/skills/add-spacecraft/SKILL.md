---
name: add-spacecraft
description: 機体名を指定して図鑑データを1機分つくる。公式ページから基本情報を取得し、文章を下書きし、進化系統の候補・note 記事・書籍・映画を集め、公式の3Dモデルがあればシルエットと部品の目印も付けて database/spacecraft/<id>.yaml に下書きとして保存する。「〇〇を図鑑に追加して」と言われたら使う。
---

# add-spacecraft — 図鑑に1機追加する

引数：機体名（例：`カッシーニ`）。複数指定されたら1機ずつ順に行う。

作業の前に `docs/schema.md`（データ構造と書き方の規則）と `docs/sources.md`（機関別の公式出典）を読む。実物の例は `database/spacecraft/cassini.yaml`（ページ上部のスタッツ、大きさ比べ、3Dモデル、部品の目印まで入っている）。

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
- ページ上部のスタッツと大きさ比べに使う値も、公式ページにあれば入れる。なければ空欄のまま（その表示は出ない）。
  - `arrival_date`：最初の目的地に着いた日（軌道に入った日、着陸した日など）。`note` に何の日かを書く。
  - `height_m`・`width_m`：機体の寸法。何の寸法か（本体のみ、太陽電池パネルを広げた幅など）を `note` に書く。
  - 電波が地球に届くまでの時間：行き先が `site/src/lib/labels.ts` の `DESTINATION_SIGNAL` にまだ無く、公式ページに値があれば1行足す（根拠の文をコメントに書く）。
- `launch_vehicle` と `launch_site` には `id` を付ける。`database/rockets.yaml` と `database/launch_sites.yaml` に該当が無ければ、系列・射場の単位で1行追加する（`docs/schema.md` の「ロケットと打ち上げ場所」参照）。
- `destination` には、訪れた天体をすべて書く（途中でフライバイした惑星・衛星・小天体も。地球のスイングバイは除く）。先頭は主な目的地にする。`docs/schema.md` の「目的地」参照。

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
- 文は機体名を主語にしない（画面で【機体名（年）】が先頭に付く）。その探査をした年が公式ページで分かれば `known_year`・`year`・`found_year` に書く。
- 未解決の謎を受けつぐ予定の機体が公式ページにあれば、`science.open` の `planned`（`name` と `when`）に書く。
- 複数の話題にまたがる機体は `topic` を付けて話題ごとに分ける。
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

### 8. 3Dモデル・シルエット・部品の目印を入れる
運用機関が公式に配っている3Dモデル（.glb）がある機体だけ行う。書き方は `docs/schema.md` の `image.model`・`image.silhouette` を参照。

1. **モデルを探す**：NASA の機体は https://science.nasa.gov/3d-resources/ と機体の公式ページを探す。見つからなければこの手順は飛ばし、報告に「3Dモデルなし」と書く。
2. **利用条件を確かめる**：NASA（NASA Media Usage Guidelines）のモデルはそのまま使う。NASA 以外のモデルは `docs/sources.md` の画像規約に照らし、申請や許可が要りそうなら使わずに、報告でよーんに判断を仰ぐ。
3. **取得する**：元の .glb は scratchpad の専用フォルダに保存する（リポジトリには入れない）。`python3 scripts/make_silhouette.py <元の.glb> --info` で部品名と範囲（単位、どの軸が上か）を確かめる。
4. **シルエットを作る**：`python3 scripts/make_silhouette.py <元の.glb> <id> --view … --box … --preview <確認用.png>`。公式の寸法（`height_m`・`width_m`）に合う範囲を `--box` で選び、長いアンテナやブームは外す。確認用の画像を見て、形が機体と分かることを確かめる。`image.silhouette` にクレジットと作り方を書く。
5. **部品の目印を決める**（5〜8個）：
   - 載せるのは、公式の資料（機体の図、プレスキット、機体解説ページ）に名前と説明がある部品だけ。名前・説明は公式の記述にもとづいて自分の言葉で書き、`source` を付ける。数値は公式の値と一致させ、資料の中で値が食いちがうものは書かない。
   - 位置は、モデルを各方向から描いた図や画面の撮影と、公式の機体の図を照らして決める。どこにあるか確信が持てない部品は載せない（装置1つを特定できなければ、それを載せた台など、特定できる単位で載せる）。
   - `position`（目印の位置）、`normal`（外向きの向き）、`region`（色を付ける範囲の箱。ほかの部品を巻きこむときは `nodes` で部品名をしぼる）を書く。
6. **面を分け直す**：`image.model.file` を `<id>.glb` として、`python3 scripts/split_model_parts.py <元の.glb> <id>` を実行する。各部品の三角形の数が0でないことを確かめる。`region` を変えたら、元の .glb からやり直す。
7. **画面で確かめる**：ビルドして詳細ページを開き、「機体を3Dで見る」→ 目印を1つずつ押して、目印が部品の上にあること、狙った範囲だけが淡い赤になること、元の色に戻ることを撮影して確かめる。ずれていたら `position`・`region` を直して 6 からやり直す。

### 8b. 旅の軌道（`trajectory`）を入れる
太陽のまわりを旅した機体（惑星・小天体・彗星・星間空間へ向かった機体）に入れる。地球を回る衛星と月へ行った機体は、この図（太陽が中心）では動きが見えないので入れない。

1. **Horizons の番号を調べる**：`curl -s -G "https://ssd.jpl.nasa.gov/api/horizons.api" --data-urlencode "format=text" --data-urlencode "COMMAND='<英語名>'" --data-urlencode "MAKE_EPHEM='NO'"` で候補を出し、探査機の番号（負の数。例：カッシーニは `-82`）を確かめる。登録がなければ入れない（報告に書く）。
2. **期間を決める**：`start` は打ち上げの翌日（Horizons にデータがある最初の日。取得でエラーになったら、エラー文に出る開始日に合わせる）。`end` は主な目的地に着いた日。到着後に惑星を回るだけの期間は入れない。フライバイを続ける機体は最後のフライバイの少し後まで、いまも飛んでいる機体はデータのある最後の日まで。
3. **`step_days`**：start〜end の日数を割り切れる値にする（最後の点が end の日になる）。点の数は 300〜600 を目安にする。
4. **`bodies`**：スイングバイした惑星と目的地に加え、その間にある惑星も入れる。訪れた小惑星・彗星は `{ id: <行き先のID>, horizons: "<Horizons での指定>" }` の形で入れる（番号つき小惑星は `"433;"`、彗星は `"DES=19P;CAP"`。指定が合っているかは手順1と同じ問い合わせで天体名を確かめる）。衛星（タイタンなど）は入れない（惑星と重なって見えないため）。
5. **出典**：`sources` に JPL Horizons（https://ssd.jpl.nasa.gov/horizons/）を登録し、`trajectory.source` に書く。
6. **取得**：`python3 scripts/fetch_trajectory.py <id>`。`site/src/trajectories/<id>.json` ができる。
7. **`events` を確かめる**：図で止まって名前が出るのは、start〜end に入る、日まで分かる `events`。打ち上げ・フライバイ・到着が入っているかを見る。
8. **画面で確かめる**：ビルドして詳細ページを開き、「旅の軌道を見る」→ 再生して、探査機が惑星のそばを通る日ができごとの日と合っているか、最後まで再生できるかを見る。

書き方は `docs/schema.md` の「旅の道すじ（`trajectory`）」、実物の例は `database/spacecraft/cassini.yaml`（惑星だけ）と `near-shoemaker.yaml`（小惑星あり）。

### 9. 保存して検査する
- `status: draft`、`image.main: null`、`locked: []`、`excluded_links: []` で保存する。`zukan_no` は書かない。
- `python3 scripts/validate_spacecraft.py <id>` を実行し、エラーが無くなるまで直す。
- `python3 scripts/check_links.py <id>` を実行し、リンク切れを外すか差し替える。

### 10. 報告する
次を簡潔に伝える：キャッチコピー、空欄になった項目（寸法・到着日を含む）、系統の候補（確定待ち）、一致した note 記事、登録した書籍・映画、3Dモデルの有無と付けた目印の一覧（位置に確信が持てず載せなかった部品も）、旅の軌道の有無（入れなかった理由）、判断に迷った点。

## 再生成するとき

既存ファイルを更新する場合は、次を変更しない。

- `locked` に載っているパスの値
- 既存の `events` の `label` と `note`（出来事の追加はしてよいが、書いてある文は直さない）
- `excluded_links` にある URL（再登録しない）
- `lineage.inherits` のうち `confirmed: true` のもの
- `status`、`zukan_no`、`image`

## やらないこと

- `status: reviewed` への変更と `zukan_no` の採番（よーんの確認後に行う）
- 写真（`image.main`）の登録（ライセンス確認が必要なため別作業）
- 利用条件を確認できない3Dモデルの登録
- git の commit / push（指示があったときだけ）
