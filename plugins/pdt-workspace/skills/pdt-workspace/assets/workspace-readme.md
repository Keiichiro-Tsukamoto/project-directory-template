# {{PROJECT_NAME}}

複数のprojectを管理する作業領域です。同じ利用者・LLM・プログラムに見せてよい情報だけを置き、アクセス権限の異なる案件は別の作業領域へ分けてください。

## 作業を始める

アプリ別のプラグイン導入・Driveでの再開は[交代引継ぎの案内](reference/app_handoff.md)を参照してください。

このディレクトリ全体をLLMの作業対象として指定し、次の指示を渡してください。

> 最初に`_control/rules.md`を読み、その規則に従って、新規projectの作成と初期化を進めてください。

既存projectを再開する場合は、次のように指定します。

> 最初に`_control/rules.md`を読み、Project ID「対象のID」の作業を再開してください。

案件の背景・目的・目標は各projectで管理します。基本操作にPythonやGitは必須ではありません。共有管理情報の並行更新を行う場合は、[管理操作の手順](_control/tools/shared_operations/README.md)に従ってください。

## 別の既存projectを取り込む

別の作業領域で管理していたprojectをこの作業領域へ移す場合は、フォルダのコピーを用意して、次の指示を渡してください。複数あるときは一つずつ移します。

> 最初に`_control/rules.md`を読んでください。別の作業領域のproject「元のID」のフォルダのコピーを用意したので、`_control/reference/operation_guide.md`の「既存projectを取り込む」に従って、この作業領域に移してください。元資料は保持し、削除・Git変更は承認まで行わないでください。

管理情報のない通常の資料フォルダを使う場合は、[既存資料からの新規作成](_control/reference/operation_guide.md#既存資料から新規projectを作る)へ進みます。

取込対象は別の作業領域内のprojectです。フォルダごと移し、作業領域をまたぐ参照（`workspace:`付きのパスと依存の記録）を確かめてから、検査ツールで確認します。タスクと成果物はprojectごとに保持し、既定ではGit履歴を統合しません。詳しくは[取込手順](_control/reference/operation_guide.md#既存projectを取り込む)を参照してください。

## 更新とフィードバック

> `_control/rules.md`に従い、`library/current/skills/template-update/SKILL.md`を使って既定更新元から更新案を作成してください。反映は承認まで行わないでください。

フィードバックは`library/current/skills/product-feedback/SKILL.md`を指定して下書きを依頼できます。外部投稿は別途承認します。保守対象は[対応バージョン](_control/reference/operation_guide.md#対応バージョン)を参照してください。

## ライセンス

`PROJECT_DIRECTORY_TEMPLATE_LICENSE`はテンプレート由来部分のMIT Licenseです。この作業領域内の独自資料・各project全体を自動的にMITへ変更するものではありません。
