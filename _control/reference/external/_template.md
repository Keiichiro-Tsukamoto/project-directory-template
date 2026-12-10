# 外部リソース: <表示名>

- スキーマ版: 4
- サービス: <google-drive | onedrive | sharepoint | confluence | other>
- リソースID: <取得手段が提供する安定したID。Webページなら正確なURL>
- ロケーター: <人が開くURL。署名URLや認証情報を含めない。なければ空欄>
- 対象: <このIDが表す範囲。含まないものも書く>
- 鮮度確認方法: <updated-at | revision | content-hash | refetch>
- ローカル保存: <要承認 | 禁止 | 許可>
- Git登録: <禁止 | 要承認 | 許可>
- アクセス上の注意: <任意。認証情報や秘密情報は書かない>

<!--
Webページや1件の文書をまるごと最新版で使うなら、上の項目だけでよい。
次の二つの節は、必要なときだけコメントの外に出して使う。

## 構成

シート・ページ・章を分けて扱うときや、複数ファイルの集合のときだけ書く。

- 構造: <composite | fixed-collection | dynamic-collection>
- 構成単位: <sheet | slide | page | section | file | record | issue など>
- 構成規則: <compositeは内部単位、fixed-collectionは一覧、dynamic-collectionは決め方>

## 版の扱い

既定と違う行だけを書く。

- 取得モード: <既定はlive。版を固定するならpinned、登録した固定版だけを使うならsnapshot>
- 期待するリビジョン: <pinnedでは必須>
- 検証不能時: <既定は停止。旧版を使ってよいなら「登録スナップショットを旧版として使用」>
- ローカルスナップショット: <snapshotか、旧版を使うときだけ。登録した固定版のパス>
- 変更性: <既定はmutable。変わらないリソースならimmutable>
- キャッシュ再利用: <通常は書かない。同一版でも再利用しないときだけ「禁止」>
-->

## メモ

資料の構成や、使うときの注意。作業用の複製や原稿の場所もここに書く。なければ消す。

## 確認記録

版を確かめたら、一行追加する。新しいものを上にして、数件だけ残す。

- <YYYY-MM-DD> <確かめた版の指標と値> を確認（<projects/<project-id>#T-XXX>）
