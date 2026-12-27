# 📌 本番配置手順（suzushiro SabaLang版）

現行TypeScript版（suzushiro）からSabaLang版へ切り替えるための配置・
データ移行・起動確認・切り戻し手順です。秘密情報や実IDはこの文書へ
書かず、環境変数名とプレースホルダだけを使います。

## 構成

- 入口: `minasebot.saba`（bot宣言・store・履歴・共通処理・プレゼンス）
- モジュール: `modules/daily.saba`（おみくじ・ひとこと・今日の○○・
  テキストコマンド）、`modules/games.saba`（ミニゲーム・ポイント・
  プロフィール・ランキング・管理）、`modules/frame.saba`（額縁合成）
- SabaLang本体: `sabalang-version.txt` の固定版（v0.22.0）。
  導入は `requirements.lock.txt` で固定します
- データ: store DB（既定 `minasebot.store.db`、入口の隣）。
  `/frame` の一時ファイルは `data/downloads/` と `data/generated/`

## 環境変数（キー名のみ）

現行版と同じ名前を使うため、既存の `.env` をそのまま引き継げます。

| 変数 | 意味 |
|---|---|
| `DISCORD_TOKEN` | Botトークン（本体の仕様。コードへ書かない） |
| `DEFAULT_COMMAND_CHANNELS` | 全コマンド共通の許可チャンネルID一覧（カンマ・空白区切り）。未設定は全チャンネル許可、`all` / `*` も全許可 |
| `COMMAND_CHANNELS_<名前>` | コマンド別の許可チャンネル。名前は大文字化し記号を `_` へ置換（例: `COMMAND_CHANNELS_GAME_LOGS`）。設定があれば共通設定より優先 |
| `SUZUSHIRO_DISPLAY_NAME` | メニュー・ランキング・統計の表示名（既定 `suzushiro`） |
| `ENABLE_MESSAGE_CONTENT_INTENT` | テキストコマンドの有効化（`true` 等で有効、既定は無効）。Developer Portal側の Message Content intent 有効化も必要 |

現行版の `SUZUSHIRO_DATA_DIR` / `MABUSABA_DATA_DIR` /
`DB_BACKUP_ON_START` / `DB_BACKUP_RETENTION` / `LOG_LEVEL` は
SabaLang版では使いません（store DBの場所は起動引数 `--store`、
バックアップは下記の退避手順、ログは本体の `--log-level`）。

## 配置（再構築後の復元時）

配置先の例は `/opt/suzushiro-sabalang` です。専用ユーザーで動かし、
書き込みは配置先の `data/` と store DB だけに限ります。

```bash
# 💡 配置先へリポジトリを置き、固定版の本体をvenvへ入れる
python3 -m venv /opt/suzushiro-sabalang/.venv
/opt/suzushiro-sabalang/.venv/bin/pip install -r /opt/suzushiro-sabalang/requirements.lock.txt
mkdir -p /opt/suzushiro-sabalang/data/downloads /opt/suzushiro-sabalang/data/generated
```

`.env` は `.env.example` を元に配置先へ置き、権限を `600` にします。
systemdユニットは `deploy/suzushiro-sabalang.service` を
`/etc/systemd/system/` へ置き、`User` と配置先を実環境に合わせてから
有効化します（現行版と同時起動しないこと。同じトークンで2プロセスが
動くとコマンド登録とボタン応答が競合します）。

## データ移行（games.db → store）

現行版を止めてから行います。移行元は読み取り専用で開かれ、
スクリプトが退避コピーも作りますが、作業前に手動でも
`games.db`（と `-wal` / `-shm` があれば一緒に）を退避してください。

```bash
# 💡 まず件数と残高合計だけ確認する（書き込みなし）
python3 scripts/migrate_games_db.py \
  --db <games.dbの場所> --guild-id <対象ギルドID> \
  --store /opt/suzushiro-sabalang/data/minasebot.store.db --dry-run

# 💡 問題なければ変換する（退避コピー・照合まで自動）
python3 scripts/migrate_games_db.py \
  --db <games.dbの場所> --guild-id <対象ギルドID> \
  --store /opt/suzushiro-sabalang/data/minasebot.store.db \
  --backup-dir /opt/suzushiro-sabalang/backups
```

- `users` のポイント・プレイ数・勝敗、`game_logs` の全履歴、
  ゲーム別集計（`/game-stats` 用）を移します
- 出力JSONの `checks` がすべて `true` であることを確認します
  （人数・残高合計・履歴件数・集計の一致）
- 同じギルドの履歴が移行先に既にある場合は止まります。
  やり直す場合だけ `--replace-history` を付けます
- 旧 `games.db` は切り戻し用にそのまま残し、消しません

## 起動と確認

```bash
# 💡 接続せずに検査と診断をする
.venv/bin/saba check minasebot.saba
.venv/bin/saba doctor minasebot.saba
.venv/bin/saba test .

# 💡 起動する（systemd経由が通常運用）
systemctl start suzushiro-sabalang
journalctl -u suzushiro-sabalang -f
```

起動後の目視確認（実Discord）:

1. プレゼンスが「<Bot名> | 起動して …分」と
   「<Bot名> | 現在時刻 HH:MM JST」を1分ごとに切り替える
2. `/omikuji` の詳細フィールド（願望・恋愛・仕事・金運・健康・
   ラッキー）、`/random`・`/today`、テキストコマンド
   （有効化した場合のみ、許可チャンネル内だけ）
3. `/game` の全9ゲームと「ゲーム選択に戻る」、ポイント増減と
   `/profile`・`/ranking` の一致
4. 管理系 `/game-points`・`/game-logs`（ゲーム絞り込み含む）・
   `/game-stats` が移行前データと一致する
5. `/frame` の全スタイル・影なし・銘板付き、許可チャンネル外での
   拒否文面
6. 許可チャンネル外で各コマンドが現行版と同じ案内文を返す

## 切り戻し

SabaLang版を止め、現行TypeScript版を旧 `games.db` のまま起動し直す
だけです。移行スクリプトは移行元を変更しないため、切り戻しに
変換は要りません。ただしSabaLang版稼働中に増えたポイント・履歴は
旧DBへ戻りません。切り替え直後の確認期間は短く区切り、
問題があれば早めに戻してください。

## 現行版との差異（意図したもの・言語側の制約）

- `/frame` の作者オプション名は `author` ではなく `author_name`
  （SabaLangでは文脈変数 `author` と重なるため）。銘板の字形は
  本体組み込み `frame_image` のフォントで、現行版のNotoSansJPと
  異なります。合成自体は外部スクリプト連携
  （`external_commands` + `run_external`）も可能ですが、組み込みで
  同等のスタイル・影・銘板を生成できるため採用していません
- `/ranking` はサーバー内だけ（member storeがギルド単位のため）。
  ランキング表示はユーザー名ではなくメンションです
- 履歴の保持上限は100000件（本体上限）。`/game-logs` の
  ゲーム絞り込みは直近1000件から探します
- ゲームメニューの操作期限は120秒で、対局状態は
  「ギルド+ユーザー」単位です（同じ人が複数メニューを開くと
  最後のメニューの状態を共有します）
- `/game` の説明文は固定文面です（表示名の差し替えは
  メニュー・ランキング・統計の見出しにだけ効きます）
- 実行ログは本体の `execution_log` 形式で、現行版の
  `[exec]` 行形式とは異なります
