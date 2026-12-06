# アプリ別の導入と交代引継ぎ

| 環境 | 導入方法 | 確認できた範囲 |
|---|---|---|
| ChatGPT Work（Mac） | リリースの `pdt-work-marketplace.zip` を展開し、その中の `work-marketplace` をローカル配布元として登録。`pdt-workspace` をインストールし、作業対象には配布元とは別のフォルダを選ぶ | 空フォルダでの初期化と作業開始 |
| Claude Cowork | カスタマイズのプラグイン追加から `pdt-workspace-cowork.plugin` を指定（ZIP指定なら同内容の `.zip`）。独立した追加スキルは不要 | Workと同じPC・同じフォルダで下書きと進捗を更新。新規初期化はしない。Driveだけの再開では読取・提案まで。別途、Drive＋Google Docs接続で既存Googleドキュメントの直接編集を確認 |
| Gemini Web | カスタマイズ → スキル → 作成 → 手動で作成。下の3欄を登録し、新しい会話で選択 | Driveだけで指定タスクの下書きと次の作業を読み、続きを提案。既存Markdownの直接保存は確認していない |

配布物は[GitHub Releases](https://github.com/Keiichiro-Tsukamoto/project-directory-template/releases)から利用する版を選ぶ。Workでローカル配布元の登録が必要な場合は、CLIが使える環境で `codex plugin marketplace add "/展開先/work-marketplace"` を一度実行し、アプリを再起動する。作業のたびにコマンドを実行する必要はない。

## Gemini Webの登録内容

**名前**：`pdt-drive-resume`

**説明**：指定したDriveフォルダの作業領域から、進行中のタスクを読み、続きを提案する。

**指示**：指定されたDriveフォルダだけを対象に、直下の `_control/rules.md` と、そこから指定されるリモート用ガイド・保存先記述に従う。Driveから直接読み、指定projectのタスク詳細・正規入力から次の作業を確認する。対象が不明または読めなければ止まる。読取結果とチャット内の提案だけを返し、編集済みコピー、形式変換、権限変更、更新・完了の報告で代用しない。

## 作業を交代する

送信側の編集を止める。同じPCなら受信側で同じ作業フォルダを選ぶ。Drive経由なら[保存と交代](../_control/reference/remote_workspace.md)の手順で、承認したprojectの新規・更新済み確定成果物、起動用管理情報、指定タスクの詳細と必要な入力だけを保存する。他タスクのWIPは送らない。確定成果物は指定タスクの入力にないものも含む。受信側にはDriveフォルダのURL、Project ID、Task IDを渡す。

> この作業領域で、project「対象のID」のタスク「対象のID」を再開してください。

**下書きと進捗の両方を保存できなければ、どちらも編集しない。** 通常のMarkdownを同じIDに保存する操作は試験したDrive接続では利用できなかった。Googleドキュメント単体の編集成功は、Markdownの管理情報まで更新できることを意味しない。保存不能・不明ならチャットに案だけを返す。保存開始後に一部で失敗した場合は、元ファイルを読み直して更新済みと未更新を区別する。同時編集、自動同期、Grok対応は対象外。
