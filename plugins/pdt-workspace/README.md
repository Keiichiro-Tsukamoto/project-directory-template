# pdt-workspace

[project-directory-template](https://github.com/Keiichiro-Tsukamoto/project-directory-template) の作業領域を開くプラグインです。AIサービスに依存せずに使えるMarkdownのハーネスで、案件ごとの作業領域、タスクの管理表、成果物のフェーズ管理、外部資料の参照管理を提供します。

このプラグインのスキル `pdt-workspace` は、次の三つを受け持ちます。

- 空のローカルフォルダーに作業領域を新しく作る（端末コマンドを実行できるアプリだけ）
- 同じフォルダーで、以前の作業を再開する
- 指定した外部ストレージ（Googleドライブ、OneDrive、SharePointなど）のフォルダーから、途中の作業を再開する

## インストール

- Claude Code：`/plugin marketplace add Keiichiro-Tsukamoto/project-directory-template@dist` のあと `/plugin install pdt-workspace@pdt-workspace-distribution`
- ChatGPT Work・Codex：`codex plugin marketplace add Keiichiro-Tsukamoto/project-directory-template --ref dist` のあと、アプリのプラグイン一覧から `pdt-workspace` を入れる
- Claude Cowork：Releasesの `pdt-workspace.plugin` を、カスタマイズのプラグイン追加で指定する

## 使い方

作業対象に空のフォルダーを選び、「`pdt-workspace`で、このフォルダーに作業領域を作ってください」と頼みます。再開するときは、同じフォルダーを選び、「`pdt-workspace`で、Project ID「対象のID」の作業を再開してください」と頼みます。

規則は作業領域の `_control/rules.md` が正本です。プラグインを更新しても、既存の作業領域は変わりません。アプリごとの導入方法と確認できた範囲は、配布元の `reference/app_handoff.md` を参照してください。
