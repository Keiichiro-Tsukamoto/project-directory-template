"""外部参照記述をスキーマ版4の形に変換する。使うかどうかは任意。

v3は機械的に変換できる。既定値どおりの項目と、他の項目から決まるキャッシュ再利用を省き、
既定と違う項目だけを「構成」「版の扱い」の節に残す。変換後の値をv3と照合し、意味が
変わる場合は変換しない。

v2は対象の境界を人が決める必要があるので、下書きだけを作り、needs_reviewとして返す。

既定では変換結果を標準出力に出すだけで、ファイルは変えない。--writeを付けたときだけ
元のファイルを書き換える。書き換えは対象と操作の承認を得てから行う。
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from external_descriptors import (EXTERNAL_FIELDS_V2, EXTERNAL_FIELDS_V3, FIELD_LINE,
    V4_DEFAULTS, derived_cache_reuse, normalized_v4_fields)

RECORD_KEYS = {"確認記録", "改訂記録", "参照日", "読んだ日", "確認日"}
STRUCTURE_KEYS = ("構造", "構成単位", "構成規則")
VERSION_KEYS = ("変更性", "取得モード", "期待するリビジョン", "キャッシュ再利用",
                "検証不能時", "ローカルスナップショット")
COMPARED_V3 = [name for name in EXTERNAL_FIELDS_V3 if name not in {"スキーマ版", "ローカルスナップショット"}]


def split_descriptor(text):
    """見出し、項目、項目以外の本文（説明文や追加の節）に分ける。"""
    lines = text.splitlines()
    title = ""
    fields, extras, body = {}, [], []
    section = None
    for line in lines:
        if not title and line.startswith("# 外部リソース:"):
            title = line
            continue
        heading = re.match(r"^(#{2,6})[ \t]+(.*)$", line)
        if heading:
            section = heading.group(2)
            # 追加の節はメモの中に入るので、一段下げる。
            body.append("#" + line if len(heading.group(1)) < 6 else line)
            continue
        if section is not None:
            body.append(line)
            continue
        match = FIELD_LINE.match(line)
        if match:
            name, value = match.group(1).strip(), match.group(2).strip()
            if name in EXTERNAL_FIELDS_V3 or name in EXTERNAL_FIELDS_V2:
                fields.setdefault(name, value)
            else:
                extras.append((name, value))
            continue
        body.append(line)
    return title, fields, extras, body


def leftover_body(body):
    """ひな型の定型文を除いた本文。メモに移す。"""
    boilerplate = re.compile(r"^このファイルには1件の外部リソースだけを記述します")
    kept = [line for line in body if not boilerplate.match(line.strip())]
    while kept and not kept[0].strip():
        kept.pop(0)
    while kept and not kept[-1].strip():
        kept.pop()
    return kept


def convert(text):
    title, fields, extras, body = split_descriptor(text)
    version = fields.get("スキーマ版", "")
    if not title:
        return None, {"status": "skipped", "reason": "先頭に「# 外部リソース:」の見出しがない"}
    if version not in {"2", "3"}:
        return None, {"status": "skipped", "reason": f"変換対象外のスキーマ版: {version or 'なし'}"}

    notes = []
    memo = []
    records = []
    mode = fields.get("取得モード", "")
    freshness = fields.get("鮮度確認方法", "")
    unverifiable = fields.get("検証不能時", "")
    needs_snapshot = mode == "snapshot" or unverifiable == "登録スナップショットを旧版として使用"
    snapshot = fields.get("ローカルスナップショット", "")
    if not needs_snapshot and snapshot not in {"", "なし"}:
        memo.append(f"- 関連するローカル資料（旧ローカルスナップショット欄）：{snapshot}")
        notes.append("使われないローカルスナップショット欄をメモに移した")

    if version == "2":
        target = f"【要確認：対象の境界を決める】{fields.get('取得範囲', '')}".strip()
        kind = fields.get("リソース種別", "")
        if kind:
            memo.append(f"- 旧リソース種別：{kind}")
        if fields.get("取得範囲"):
            memo.append(f"- 旧取得範囲：{fields['取得範囲']}")
        notes.append("v2は対象の境界を人が決める必要がある")
    else:
        target = fields.get("対象オブジェクト", "")

    head = [
        ("スキーマ版", "4"),
        ("サービス", fields.get("サービス", "")),
    ]
    if fields.get("ワークスペース"):
        head.append(("ワークスペース", fields["ワークスペース"]))
    head += [
        ("リソースID", fields.get("リソースID", "")),
        ("ロケーター", fields.get("ロケーター", "")),
        ("対象", target),
        ("鮮度確認方法", freshness),
        ("ローカル保存", fields.get("ローカル保存", "")),
        ("Git登録", fields.get("Git登録", "")),
    ]
    if fields.get("アクセス上の注意"):
        head.append(("アクセス上の注意", fields["アクセス上の注意"]))

    structure = []
    if version == "3" and fields.get("構造", "atomic") != "atomic":
        structure = [(key, fields.get(key, "")) for key in STRUCTURE_KEYS]

    version_rows = []
    for key in VERSION_KEYS:
        value = fields.get(key, "")
        if key == "ローカルスナップショット":
            if needs_snapshot:
                version_rows.append((key, value))
            continue
        if key == "キャッシュ再利用":
            if value and value != derived_cache_reuse(mode, freshness):
                version_rows.append((key, value))
            continue
        if value and value != V4_DEFAULTS.get(key, ""):
            version_rows.append((key, value))

    for name, value in extras:
        if name in RECORD_KEYS:
            records.append(f"- {value}" if name == "確認記録" else f"- {name}：{value}")
        else:
            memo.append(f"- {name}：{value}")
    memo = leftover_body(body) + ([""] if leftover_body(body) and memo else []) + memo

    out = [title, ""]
    out += [f"- {key}: {value}".rstrip() for key, value in head]
    if structure:
        out += ["", "## 構成", ""] + [f"- {key}: {value}".rstrip() for key, value in structure]
    if version_rows:
        out += ["", "## 版の扱い", ""] + [f"- {key}: {value}".rstrip() for key, value in version_rows]
    if memo:
        out += ["", "## メモ", ""] + memo
    if records:
        out += ["", "## 確認記録", ""] + records
    converted = "\n".join(out) + "\n"

    if version == "3":
        # 意味が変わっていないかを、v4の既定値と派生値で戻した値とv3の値で照合する。
        parsed = {}
        section = None
        for line in converted.splitlines():
            heading = re.match(r"^## (.+)$", line)
            if heading:
                section = heading.group(1)
                continue
            match = FIELD_LINE.match(line)
            if match and (section is None or section in {"構成", "版の扱い"}):
                parsed[match.group(1).strip()] = match.group(2).strip()
        restored = normalized_v4_fields(parsed)
        changed = [key for key in COMPARED_V3 if restored.get(key, "") != fields.get(key, "")]
        if needs_snapshot and restored.get("ローカルスナップショット") != snapshot:
            changed.append("ローカルスナップショット")
        if changed:
            return None, {"status": "error", "reason": f"変換で意味が変わる項目: {changed}"}
        return converted, {"status": "converted", "from": version, "notes": notes}
    return converted, {"status": "needs_review", "from": version, "notes": notes}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("paths", nargs="+", type=Path)
    parser.add_argument("--write", action="store_true",
                        help="変換できたファイルだけを書き換える。needs_reviewは書き換えない")
    args = parser.parse_args()
    report = []
    for path in args.paths:
        text = path.read_text(encoding="utf-8-sig")
        converted, result = convert(text)
        result = {"path": str(path), **result}
        if converted is not None:
            if args.write and result["status"] == "converted":
                path.write_text(converted, encoding="utf-8")
                result["written"] = True
            elif not args.write:
                sys.stdout.write(f"<!-- {path} -->\n{converted}\n")
        report.append(result)
    sys.stderr.write(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    return 0 if all(item["status"] != "error" for item in report) else 2


if __name__ == "__main__":
    sys.exit(main())
