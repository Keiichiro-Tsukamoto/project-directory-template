# 外部リソース: project-directory-template stable release

- スキーマ版: 4
- サービス: other
- ワークスペース: github.com/Keiichiro-Tsukamoto
- リソースID: github:Keiichiro-Tsukamoto/project-directory-template
- ロケーター: https://github.com/Keiichiro-Tsukamoto/project-directory-template
- 対象: 最新の安定releaseが指定する版の、作業領域版の配布ファイル群。Issues、他のrelease、default branchの未公開変更、利用者の業務資料は含めない。
- 鮮度確認方法: revision
- ローカル保存: 許可
- Git登録: 要承認
- アクセス上の注意: 公開repositoryの読取専用参照。prereleaseとdefault branchの未release変更を既定更新元にしない。書き込み、branch、commit、push、tag、releaseは別途承認が必要。

## 構成

- 構造: dynamic-collection
- 構成単位: file
- 構成規則: draftとprereleaseを除く最新の安定releaseのtagを固定する。その版の配布ルートの_control/、README.md、LICENSE、.gitignoreと、library/current/skills/配下で公式スキルとして配布された各スキルの同梱ファイルを対象とする。配布ルートは当該releaseの公開説明で特定する。一意に特定できない場合、または作業領域版でない場合は停止する。
