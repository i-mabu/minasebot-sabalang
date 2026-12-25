# 🐟 SabaLang版「水無瀬組」試作

[English](README.md) | [日本語](README.ja.md)

SabaLang v0.22.0 で、水無瀬組（minasebot / suzushiro）をどこまで書けるか試した試作です。v0.7.0時点の不足一覧と現行本体を突き合わせて棚卸しし、日付・時刻、プレゼンス、添付受け取り・画像返信、画像処理は既に本体にあったため試作へ実装しました。あわせて第20段階のチャンネル制限・実行ログ・数値整形・ブロックスコープ・セッション状態・移行支援へ追随し、v0.21.0 の `frame_image` で額縁を素材なしに生成できるようにし、v0.22.0（実接続の堅牢化）へ追随しました。

**本番置き換え用ではありません。** 本番の水無瀬組には触れていません。2026-12-23〜24にテスト用Botで実Discord接続し、`/omikuji`・`/game`・`/profile`・`/ranking`・Quiz・`/frame`（額縁生成含む）の動作を確認済みです。それ以外（`/random`・`/today`、テキストコマンド、Quiz以外のゲーム、管理系コマンド、プレゼンスの長時間の交互表示等）は偽Discordまでの確認です。秘密情報や実IDは書かず、環境変数名とプレースホルダだけを使っています。

## 使い方

実行には [SabaLang本体](https://github.com/i-mabu/sabalang) が必要です。本体をインストールしたうえで、このリポジトリのフォルダで次を実行してください。

```bash
saba check <ファイル>.saba   # 検査だけ（接続しません）
saba test .                  # 偽Discordでテスト（接続しません）
```

実Discord接続はテスト用Botでの確認までで、本番への接続・置き換えは未実施です。実接続する場合は、本体のREADMEに従って環境変数でトークン等を設定してください（値はコードへ書かないでください）。テキストコマンド用の `message_content` は特権intentのため、Developer Portal側での有効化も前提です。

## ファイル

| ファイル | 内容 |
|---|---|
| `minasebot.saba` | 試作本体 |
| `minasebot.test.json` | `saba test` 用の期待文字列 |
| `MISSING_FEATURES.md` | 解消済み・残件・対象外と理由 |

## 実装できたもの

- `/omikuji`: 7種（大吉〜大凶）のEmbed表示。日付・時刻（`today()`）で**日替わり固定**し、同じ日は何度引いても同じ結果です（テキストコマンドも共通）
- `/random` / `/today`: 通常10種＋ `chance(0.05)` の激レア／超レア
- テキストコマンド: `!omikuji` / `おみくじ`、`random` / `ランダム`、`today` / `今日`（完全一致、スラッシュと共通関数）。環境変数 `MINASEBOT_COMMAND_CHANNELS` の許可チャンネルでのみ反応し、未設定時は安全側として反応しません
- プレゼンス: 起動時に「起動して <経過時間>」を表示し、schedule（1分周期）で「現在時刻 HH:MM JST」と交互に切り替えます（`set_presence`＋`bot.uptime`＋`format_datetime`、タイムゾーンは `Asia/Tokyo`）
- `/game`: ボタンメニュー（サイコロ、コイントス、じゃんけん、スロット、HIGH & LOW、**Blackjack、数字当て、Quiz、Roulette**）。メニューは1回だけ遊べ、二重クリックや古いメニューからの再実行ではポイントが二重に増減しません。HIGH & LOWは今のカードを見せてから大小を選べます
  - ポイント増減は既存5種が現行仕様どおり（サイコロ +10/-5、じゃんけん +15/-5、スロット +15/+50/-5、HIGH & LOW +20/-5、コイントスは表示のみ）。拡張4種はBlackjack +20/-5、数字当て +20/-5、Quiz +15/-5、Roulette 赤黒+10・緑+50・外れ-5です
  - 初期ポイント100pt、5pt未満では負けのあるゲームを実行不可
  - 拡張4種の対局状態はセッション状態（`session_set` 等、期限つき）で保持します。Blackjackは手札と合計を表示します（絵札10、Aの11→1倒し対応）
  - 結果は共通関数で保存し、履歴にも記録します
- `/profile [user]`: ポイント、プレイ数、勝敗、引き分け、**勝率**（`percent` で「62.5%」形式に整形。ブロックスコープのシャドーイングも使用）
- `/ranking`: `top_members` で上位10件（メンション形式で表示し、退出済みメンバーでもIDの生表示になりません）
- `/game-points`: 管理者（サーバー管理権限）によるポイント調整（整数のみ）。理由も履歴へ記録
- `/game-logs [user]`: 履歴の最新20件
- `/game-stats`: 記録数、参加メンバー、総プレイ数（全体勝率つき）、総ポイント
- `/frame`: 添付画像（`attachment` 型、png/jpg/jpeg/webp、10MBまで）を受け取り、`frame_image` で素材なしに額縁を生成して画像添付で返します
  - `style`（金/木/黒/白/銀、既定は金）、`shadow`（壁と影、既定で有効）、`title` / `author_name`（下辺プレートへ刻むタイトル・作者名、任意）を現行suzushiroの仕様に寄せて付けました
  - 壊れた画像や取得失敗、保存先への書き込み失敗は日本語の `SabaError` として捕捉できるため（本体v0.20.3〜v0.20.4）、汎用エラーではなく日本語の案内を返します。画像処理で応答が長引いても本体が2秒で自動deferするため（v0.20.2）、明示的な `defer` は書いていません。v0.22.0では画像処理自体も別スレッド化され、PNG展開の打ち切りと寸法検査で展開爆弾も防がれます
- チャンネル制限: `/game`・`/profile`・`/ranking` は `only_in_channel_env "MINASEBOT_COMMAND_CHANNELS"`、`/frame` は `only_in_channel_env "MINASEBOT_FRAME_CHANNELS"` で、環境変数に書いたチャンネルID（カンマ・空白区切り）でだけ使えます。**未設定時は安全側としてどこでも使えません**（現行の `DEFAULT_COMMAND_CHANNELS` / `COMMAND_CHANNELS_<NAME>` 相当）。使う場合は必ず環境変数を設定してください
- 実行ログ: bot宣言の `execution_log enabled` で、コマンド実行の開始・終了・エラーを自動出力します（本文や値は出しません）

## 環境変数の一覧と意味（値は書きません）

| 環境変数 | 意味 |
|---|---|
| `DISCORD_TOKEN` | Botトークン（本体の仕様。コードへ書かない） |
| `MINASEBOT_COMMAND_CHANNELS` | `/game`・`/profile`・`/ranking` とテキストコマンドの許可チャンネルID一覧。未設定時はスラッシュ側がどこでも使えません |
| `MINASEBOT_FRAME_CHANNELS` | `/frame` の許可チャンネルID一覧。未設定時はどこでも使えません |

## 既存DB移行（import-store手順）

試作では実DBに触れていません。既存ユーザーのポイント・戦績を引き継ぐ場合は、本体の移行支援CLI `saba import-store` を使います。

1. 既存DB（`games.db` 等）は**読み取り専用**で開かれますが、念のため作業前にコピーを取ってください。
2. member項目の `scope_id` は「ギルドID:ユーザーID」形式です。既存DBのユーザーIDだけでは引けないため、その形式へ変換した中間JSONを用意します（項目は `points` / `plays` / `wins` / `losses` / `draws`。値は例です）。

   ```json
   {"member": {"<guild_id>:<user_id>": {"points": 250, "plays": 10, "wins": 6, "losses": 3, "draws": 1}}}
   ```

   CSV（`scope,scope_id,field,value` 列）や、既存表の形のまま `--scope member --field points --id-column <列名>` で1項目ずつ取り込む形も使えます。ただしその場合もID列は「ギルドID:ユーザーID」形式へ変換済みである必要があります。
3. まず `--dry-run` で型検査と件数だけ確認します（書き込みなし）。

   ```bash
   saba import-store minasebot.saba --from migrated.json --dry-run
   ```

4. 問題なければ取り込みます。既存値は既定で見送り、上書きしたい場合だけ `--overwrite` を付けます。保存先は既定で `.saba` の隣で、`--store` で指定できます。

   ```bash
   saba import-store minasebot.saba --from migrated.json
   ```

履歴（`game_logs`）の移行は `import-store` の対象外です（store項目だけが対象）。履歴を引き継ぐ場合は別途変換が必要です。

## 検証

GitHub ActionsのCIでも、pushとPRごとに本体v0.22.0（タグ固定）で全`.saba`の`saba check`と`saba test .`を回します（実Discordへは接続しません）。

本体v0.22.0で検査と偽Discordのテストを確認しました。

```bash
saba check minasebot.saba
# OK: minasebot-prototype（コマンド 10 件、ハンドラ 34 件、モーダル 0 件、store 2 件、schedule 1 件、reminder 0 件、extension 0 件、ファイル 1 件）

saba test .
# 14 件成功、0 件失敗（全 14 件）
```

2026-12-23〜24にはテスト用Botで実Discord接続し、`/omikuji`・`/game`・`/profile`・`/ranking`・Quiz・`/frame`（額縁生成含む）の動作を確認しました。この実接続で見つかった本体側の不具合（チャンネル表示生成の例外、部品なし送信と自動defer、書き込み失敗の例外、intent名の対応表と部品容量の検査）は本体v0.20.1〜v0.20.4で修正済みです。実接続で未確認なのは `/random`・`/today`、テキストコマンド、Quiz以外のゲーム、管理系コマンド（`/game-points`・`/game-logs`・`/game-stats`）、プレゼンスの長時間の交互表示、`/frame` の全スタイル・影なし・プレート付きの組み合わせです（これらは偽Discordで確認済み）。

`saba test` では環境変数を注入できないため、チャンネル制限つきコマンド（`/game`・`/profile`・`/ranking`・`/frame`）は制限の案内文を期待値にしています。あわせて、環境変数を注入した偽Discordで横断確認しました: おみくじの日替わり固定、プレゼンスの交互切り替え、許可チャンネル内での `/game`・`/profile`（勝率表示）と許可外での拒否、拡張ゲーム4種のボタン遷移、`/frame` の全スタイル・影なし・プレート付きの添付返信、実行ログの自動出力。`import-store` はダミーJSONの `--dry-run` で手順を確認しました（実DBには触れていません）。

2026-12-23には全コマンド・全ボタン・異常系（ポイント不足、権限不足、DM、チャンネル制限の未設定／設定時、添付の形式・サイズ・破損、二重クリック等）を偽Discordで96項目確認し、見つかった不具合（HIGH & LOWで今のカードが見えない、ポイント調整で小数が通る、壊れた画像で汎用エラーになる、プロフィール見出しがユーザー名表示、ランキングで退出済みメンバーがID生表示、ボタンの二重実行で二重精算）を修正しました。ゲームの配分は各300回の試行で想定どおりの増減だけが出ることも確認しています。

## 残る不足

P0〜P2の言語側不足は解消しました。残るのは実接続の未確認範囲（上記）、履歴移行などです。詳しくは [MISSING_FEATURES.md](MISSING_FEATURES.md) を参照してください。
