"""スキーマ版2〜4の参照記述を、版5（正本の場所・対象）に変換する。

- 正本の場所：ロケーター。なければリソースID。どちらもURLか絶対パスでなければ変換しない
- 対象：版4の対象、版3の対象オブジェクト、版2の取得範囲。構成規則があれば後ろに足す
- `## メモ`はそのまま残し、アクセス上の注意があれば足す。`## 運用方針`など、ほかの節もそのまま残す
- サービス、鮮度確認方法、取得モード、確認記録などの項目と節は消す

版を固定する設定（取得モードのpinned・snapshot、旧版の利用、ローカルスナップショット）がある記述は、
人が扱いを決める必要があるので変換しない（needs_review）。

既定では変換結果を標準出力に出すだけで、ファイルは変えない。--writeを付けたときだけ、
変換できたファイルを書き換える。書き換えは対象と操作の承認を得てから行う。
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from external_descriptors import FIELD_LINE, HEADING, LEGACY_VERSIONS, LOCATION, LOCATION_FORMAT, SCHEMA_VERSION

KNOWN_FIELDS = {
    "スキーマ版", "サービス", "ワークスペース", "リソース種別", "リソースID", "ロケーター",
    "対象", "対象オブジェクト", "取得範囲", "構造", "構成単位", "構成規則", "変更性",
    "取得モード", "期待するリビジョン", "鮮度確認方法", "キャッシュ再利用", "検証不能時",
    "ローカルスナップショット", "代替手段", "ローカル保存", "Git登録", "アクセス上の注意",
}
DROPPED_SECTIONS = {"構成", "版の扱い", "確認記録"}
EMPTY = {"", "なし", "none", "-"}


def parse(text):
    """見出し、既知の項目、メモの行、そのまま残す節を取り出す。"""
    title = None
    fields = {}
    memo = []
    kept = []          # [(見出し, 行のリスト)]
    section = None
    comment = False
    for line in text.splitlines():
        if comment:
            comment = "-->" not in line
            continue
        if line.lstrip().startswith("<!--"):
            comment = "-->" not in line
            continue
        if title is None and line.startswith(HEADING):
            title = line
            continue
        heading = re.match(r"^ {0,3}## +(.+?)\s*$", line)
        if heading:
            section = heading.group(1)
            if section not in DROPPED_SECTIONS and section != "メモ":
                kept.append((section, []))
            continue
        match = FIELD_LINE.match(line)
        name = match.group(1).strip() if match else None
        if section is None or section in {"構成", "版の扱い"}:
            if name in KNOWN_FIELDS and name not in fields:
                fields[name] = match.group(2).strip()
            continue
        if section == "メモ":
            memo.append(line)
        elif section not in DROPPED_SECTIONS:
            kept[-1][1].append(line)
    return title, fields, memo, kept


def pinned_reasons(fields):
    reasons = []
    if fields.get("取得モード", "live") in {"pinned", "snapshot"}:
        reasons.append(f"取得モードが{fields['取得モード']}")
    if fields.get("検証不能時", "").startswith("登録スナップショット"):
        reasons.append("旧版の利用を許している")
    if fields.get("ローカルスナップショット", "").strip().lower() not in EMPTY:
        reasons.append("ローカルスナップショットがある")
    if fields.get("代替手段", "") == "local-snapshot":
        reasons.append("代替手段がlocal-snapshot")
    return reasons


def strip_blank_edges(lines):
    while lines and not lines[0].strip():
        lines = lines[1:]
    while lines and not lines[-1].strip():
        lines = lines[:-1]
    return lines


def convert(text):
    title, fields, memo, kept = parse(text)
    if title is None:
        return None, {"status": "skipped", "reason": "参照記述の見出しがない"}
    version = fields.get("スキーマ版", "")
    if version == SCHEMA_VERSION:
        return None, {"status": "skipped", "reason": "すでに版5"}
    if version not in LEGACY_VERSIONS:
        return None, {"status": "skipped", "reason": f"対象外の版: {version or '不明'}"}

    reasons = pinned_reasons(fields)
    if reasons:
        return None, {"status": "needs_review", "from": version,
                      "reason": "版を固定する設定がある: " + "、".join(reasons)}

    candidates = [fields.get(name, "") for name in ("ロケーター", "リソースID")]
    candidates = [value for value in candidates if value.lower() not in EMPTY]
    if not candidates:
        return None, {"status": "error", "from": version, "reason": "ロケーターもリソースIDもない"}
    location = next((value for value in candidates if LOCATION_FORMAT.match(value)), None)
    if location is None:
        return None, {"status": "needs_review", "from": version,
                      "reason": "ロケーターもリソースIDもURLや絶対パスではない。正本を開けるURLを人に確かめる"}

    scope = fields.get("対象") or fields.get("対象オブジェクト") or fields.get("取得範囲") or ""
    rule = fields.get("構成規則", "")
    if rule and rule.lower() not in EMPTY:
        scope = f"{scope} 構成規則：{rule}".strip()

    out = [title, "", f"- スキーマ版: {SCHEMA_VERSION}", f"- {LOCATION}: {location}"]
    if scope:
        out.append(f"- 対象: {scope}")

    memo = strip_blank_edges(memo)
    note = fields.get("アクセス上の注意", "")
    if note and note.lower() not in EMPTY:
        memo = memo + ([""] if memo else []) + [f"アクセス上の注意：{note}"]
    if memo:
        out += ["", "## メモ", ""] + memo
    for heading, lines in kept:
        out += ["", f"## {heading}", ""] + strip_blank_edges(lines)

    dropped = sorted(name for name in fields
                     if name not in {"スキーマ版", "ロケーター", "リソースID", "対象", "対象オブジェクト",
                                     "取得範囲", "構成規則", "アクセス上の注意"})
    return "\n".join(out) + "\n", {"status": "converted", "from": version, "dropped": dropped}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("paths", nargs="+", type=Path)
    parser.add_argument("--write", action="store_true",
                        help="変換できたファイルだけを書き換える。needs_reviewとerrorは書き換えない")
    args = parser.parse_args()
    report = []
    for path in args.paths:
        converted, result = convert(path.read_text(encoding="utf-8-sig"))
        result = {"path": str(path), **result}
        if converted is not None:
            if args.write:
                path.write_text(converted, encoding="utf-8")
                result["written"] = True
            else:
                sys.stdout.write(f"<!-- {path} -->\n{converted}\n")
        report.append(result)
    sys.stderr.write(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    return 0 if all(item["status"] != "error" for item in report) else 2


if __name__ == "__main__":
    sys.exit(main())
