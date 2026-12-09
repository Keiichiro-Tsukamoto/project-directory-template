"""Existing v2/v3 and v4 descriptor checks shared by legacy and workspace validators.

Field lists and conditions are extracted unchanged from validate_template.py.
Only path resolution, registered snapshot matching and identity scope are
injected by the workspace adapter; this module never scans unregistered files.
"""
from pathlib import Path
import re

EXTERNAL_FIELDS_V2 = (
    "スキーマ版",
    "サービス",
    "ワークスペース",
    "リソース種別",
    "リソースID",
    "ロケーター",
    "変更性",
    "取得モード",
    "期待するリビジョン",
    "取得範囲",
    "鮮度確認方法",
    "キャッシュ再利用",
    "検証不能時",
    "ローカルスナップショット",
    "代替手段",
    "ローカル保存",
    "Git登録",
    "アクセス上の注意",
)
NONEMPTY_EXTERNAL_FIELDS_V2 = (
    "スキーマ版",
    "サービス",
    "ワークスペース",
    "リソース種別",
    "リソースID",
    "変更性",
    "取得モード",
    "取得範囲",
    "鮮度確認方法",
    "キャッシュ再利用",
    "検証不能時",
    "代替手段",
    "ローカル保存",
    "Git登録",
)
EXTERNAL_FIELDS_V3 = (
    "スキーマ版",
    "サービス",
    "ワークスペース",
    "リソースID",
    "ロケーター",
    "対象オブジェクト",
    "構造",
    "構成単位",
    "構成規則",
    "変更性",
    "取得モード",
    "期待するリビジョン",
    "鮮度確認方法",
    "キャッシュ再利用",
    "検証不能時",
    "ローカルスナップショット",
    "ローカル保存",
    "Git登録",
    "アクセス上の注意",
)
NONEMPTY_EXTERNAL_FIELDS_V3 = tuple(
    field
    for field in EXTERNAL_FIELDS_V3
    if field
    not in {
        "ロケーター",
        "期待するリビジョン",
        "ローカルスナップショット",
        "アクセス上の注意",
    }
)
V3_LEGACY_FIELDS = {"リソース種別", "取得範囲", "代替手段"}
# v4: 既定値で決まる項目と、他の項目から決まる項目を省略できる。
NONEMPTY_EXTERNAL_FIELDS_V4 = (
    "スキーマ版",
    "サービス",
    "リソースID",
    "対象",
    "鮮度確認方法",
    "ローカル保存",
    "Git登録",
)
OPTIONAL_EXTERNAL_FIELDS_V4 = (
    "ワークスペース",
    "ロケーター",
    "アクセス上の注意",
    "構造",
    "構成単位",
    "構成規則",
    "変更性",
    "取得モード",
    "期待するリビジョン",
    "キャッシュ再利用",
    "検証不能時",
    "ローカルスナップショット",
)
V4_FIELD_SECTIONS = {"構成", "版の扱い"}
V4_DEFAULTS = {
    "ワークスペース": "",
    "ロケーター": "",
    "構造": "atomic",
    "構成単位": "なし",
    "構成規則": "なし",
    "変更性": "mutable",
    "取得モード": "live",
    "期待するリビジョン": "",
    "検証不能時": "停止",
    "ローカルスナップショット": "",
}
ALLOWED_EXTERNAL_STRUCTURES = {
    "atomic",
    "composite",
    "fixed-collection",
    "dynamic-collection",
}
ALLOWED_RETRIEVAL_MODES = {"live", "pinned", "snapshot"}
ALLOWED_MUTABILITY = {"mutable", "immutable"}
ALLOWED_FRESHNESS_METHODS = {
    "revision",
    "updated-at",
    "content-hash",
    "refetch",
    "not-applicable",
}
ALLOWED_CACHE_REUSE = {"禁止", "同一版確認時のみ", "固定スナップショットのみ"}
ALLOWED_UNVERIFIABLE_ACTIONS = {"停止", "登録スナップショットを旧版として使用"}
ALLOWED_FALLBACKS = {"none", "local-snapshot"}
ALLOWED_STORAGE_VALUES = {"許可", "禁止", "要承認"}
SECRET_PATTERN = re.compile(
    r"(?i)(access[_-]?token|session[_-]?(?:id|token)|x-amz-signature|"
    r"[?&](?:token|sig|signature)=)[^\s<]*"
)


FIELD_LINE = re.compile(r"^- ([^:：]+)[:：]\s*(.*)$")


def _field_pairs(text: str) -> list[tuple[str, str]]:
    """v2/v3は全行を、v4は見出しなし・構成・版の扱いの節だけを項目として読む。"""
    pairs: list[tuple[str, str]] = []
    v4_pairs: list[tuple[str, str]] = []
    section = None
    fence = None
    comment = False
    for line in text.splitlines():
        # HTMLコメントの中は、ひな型の説明や使わない節なので項目として読まない。
        if comment:
            if "-->" in line:
                comment = False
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
        heading = re.match(r"^ {0,3}(#{1,6})[ \t]+(.*?)[ \t]*#*[ \t]*$", line)
        if heading:
            level = len(heading.group(1))
            if level == 1:
                section = None
            elif level == 2:
                section = heading.group(2).strip()
            continue
        match = FIELD_LINE.match(line)
        if not match:
            continue
        pair = (match.group(1).strip(), match.group(2).strip())
        pairs.append(pair)
        if section is None or section in V4_FIELD_SECTIONS:
            v4_pairs.append(pair)
    if ("スキーマ版", "4") in v4_pairs:
        return v4_pairs
    return pairs


def descriptor_fields(path: Path) -> dict[str, str]:
    fields: dict[str, str] = {}
    for name, value in _field_pairs(path.read_text(encoding="utf-8")):
        fields[name] = value
    return fields


def descriptor_field_names(path: Path) -> list[str]:
    return [name for name, _ in _field_pairs(path.read_text(encoding="utf-8"))]


def derived_cache_reuse(mode: str, freshness_method: str) -> str:
    """v4でキャッシュ再利用を省略したときの値。取得モードと鮮度確認方法から決まる。"""
    if mode == "snapshot":
        return "固定スナップショットのみ"
    if freshness_method == "refetch":
        return "禁止"
    return "同一版確認時のみ"


def normalized_v4_fields(fields: dict[str, str]) -> dict[str, str]:
    """v4の省略項目に既定値と派生値を入れ、v3と同じ検査にかけられる形にする。"""
    values = dict(fields)
    for name, value in V4_DEFAULTS.items():
        if not values.get(name):
            values[name] = value
    if not values.get("キャッシュ再利用"):
        values["キャッシュ再利用"] = derived_cache_reuse(
            values.get("取得モード", ""), values.get("鮮度確認方法", ""))
    values["対象オブジェクト"] = values.get("対象", "")
    return values


def is_external_descriptor(path: Path, task_id: str) -> bool:
    approved_location = (
        len(path.parts) >= 3
        and path.parts[0:2] == ("reference", "external")
    ) or (
        len(path.parts) >= 5
        and path.parts[0:2] == ("wip", task_id)
        and path.parts[2:4] == ("reference", "external")
    )
    return approved_location and path.suffix == ".md" and not path.name.startswith("_")


def safe_relative_path(value: str) -> tuple[Path, bool]:
    path = Path(value)
    safe = bool(value) and not path.is_absolute() and ".." not in path.parts
    return path, safe


def path_within_root(root: Path, path: Path) -> bool:
    try:
        (root / path).resolve().relative_to(root.resolve())
    except ValueError:
        return False
    return True


def validate_descriptors(root, descriptors, context_pair_set, record, warn, *,
                         resolve_snapshot=None, snapshot_mapped=None, identity_scope=None,
                         duplicate_scope=None):
    identity_paths: dict[tuple[str, ...], set[str]] = {}
    scope_paths: dict[tuple[str, ...], set[str]] = {}
    for task_id, descriptor_path, raw_fields in descriptors:
        label = descriptor_path.as_posix()
        descriptor = root / descriptor_path
        field_names = descriptor_field_names(descriptor)
        duplicate_fields = sorted(
            {name for name in field_names if field_names.count(name) > 1}
        )
        content = descriptor.read_text(encoding="utf-8")
        resource_heading_count = len(
            re.findall(r"^# 外部リソース:", content, flags=re.MULTILINE)
        )
        record(
            f"external_single_resource_heading:{label}",
            resource_heading_count == 1,
            f"count={resource_heading_count}",
        )
        record(
            f"external_fields_unique:{label}",
            not duplicate_fields,
            f"duplicates={duplicate_fields}",
        )
        schema_version = raw_fields.get("スキーマ版", "")
        if schema_version == "4":
            known = set(NONEMPTY_EXTERNAL_FIELDS_V4) | set(OPTIONAL_EXTERNAL_FIELDS_V4)
            unknown = sorted(name for name in raw_fields if name not in known)
            record(
                f"external_v4_fields_known:{label}",
                not unknown,
                f"unknown={unknown}",
            )
            expected_fields = NONEMPTY_EXTERNAL_FIELDS_V4
            required_fields = NONEMPTY_EXTERNAL_FIELDS_V4
            fields = normalized_v4_fields(raw_fields)
        else:
            fields = raw_fields
            expected_fields = (
                EXTERNAL_FIELDS_V3 if schema_version == "3" else EXTERNAL_FIELDS_V2
            )
            required_fields = (
                NONEMPTY_EXTERNAL_FIELDS_V3
                if schema_version == "3"
                else NONEMPTY_EXTERNAL_FIELDS_V2
            )
        missing = [field for field in expected_fields if field not in raw_fields]
        record(
            f"external_fields_present:{label}",
            not missing,
            f"missing={missing}",
        )
        empty = [field for field in required_fields if not raw_fields.get(field)]
        record(
            f"external_required_values:{label}",
            not empty,
            f"empty={empty}",
        )

        mutability = fields.get("変更性", "")
        mode = fields.get("取得モード", "")
        freshness_method = fields.get("鮮度確認方法", "")
        cache_reuse = fields.get("キャッシュ再利用", "")
        unverifiable_action = fields.get("検証不能時", "")
        fallback = fields.get("代替手段", "")
        structure = fields.get("構造", "")
        component_unit = fields.get("構成単位", "")
        component_rule = fields.get("構成規則", "")
        local_storage = fields.get("ローカル保存", "")
        git_tracking = fields.get("Git登録", "")
        record(
            f"external_schema_version:{label}",
            schema_version in {"2", "3", "4"},
            schema_version,
        )
        if schema_version == "2":
            warn(
                f"external_schema_legacy:{label}",
                "スキーマ版2の記述です。新しい記述は_template.md（スキーマ版4）から作ってください。"
                "既存の記述は、そのままでも使えます。",
            )
        if schema_version in {"3", "4"}:
            legacy_fields = sorted(V3_LEGACY_FIELDS.intersection(fields))
            record(
                f"external_v3_legacy_fields_absent:{label}",
                not legacy_fields,
                f"legacy_fields={legacy_fields}",
            )
            record(
                f"external_structure_allowed:{label}",
                structure in ALLOWED_EXTERNAL_STRUCTURES,
                structure,
            )
            atomic_shape = component_unit == "なし" and component_rule == "なし"
            record(
                f"external_structure_components:{label}",
                atomic_shape
                if structure == "atomic"
                else component_unit not in {"", "なし"}
                and component_rule not in {"", "なし"},
                f"structure={structure}, unit={component_unit}, rule={component_rule}",
            )
        record(
            f"external_mutability_allowed:{label}",
            mutability in ALLOWED_MUTABILITY,
            mutability,
        )
        record(
            f"external_mode_allowed:{label}",
            mode in ALLOWED_RETRIEVAL_MODES,
            mode,
        )
        record(
            f"external_freshness_method_allowed:{label}",
            freshness_method in ALLOWED_FRESHNESS_METHODS,
            freshness_method,
        )
        record(
            f"external_cache_reuse_allowed:{label}",
            cache_reuse in ALLOWED_CACHE_REUSE,
            cache_reuse,
        )
        record(
            f"external_unverifiable_action_allowed:{label}",
            unverifiable_action in ALLOWED_UNVERIFIABLE_ACTIONS,
            unverifiable_action,
        )
        if schema_version == "2":
            record(
                f"external_fallback_allowed:{label}",
                fallback in ALLOWED_FALLBACKS,
                fallback,
            )
        record(
            f"external_local_storage_allowed_value:{label}",
            local_storage in ALLOWED_STORAGE_VALUES,
            local_storage,
        )
        record(
            f"external_git_tracking_allowed_value:{label}",
            git_tracking in ALLOWED_STORAGE_VALUES,
            git_tracking,
        )
        record(
            f"external_pinned_revision:{label}",
            mode != "pinned" or bool(fields.get("期待するリビジョン")),
            fields.get("期待するリビジョン", ""),
        )
        record(
            f"external_snapshot_freshness:{label}",
            (mode == "snapshot") == (freshness_method == "not-applicable"),
            f"mode={mode}, freshness={freshness_method}",
        )
        record(
            f"external_snapshot_cache_policy:{label}",
            (mode == "snapshot") == (cache_reuse == "固定スナップショットのみ"),
            f"mode={mode}, cache={cache_reuse}",
        )
        record(
            f"external_refetch_cache_policy:{label}",
            freshness_method != "refetch" or cache_reuse == "禁止",
            f"freshness={freshness_method}, cache={cache_reuse}",
        )
        record(
            f"external_live_or_pinned_cache_policy:{label}",
            mode not in {"live", "pinned"}
            or cache_reuse in {"禁止", "同一版確認時のみ"},
            f"mode={mode}, cache={cache_reuse}",
        )
        registered_snapshot_fallback = (
            unverifiable_action == "登録スナップショットを旧版として使用"
        )
        if schema_version == "2":
            record(
                f"external_fallback_unverifiable_consistency:{label}",
                (fallback == "local-snapshot") == registered_snapshot_fallback,
                f"fallback={fallback}, unverifiable={unverifiable_action}",
            )
        record(
            f"external_snapshot_fallback_not_redundant:{label}",
            mode != "snapshot" or not registered_snapshot_fallback,
            f"mode={mode}, unverifiable={unverifiable_action}",
        )

        record(
            f"external_no_obvious_secret:{label}",
            SECRET_PATTERN.search(content) is None,
            "no token, session, or signed-URL pattern",
        )

        identity_fields = ["サービス", "ワークスペース", "リソースID"]
        identity = tuple(fields.get(field, "") for field in identity_fields)
        # v4のワークスペースは任意なので、サービスとリソースIDがあれば識別に使う。
        if all(identity) or (schema_version == "4" and identity[0] and identity[2]):
            identity_paths.setdefault((identity_scope(task_id, descriptor_path), *identity) if identity_scope else identity, set()).add(label)
            if duplicate_scope is not None:
                scope_paths.setdefault(
                    (duplicate_scope(task_id, descriptor_path), identity[0], identity[2]), set()
                ).add(label)

        needs_snapshot = mode == "snapshot" or registered_snapshot_fallback
        snapshot_value = fields.get("ローカルスナップショット", "")
        if not needs_snapshot and snapshot_value not in {"", "なし"}:
            warn(
                f"external_snapshot_unused:{label}",
                "ローカルスナップショットは、取得モードがsnapshotか、検証不能時に旧版を使うときだけ使われます。"
                "作業用の複製や原稿の場所なら、メモに書いてください。",
            )
        if resolve_snapshot is None:
            snapshot_path, snapshot_is_relative = safe_relative_path(snapshot_value)
            snapshot_within_root = snapshot_is_relative and path_within_root(root, snapshot_path)
        else:
            snapshot_path, snapshot_within_root = resolve_snapshot(descriptor_path, snapshot_value)
        record(
            f"external_snapshot_path:{label}",
            not needs_snapshot or snapshot_within_root,
            snapshot_value,
        )
        snapshot_exists = snapshot_within_root and (root / snapshot_path).is_file()
        record(
            f"external_snapshot_exists:{label}",
            not needs_snapshot or snapshot_exists,
            snapshot_value,
        )
        record(
            f"external_snapshot_mapped:{label}",
            not needs_snapshot
            or (snapshot_mapped(task_id, snapshot_path) if snapshot_mapped else
                (task_id, snapshot_path.as_posix()) in context_pair_set),
            f"{task_id}:{snapshot_value}",
        )
        record(
            f"external_snapshot_storage_not_forbidden:{label}",
            not needs_snapshot or local_storage != "禁止",
            local_storage,
        )
        if needs_snapshot and local_storage == "要承認":
            warn(
                f"external_snapshot_storage_requires_approval:{label}",
                "ローカルスナップショットの保存には人の明示承認が必要です。",
            )
        if snapshot_exists and git_tracking == "要承認":
            warn(
                f"external_snapshot_git_requires_approval:{label}",
                "スナップショットをGitへ登録する場合は人の明示承認が必要です。",
            )
    for identity, paths in identity_paths.items():
        record(
            "external_identity_unique:" + "/".join(identity),
            len(paths) == 1,
            str(sorted(paths)),
        )
    for identity, paths in scope_paths.items():
        if len(paths) > 1:
            warn(
                "external_identity_duplicate_in_scope:" + "/".join(identity),
                f"同じ所有範囲で同じリソースを複数の記述が指しています: {sorted(paths)}",
            )



def has_descriptor_heading(path):
    if path.suffix.lower() != '.md' or path.name.startswith('_'):
        return False
    with path.open(encoding='utf-8') as stream:
        for line in stream:
            if line.strip():
                return line.startswith('# 外部リソース:')
    return False
