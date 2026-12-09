"""管理表・登録パス・管理文書の読取専用検査。登録済み参照記述以外の業務本文や未登録資料を走査しない。"""
import argparse
import json
import re
from pathlib import Path

from dependency_model import Stopped, model_root, local_path, parse, check_pending
from source_model import table, project_directories
from external_descriptors import (descriptor_fields, is_external_descriptor,
    has_descriptor_heading, validate_descriptors)


def check_sections(path, root, required, blocked=False):
    """管理文書の第2レベル見出しと、停止中の記録の有無だけを見る。"""
    sections = {}
    section = None
    fence = None
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        marker = re.match(r'^ {0,3}(\x60{3,}|~{3,})(.*)$', line)
        if fence:
            if marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence) and not marker[2].strip():
                fence = None
            continue
        if marker:
            fence = marker[1]
            continue
        heading = re.match(r'^ {0,3}(#{1,6})(?:[ \t]+(.*)|$)', line)
        if heading and len(heading[1]) <= 2:
            section = None
            if len(heading[1]) == 2:
                section = re.sub(r'[ \t]+#+$', '', (heading[2] or '').strip())
                sections.setdefault(section, [])
        elif section is not None and line.strip():
            sections[section].append(line)
    label = path.relative_to(root).as_posix()
    missing = [name for name in required if name not in sections]
    if missing:
        raise Stopped(f'{label}: 必須見出しがありません: {", ".join(missing)}')
    if blocked and not sections['Notes']:
        raise Stopped(f'{label}: blocked の Notes が空です。停止理由と再開条件を記録してください')
    return sections


PLAN_HEADING = re.compile(r'^ {0,3}#{3,6}[ \t]+実行計画[ \t]*#*[ \t]*$')


RULES_VERSION = re.compile(r'^規則の版[ \t]*[:：][ \t]*(\S+)[ \t]*$')
PLAN_RULES_VERSION = re.compile(r'^[ \t]*[-*][ \t]+規則の版[ \t]*[:：][ \t]*(\S+)')


def rules_version(path):
    """rules.mdの先頭近くにある「規則の版」を返す。なければNone。"""
    for line in path.read_text(encoding='utf-8-sig').splitlines()[:10]:
        match = RULES_VERSION.match(line.strip())
        if match:
            return match[1]
    return None


def plan_rules_version(notes):
    """Notesの実行計画に書かれた規則の版を返す。なければNone。"""
    for line in notes:
        match = PLAN_RULES_VERSION.match(line)
        if match:
            return match[1].strip('`')
    return None


DECISION_TASK = re.compile(r'(?<![#\w/-])(T-\d+)\b')


def decision_task_ids(lines):
    """決定事項の行にある、同じprojectのTask IDを返す。範囲をまたぐ「…#T-001」は対象外。"""
    return {match for line in lines for match in DECISION_TASK.findall(line)}


def has_plan(notes):
    """Notes内に「実行計画」の下位見出しがあるかだけを見る。計画の内容は検査しない。"""
    return any(PLAN_HEADING.match(line) for line in notes)


def validate(root):
    checked = 0
    warnings = []
    try:
        root = model_root(root)
        check_pending(root / '_control')
        current_rules = rules_version(local_path(root, 'workspace:_control/rules.md'))
        projects = project_directories(root)
        descriptors, registered_inputs = [], set()
        for project in [None, *projects]:
            scope = root / '_control' if project is None else project
            control = scope if project is None else scope / '_control'
            prefix = scope.relative_to(root).as_posix() + '/'
            def scoped(value, allow_workspace=True):
                if value.startswith('workspace:'):
                    if not allow_workspace:
                        raise Stopped('Detailは所有範囲内の相対パスが必要')
                    return local_path(root, value)
                return local_path(root, 'workspace:' + prefix + value)
            if project is not None:
                definition = scoped('_control/project.md')
                if not definition.is_file():
                    raise Stopped('project定義がファイルではない')
                project_sections = check_sections(definition, root, ('Background', 'Purpose', 'Goal'))
            tasks_path = local_path(root, 'workspace:' + (control / 'tasks.md').relative_to(root).as_posix())
            context_path = local_path(root, 'workspace:' + (control / 'context.md').relative_to(root).as_posix())
            tasks = table(tasks_path, ['Task ID', 'Name', 'Status', 'Detail'])
            states, details = {}, {}
            for tid, name, state, detail in tasks:
                if not tid or not name or tid in states or state not in ('pending', 'active', 'blocked', 'done'):
                    raise Stopped('Task ID・名称・状態が不正')
                path = scoped(detail, False)
                expected = scope / ('archive' if state == 'done' else 'wip')
                if not path.is_file() or not path.is_relative_to(expected):
                    raise Stopped('Task詳細の配置が状態と不整合')
                states[tid], details[tid] = state, path
                checked += 1
            if project is not None:
                # 決定事項の経緯は、決めたタスクの記録をTask IDでたどる。行が消えると経緯を失う。
                for missing in sorted(decision_task_ids(project_sections.get('決定事項', [])) - set(states)):
                    warnings.append({'warning': f'decision_task_missing:{prefix}{missing}',
                                     'detail': 'project.mdの決定事項が参照するTask IDがtasks.mdにありません。決定の経緯をたどれません'})
            if list(states.values()).count('active') > 1:
                raise Stopped('同一範囲にactiveが複数ある')
            for tid, state in states.items():
                if state != 'done':
                    sections = check_sections(details[tid], root, ('Background', 'Purpose', 'Goal', 'Notes'), state == 'blocked')
                    # 実行計画は後方互換のため警告だけにする。activeだけを対象にする。
                    if state == 'active' and not has_plan(sections['Notes']):
                        label = details[tid].relative_to(root).as_posix()
                        warnings.append({'warning': f'task_plan_missing:{label}',
                                         'detail': 'activeのタスク詳細のNotesに「### 実行計画」がありません。作業を続ける前に実行計画を書いてください'})
                    planned = plan_rules_version(sections['Notes']) if state == 'active' else None
                    if planned and current_rules and planned != current_rules:
                        label = details[tid].relative_to(root).as_posix()
                        warnings.append({'warning': f'rules_version_mismatch:{label}',
                                         'detail': f'実行計画は規則の版{planned}で書かれていますが、今の規則は{current_rules}です。計画が使う共通ガイドを読み直し、計画を直してください'})
            seen = set()
            registered = []
            for tid, value in table(context_path, ['Task ID', 'File']):
                if tid not in states or states[tid] == 'done':
                    raise Stopped('contextとtasksが不整合')
                path = scoped(value)
                if value.startswith('workspace:') and path.is_relative_to(scope):
                    relative = path.relative_to(scope).as_posix()
                    raise Stopped(f'contextのFileは同じ所有範囲内では相対パスが必要: {value} → {relative}')
                if not path.is_file() or path == details[tid] or (tid, path) in seen:
                    raise Stopped('入力がファイルでない、自タスク詳細の重複、または重複行')
                seen.add((tid, path))
                registered.append((tid, path))
                registered_inputs.add((prefix + tid, path))
                checked += 1
            # Ownership follows the descriptor, not the scope registering it.
            def owner(path):
                parts = path.relative_to(root).parts
                if parts[0] == 'projects' and len(parts) >= 3:
                    return root.joinpath(*parts[:2])
                if parts[0] == 'profiles' and len(parts) >= 3:
                    return root.joinpath(*parts[:2])
                if parts[0] in ('library', '_control'):
                    return root / parts[0]
                raise Stopped('参照記述の所有範囲を解決不能')
            for tid, path in registered:
                if path.suffix.lower() != '.md':
                    continue
                # Legacy placements remain descriptors even with a broken heading.
                try:
                    relative = path.relative_to(owner(path))
                except Stopped:
                    if has_descriptor_heading(path):
                        raise
                    continue  # Ordinary registered workspace files have no descriptor owner.
                legacy = is_external_descriptor(relative, tid)
                if relative.parts[:3] == ('_control', 'reference', 'external'):
                    legacy = not path.name.startswith('_')
                if legacy or has_descriptor_heading(path):
                    descriptors.append((prefix + tid, path.relative_to(root), descriptor_fields(path)))
            checked += 1
        def snapshot(descriptor_path, value):
            try:
                prefix = owner(root / descriptor_path).relative_to(root).as_posix() + '/'
                logical = value if value.startswith('workspace:') else 'workspace:' + prefix + value
                return local_path(root, logical), True
            except (Stopped, OSError, ValueError):
                return Path(value), False
        descriptor_checks, descriptor_warnings = [], []
        def record(name, passed, detail):
            descriptor_checks.append({'check': name, 'passed': passed, 'detail': detail})
        def warn(name, detail):
            descriptor_warnings.append({'warning': name, 'detail': detail})
        validate_descriptors(root, descriptors, set(), record, warn,
            resolve_snapshot=snapshot,
            snapshot_mapped=lambda tid, path: (tid, path) in registered_inputs,
            identity_scope=lambda task, path: task,
            duplicate_scope=lambda task, path: owner(root / path).relative_to(root).as_posix())
        checked += len(descriptor_checks)
        warnings.extend(descriptor_warnings)
        failures = [item for item in descriptor_checks if not item['passed']]
        if failures:
            return {'passed': False, 'checked': checked, 'reason': '参照記述が不正',
                    'descriptor_failures': failures, 'warning_details': warnings}
        dependencies = local_path(root, 'workspace:_control/dependencies.md')
        rows = parse(root, dependencies.read_bytes())
        for consumer, source in rows:
            if consumer == source:
                raise Stopped('自己依存')
        checked += len(rows) + 1
        return {'passed': True, 'checked': checked, 'projects': len(projects),
                'warning_details': warnings,
                'scope': '管理表の形式・状態・配置・登録先の実在。管理文書の必須見出しとblockedのNotesの有無。activeのNotesの実行計画の有無と、計画に書かれた規則の版の食い違い、project.mdの決定事項が参照するTask IDの実在（警告のみ）。登録済み参照記述のv2/v3/v4形式・条件。本文内容の妥当性、未登録資料、承認、並行更新中の一貫性は対象外。'}
    except (Stopped, OSError, UnicodeError, ValueError) as exc:
        return {'passed': False, 'checked': checked, 'reason': str(exc)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', required=True, type=Path)
    args = parser.parse_args()
    report = validate(args.root)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    raise SystemExit(0 if report['passed'] else 2)
