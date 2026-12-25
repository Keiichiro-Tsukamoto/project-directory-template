"""共有管理操作。利用者向け入口はmanage.py。"""
import re

from dependency_model import (Stopped, model_root, local_path, parse,
                              check_pending, commit)
from locking import locks


def table(path, columns):
    if path.is_symlink():
        raise Stopped('管理表がリンク')
    return table_bytes(path.read_bytes(), columns)


def table_bytes(raw, columns):
    lines = raw.decode('utf-8').splitlines()
    # 管理データ以外は見出しと空行だけ。解釈できない行を読み飛ばさない。
    rows = [x for x in lines if x and not x.startswith('#')]
    if len(rows) < 2:
        raise Stopped('管理表欠落')
    def cells(line):
        parts = line.split('|')
        if len(parts) != len(columns) + 2 or parts[0] or parts[-1]:
            raise Stopped('管理表形式不正')
        return [x.strip() for x in parts[1:-1]]
    if cells(rows[0]) != columns or any(not re.fullmatch(r':?-{3,}:?', x) for x in cells(rows[1])):
        raise Stopped('管理表定義不一致')
    return [cells(x) for x in rows[2:]]


def overlaps(a, b):
    return a == b or a in b.parents or b in a.parents


def project_directories(root):
    projects = root / 'projects'
    if projects.is_symlink() or not projects.is_dir():
        raise Stopped('project一覧を確認不能')
    result = []
    for p in sorted(projects.iterdir()):
        if p.name == '.DS_Store' and not p.is_symlink() and p.is_file():
            continue  # OS補助ファイルの本文は読まず、削除もしない。
        if p.name == '.gitkeep' and not p.is_symlink() and p.is_file() and p.stat().st_size == 0:
            continue
        if p.is_symlink() or not p.is_dir():
            raise Stopped('project直下にディレクトリ以外またはリンクがある')
        result.append(p)
    return result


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


DECISION_SOURCE = re.compile(r'`(workspace:library/current/[^`]+)`')
SCHEDULED_SOURCE = re.compile(r'`(workspace:[^`]+)`')


def scheduled_reads(root, scope):
    """定期実行の指示文（current/scheduled/直下の.md）の「読むファイル」にあるパスを返す。

    「<project-id>」のように対象が決まっていないパスは除く。
    """
    folder = scope / 'current/scheduled'
    if folder.is_symlink():
        raise Stopped('定期実行の指示文の置き場所がリンク')
    result = []
    for path in sorted(folder.glob('*.md')) if folder.is_dir() else ():
        label = path.relative_to(root).as_posix()
        if path.is_symlink():
            raise Stopped(f'定期実行の指示文がリンク: {label}')
        for line in check_sections(path, root, ('読むファイル',))['読むファイル']:
            result += [(label, x) for x in SCHEDULED_SOURCE.findall(line) if '<' not in x]
    return result


def protect_inputs(root, target, *, deleting=True):
    scopes = [root, *project_directories(root)]
    for scope in scopes:
        control = scope / '_control'
        if control.is_symlink():
            raise Stopped('管理領域がリンク')
        tasks = table(control / 'tasks.md', ['Task ID', 'Name', 'Status', 'Detail'])
        states = {}
        for task_id, name, status, detail in tasks:
            if not task_id or task_id in states or status not in ('pending', 'active', 'blocked', 'done'):
                raise Stopped('Task状態不正')
            if not name or not detail:
                raise Stopped('Task必須値不足')
            states[task_id] = status
        if scope == root and list(states.values()).count('active') > 1:
            raise Stopped('作業領域管理のactive重複')
        if scope != root:
            definition = local_path(root, 'workspace:' + (control / 'project.md').relative_to(root).as_posix())
            sections = check_sections(definition, root, ('Background', 'Purpose', 'Goal'))
            for line in sections.get('決定事項', ()):
                for logical in DECISION_SOURCE.findall(line):
                    if overlaps(target, local_path(root, logical)):
                        raise Stopped('project.mdの決定事項が参照中')
            # 同じパスでの置換は、次の定期実行に新しい版を読ませる通常の更新。削除だけを止める。
            if deleting:
                for label, logical in scheduled_reads(root, scope):
                    if overlaps(target, root / logical[len('workspace:'):]):
                        raise Stopped(f'定期実行の指示文が参照中: {label}')
        for task_id, value in table(control / 'context.md', ['Task ID', 'File']):
            if task_id not in states or states[task_id] == 'done':
                raise Stopped('contextとtasksが不整合')
            if not value.startswith('workspace:'):
                prefix = '_control/' if scope == root else scope.relative_to(root).as_posix() + '/'
                value = 'workspace:' + prefix + value
            referenced = local_path(root, value)
            if overlaps(target, referenced):
                raise Stopped('未完了タスクの入力が参照中')


def change_source(root, source, expected, *, replacement=None, approved=False, checkpoint=None, guard=None):
    """replacement=Noneは削除。共有current内の単一通常ファイルだけが対象。"""
    root = model_root(root)
    with locks(root, [('0-gate', True)]):
        control = root / '_control'
        if control.is_symlink():
            raise Stopped('管理領域がリンク')
        check_pending(control)
        if guard:
            guard()
        if not approved:
            raise Stopped('対象操作の承認なし')
        target = local_path(root, source)
        allowed = root / 'library/current'
        if not target.is_relative_to(allowed) or not target.is_file():
            raise Stopped('共有ファイル変更の対象外')
        before = target.read_bytes()
        if before != expected:
            raise Stopped('確認後に対象が変化')
        dep = control / 'dependencies.md'
        if dep.is_symlink():
            raise Stopped('依存表がリンク')
        for consumer, origin in parse(root, dep.read_bytes()):
            if any(overlaps(target, local_path(root, x)) for x in (consumer, origin)):
                raise Stopped('永続依存あり')
        protect_inputs(root, target, deleting=replacement is None)
        pending = control / 'source-update'
        return commit(root, pending, target, before, replacement,
                      {'operation': 'delete' if replacement is None else 'replace', 'Source': source},
                      checkpoint, 'changed')
