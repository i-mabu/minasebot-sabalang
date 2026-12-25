# コントリビューションガイド

[English](CONTRIBUTING.md) | [日本語](CONTRIBUTING.ja.md)

## イシューとプルリクエスト

- イシューは小さい話題ごとに一つ作成してください。大きな作業は
  小さい話題へ分けてイシューを切り、親イシューには子イシューへの
  リンクと全体像だけを残してください。
- 作業の節目ごとに、進捗・判断と理由・検証結果・残件をメモとして
  イシューへコメントでまとめて追加してください。イシューを閉じる前に
  結果（コミット、テスト・CI、未確認事項）をコメントし、イシューだけ
  読めば経緯が追える形にしてください。
- イシューテンプレート（バグ報告 / 機能要望 / 作業）を使ってください。
  ラベルは種類 `bug` / `enhancement` / `task` / `documentation`、
  優先度 `priority: high` / `priority: low`、
  状態 `blocked` / `needs decision` です。
- Pull Request は小さく、1イシューの範囲に絞り、`Closes #<番号>` で
  イシューと連携してください。検証結果を書き、CI が緑のときだけ
  マージしてください。
- コミットメッセージは英語の
  [Conventional Commits](https://www.conventionalcommits.org/) 形式で、
  コミットには GPG 署名を付けてください。
- 秘密情報や個人情報をイシュー・Pull Request に書かないでください。
  伏せてから貼ってください。

## 依存関係の更新

- SabaLang本体の版は `sabalang-version.txt` が正本で、本体は
  `requirements.lock.txt` でコミット固定し、推移的依存も同ファイルで
  版固定します。CIやREADMEへ別の固定を書かないでください。導入は
  `pip install -r requirements.lock.txt` を使います。
- 本体を上げる場合は、`sabalang-version.txt`、ロックのコミットと
  推移的依存、READMEの版表記を同じ変更で更新し、
  `python scripts/check_dependencies.py --installed` と
  `pip-audit -r requirements.lock.txt --no-deps --disable-pip` と
  `saba check` / `saba test .` を通してください。片方だけの更新は
  CIの一致検査で止まります。テスト配置への反映は別途判断します。
- 依存更新は Dependabot の PR（週次、minor/patch はグループ化、major は
  個別、GitHub Actions も対象）でも提案されます。本体の固定上げは
  手順どおり手で行い、PRは検証材料として扱ってください。CIが緑の
  ものだけ取り込んでください。
- 監査の除外は、修正版が無い場合だけ理由と確認日を添えて1件ずつ
  入れてください（現在は Pillow 13.0.0 の CVE-2026-137940、
  2026-12-25確認）。修正版が出たら除外を外して版を上げてください。
- 戻す場合は、更新コミットを revert するだけで版ファイルとロックが
  一緒に戻ります。ロックだけ・版ファイルだけを戻さないでください。
