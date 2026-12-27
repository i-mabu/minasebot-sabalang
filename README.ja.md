# 🐟 SabaLang版「水無瀬組」（suzushiro）

[English](README.md) | [日本語](README.ja.md)

水無瀬組（suzushiro）のSabaLang本番版です。
[SabaLang](https://github.com/i-mabu/sabalang) v0.22.0
（`sabalang-version.txt` / `requirements.lock.txt` で固定）で書き、
現行TypeScript版のコマンド・文面・ポイント表・環境変数名に
合わせているため、既存の `.env` と `games.db` を引き継げます。
配置・データ移行・切り戻しの手順は
[docs/production.md](docs/production.md) を参照してください。
秘密情報や実IDは書かず、環境変数名とプレースホルダだけを使います。

## 構成

| ファイル | 内容 |
|---|---|
| `minasebot.saba` | 入口（bot宣言・store・履歴・共通処理・プレゼンス） |
| `modules/daily.saba` | 日替わり（`/omikuji`・`/random`・`/today`・テキストコマンド） |
| `modules/games.saba` | ゲーム+ポイント（`/game` 9種・`/profile`・`/ranking`・管理系） |
| `modules/frame.saba` | 額縁合成（`/frame`） |
| `scripts/migrate_games_db.py` | 既存 `games.db` をSabaLang storeへ変換 |
| `deploy/suzushiro-sabalang.service` | systemdユニット例 |
| `docs/production.md` | 配置・移行・起動確認・切り戻し手順 |
| `MISSING_FEATURES.md` | 仕様一致の状況と残る差異 |

## 使い方

固定版の本体を入れて、接続せずに検査できます。

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.lock.txt
.venv/bin/saba check minasebot.saba   # 検査だけ（接続しません）
.venv/bin/saba test .                 # 偽Discordでテスト
python3 -m unittest discover -s tests # 移行・仕様一致・遷移テスト
```

実接続する場合はトークン等を環境変数で設定し（値はコードへ
書かない）、`saba run minasebot.saba` で起動します。
テキストコマンドにはDeveloper Portal側の Message Content intent
有効化と `ENABLE_MESSAGE_CONTENT_INTENT=true` の両方が必要です。

## 実装内容

- `/omikuji`: 7種（大吉〜大凶）の説明文・色・詳細6項目
  （願望・恋愛・仕事・金運・健康・ラッキー）を現行版と一致させ、
  引くたびに抽選します
- `/random` / `/today`: 通常10種＋5%の激レア5種／超レア3種
  （文面は現行版どおり）
- テキストコマンド: `!omikuji` / `おみくじ`、`random` / `ランダム`、
  `today` / `今日`（完全一致）。`ENABLE_MESSAGE_CONTENT_INTENT` で
  opt-inし、許可チャンネル外では無言で無視します
- プレゼンス: 1分周期で「<Bot名> | 起動して X時間YY分」と
  「<Bot名> | 現在時刻 HH:MM JST」を交互表示します
- `/game`: サイコロ・コイントス・じゃんけん・HIGH & LOW・スロット・
  ブラックジャック・ルーレット・クイズ・数字当て（1〜6、3回まで）の
  ボタンメニュー。「ゲーム選択に戻る」付きで、メニューの操作期限は
  120秒です。ポイント表は現行版と一致させています
  （ブラックジャック +25/-10/+5、ルーレット +20/-10、クイズ +15/-5、
  数字当て +20/-5、サイコロ +10/-5/0、コイントス 0、
  じゃんけん +15/-5/0、HIGH & LOW +20/-5/0、
  スロット ジャックポット+50/当たり+15/外れ-5）。
  残高が0未満になる結果は記録せずにエラーを返します。初期100pt
- `/profile [user]`、`/ranking`（上位10件、サーバー内）
- `/game-points`・`/game-logs [user] [game]`・`/game-stats`:
  管理系（サーバー管理権限）。オプション・埋め込み・ゲーム別集計を
  現行版に合わせています
- `/frame`: 添付画像（png/jpg/jpeg/webp/gif、8MBまで）を本体組み込みの
  `frame_image`（Python/Pillow、素材なし）で額縁合成します。
  `style`（金/木/黒/白/銀、既定は金）、`shadow`（既定で有効）、
  `title`（60字まで）/ `author_name`（40字まで）の銘板付き。
  作者オプション名は文脈変数 `author` と重なるため `author_name` です
- チャンネル制限は現行版と同じ環境変数名です。コマンド別
  `COMMAND_CHANNELS_<名前>` が共通 `DEFAULT_COMMAND_CHANNELS` より
  優先され、未設定は全チャンネル許可、`all` / `*` も全許可、
  スレッドは親チャンネルで判定し、拒否文面も現行版どおりです
- 実行ログは `execution_log enabled` で自動出力します
  （本文や値は出しません）

## 環境変数（キー名と意味のみ）

| 変数 | 意味 |
|---|---|
| `DISCORD_TOKEN` | Botトークン（本体の仕様。コードへ書かない） |
| `DEFAULT_COMMAND_CHANNELS` | 全コマンド共通の許可チャンネルID一覧。未設定は全許可 |
| `COMMAND_CHANNELS_<名前>` | コマンド別の上書き（例: `COMMAND_CHANNELS_GAME_LOGS`） |
| `SUZUSHIRO_DISPLAY_NAME` | メニュー・ランキング・統計の表示名 |
| `ENABLE_MESSAGE_CONTENT_INTENT` | テキストコマンド有効化（`true` で有効、既定は無効） |

## 既存DB移行

`scripts/migrate_games_db.py` が `games.db`（ユーザー・履歴・
ゲーム別集計）をSabaLang storeへ変換します。退避コピーと
件数・残高合計の照合付きです。まず `--dry-run` で確認してください。
手順の詳細は [docs/production.md](docs/production.md) を参照。
移行元は読み取り専用で開き、切り戻し用にそのまま残します。

## 検証

CIではpushとPRごとに本体v0.22.0固定で `saba check`・
`saba test .`（偽Discord）・単体テストを回します
（実Discordへは接続しません）。

本体v0.22.0でローカル確認済み: `saba check` 成功、
`saba test .` 14件成功、単体テスト成功（合成サンプルDBでの移行、
仕様一致、偽Discordでのボタン遷移とチャンネル制限）、
移行済みサンプルstoreを `/profile`・`/ranking`・`/game-stats`・
`/game-logs` で読み戻せること。試作版は2026-12-23〜24に
テスト用Botで実Discord接続し `/omikuji`・`/game`・`/profile`・
`/ranking`・Quiz・`/frame` を確認済みですが、この本番版の
本番配置・実接続は未実施のため、docs/production.md の
目視確認が残ります。

## 残る差異

[MISSING_FEATURES.md](MISSING_FEATURES.md) と
[docs/production.md](docs/production.md) の差異の節を参照してください。

## ライセンス

MIT
