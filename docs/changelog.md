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
