# アプリ別の導入と交代引継ぎ

**インストールするときも、会話で呼び出すときも、選ぶ名前は `pdt-workspace` です。** どのアプリでも、同じ一つのプラグインに同名のスキルが一つ入っています。候補がプラグインとスキルの二段に分かれる画面では、どちらも `pdt-workspace` を選んでください。Gemini Webではプラグインを入れず、同じ名前でスキルを登録します。

プラグインは、空のローカルフォルダに作業領域を新しく作る（端末コマンドを実行できるアプリだけ）、同じフォルダで再開する、指定した外部ストレージのフォルダから再開する、の三つを受け持ちます。プラグインを更新しても、既存の作業領域の規則は変わりません。作業領域の更新は、[テンプレートの更新手順](template_update_guide.md)で行います。

| 環境 | 導入方法 | 確認できた範囲 |
|---|---|---|
| ChatGPT Work（Mac） | リリースの `pdt-marketplace.zip` を展開し、その中の `pdt-marketplace` をローカル配布元として登録。`pdt-workspace` をインストールし、作業対象には配布元とは別のフォルダを選ぶ | 空フォルダでの初期化と作業開始（v2.12.0までのWork版で確認）。統合版で、空フォルダでの新規初期化、project作成、別の会話からの再開を確認。配布元の登録は、zipを会話に添付してAIに頼む方法でも行えた |
| Claude Cowork | カスタマイズのプラグイン追加から `pdt-workspace.plugin` を指定（ZIP指定なら同内容の `pdt-workspace.zip`）。独立した追加スキルは不要 | Workと同じPC・同じフォルダで下書きと進捗を更新。Driveだけの再開では読取・提案まで。別途、Drive＋Google Docs接続で既存Googleドキュメントの直接編集を確認（v2.12.0までのCowork版で確認）。統合版で、空フォルダでの新規初期化、project作成、別の会話からの再開を確認。新規初期化では、資材を一時ファイルとしてフォルダ経由でPCに渡すため、フォルダ内の削除の許可を求められることがある |
| Claude Code | `pdt-marketplace.zip` を展開し、`/plugin marketplace add "/展開先/pdt-marketplace"` のあと `/plugin install pdt-workspace@pdt-workspace-distribution` | 未確認 |
| Gemini Web | カスタマイズ → スキル → 作成 → 手動で作成。下の3欄を登録し、新しい会話で選択 | Driveだけで指定タスクの下書きと次の作業を読み、続きを提案。既存Markdownの直接保存は確認していない |

配布物は[GitHub Releases](https://github.com/Keiichiro-Tsukamoto/project-directory-template/releases)から利用する版を選ぶ。Workでローカル配布元の登録が必要な場合は、CLIが使える環境で `codex plugin marketplace add "/展開先/pdt-marketplace"` を一度実行し、アプリを再起動する。自分でコマンドを打たずに、`pdt-marketplace.zip`を会話に添付し、消えない場所（例：`~/pdt-plugins/`）への展開と登録をAIに頼んでもよい。そのあとのアプリの再起動とインストールは自分で行う。作業のたびにコマンドを実行する必要はない。v2.12.0以前の `work-marketplace` を登録している場合は、`codex plugin marketplace remove pdt-workspace-distribution` で外してから登録し直す。

## Gemini Webの登録内容

**名前**：`pdt-workspace`

**説明**：指定したDriveフォルダの作業領域から、進行中のタスクを読み、続きを提案する。

**指示**：指定されたDriveフォルダだけを対象に、直下の `_control/rules.md` と、そこから指定されるリモート用ガイド・保存先記述に従う。Driveから直接読み、指定projectのタスク詳細・正規入力から次の作業を確認する。対象が不明または読めなければ止まる。読取結果とチャット内の提案だけを返し、編集済みコピー、形式変換、権限変更、更新・完了の報告で代用しない。

## 作業を交代する

送信側の編集を止める。同じPCなら受信側で同じ作業フォルダを選ぶ。外部ストレージ経由なら[保存と交代](../_control/reference/remote_workspace.md)の手順で、承認したprojectの新規・更新済み確定成果物、起動用管理情報、指定タスクの詳細と必要な入力だけを保存する。他タスクのWIPは送らない。確定成果物は指定タスクの入力にないものも含む。受信側には外部ストレージのフォルダのURL、Project ID、Task IDを渡す。

> この作業領域で、project「対象のID」のタスク「対象のID」を再開してください。

**下書きと進捗の両方を保存できなければ、どちらも編集しない。** 通常のMarkdownを同じIDに保存する操作は試験したDrive接続では利用できなかった。Googleドキュメント単体の編集成功は、Markdownの管理情報まで更新できることを意味しない。保存不能・不明ならチャットに案だけを返す。保存開始後に一部で失敗した場合は、元ファイルを読み直して更新済みと未更新を区別する。同時編集、自動同期、Grok対応は対象外。
