<!-- project-directory-template:source-readme -->
# project-directory-template

ナレッジワーカーがAIと一緒に仕事を進めるための作業環境（ハーネス）です。決まった構成のフォルダーとMarkdownの規則ファイルでできていて、フォルダー全体をAIの作業対象に指定して使います。ファイルを読み書きできるAIサービスであれば、ChatGPTでもClaudeでも同じ規則で動きます。

これはv4.2.0の作業領域版です。保守対象は[対応バージョン](_control/reference/operation_guide.md#対応バージョン)を参照してください。

## できること

- **案件ごとに分ける**：一つの作業領域に複数のprojectを置きます。AIは指定されたprojectの、そのタスクに必要な資料だけを読みます。
- **ゴールと経緯を残す**：projectには背景・目的・目標と、今も効いている決定事項を書きます。タスクには目標、実行計画、経緯、次の行動を書くので、会話が変わっても続きから再開できます。
- **成果物を段階で分ける**：作業中は`wip/`、人が承認したものは`current/`、旧版と完了記録は`archive/`に置きます。
- **外部資料は参照として扱う**：Googleドライブなどの資料はコピーせず、どこにある何を正本とするかを記録して使います。
- **大事な操作は人が決める**：成果物の確定、タスクの完了、削除、外部への共有は、人の承認を得てから行います。
- **AIサービスを乗り換えられる**：作業の状態はすべてファイルにあるので、Googleドライブなどの外部ストレージを介して別のAIサービスに作業を引き継げます。

## はじめかた

始め方は二つあります。GitHubを使わないなら、プラグインから始めるのが手軽です。

### プラグインで始める

AIアプリに`pdt-workspace`というプラグインを入れると、空のフォルダーに作業領域を作るところから、AIに任せられます。どのアプリでも同じプラグインです。

| アプリ | 入れ方 |
|---|---|
| ChatGPT Work・Codex | `codex plugin marketplace add Keiichiro-Tsukamoto/project-directory-template --ref dist` を一度実行し、アプリのプラグイン一覧から`pdt-workspace`を入れる |
| Claude Code | `/plugin marketplace add Keiichiro-Tsukamoto/project-directory-template@dist` のあと、`/plugin install pdt-workspace@pdt-workspace-distribution` |
| Claude Cowork | [Releases](https://github.com/Keiichiro-Tsukamoto/project-directory-template/releases)から`pdt-workspace.plugin`をダウンロードし、カスタマイズのプラグイン追加で指定する |

入れたら、空のフォルダーを作業対象に選び、「`pdt-workspace`で、このフォルダーに作業領域を作ってください」と頼みます。作業領域ができたら、下の「最初のprojectを作る」に進みます。前の作業を続けるときは、同じフォルダーを選んで「`pdt-workspace`で、Project ID「対象のID」の作業を再開してください」と頼みます。

新しく作るには、AIが端末コマンドを実行できるアプリが要ります。実行できないアプリでは再開だけができます。アプリごとに確かめた範囲と、Gemini Webでの使い方は、[アプリ別の導入と交代引継ぎ](reference/app_handoff.md)にあります。

### GitHubのテンプレートで始める

1. GitHubの「Use this template」で新しいリポジトリを作ります。初回に自動処理が動き、READMEを作業領域用に書き換え、配布元のLICENSEを`PROJECT_DIRECTORY_TEMPLATE_LICENSE`に改名します。自動処理が使えないときは、[手動初期化](reference/template_update_guide.md#新規作成時の手動初期化)に従ってください。すでに使っている作業領域では、この初期化を実行しないでください。
2. 手元に取得したフォルダー全体を、AIの作業対象に指定します。共有のローカルフォルダーで編集する場合と、外部ストレージ経由で使う場合では、使える機能が違います。

### 最初のprojectを作る

1. AIに次のように頼みます。最初のタスクで、projectの背景・目的・目標を一緒に整理します。

   > 最初に`_control/rules.md`を読み、その規則に従って、新規projectの作成と初期化を進めてください。

2. 次からは、projectを指定して再開します。

   > 最初に`_control/rules.md`を読み、Project ID「対象のID」の作業を再開してください。

一つの作業領域には、同じ利用者・AI・プログラムに見せてよい情報だけを入れてください。閲覧権限の違う案件は、作業領域を分けます。Markdownの規則は技術的なアクセス制限にはならないので、アクセス権限は利用環境で設定してください。

## フォルダーの構成

```text
<作業領域>/
├── _control/            共通の規則・ガイド・管理プログラム、作業領域の管理タスク
│   └── rules.md         AIが最初に読む規則
├── projects/
│   └── <project-id>/    案件ごとの定義・タスク・成果物・参照資料
├── library/             全projectで共通に使う資料・スキル
└── profiles/            利用者ごとの手順・素材・スキル（必要なときに作る）
```

各projectは`_control/`、`wip/`、`current/`、`reference/external/`、`archive/discarded/`を持ちます。規則は`_control/rules.md`の一か所だけで、project用の規則ファイルは作りません。既存のソースコードなどの配置を、一律に変える仕組みではありません。

## よく使う依頼

### 既存のprojectに外部資料を追加する

資料は元の場所に残したまま、参照として追加します。

> `_control/rules.md`に従い、Project ID「対象のID」で、指定する外部資料を元の場所に残したまま参照追加してください。`_control/reference/operation_guide.md`の「既存projectへ外部資料を参照追加する」を使い、新しい作業はprojectのWIPで行ってください。元資料の変更・移動・削除はしないでください。

取得先、対象の範囲、使えるアクセス手段をあわせて伝えてください。登録しただけでは権限は増えません。AIが読めない環境では、必要な部分の提供を頼まれます。詳しくは[参照追加の手順](_control/reference/operation_guide.md#既存projectへ外部資料を参照追加する)を参照してください。

### 別の作業領域からprojectを取り込む

別の作業領域で管理していたprojectは、フォルダごと移せばおおむねそのまま使えます。AIは、作業領域をまたぐ参照（`workspace:`付きのパスと依存の記録）を一緒に確かめてから、検査ツールで確認します。

> 最初に`_control/rules.md`を読んでください。別の作業領域のproject「元のID」のフォルダのコピーを用意したので、`_control/reference/operation_guide.md`の「既存projectを取り込む」に従って、この作業領域に移してください。元資料は保持し、削除・Git変更は承認まで行わないでください。

タスクと成果物はprojectごとに保持し、既定ではGitの履歴を統合しません。管理情報のない普通の資料フォルダーから始めるときは、[既存資料からの新規作成](_control/reference/operation_guide.md#既存資料から新規projectを作る)を使います。詳しくは[取込手順](_control/reference/operation_guide.md#既存projectを取り込む)を参照してください。

### 外部ストレージに保存して、別のAI環境で続ける

フォルダーの構成はそのままに、管理情報・成果物・必要な作業途中の資料を、GoogleドライブやMicrosoft 365（OneDrive・SharePoint）などの外部ストレージに保存し、担当するAI環境を交代できます。

使える環境なら、作業領域をGoogleドライブのデスクトップアプリやOneDriveの同期フォルダーの中に置くのがいちばん手軽です。保存は同期アプリが行うので、AIは保存のための操作をしません。同期アプリが使えないときは、AIがコネクターで保存します。保存先の運用方針で確定した成果物の正本を外部にすると決めておけば、成果物を`current/`に確定するたびに、AIが外部にも保存します。

交代するときは、次のように頼みます。

> `_control/rules.md`に従い、`_control/reference/remote_workspace.md`を使って、指定する外部ストレージのフォルダーへの保存と交代引継ぎを進めてください。ローカル資料の削除は、保存確認後に対象を提示し、承認を待ってください。

新しい環境では、保存先フォルダーのURLと新しい空の作業場所を指定し、「保存先の`_control/rules.md`から入り、必要な一式を元の配置で取得して作業を再開してください」と頼みます。必要なファイルだけを取得すればよく、全本文をAIに読ませる必要はありません。

Googleドキュメントなどの純正形式は正本を直接使い、別の形式に勝手に変換しません。自動同期や同時編集の調停は行いません。使える接続機能はアプリによって違います。詳しくは[リモート保存と交代引継ぎ](_control/reference/remote_workspace.md)を参照してください。

### 定期タスクから作業領域を使う

パソコンのフォルダーを使う定期タスクは、パソコンが切れていると動きません。作業領域を同期アプリで外部ストレージに同期し、定期タスクには外部ストレージから読ませると、パソコンが切れていても動きます。

> `_control/rules.md`に従い、Project ID「対象のID」で、`_control/reference/scheduled_runs.md`を使って、次の定期タスクをパソコンなしで動くように直してください。作業領域のフォルダーのURLは「外部ストレージのURL」です。今の指示文は次のとおりです。

定期タスクは作業領域を読むだけにし、結果は報告やスプレッドシートなど、作業領域の外に出します。指示文も成果物としてprojectに残すので、別のAIサービスに移るときも作り直さずに済みます。同期の設定と、アプリへの登録の承認は、自分で行います。

### テンプレートを更新する

> `_control/rules.md`に従い、`library/current/skills/template-update/SKILL.md`を使って既定更新元から更新案を作成してください。反映は承認まで行わないでください。

プラグインを新しい版にしても、すでにある作業領域は変わりません（ChatGPT Work・Codexでは`codex plugin marketplace upgrade`、Claude Codeでは`/plugin marketplace update`でプラグインを更新できます）。作業領域を新しい版にするには、この依頼で更新案を作ります。

新しい版を、使っている作業領域に上書きコピーしないでください。更新案では、README・既存のコード・固有の資料を残す対応表と、元に戻す手順を用意し、承認してから切り替えます。更新が終わったら、各projectは新しい会話で再開してください。

### 不具合や要望を報告する

`library/current/skills/product-feedback/SKILL.md`を指定して、報告の下書きを頼めます。外部への投稿は、別に承認してから行います。

## 常駐エージェントに入れる指示

アプリの常駐指示や説明欄に入れる場合は、次の例が使えます。`<root>`には、実際に指定した作業領域の絶対パスを入れます。例を置いただけでは、各アプリに自動で設定されません。

作業を始める担当（親）用：

> 作業領域は`<root>`です。新しい依頼への着手・再開前に`<root>/_control/rules.md`を読み、その起動手順に従ってください。対象はProject ID「対象のID」です。作業領域管理ならその旨を指定します。記憶した古いパスや手順で代用せず、対象不明なら確認してください。

親から分担を受ける担当（子）用：

> 作業領域は`<root>`です。`<root>/_control/rules.md`と`<root>/_control/reference/model_routing_and_delegation.md`に従い、親が指定した管理範囲・Task ID・入力・WIP出力先を引き継いでください。独立したタスクの登録・開始や管理表更新は行わず、不足・競合・成果は親の指定経路で返してください。

親は作業を渡すたびに、具体的な割当を伝えます。共通規則の細則は常駐指示に写さないでください。規則が変わったら、関係する担当で読み直します。

## 動作の前提と制約

- 基本の操作はMarkdownの読み書きだけでできます。PythonやGitは必須ではありません。
- 一つのprojectで、複数のチャットが別々のタスクを同時に進められます。同じPCの同じフォルダーを、どのチャットも直接読み書きしていることが条件です。同じファイルを書き換えるタスクが重なったときは、AIが止まって知らせます。詳しくは[複数のタスクを並行して進める](_control/reference/operation_guide.md#複数のタスクを並行して進める)を参照してください。
- この仕組みはファイルのロックではないので、まったく同時の書込みまでは防げません。別のPCや同期サービスをまたぐ同時更新の安全性も保証しません。ロックが必要な管理操作には、[共有管理操作の手順](_control/tools/shared_operations/README.md)を使います（Python 3.10以降とOSのロック機能が必要です）。
- 複数の工程や成果物がある依頼では、`library/current/skills/task-decomposition/SKILL.md`で実行計画を立ててから進めます。委譲できる環境では、一つの作業中タスクの中で、重ならない作業を分担できます。管理表の更新と結果の統合は親が行います。委譲できない環境では、同じ計画を順に実行します。詳しくは[委譲の条件](_control/reference/model_routing_and_delegation.md)を参照してください。

## 確認範囲と版

プラグインは、ChatGPT Work、Claude Cowork、Claude Codeで、作業領域の新規作成、projectの作成、再開を確認しています（v3.0.0）。規則は、Claude HaikuとClaude Sonnetで、新規作成、承認の関門、対象未選択、外部参照の追加、project複数、完了の処理、タスクの分解、正本を読めないときの停止の各場面を、それぞれ数回ずつ確認しています（v4.0.0の候補）。一つのprojectで複数のタスクを並行して進める場面（書き換えるファイルの重なり、確定直前の食い違い、二つの会話の同時作業と同時登録）も、同じ二つのモデルで1〜3回ずつ確認しています（v4.1.0の候補）。全モデル・全アプリ、スキルの自動発見、実際のコネクターでの外部保存、異なるアプリの間や別のPC・同期サービスをまたぐ同時更新を確認した結果ではありません。実際に消費したトークンや料金の削減も測定していません。

安定版は[GitHub Releases](https://github.com/Keiichiro-Tsukamoto/project-directory-template/releases)のタグで固定します。「Use this template」はmainを使うので、同じ版を再現するときはReleaseのSource codeを使ってください。プラグインの配布元にしている`dist`ブランチは、Releaseを公開するたびに自動で更新され、いつも最新の公開版を指します。公開済みのタグは付け替えません。
