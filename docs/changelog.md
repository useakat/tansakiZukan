---
title: 変更ログ
---

# 変更ログ

## 2026-12-13 プロジェクト開始（フェーズ0）

- 方針を決定：対象は探査機と主要衛星のみ（量産機は載せない）。主軸は進化系統。基本情報は運用機関の公式情報のみを出典とする。文章は AI が下書きし、よーんが編集する。収益は関連商品のアフィリエイトと note 誘導。
- git を初期化。`CLAUDE.md` を作成（`CLAUDE_temp.md` を元に目的・データの原則・ディレクトリ構成を記入）。
- `docs/schema.md`：図鑑データのスキーマ案を作成。
- `docs/sources.md`：機関別の公式出典リストと画像利用規約の調査結果を作成。

## 2026-12-14 方針変更と整理

- **アフィリエイトを入れない**と決定。理由：商用扱いになると JAXA の画像が有償許諾、ESA の CC 明示なし画像が書面許諾になり、図鑑づくりに制約が出るため。収益は note 誘導のみ。`CLAUDE.md`、`docs/schema.md`（`asin`・`goods` を削除）、`docs/sources.md`（画像の判断を非商用前提に書き換え）を更新。
- 旧ソ連機は後回し。最初の30機は NASA・ISAS・ESA の機体から選ぶ。
- xClaude の残骸を削除：`.claude/agents/`、`reporter-*` スキル、`starlight/`、`.github/`、`CLAUDE_temp.md`、`.claude/hashTag-note.md`、`settings.json` の xClaude 向け許可とフック。
- スキーマ案（`docs/schema.md`）を承認。

## 2026-12-14 スキーマの試行（3機）

- `database/spacecraft/` に `hayabusa2.yaml`、`voyager-1.yaml`、`opportunity.yaml` を作成（すべて `status: draft`、画像なし）。基本情報は ISAS と NASA Science の公式ページから手作業で取得。
- スキーマを修正：`arrival_date` を廃止して `events` を追加。`facts` の各項目に `note` を追加。`zukan_no` は確認済みにするときに採番。「日付と数値の書き方」の節を追加。
- note 照合：オポチュニティ1件、ボイジャー1号2件が一致。はやぶさ2は該当なし。
- 書籍・映画：検索で実在を確認できたものだけ登録（はやぶさ2の書籍1・映画1、ボイジャーの映画1、オポチュニティの映画1）。AI が記憶から挙げた書名2件は検索で確認できず、登録しなかった。

## 2026-12-14 生成の仕組み（フェーズ1）

- `scripts/fetch_official.py`：公式ページを取得して本文を `outputs/pages/` に保存。robots.txt で禁止されたパスと、本文が極端に短いページ（移動・削除の疑い）は失敗として扱う。
- `scripts/validate_spacecraft.py`：図鑑データの形式・出典の抜け・文字数・系統の参照先を検査。
- `scripts/check_links.py`：出典とリンクの実在を確認。Python の requests では pbs.org が応答しなかったため、curl を呼ぶ方式にした。
- `.claude/skills/add-spacecraft/`：機体名を指定して1機分の下書きを作るスキル。

## 2026-12-14 サイトのプレビュー版

- `site/`：Astro で一覧ページ（カード）と詳細ページを作成。図鑑データの YAML を直接読み込む。PC とスマホの両方の幅で表示を確認。
- プレビュー期間の扱い：`PREVIEW = true` の間は下書きと未確定の系統候補も印付きで表示し、`noindex` を付ける。正式公開時に `false` にする。
- 3機の主画像を登録（ボイジャー1号：NASA/JPL-Caltech PIA21839、オポチュニティ：NASA/JPL PIA04240、はやぶさ2：ISAS のミッションページ掲載画像）。
- スキーマに `image.main.focus`（切り抜きの中心）と `lineage.inherits[].name`（未登録の相手の表示名）を追加。
- `.github/workflows/deploy.yml`：master への push でデータ検査 → ビルド → GitHub Pages 公開。

## 2026-12-14 3機の確認を受けた修正

- 外部リンクを新しいタブで開くようにした（図鑑内の移動は同じタブ）。
- 詳細ページに「タイプ」の見出しと一言説明を追加（`site/src/lib/labels.ts` の `TYPE_DESCRIPTIONS`）。
- スタッツから「史上初の数」を削除。
- 重さの項目名を `launch_mass_kg` から `mass_kg` に変更し、表示を「重さ」にした。理由：公式ページの表記が機関ごとに違い、「打ち上げ時」と言い切れない機体がある（ボイジャー1号は Spacecraft Mass とだけ書かれている）。何の質量かは `note` に書く。
- 進化系統の図を「もとになった機体 → この機体 → この機体をもとにした機体」の3列に作り直し、同型機は別枠に分けた。理由：同型機が矢印の先に並び、系統の一部に見えていた。
- `events` に `tag` を追加（いまは「延命」のみ）。旅の記録に印として出る。
- ボイジャー1号：タイタン観測を旅の記録と業績に追加。延命処置4件（2017年のスラスター再点火、2025年のロール用スラスター復旧、2026年4月の LECP 停止、2026年9月の「ビッグバン」）を NASA の公式記事を出典に追加。
- `scripts/fetch_official.py`：jpl.nasa.gov で応答が止まったため、curl を呼ぶ方式に変更（全体の制限時間が確実に効く）。Shift_JIS のページも読めることを確認。

## 2026-12-14 ロケットと打ち上げ場所のページ（第1段階）

- `database/rockets.yaml`、`database/launch_sites.yaml` を追加（id と名前のみ）。機体側は `facts.launch_vehicle.id`、`facts.launch_site.id` で参照する。
- サイトに `/rocket/<id>/` と `/site/<id>/` を追加。そこから打ち上げられた機体の一覧を出す。基本データのロケットと打ち上げ場所がリンクになる。
- 系列・射場の単位でまとめる方針（号機・型式・発射台は機体側の `value` に残す）。全長や所在地などの情報は、機体が増えてから出典付きで足す（第2段階）。
- 検査スクリプトに、id が定義ファイルにあるかの確認を追加。`add-spacecraft` スキルに id を付ける手順を追加。
- ボイジャー1号：旅の記録の「ビッグバン」に内容の説明を加筆。
