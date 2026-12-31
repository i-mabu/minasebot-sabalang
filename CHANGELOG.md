# 📝 更新履歴

## [Unreleased]

- CONTRIBUTINGを日本語正本化し（日本語 `CONTRIBUTING.md`／英語 `CONTRIBUTING.en.md`）、言語切替リンクと参照を更新した。

- 文書: 日本語READMEを正本の `README.md` とし、英語READMEを `README.en.md` へ移して、言語切替リンクと参照を更新した。最小構成の `.editorconfig` も追加した。

- 依存関係の不安定化を防ぐ機構をnightcalm-sabalangと同じ形へそろえた（`sabalang-version.txt` 一元化、本体v0.22.0のコミット固定と `requirements.lock.txt`、一致検査、CI依存監査 `pip-audit`、Dependabot週次・minor/patchグループ化・major分離、更新・戻し手順の文書化）。本体の版は上げておらず、テスト配置への反映は含まない。Pillow 13.0.0のCVE-2026-137940は修正版が無いため監査で1件だけ除外（2026-12-25確認）

- イシュー・プルリクエスト運用を全リポジトリ共通の形へ統一した（小さい話題ごとにイシューを一つ作成し、節目ごとにメモコメントを残す。イシューテンプレート3種、PRテンプレート、ラベル体系、CONTRIBUTINGの明記）。

- 試作のため独自のバージョン・タグ・Releaseは作らず、SabaLang本体の版に追随する。変更は `[Unreleased]` へ記録する。

- READMEを英日二本立てにした（`README.md` 英語・`README.ja.md` 日本語、冒頭に言語切替リンク）。行数表記は陳腐化するため外した

- CIワークフローを追加した。pushとPRで、SabaLang本体v0.22.0
  （タグ固定、discord/image拡張込み）を入れて全`.saba`の
  `saba check`と`saba test .`（偽Discord、実Discordへは接続しない）
  を回す。テスト件数が減った場合と、`.saba`へ実ID・トークンらしい
  値が混ざった場合は失敗として出す
- `.gitignore`へstore DBのWAL/SHM・`.env.*`・生成フォルダの
  除外を追加した
