---
title: 図鑑データのスキーマ
---

# 図鑑データのスキーマ

1機につき1ファイル、`database/spacecraft/<id>.yaml` に置く。

## 設計の考え方

- **項目を作り方で分ける**：`facts`（公式情報から取得）、`copy`（AI が下書きし人が編集）、`lineage`（AI が候補を出し人が確定）、`links`（自動収集）。
- **事実には出典を付ける**：`facts` の各項目は `value` と `source`（`sources` のキー）を持つ。確認できない項目は書かない。
- **系統は片方向で持つ**：各機体は「自分が何を受け継いだか」（`lineage.inherits`）だけを書く。後継はビルド時に逆引きして求める。例外として、後継がまだ図鑑にない間だけ、渡した側の `lineage.passes_to` に書ける（`to`・`name`・`relation`・`what`・`note`・`source`・`confirmed`。リンクなしで「この機体をもとにした機体」に出る）。相手を図鑑に追加したら、相手の `inherits` に移して `passes_to` から消す。両側に書くと食い違うため。
- **手編集を守る**：人が直した項目のパスを `locked` に入れる。再生成はそこを変更しない。

## 全体構造

実物の例は `database/spacecraft/hayabusa2.yaml` を参照。下は構造の説明用。

```yaml
id: hayabusa2              # 英小文字とハイフン。変更しない
zukan_no: 12               # 図鑑番号。reviewed にするときに採番し、欠番を詰めない。draft の間は書かない
status: draft              # draft | reviewed（reviewed だけ公開）
updated: 2026-12-13

name:
  ja: はやぶさ2
  en: Hayabusa2
  aliases: []              # 別名・開発名

agencies: [JAXA]           # 主担当を先頭に
type: [sample-return]      # 下の「タイプ」参照。複数可
state: active              # 下の「状態」参照

facts:
  launch_date:      { value: 2014-12-03, source: s1, note: 13時22分04秒（日本標準時） }
  launch_vehicle:   { value: H-IIA 26号機, source: s1 }
  launch_site:      { value: 種子島宇宙センター, source: s1 }
  destination:      { value: [ryugu], source: s1 }     # 下の「目的地」の ID
  end_date:         { value: null, source: s1 }        # 運用中は null
  mass_kg:          { value: 609, source: s1, note: 公式表記は「質量 約609kg」 }
  arrival_date:   { value: 2004-07-01, source: s2, note: 土星を回る軌道に入った日 }   # 任意。最初の目的地に着いた日。スタッツ「〇〇までの旅」の計算に使う。主な目的地が destination の先頭でないときは `at: <天体のid>` を足す（例：ニア・シューメーカーは at: eros）
  interstellar_date: { value: 2012-08-25, source: s1 }   # 任意。星間空間に入った機体だけ。あるとスタッツは「〇〇までの旅」の代わりに「星間空間までの旅」になる
  height_m:       { value: 6.7, source: s2, note: オービター本体の寸法 }   # 任意。高さ（m）。width_m とそろったとき「大きさくらべ」の図を出す。どこを測った値かを note に書く
  width_m:        { value: 4, source: s2 }                             # 任意。幅（m）
  cospar_id:        { value: 2014-076A, source: s2 }

events:                    # 主要な出来事。到着・着陸・フライバイ・最後の交信など。任意の watch_from（日付）を付けると、旅の軌跡の図でそのできごとを選んだとき、その日へ移る。任意の show_before: ring_crossing を付けると、その日よりあとで、はじめて環の外側のふちのそばを通り抜ける直前（10分前の、さらに再生で2秒前）に名前を出す
  - { date: 2018-06-27, label: 小惑星リュウグウに到着, source: s1 }
  - { date: 2012-08, label: 月までしか公式に示されていない場合は年月で書く, source: s1 }
  - { date: 2017-11-28, label: 37年ぶりにスラスターを噴射, source: s2, note: 補足を書ける }

sources:
  s1:
    url: https://www.hayabusa2.jaxa.jp/
    title: はやぶさ2プロジェクト
    publisher: JAXA
    official: true         # 運用機関の公式なら true。代替出典は false
    accessed: 2026-12-13
  s2: { url: ..., title: ..., publisher: NASA NSSDCA, official: false, accessed: 2026-12-13 }

copy:
  catchcopy: 玉手箱を届けて、また旅に出た。
  summary: 小惑星リュウグウのかけらを地球に持ち帰った探査機。      # 一言説明（60字以内）
  skills:                                                        # 得意技（1〜3個）
    - name: タッチダウン
      description: 数秒だけ着地して砂を採る。                       # 技の説明。現在形で書く
      used: リュウグウで2回成功させた。                              # 任意。実際の探査で使った場面。過去形で1文。事実は events・achievements・出典にあるものだけ
  onepoint: |                                                    # ワンポイント解説（200〜400字）。空行で段落を分けられる
    ...
  achievements:                                                  # 業績。各項目に出典
    - text: 小惑星の地下物質を世界で初めて採取した。
      source: s1
      image:                                                     # 任意。その業績を示す写真を文の下に出す
        file: hayabusa2/crater.jpg
        credit: ISAS/JAXA
        license: ...
        source_url: https://...
        alt: ...
        caption: 写真の下に出す短い説明                              # 任意

lineage:
  inherits:
    - from: hayabusa
      name: はやぶさ              # 相手がまだ図鑑にないときの表示名
      relation: direct           # direct | tech | idea | sibling | related | carried
      what: ミッション全体
      note: 初代の後継機。
      source: s1
      confirmed: false           # よーんが確定したら true。false は系譜図に出さない
    - from: ikaros
      relation: tech
      what: 深宇宙航行の運用技術
      confirmed: false

science:
  follows:                       # 探査のバトン。前の機体が残した問いを、この機体がどう深めた・解いたか
    - from: hayabusa
      name: はやぶさ              # 相手がまだ図鑑にないときの表示名
      destination: ryugu         # 任意。天体ごとの系譜ページのうち、どの天体に出すか
      topic: タイタン             # 任意。話題の名前。1機に複数のバトンがあるとき、同じ topic を1つの流れにまとめて出す
      known: 前の機体で分かったこと（1文。主語の機体名は書かない。画面で先頭に【前の機体名】が付く。相手のページにも出るので「〜を見つけた」のように書く）。表示は「分かったこと → では〜」の順   # 任意
      known_year: 1980年          # 任意。known の探査をした年（「1980年」「1990〜1992年」「1980年代」など）。画面で【機体名（年）】と出る。公式で確認できた年だけ書く
      known_source: s1           # known を書いたときは必須。前の機体の成果の出典（この機体の sources のキー）
      question: では、前の機体で分からなかったこと・残った謎は…（1文、「では、」で始める）
      year: 2005年                # 任意。answer の探査をした年。書き方は known_year と同じ
      answer: この機体が何をして、何が分かったか（1〜2文。主語の機体名は書かない。画面で先頭に【機体名】が付く。子機の成果は子機のページに書く）
      note: 根拠のメモ（画面には出ない）
      source: s1
      confirmed: false           # よーんが確定したら true
  open:                          # まだ誰も解いていない謎。謎を残した機体のファイルに書く
    - destination: ryugu         # 任意。天体ページのどこに出すか（目的地が1つの機体は省略可）
      topic: エンケラドス         # 任意。follows の topic と同じ名前にすると、その流れの「未解決の疑問」に入る
      found_year: 2004〜2017年    # 任意。found の探査をした年
      found: この機体が見つけたこと（1文。主語の機体名は書かない）   # 任意。前の機体から受けついだのではなく、この機体から始まった話題のときに書く
      question: 残っている謎（1文）
      planned:                   # 任意。この謎を受けつぐ予定の、まだ打ち上げられていない機体。「➜ 〇〇が受けつぐ予定」と出る。根拠は公式ページ（note に書く）
        name: ドラゴンフライ
        when: 打ち上げは早くて2028年7月、到着は2034年の後半   # 任意。公式ページの予定
      background: どこまで分かっていて、何が分かっていないか（1〜2文）   # 任意
      note: 根拠のメモ（画面には出ない）
      source: s1                 # 必須
      confirmed: false

image:
  main:
    file: hayabusa2/main.jpg
    credit: JAXA
    license: 要確認
    source_url: https://...
    alt: 小惑星に接近するはやぶさ2の想像図
    focus: "45% 50%"            # 切り抜くときの中心（左からの%、上からの%）。省略時は中央
  official:                     # 任意。main がイメージ図のときの公式の画像（項目は main と同じ）。詳細ページで画像を押している間だけ切り替わる
  gallery: []
  model:                        # 任意。3Dモデル（site/public/models/ に置いた .glb）。あると、写真の枠に「機体を3Dで見る」ボタンが出る
    file: cassini_v2.glb        # region を変えたら、scripts/split_model_parts.py で面を分け直したモデルを作り直す（素材名「part<番号>:…」で色を変えるため）
    credit: NASA VTAD
    license: NASA Media Usage Guidelines
    source_url: https://science.nasa.gov/resource/cassini-3d-model/
    camera: "30deg 72deg 55%"   # 任意。最初の見る位置（model-viewer の camera-orbit）。長いアンテナで本体が小さくなる機体は寄せる
    parts:                      # 任意。部品の目印。丸を押すと名前と説明が出る。名前・説明は公式ページの記述にもとづき、出典を付ける
      - name: 高利得アンテナ
        text: 直径4mの皿形アンテナ。…（1〜2文）
        position: "1.3 2.33 1.3"   # モデルの座標（x y z）。scripts/make_silhouette.py --info で部品の範囲を調べて決める
        normal: "0.4 0.8 0.4"      # 目印の向き。裏側に回ったとき薄くするのに使う
        source: s5
        note: …                    # 任意。位置の根拠など。画面には出ない
        region:                    # 任意。目印を押したとき淡い赤にする範囲。箱（x0, x1, y0, y1, z0, z1）を並べる。nodes を書くと、その名前の部品の面だけが対象
          - { box: [-2.1, 2.1, 1.445, 3.4, -2.1, 2.1] }
          - { box: [0.98, 1.85, -2.45, 0.2, -1.35, 1.35], nodes: [foil_gold_h, huygens_strip] }
  silhouette:                   # 任意。大きさ比べのシルエット（site/src/silhouettes/<id>.svg）の出どころ。写真や公式の図・3Dモデルから輪郭を取ったときに書く
    credit: NASA VTAD
    license: NASA Media Usage Guidelines
    source_url: https://science.nasa.gov/resource/cassini-3d-model/
    note: どう作ったか、何を除いたか

links:
  note:                          # 「note投稿一覧」シートから自動照合
    - { url: https://note.com/..., title: ..., matched: auto }
  articles:                      # 公式のプレスリリース・特集。一般の読者向けのものだけ。プレスキットなど報道・専門家向けの資料は載せず、値の根拠に使ったなら sources に書く
    - { url: ..., title: ..., publisher: JAXA }
  books:
    - { title: ..., author: ..., url: ..., isbn: ..., verified: 2026-12-13 }
  movies:
    - { title: ..., year: 2020, url: ..., verified: 2026-12-13 }

locked:                          # 手編集済み。再生成で変更しない項目のパス
  - copy.catchcopy
excluded_links:                  # 手で外したリンク。再収集しても戻さない
  - https://...
```

## 項目の作り方

| ブロック | 作り方 | 規則 |
|---|---|---|
| `facts`, `events`, `sources` | 公式ページから取得 | 出典なしの値は書かない。機関間で値が違うときは運用機関の値を採る |
| `copy` | AI が下書き | 文中の日付・数値は `facts` と一致させる。`facts` にない事実を足さない |
| `lineage` | AI が候補、人が確定 | `confirmed: true` だけ系譜図に出す |
| `links.note` | シートと自動照合 | タイトル・ハッシュタグと `name` を照合。定期的に再照合 |
| `links.books` ほか | Web 検索 | リンク先の実在と関連を確認してから登録。`verified` に確認日 |
| `image` | 公式の画像アーカイブ | ライセンス未確認の画像は公開しない |

## 日付と数値の書き方

3機で試した結果、次の規則を加えた。

- **日付は公式ページの表記どおりに書く。** 時刻と時間帯が分かるときは `note` に書く。米国の機体は現地時間で書かれていることがあり、世界時では日付が1日ずれる（例：オポチュニティの打ち上げは現地7月7日、世界時7月8日）。
- **質量（`mass_kg`）は何の質量かを `note` に書く。** 公式ページの表記は機関によって違い、燃料を含むかどうかが書かれていないこともある。項目名を「打ち上げ時の質量」と決めつけず、公式の表記を `note` に残す。公式の質量が巡航段や着陸機を含むことがある（例：オポチュニティは全体1,062kg、ローバー本体185kg）。
- **到着日は `facts` に置かず `events` に書く。** 目的地が複数ある機体（ボイジャー、はやぶさ2）では1つに決められないため。
- **「世界初」「史上初」は、公式ページがそう書いているときだけ業績の文中に書く。** 印（バッジ）は付けない。
- **邦題が確認できない映画は原題で登録し、「邦題は未確認」と添える。**

## ロケットと打ち上げ場所

ロケットは `database/rockets.yaml`、打ち上げ場所は `database/launch_sites.yaml` に、id と名前（和名・英名）を定義する。機体側は `facts.launch_vehicle.id` と `facts.launch_site.id` で参照し、サイトではそれぞれの詳細ページ（そこから打ち上げられた機体の一覧）へのリンクになる。

- **系列・射場でまとめる。** 号機や型式（H-IIA 26号機、Delta 7925H）、発射台（SLC-17B）の違いは機体側の `value` に公式表記のまま書き、id は系列（`h-iia`、`delta-ii`）と射場（`cape-canaveral`）にする。
- **系列名は公式の呼び方に合わせる。** 例：NASA は Delta 7925H を Delta II と呼んでいる。
- **新しいロケット・射場が出てきたら、定義ファイルに1行足す。**
- いまは名前だけ（第1段階）。全長・運用期間・所在地などは、機体が増えてから出典付きで足す。

## 探査の系譜（科学の切り口）

進化系統（`lineage`）が「機体がどう作られたか」の軸なのに対し、こちらは「何を調べに行ったか」の軸。

- **天体ごとの系譜ページ**（`/destination/<id>/`）：`facts.destination` から自動で作る。その天体に向かった機体を打ち上げ順に並べ、`events` のうちその天体の名前を含む出来事を添える。衛星名など別の語でも拾いたい天体は `site/src/lib/labels.ts` の `DESTINATION_KEYWORDS` に足す。
- **探査のバトン**（`science.follows`）：前の機体で分かったこと・残った謎を、次の機体がどう深めた・解いたかのつながり。進化系統と同じく**答えた側のファイルに片方向で書き**、渡した側のページにはビルド時に逆引きして出す。
  - 根拠は公式ページの記述（「〜に続くミッション」「〜では見えなかった」「〜の成果を上回った」など）。問いの文は図鑑側でまとめてよいが、その旨を `note` に書く。
  - すべて `confirmed: false` で登録し、確定はよーんが行う。
- **まだ解かれていない謎**（`science.open`）：その機体の探査で残った謎。謎を残した機体のファイルに書き、機体ページと天体ページに出す。
  - 公式ページが「可能性がある」「確かめられていない」「裏づけも否定もしなかった」のように未解決と書いているものに限る。出典は必須。
  - あとで別の機体がその謎を解いたら、解いた機体の `science.follows` に書き、こちらの `open` からは外す。
- **1機に複数のバトンがあるとき**（例：カッシーニのタイタンとエンケラドス）：`follows` と `open` に `topic`（話題の名前）を付ける。機体ページでは話題ごとに枠を分け、それぞれ「前の機体で分かっていたこと → この機体で分かったこと → 未解決の疑問」の流れにする。未解決の疑問は、同じ話題を受けつぐものを書く（タイタンの流れの最後にエンケラドスの謎を置かない）。この機体から始まった話題は、`open` に `found` を書いて流れの出発点にする。
- 検査：`validate_spacecraft.py` が、`follows` と `open` の項目の欠け・出典・`destination` を検査する。
  - 「同じ役割を担った」だけの関係はここにも `lineage` にも入れない（将来のテーマ別グループで扱う）。

## 選択肢

### タイプ（`type`）

| 値 | 表示名 |
|---|---|
| `flyby` | フライバイ |
| `orbiter` | オービター |
| `lander` | ランダー |
| `rover` | ローバー |
| `sample-return` | サンプルリターン |
| `impactor` | インパクター |
| `atmospheric` | 大気探査（プローブ・気球・ヘリ） |
| `space-telescope` | 宇宙望遠鏡 |
| `earth-observation` | 地球観測 |
| `comms-nav` | 通信・測位 |
| `tech-demo` | 技術実証 |
| `crewed` | 有人宇宙船・宇宙ステーション |

### 状態（`state`）

| 値 | 意味 |
|---|---|
| `active` | 運用中 |
| `cruise` | 目的地へ航行中 |
| `ended` | 運用終了（成功） |
| `partial` | 一部成功 |
| `failed` | 失敗 |
| `lost` | 通信途絶 |

### 系統の関係（`lineage.inherits[].relation`）

| 値 | 意味 | 系譜図での線 |
|---|---|---|
| `direct` | 直系の先代（同じ計画の前の機体） | 太い実線 |
| `tech` | 技術を受け継いだ（エンジン、着陸方式、観測装置など） | 細い実線。`what` に受け継いだものを書く |
| `idea` | 発想や構想を受け継いだ（装置や設計は別物。例：パイオニアの金属板 → ボイジャーのゴールデンレコード） | 細い実線。`what` に受け継いだものを書く |
| `sibling` | 同型機・姉妹機 | 横並び |
| `related` | 関連機（共同観測、同じ目的地など） | 点線 |
| `carried` | 相乗り。この機体を目的地まで運んだ母船（例：ホイヘンス ← カッシーニ）。子機の側に書く | 系統図の下に「この機体を運んだ母船」。母船のページには逆引きで「この機体が運んだ子機」 |

### 親機と子機の分け方

- 運用機関が独立した機体として公式ページ・諸元を持つ子機は、1機として独立させる（例：ホイヘンス）。母船とは `relation: carried` でつなぐ。
- それ以外の子機（例：はやぶさ2のミネルバII・MASCOT）は、母船のページの旅の記録と業績に含める。
- 運用機関が1つのミッションとして扱う組（例：バイキングの周回機と着陸機）は、1ページにまとめる。

### 目的地（`facts.destination`）

`sun`, `mercury`, `venus`, `earth-orbit`, `moon`, `mars`, `asteroid-belt`, `jupiter`, `saturn`, `uranus`, `neptune`, `pluto-kuiper`, `comet`, `interstellar`, `lagrange-l1`, `lagrange-l2`, `heliocentric`。個別の小天体と衛星は名前の ID（例：`ryugu`, `bennu`, `titan`）を追加してよい（表示名は `site/src/lib/labels.ts` の `DESTINATION_LABELS` に足す）。

- **訪れた天体はすべて書く**：周回・着陸した天体だけでなく、途中でフライバイした惑星・衛星・小天体も入れる。公式の出典で確認できたものだけ（`events` に書いた通過など）。地球のスイングバイは入れない。
- **先頭は主な目的地**：スタッツ「〇〇までの旅」「電波が地球に届くまで」は先頭の天体を使う。
- 目的地が2つ以上の機体は、`science` の各項目に `destination` を書く（書かないと、天体ページの「残っている謎」に出ない）。

## 統一スタッツ（ビルド時に計算）

データには持たず、`facts` から計算して表示する。値が欠ける項目は表示しない。

| スタッツ | 求め方 |
|---|---|
| 活動した年数（運用中は「打ち上げから」） | `end_date`（運用中は今日）− `launch_date` |
| 打ち上げは何年前か（運用終了の機体のみ） | 今日 − `launch_date` |
| 目的地までの旅 | `arrival_date` − `launch_date`（`arrival_date` がある機体のみ） |
| 電波が地球に届くまで | 最初の目的地ごとの値（`site/src/lib/labels.ts` の `DESTINATION_SIGNAL`。公式で確認できた目的地のみ） |
| 遠さ | `destination` ごとの代表距離 |
| 後継の数 | この機体を `inherits` に挙げている機体の数 |

## 旅の道すじ（`trajectory`）

任意。書くと、詳細ページに動く軌道図（太陽を中心に上から見た2Dの図）が出る。

```yaml
trajectory:
  horizons_id: "-82"            # NASA/JPL Horizons での探査機の番号
  start: 1997-10-16             # 図を始める日。Horizons にデータがある日（打ち上げの翌日など）から
  end: 2004-07-01               # 図を終える日（到着日など）
  step_days: 5                  # 位置を取る間隔（日）。start〜end の日数を割り切れる値にすると、最後の点が end の日になる
  bodies:                       # 一緒に描く天体。スイングバイした惑星と目的地に加え、その間にある惑星も入れる
    - earth                     # 惑星は名前だけ（mercury〜neptune）
    - { id: eros, horizons: "433;" }                              # 小惑星・彗星は、Horizons での指定を書く（番号つき小惑星は「番号;」）
    - { id: comet, horizons: "DES=19P;CAP", name: ボレリー彗星 }  # 彗星は「DES=符号;CAP」。name は図に出す名前（省くと id の表示名）
  source: s9                    # Horizons を sources に登録しておく
```

- 位置のデータは `python3 scripts/fetch_trajectory.py <id>` で取得し、`site/src/trajectories/<id>.json` に保存する（太陽中心・黄道面の x, y、天文単位）。閲覧時に NASA へは問い合わせない。
- **第1幕を立体の図にする（`trajectory.cruise`）**：目的地までの旅も、第2幕と同じ立体の図（追う視点・探査機カメラ・横から見る・2D、フライバイのスロー）で出すときに足す。項目は `step_minutes`、`bodies`（惑星の名前）、`flybys`（`body`・`name`・`date`、あれば `time`。日付は `events` と同じ公式の値）。期間は `trajectory.start`〜`end`（`cruise.start` と `cruise.start_time`〔世界時。`step_minutes` の倍数〕を書くと、その日時から。打ち上げの直後から始めるとき。はじめの2日は点を間引かない）。出力は `site/src/trajectories/<id>-cruise.json`（太陽を中心とした黄道面の x, y と、面からの高さ z、1000km 単位。惑星の位置にも高さが入る）。`--cruise-only` を付けると、これだけ取り直す。`cruise` があれば、図はこのデータを使う（`<id>.json` は残すが、図には使わない）。 `end_time`（世界時）を書くと、終わりの日のその時刻まで取る。第2幕（`around`）は、図の上でその時刻から始まる。 `burns`（`{ date, time, minutes, label, source }`。time は探査機の上での世界時）を書くと、その時間帯に、図の右上へ label を出す。 噴射中は図をさらにゆっくり進め、探査機の点から炎を描く（`brake: true` は減速の噴射で、炎を進む向きへ描く）。噴射に `done`（終わりに出す言葉。例：投入完了）を書くと、同じ日のできごとの名前を噴射の直前に出し、噴射の終わりの1秒後（図の時刻で20分後）に done を出して第1幕を終える。第2幕は、その噴射がはじまる時刻から始まり、噴射の場面を少しくり返す（位置のデータは `end_time` まで取っておく）。
- **到着の場面の衛星（`trajectory.cruise.approach`）**：`approach: { days: 30 }` を書くと、第1幕の到着の場面に、目的地の衛星（軌道の点線と点。名前は出さない）を出す。着く日（`trajectory.end`）の days 日前から `cruise.end_time` までの、目的地を中心にした衛星の位置を取る（中心と衛星は `around` と同じなので、`around` が必要）。出力は `site/src/trajectories/<id>-approach.json`（第2幕のデータと同じ形）。`--approach-only` を付けると、これだけ取り直す。
- **フライバイの場面の衛星（`trajectory.cruise.moons`）**：`- { center: earth, date: 1999-08-18, days: 20, bodies: [ { id: moon, horizons: "301", name: 月 } ] }` のように書くと、その惑星のフライバイの場面に衛星（軌道の点線と点。名前は、衛星に `label: true` を書いたものだけ出す）を出す。date の前後 days 日ぶんの、惑星を中心にした位置を取る（データの終わりではうすくして消すので、軌道が点と見分けられなくなるまで映るよう、長めに取る。打ち上げの日を書けば、出発の場面にも出る）。出力は `site/src/trajectories/<id>-moons.json`。`--moons-only` を付けると、これだけ取り直す。
- **第2幕（`trajectory.around`）**：目的地の惑星を長く回った機体は、到着後の周回を、その惑星を中心にした図として足せる。書き方は `scripts/fetch_trajectory.py` の冒頭と `database/spacecraft/cassini.yaml`。項目は `title`（図の題）、`center`（惑星）、`start`・`end`・`end_time`、`step_minutes`、`bodies`（衛星。位置は1周の35%以下の間隔で取り、半径も Horizons の値を取り込む。`ring_only: true` は軌道の輪だけ。`quiet: true` は、ふだんは位置と軌道の線だけを描く衛星。探査機カメラが追うのはフライバイのあいだだけで、平らな図の広さの決め方にも入れない）、`flybys`（狙ったフライバイの公式の一覧。`body`・`name`（出典の番号）・`date`・`time`（世界時）。出典は `flybys_source`。`name` のない行は、狙っていない通過を個別に足すもの（番号なしで出す。`time` がなければ、その日のうちでいちばん近づく時刻を求める）。図でフライバイとして出すのは、この一覧の回と、一覧になくても表面から 5000km 以内まで近づいた回（番号なし）。最接近の時刻と高度は Horizons の位置から求める。`flybys` がなければ、`quiet` でない衛星に 2万km 以内まで近づいた回）、`photos[].camera: narrow`（公式ページに狭角カメラで撮ったとある写真。撮る演出で望遠カメラに切り替える）、`rings`（環の内側・外側の半径 km。出典は `rings_source`）、`source`。出力は `site/src/trajectories/<id>-around.json`（惑星の赤道面の x, y と、面からの高さ z、1000km 単位。高さがあると、図に「3D」の切り替えが出る。点は曲がりに合わせて間引く）。`--around-only` を付けると第2幕だけ取り直す。
  - `end_fine`（任意）：`{ time, step_minutes }`。`end_time` から `time` までの探査機の位置を、細かい間隔（省くと1分）で終わりに足す（時刻は通し番号の小数）。天体へ突入して終わる図で、突入の直前まで見せるため。時刻は Horizons の時刻系（TDB。世界時より約69秒進んでいる）。`--tail-only` を付けると、いまある `<id>-around.json` にこの分だけ足し直す。
  - 見せ方の項目（任意）：`closeup_from`（この日から中心の天体に寄り、近くではゆっくり再生する。最後の見せ場に使う）、`hint`（図の下に出す見方のひとこと）、`ending`（最後に出す締めの文。書くと、最後に探査機の点が消える）。`hint` と `ending` は文章なので、数値は基本情報と一致させる。
  - `probes`（任意）：途中で切り離した子機（着陸機など）。`{ id, horizons, name, start, start_time, end, end_time, note, entry, entry_source, relay }`。`entry`（任意）は子機が大気に入った時刻（世界時の ISO 形式、公式の値）で、この時刻から道すじの線を消す。`relay`（任意）は探査機が子機のデータを受信していた時間帯 `{ start, end, start_source, end_source, note }`（世界時の ISO 形式。公式ページの値と、その出典 URL）で、図の「探査機を追う」視点に電波の点線で描く。切り離しから終わりまでの位置を探査機と同じ間隔で取り、図にだいだい色の線と点で描く。`start_time` / `end_time` は世界時で `step_minutes` の倍数の時刻。`note` は図の注記に出す（データの性質など）。
  - `camera`（任意）：`{ name, fov_deg, source }`。写真を撮る演出で、小さく写る天体のときに探査機カメラを切り替える先のカメラ（望遠カメラ）の名前と視野（1辺の角度）。視野は公式の値を書く。
  - `maps`（任意）：天体の表面の地図を、この図だけ差し替える。`{ <天体の id>: { file, credit, source } }`
  - `movie`（任意）：`{ file, caption, credit, source_url }`。図を最後まで再生したあと、続けて画面いっぱいに再生する動画（`site/public/videos/<file>`）。終わるか、閉じると、図に戻る。出典と加工は `docs/sources.md` に書く
  - `photos`（任意）：道すじの途中で出す写真。`{ id, date, near, time, target, file, caption, credit, source_url }`。`time`（世界時 "HH:MM"）を付けるとその時刻に出す。`target` は撮る前に探査機カメラを向ける衛星の id（太陽を中心にした図では惑星の id。`moons` に書いた衛星（月など）の id も書ける）（省くと `near` の衛星、どちらもなければ中心の天体）。`date` は公式ページに書かれた撮影日（確認できない写真は載せない）。`near` に衛星の id を書くと、その日にその衛星へいちばん近づいた時刻に出す。なければその日のはじめ。同じ日のできごとがあれば、できごとの名前が出るときに一緒に出す（`lead_minutes` を付けると、できごとのその分だけ前に写真だけで出す）。再生がそこを通ると、再生を止めて写真を出す。`photo_groups`（任意）：`[{ name, photos: [写真の id] }]`。できごとを選ぶ一覧では名前と期間（最初と最後の撮影日）の見出しの下にまとめ、過ぎたできごとの欄では「名前（写真 3/7）」の1行にまとめ、写真の説明の後ろに「名前 3/7」を出す。できごとと同じ日の写真は入れられない。`frame: [右, 上]`（任意）は、撮る演出で写真の構図に合わせる指定：画面の中心を、`target` の中心から右と上へ、天体の半径の何倍ずらすか。`file` は `site/public/images/` からのパス。
  - 第2幕の期間にある `events`（日付が年月日まであるもの）は、図の中で止まるできごとになる。止める時刻は日付から決める：名前に衛星があればその衛星にいちばん近づいた時刻、その日に環より内側まで近づくならその時刻、どちらでもなければ正午。
- 図の上の印と説明は、`events` のうち start〜end に入る、日まで分かるものを使う。
