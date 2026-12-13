"""参照記述（スキーマ版5）の検査。登録済みの記述だけを読み、未登録の資料は走査しない。

版5の項目は「スキーマ版」「正本の場所」と任意の「対象」だけ。正本の場所は、URLか絶対パスでなければならない。項目は、最初の`##`見出しより
前にある`- 名前: 値`の行として読む。`## メモ`や`## 運用方針`などの節の中身は検査しない。
版2〜4の記述は不合格にし、convert_descriptor.pyで版5にするよう示す。
"""
from pathlib import Path
import re

SCHEMA_VERSION = "5"
LOCATION = "正本の場所"
FIELDS = ("スキーマ版", LOCATION, "対象")
REQUIRED_FIELDS = ("スキーマ版", LOCATION)
LEGACY_VERSIONS = {"2", "3", "4"}
HEADING = "# 外部リソース:"
FIELD_LINE = re.compile(r"^- ([^:：]+)[:：][ \t]*(.*)$")
# URL（file://を含む）、POSIXの絶対パス、ホームからのパス、Windowsのドライブから始まるパス。
LOCATION_FORMAT = re.compile(r"^(?:[A-Za-z][A-Za-z0-9+.-]*://\S+|/\S*|~/\S*|[A-Za-z]:[\\/]\S*)$")
SECRET_PATTERN = re.compile(
    r"(?i)(access[_-]?token|session[_-]?(?:id|token)|x-amz-signature|"
    r"[?&](?:token|sig|signature)=)[^\s<]*"
)


def _header_pairs(text: str) -> list[tuple[str, str]]:
    """最初の`##`見出しより前の項目行。HTMLコメントとコードブロックの中は読まない。"""
    pairs: list[tuple[str, str]] = []
    comment = False
    fence = None
    for line in text.splitlines():
        if comment:
            comment = "-->" not in line
            continue
        if line.lstrip().startswith("<!--"):
            comment = "-->" not in line
            continue
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if fence:
            if marker and marker.group(1)[0] == fence[0] and len(marker.group(1)) >= len(fence):
                fence = None
            continue
        if marker:
            fence = marker.group(1)
            continue
        if re.match(r"^ {0,3}##[ \t]", line):
            break
        match = FIELD_LINE.match(line)
        if match:
            pairs.append((match.group(1).strip(), match.group(2).strip()))
    return pairs


def descriptor_fields(path: Path) -> dict[str, str]:
    return dict(_header_pairs(path.read_text(encoding="utf-8")))


def is_external_descriptor(path: Path, task_id: str) -> bool:
    """従来の置き場所（reference/external/、WIP内のreference/external/）にある記述か。"""
    approved_location = (
        len(path.parts) >= 3
        and path.parts[0:2] == ("reference", "external")
    ) or (
        len(path.parts) >= 5
        and path.parts[0:2] == ("wip", task_id)
        and path.parts[2:4] == ("reference", "external")
    )
    return approved_location and path.suffix == ".md" and not path.name.startswith("_")


def has_descriptor_heading(path: Path) -> bool:
    if path.suffix.lower() != ".md" or path.name.startswith("_"):
        return False
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            if line.strip():
                return line.startswith(HEADING)
    return False


def _normalized_location(value: str) -> str:
    return value.strip().rstrip("/")


def validate_descriptors(root, descriptors, context_pair_set, record, warn, *,
                         duplicate_scope=None, **_unused):
    """descriptorsは(task_id, 作業領域ルートからの相対パス, 項目)の並び。"""
    locations: dict[tuple[str, str], set[str]] = {}
    for task_id, descriptor_path, _fields in descriptors:
        label = descriptor_path.as_posix()
        content = (root / descriptor_path).read_text(encoding="utf-8")
        pairs = _header_pairs(content)
        names = [name for name, _ in pairs]
        fields = dict(pairs)
        first = next((line for line in content.splitlines() if line.strip()), "")

        record(f"external_heading:{label}", first.startswith(HEADING)
               and content.count("\n" + HEADING) + content.startswith(HEADING) == 1,
               f"先頭の見出しが「{HEADING}」で、一つだけある")

        version = fields.get("スキーマ版", "")
        if version in LEGACY_VERSIONS:
            record(f"external_schema_version:{label}", False,
                   f"スキーマ版{version}は使えない。convert_descriptor.pyで版5に変換する")
            continue
        record(f"external_schema_version:{label}", version == SCHEMA_VERSION,
               f"スキーマ版が{SCHEMA_VERSION}")

        duplicates = sorted({name for name in names if names.count(name) > 1})
        record(f"external_no_duplicate_fields:{label}", not duplicates,
               f"同じ項目が重複していない: {duplicates}" if duplicates else "同じ項目が重複していない")

        unknown = sorted({name for name in names if name not in FIELDS})
        record(f"external_known_fields:{label}", not unknown,
               f"版5にない項目: {unknown}" if unknown else "版5の項目だけを使っている")

        missing = [name for name in REQUIRED_FIELDS if not fields.get(name)]
        record(f"external_required_fields:{label}", not missing,
               f"必須の項目が空: {missing}" if missing else "正本の場所が書かれている")

        location_value = fields.get(LOCATION, "")
        if location_value:
            record(f"external_location_format:{label}", LOCATION_FORMAT.match(location_value) is not None,
                   "正本の場所がURLか絶対パス。「この場所」などの指示語や、相対パス・IDだけの値は書けない")

        record(f"external_no_obvious_secret:{label}", SECRET_PATTERN.search(content) is None,
               "トークン、セッション情報、署名URLらしい文字列がない")

        location = _normalized_location(fields.get(LOCATION, ""))
        if location:
            scope = duplicate_scope(task_id, descriptor_path) if duplicate_scope else task_id
            locations.setdefault((scope, location), set()).add(label)

    for (scope, location), paths in locations.items():
        if len(paths) > 1:
            warn(f"external_location_duplicate_in_scope:{scope}",
                 f"同じ所有範囲で、複数の参照記述が同じ正本の場所を指しています（{location}）: {sorted(paths)}")
