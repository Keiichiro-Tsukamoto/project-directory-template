"""配布固有の差分と管理表検査の代表確認。実環境は変更しない。"""
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

BASE = Path(__file__).resolve().parent
DIST = BASE.parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(DIST / '_control/tools/shared_operations'))
from validate_workspace import validate
from source_model import change_source, protect_inputs, Stopped


TASK = '# Task\n\n## Background\n\n## Purpose\n\n## Goal\n\n## Notes\n'


class DistributionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='workspace-test-')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'workspace'
        self.root.mkdir()
        for name in ('rules.md', 'tasks.md', 'context.md', 'dependencies.md'):
            self.put('_control/' + name, (DIST / '_control' / name).read_text())
        self.put('projects/.gitkeep', '')
        self.put('library/current/shared.md', '共有資料')

    def put(self, name, body):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding='utf-8')

    def project(self, name='P-001', state='active'):
        prefix = 'projects/' + name + '/'
        self.put(prefix + '_control/project.md', '# Project\n\n## Background\n背景\n## Purpose\n目的\n## Goal\n目標\n')
        location = 'archive' if state == 'done' else 'wip'
        self.put(prefix + '_control/tasks.md', f'# Tasks\n\n| Task ID | Name | Status | Detail |\n|---|---|---|---|\n| T-001 | 作業 | {state} | {location}/T-001.md |\n')
        self.put(prefix + location + '/T-001.md', TASK)
        self.put(prefix + '_control/context.md', '# Context\n\n| Task ID | File |\n|---|---|\n')

    def input(self, value, name='P-001'):
        values = [value] if isinstance(value, str) else value
        self.put(f'projects/{name}/_control/context.md', '# Context\n\n| Task ID | File |\n|---|---|\n' +
                 ''.join('| T-001 | ' + item + ' |\n' for item in values))

    @staticmethod
    def descriptor(**overrides):
        values = {'スキーマ版': '3', 'サービス': 'test-service',
                  'ワークスペース': 'test-workspace', 'リソースID': 'report-1',
                  'ロケーター': '', '対象オブジェクト': '指定document全体',
                  '構造': 'atomic', '構成単位': 'なし', '構成規則': 'なし',
                  '変更性': 'mutable', '取得モード': 'live',
                  '期待するリビジョン': '', '鮮度確認方法': 'revision',
                  'キャッシュ再利用': '同一版確認時のみ', '検証不能時': '停止',
                  'ローカルスナップショット': '', 'ローカル保存': '許可',
                  'Git登録': '禁止', 'アクセス上の注意': ''}
        values.update(overrides)
        return '# 外部リソース: Test\n\n' + ''.join(
            f'- {key}: {value}\n' for key, value in values.items())

    def test_33_external_local_folder_uses_descriptor_not_context_path(self):
        self.project()
        external = Path(self.tmp.name) / 'external-materials'
        external.mkdir()
        (external / 'sample.txt').write_text('架空の参照資料', encoding='utf-8')
        uri = external.as_uri() + '/'
        self.put('projects/P-001/reference/external/materials.md', self.descriptor(**{
            'サービス': 'other', 'ワークスペース': 'fixture-pc', 'リソースID': uri,
            'ロケーター': uri, '対象オブジェクト': 'sample.txtのみ',
            '構造': 'dynamic-collection', '構成単位': 'file',
            '構成規則': '直下のsample.txtのみ。その他を含めない',
            '鮮度確認方法': 'refetch', 'キャッシュ再利用': '禁止'}))
        self.input('reference/external/materials.md')
        self.assertTrue(validate(self.root)['passed'])
        # 形式検査は外の資料を取得しない。contextに外の実体は直接登録しない。
        self.assertFalse((self.root / 'projects/P-001/reference/sample.txt').exists())
        self.input(uri)
        self.assertFalse(validate(self.root)['passed'])

    def test_01_empty_distribution(self):
        self.assertTrue(validate(DIST)['passed'])

    def test_02_two_projects_can_have_same_active_id(self):
        self.project(); self.project('P-002')
        self.assertTrue(validate(self.root)['passed'])

    def test_03_duplicate_active_stops(self):
        self.project()
        path = self.root / 'projects/P-001/_control/tasks.md'
        path.write_text(path.read_text() + '| T-002 | 別作業 | active | wip/T-002.md |\n')
        self.put('projects/P-001/wip/T-002.md', TASK)
        self.assertFalse(validate(self.root)['passed'])

    def test_required_project_headings(self):
        self.project()
        self.put('projects/P-001/_control/project.md', '~~~md\n## Background\n~~~\n## Purpose\n## Goal\n')
        self.assertIn('必須見出しがありません: Background', validate(self.root).get('reason', ''))

    def test_required_open_task_headings(self):
        self.project()
        self.put('projects/P-001/wip/T-001.md', TASK.replace('## Goal', '### Goal'))
        self.assertIn('wip/T-001.md: 必須見出しがありません: Goal', validate(self.root).get('reason', ''))

    def test_blocked_notes_require_record(self):
        self.project(state='blocked')
        path = 'projects/P-001/wip/T-001.md'
        self.put(path, TASK + '  \n')
        self.assertIn('blocked の Notes が空', validate(self.root).get('reason', ''))
        self.put(path, TASK + '\n- 停止理由: 入力未着\n- 再開条件: 入力受領\n')
        self.assertTrue(validate(self.root)['passed'])

    def test_active_task_plan_is_warning_only(self):
        self.project()
        path = 'projects/P-001/wip/T-001.md'
        result = validate(self.root)
        self.assertTrue(result['passed'], result)
        self.assertIn('task_plan_missing:projects/P-001/wip/T-001.md',
                      [item['warning'] for item in result['warning_details']])
        self.put(path, TASK + '\n### 実行計画\n\n- 分解：不要（成果物は一つ）\n')
        result = validate(self.root)
        self.assertTrue(result['passed'], result)
        self.assertFalse([item for item in result['warning_details']
                          if item['warning'].startswith('task_plan_missing:')])
        self.put(path, TASK + '\n```md\n### 実行計画\n```\n')
        self.assertTrue([item for item in validate(self.root)['warning_details']
                         if item['warning'].startswith('task_plan_missing:')])

    def test_rules_version_mismatch_is_warning(self):
        self.project()
        version = re.search(r'^規則の版: (\S+)$', (DIST / '_control/rules.md').read_text(), re.M)[1]
        path = 'projects/P-001/wip/T-001.md'
        names = lambda result: {item['warning'].split(':', 1)[0] for item in result['warning_details']}
        self.put(path, TASK + f'\n### 実行計画\n\n- 規則の版：{version}\n- 分解：不要\n')
        result = validate(self.root)
        self.assertTrue(result['passed'], result)
        self.assertNotIn('rules_version_mismatch', names(result))
        self.put(path, TASK + '\n### 実行計画\n\n- 規則の版：0.0.1\n- 分解：不要\n')
        result = validate(self.root)
        self.assertTrue(result['passed'], result)
        self.assertIn('rules_version_mismatch', names(result))
        self.put(path, TASK + '\n### 実行計画\n\n- 分解：不要\n')
        self.assertNotIn('rules_version_mismatch', names(validate(self.root)))

    def test_rules_version_matches_release_files(self):
        build = DIST / '.github/distribution/build.py'
        if not build.is_file():
            self.skipTest('配布元リポジトリでだけ確かめる')
        rules = re.search(r'^規則の版: (\S+)$', (DIST / '_control/rules.md').read_text(), re.M)[1]
        readme = re.search(r'これはv(\S+)の作業領域版です', (DIST / 'README.md').read_text())[1]
        manifest = re.search(r'"version": "([^"]+)"', build.read_text())[1]
        self.assertEqual({rules, readme, manifest}, {rules}, (rules, readme, manifest))

    def test_release_package_layout(self):
        build = DIST / '.github/distribution/build.py'
        if not build.is_file() or not (DIST / '.git').exists():
            self.skipTest('配布元リポジトリでだけ確かめる')
        import subprocess, zipfile
        out = Path(self.tmp.name) / 'dist'
        subprocess.run([sys.executable, '-B', str(build), 'HEAD', str(out)], check=True)
        self.assertEqual(sorted(p.name for p in out.iterdir()),
                         ['pdt-marketplace.zip', 'pdt-workspace.plugin', 'pdt-workspace.zip'])
        self.assertEqual((out / 'pdt-workspace.plugin').read_bytes(), (out / 'pdt-workspace.zip').read_bytes())
        with zipfile.ZipFile(out / 'pdt-workspace.plugin') as z:
            names = set(z.namelist())
            portable = json.loads(z.read('plugin.json'))
            claude = json.loads(z.read('.claude-plugin/plugin.json'))
            nested = [n for n in names if z.read(n)[:4] == b'PK\x03\x04']
            seed = z.read('skills/pdt-workspace/assets/workspace.tar.gz')
        self.assertEqual(seed[:2], b'\x1f\x8b')
        self.assertEqual(int.from_bytes(seed[4:8], 'little'), 0, 'gzipヘッダーの時刻を固定する')
        self.assertEqual(nested, [], 'Coworkは入れ子のzipを含むプラグインを拒否する')
        allowed = {'$schema', 'name', 'version', 'description', 'author', 'homepage',
                   'repository', 'license', 'keywords', 'extensions'}
        self.assertEqual(portable['$schema'], 'https://agent-plugins.org/schemas/1.0.0/plugin.schema.json')
        self.assertLessEqual(set(portable), allowed)
        self.assertEqual({k: v for k, v in portable.items() if k != '$schema'}, claude)
        skill = 'skills/pdt-workspace/'
        self.assertLessEqual({skill + 'SKILL.md', skill + 'scripts/initialize.sh',
                              skill + 'assets/workspace.tar.gz', skill + 'assets/workspace-readme.md'}, names)
        with zipfile.ZipFile(out / 'pdt-marketplace.zip') as z:
            market = set(z.namelist())
            codex = json.loads(z.read('pdt-marketplace/.agents/plugins/marketplace.json'))
            cc = json.loads(z.read('pdt-marketplace/.claude-plugin/marketplace.json'))
        self.assertEqual({'pdt-marketplace/plugins/pdt-workspace/' + n for n in names}
                         | {'pdt-marketplace/.agents/plugins/marketplace.json',
                            'pdt-marketplace/.claude-plugin/marketplace.json'}, market)
        self.assertEqual(codex['plugins'][0]['source']['path'], './plugins/pdt-workspace')
        self.assertEqual(cc['plugins'][0]['source'], './plugins/pdt-workspace')
        self.assertEqual(codex['name'], cc['name'])

    def test_decision_task_reference_is_warning(self):
        self.project(state='done')
        definition = 'projects/P-001/_control/project.md'
        base = '# Project\n\n## Background\n背景\n## Purpose\n目的\n## Goal\n目標\n'
        names = lambda result: {item['warning'] for item in result['warning_details']}
        self.put(definition, base + '\n## 決定事項\n\n- 2026-12-10 正本はGoogleドキュメント（理由：共有のため／T-001）\n'
                 '- 2026-12-10 共通の判断に従う（workspace#T-009）\n')
        result = validate(self.root)
        self.assertTrue(result['passed'], result)
        self.assertFalse([w for w in names(result) if w.startswith('decision_task_missing:')])
        self.put(definition, base + '\n## 決定事項\n\n- 2026-12-10 別の決定（T-007）\n')
        result = validate(self.root)
        self.assertTrue(result['passed'], result)
        self.assertIn('decision_task_missing:projects/P-001/T-007', names(result))

    def test_plan_warning_skips_non_active_tasks(self):
        for state in ('pending', 'blocked', 'done'):
            with self.subTest(state=state):
                self.project(state=state)
                if state == 'blocked':
                    self.put('projects/P-001/wip/T-001.md', TASK + '\n- 停止理由: 入力未着\n')
                result = validate(self.root)
                self.assertTrue(result['passed'], result)
                self.assertFalse([item for item in result['warning_details']
                                  if item['warning'].startswith('task_plan_missing:')])
                shutil.rmtree(self.root / 'projects/P-001')

    def test_uninitialized_project_and_archived_task(self):
        self.project(state='done')
        self.put('projects/P-001/_control/project.md', '## Background\n## Purpose\n## Goal\n')
        self.put('projects/P-001/archive/T-001.md', '# 旧記録\n')
        self.assertTrue(validate(self.root)['passed'])

    def test_04_missing_input_stops(self):
        self.project(); self.input('reference/missing.md')
        self.assertFalse(validate(self.root)['passed'])

    def test_05_done_input_stops(self):
        self.project(state='done'); self.input('workspace:library/current/shared.md')
        self.assertFalse(validate(self.root)['passed'])

    def test_06_pending_input_allowed(self):
        self.project(state='pending'); self.input('workspace:library/current/shared.md')
        self.assertTrue(validate(self.root)['passed'])

    def test_07_unsafe_path_stops(self):
        self.project(); self.input('../P-002/current/data.md')
        self.assertFalse(validate(self.root)['passed'])

    def test_08_missing_dependency_stops(self):
        self.put('_control/dependencies.md', '# Dependencies\n\n| Consumer | Source |\n|---|---|\n| workspace:library/current/shared.md | workspace:library/current/missing.md |\n')
        self.assertFalse(validate(self.root)['passed'])

    def test_09_placeholder_allows_protection(self):
        protect_inputs(self.root, self.root / 'library/current/shared.md')

    def test_10_nonempty_placeholder_stops(self):
        self.put('projects/.gitkeep', '未知の情報')
        self.assertFalse(validate(self.root)['passed'])
        with self.assertRaises(Stopped):
            protect_inputs(self.root, self.root / 'library/current/shared.md')

    def test_11_symlink_placeholder_stops(self):
        path = self.root / 'projects/.gitkeep'
        path.unlink()  # このテストだけが作った一時物
        path.symlink_to('../library/current/shared.md')
        self.assertFalse(validate(self.root)['passed'])

    def test_12_context_still_protects_source(self):
        self.project(); self.input('workspace:library/current/shared.md')
        with self.assertRaises(Stopped):
            protect_inputs(self.root, self.root / 'library/current/shared.md')

    def test_decision_source_prevents_shared_delete_and_replace(self):
        self.project(state='done')
        source = 'workspace:library/current/shared.md'
        target = self.root / 'library/current/shared.md'
        before = target.read_bytes()
        definition = self.root / 'projects/P-001/_control/project.md'
        with definition.open('a', encoding='utf-8') as file:
            file.write(f'\n## 決定事項\n\n- 共有資料を採用（T-001） `{source}`\n')
        for replacement in (None, b'new'):
            with self.subTest(replacement=replacement):
                with self.assertRaisesRegex(Stopped, '決定事項が参照中'):
                    change_source(self.root, source, before, replacement=replacement, approved=True)
                self.assertEqual(target.read_bytes(), before)

    def test_13_incomplete_operation_stops(self):
        self.put('_control/context-update/operation.json', '{}')
        self.assertFalse(validate(self.root)['passed'])

    def test_14_export_import_reference_closure(self):
        self.project(); self.input('workspace:library/current/shared.md')
        exported = Path(self.tmp.name) / 'exported'
        # 明示した共通規則・管理表、project、必要な共有資料だけを収録。
        shutil.copytree(self.root / '_control', exported / '_control')
        shutil.copytree(self.root / 'projects/P-001', exported / 'projects/P-001')
        self.assertFalse(validate(exported)['passed'])
        shutil.copytree(self.root / 'library', exported / 'library')
        self.assertTrue(validate(exported)['passed'])
        imported = Path(self.tmp.name) / 'imported'
        shutil.copytree(exported, imported)
        self.assertTrue(validate(imported)['passed'])
        # 同名取込を上書きせず停止する。
        with self.assertRaises(FileExistsError):
            shutil.copytree(exported / 'projects/P-001', imported / 'projects/P-001')

    def test_16_os_metadata_is_ignored_without_change(self):
        self.project()
        self.put('projects/.DS_Store', 'OS metadata')
        path = self.root / 'projects/.DS_Store'
        before = path.read_bytes()
        result = validate(self.root)
        self.assertTrue(result['passed'], result)
        self.assertEqual(result['projects'], 1)
        protect_inputs(self.root, self.root / 'library/current/shared.md')
        self.assertEqual(path.read_bytes(), before)
        self.input('workspace:library/current/shared.md')
        with self.assertRaises(Stopped):
            protect_inputs(self.root, self.root / 'library/current/shared.md')

    def test_17_unknown_files_still_stop(self):
        for name in ('unknown.md', '.unknown', '.DS_Store.backup'):
            with self.subTest(name=name):
                self.put('projects/' + name, 'unknown')
                self.assertFalse(validate(self.root)['passed'])
                with self.assertRaises(Stopped):
                    protect_inputs(self.root, self.root / 'library/current/shared.md')
                (self.root / 'projects' / name).unlink()  # 本試験で生成した一時物だけ。

    def test_18_os_metadata_symlink_still_stops(self):
        path = self.root / 'projects/.DS_Store'
        for target in ('../library/current/shared.md', '../missing'):
            with self.subTest(target=target):
                path.symlink_to(target)
                self.assertFalse(validate(self.root)['passed'])
                with self.assertRaises(Stopped):
                    protect_inputs(self.root, self.root / 'library/current/shared.md')
                path.unlink()  # 本試験で生成したリンクだけ。

    def test_19_os_metadata_directory_is_not_hidden(self):
        (self.root / 'projects/.DS_Store').mkdir()
        self.assertFalse(validate(self.root)['passed'])
        with self.assertRaises((Stopped, OSError)):
            protect_inputs(self.root, self.root / 'library/current/shared.md')

    def test_15_validation_is_read_only(self):
        self.project(); self.input('workspace:library/current/shared.md')
        def snapshot():
            return {p.relative_to(self.root).as_posix(): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        before = snapshot()
        self.assertTrue(validate(self.root)['passed'])
        self.assertEqual(before, snapshot())

    def test_20_registered_current_descriptor_valid_and_invalid(self):
        self.project()
        self.put('projects/P-001/current/report.remote.md', self.descriptor())
        self.input('current/report.remote.md')
        self.assertTrue(validate(self.root)['passed'])
        self.put('projects/P-001/current/report.remote.md', self.descriptor(**{'取得モード': 'invalid'}))
        self.assertFalse(validate(self.root)['passed'])
        self.put('projects/P-001/reference/external/broken.md', '# Broken heading\n')
        self.input('reference/external/broken.md')
        self.assertFalse(validate(self.root)['passed'])

    def test_21_snapshot_uses_descriptor_owner_not_consumer(self):
        self.project(); self.project('P-002')
        for owner in ('projects/P-002', 'library', 'profiles/test-user', '_control'):
            with self.subTest(owner=owner):
                self.put(owner + '/reference/snapshot.txt', 'snapshot')
                self.put(owner + '/current/report.remote.md', self.descriptor(**{
                    '取得モード': 'snapshot', '鮮度確認方法': 'not-applicable',
                    'キャッシュ再利用': '固定スナップショットのみ',
                    'ローカルスナップショット': 'reference/snapshot.txt'}))
                descriptor = 'workspace:' + owner + '/current/report.remote.md'
                self.input([descriptor, 'workspace:' + owner + '/reference/snapshot.txt'])
                self.assertTrue(validate(self.root)['passed'])
                self.put('projects/P-001/reference/snapshot.txt', 'consumer-local copy')
                self.input([descriptor, 'reference/snapshot.txt'])
                self.assertFalse(validate(self.root)['passed'])
        self.put('projects/P-001/current/report.remote.md', self.descriptor(**{
            '取得モード': 'snapshot', '鮮度確認方法': 'not-applicable',
            'キャッシュ再利用': '固定スナップショットのみ',
            'ローカルスナップショット': 'workspace:library/reference/snapshot.txt'}))
        self.input(['current/report.remote.md', 'workspace:library/reference/snapshot.txt'])
        self.assertTrue(validate(self.root)['passed'])

    def test_22_identity_is_scoped_to_consuming_task(self):
        self.project(); self.project('P-002')
        for project in ('P-001', 'P-002'):
            self.put(f'projects/{project}/current/report.remote.md', self.descriptor())
            self.input('current/report.remote.md', name=project)
        self.assertTrue(validate(self.root)['passed'])
        self.input(['current/report.remote.md', 'workspace:projects/P-002/current/report.remote.md'])
        self.assertFalse(validate(self.root)['passed'])

    def test_23_nonresources_and_unregistered_descriptors_are_excluded(self):
        self.project()
        self.put('projects/P-001/current/report.md', '# Report\n\n# 外部リソース: example only\n')
        self.put('projects/P-001/_control/reference/external/_template.md', '# 外部リソース: template\n')
        self.put('projects/P-001/current/unregistered.remote.md', '# 外部リソース: broken\n')
        self.input(['current/report.md', '_control/reference/external/_template.md'])
        before = {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        self.assertTrue(validate(self.root)['passed'])
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()})


    @staticmethod
    def descriptor_v2(**overrides):
        # 外部参照のスキーマ版2は、製品の旧v1構造とは別に維持する。
        body = DistributionTests.descriptor(**{'スキーマ版': '2', **overrides})
        body = '\n'.join(line for line in body.splitlines()
                         if not line.startswith(('- 対象オブジェクト:', '- 構造:', '- 構成単位:', '- 構成規則:')))
        return body + '\n- リソース種別: document\n- 取得範囲: 本文全体\n- 代替手段: none\n'

    def check_descriptor(self, body, expected=(), passed=False):
        self.put('projects/P-001/current/report.remote.md', body)
        self.input('current/report.remote.md')
        result = validate(self.root)
        self.assertEqual(result['passed'], passed, result)
        names = {item['check'].split(':', 1)[0]
                 for item in result.get('descriptor_failures', [])}
        self.assertTrue(set(expected) <= names, result)
        return result

    V4_WEB = ('# 外部リソース: 公開ページ\n\n- スキーマ版: 4\n- サービス: other\n'
              '- リソースID: https://example.com/guide\n- ロケーター: https://example.com/guide\n'
              '- 対象: ページ本文。リンク先は含まない\n- 鮮度確認方法: refetch\n'
              '- ローカル保存: 禁止\n- Git登録: 禁止\n')

    @staticmethod
    def warning_names(result):
        return {item['warning'].split(':', 1)[0] for item in result.get('warning_details', [])}

    def test_v4_minimal_web_page_uses_defaults(self):
        self.project()
        body = self.V4_WEB + ('\n## メモ\n\n- 見出し構成: 3章\n\n## 確認記録\n\n'
                              '- 2026-12-10 09:30 再取得して確認（projects/P-001#T-001）\n')
        result = self.check_descriptor(body, passed=True)
        self.assertFalse({'external_schema_legacy', 'external_snapshot_unused'} & self.warning_names(result))

    def test_v4_storage_policy_section_is_not_parsed_as_fields(self):
        self.project()
        body = self.V4_WEB.replace('サービス: other', 'サービス: onedrive') + (
            '\n## 運用方針\n\n- 保存の方式：コネクター\n- 現行成果物の正本：外部\n'
            '- 編集の段階：ファイルの出し入れだけ（2026-12-10、T-001）\n')
        self.check_descriptor(body, passed=True)

    def test_v4_rejects_unknown_or_v3_only_fields(self):
        self.project()
        self.check_descriptor(self.V4_WEB + '- 取得範囲: 本文\n', ['external_v4_fields_known'])
        self.check_descriptor(self.V4_WEB.replace('- 対象:', '- 対象オブジェクト:'),
                              ['external_v4_fields_known', 'external_required_values'])

    def test_v4_keeps_v3_consistency_rules(self):
        self.project()
        self.check_descriptor(self.V4_WEB + '\n## 版の扱い\n\n- キャッシュ再利用: 同一版確認時のみ\n',
                              ['external_refetch_cache_policy'])
        self.check_descriptor(self.V4_WEB + '\n## 版の扱い\n\n- 取得モード: pinned\n',
                              ['external_pinned_revision'])
        self.check_descriptor(self.V4_WEB + '\n## 構成\n\n- 構造: composite\n',
                              ['external_structure_components'])
        self.check_descriptor(self.V4_WEB + '\n## 構成\n\n- 構造: composite\n- 構成単位: section\n'
                              '- 構成規則: 第1章と第2章\n', passed=True)

    def test_v4_snapshot_mode_derives_cache_and_needs_registered_snapshot(self):
        self.project()
        body = self.V4_WEB.replace('refetch', 'not-applicable').replace('ローカル保存: 禁止', 'ローカル保存: 許可')
        body += '\n## 版の扱い\n\n- 取得モード: snapshot\n- ローカルスナップショット: reference/snapshot.txt\n'
        self.check_descriptor(body, ['external_snapshot_exists'])
        self.put('projects/P-001/reference/snapshot.txt', 'snapshot')
        self.put('projects/P-001/current/report.remote.md', body)
        self.input(['current/report.remote.md', 'reference/snapshot.txt'])
        self.assertTrue(validate(self.root)['passed'])

    def test_descriptor_warnings_for_legacy_unused_snapshot_and_duplicates(self):
        self.project()
        result = self.check_descriptor(self.descriptor_v2(), passed=True)
        self.assertIn('external_schema_legacy', self.warning_names(result))
        result = self.check_descriptor(self.descriptor(**{'ローカルスナップショット': 'wip/T-001/draft.md'}), passed=True)
        self.assertIn('external_snapshot_unused', self.warning_names(result))
        result = self.check_descriptor(self.descriptor(**{'ローカルスナップショット': 'なし'}), passed=True)
        self.assertNotIn('external_snapshot_unused', self.warning_names(result))
        tasks = self.root / 'projects/P-001/_control/tasks.md'
        tasks.write_text(tasks.read_text() + '| T-002 | 別作業 | pending | wip/T-002.md |\n')
        self.put('projects/P-001/wip/T-002.md', TASK)
        self.put('projects/P-001/current/a.remote.md', self.V4_WEB)
        self.put('projects/P-001/reference/external/b.md', self.V4_WEB)
        self.put('projects/P-001/_control/context.md', '# Context\n\n| Task ID | File |\n|---|---|\n'
                 '| T-001 | current/a.remote.md |\n| T-002 | reference/external/b.md |\n')
        result = validate(self.root)
        self.assertTrue(result['passed'], result)
        self.assertIn('external_identity_duplicate_in_scope', self.warning_names(result))

    def test_convert_v3_to_v4_keeps_meaning(self):
        from convert_descriptor import convert
        self.project()
        source = self.descriptor(**{'鮮度確認方法': 'refetch', 'キャッシュ再利用': '禁止'}) + \
            '- 確認記録: 2026-12-10 確認\n\n## 補足\n\n- 取得日: 2026-12-10\n'
        self.check_descriptor(source, passed=True)
        converted, result = convert(source)
        self.assertEqual(result['status'], 'converted', result)
        self.assertNotIn('キャッシュ再利用', converted)
        self.assertIn('### 補足', converted)
        self.assertIn('## 確認記録', converted)
        self.check_descriptor(converted, passed=True)
        draft, result = convert(self.descriptor_v2())
        self.assertEqual(result['status'], 'needs_review')
        self.assertIn('【要確認', draft)
        self.assertEqual(convert('# メモ\n')[1]['status'], 'skipped')

    def test_24_v2_live_and_snapshot_fallback_remain_supported(self):
        self.project()
        self.check_descriptor(self.descriptor_v2(), passed=True)
        self.put('projects/P-001/reference/snapshot.txt', 'snapshot')
        body = self.descriptor_v2(**{
            '検証不能時': '登録スナップショットを旧版として使用',
            'ローカルスナップショット': 'reference/snapshot.txt'})
        self.check_descriptor(body, ['external_fallback_unverifiable_consistency'])
        body = body.replace('- 代替手段: none', '- 代替手段: local-snapshot')
        self.put('projects/P-001/current/report.remote.md', body)
        self.input(['current/report.remote.md', 'reference/snapshot.txt'])
        self.assertTrue(validate(self.root)['passed'])

    def test_25_v3_structure_contract(self):
        self.project()
        for structure in ('atomic', 'composite', 'fixed-collection', 'dynamic-collection'):
            with self.subTest(structure=structure):
                fields = {} if structure == 'atomic' else {
                    '構成単位': 'item', '構成規則': '明示した集合のitem'}
                self.check_descriptor(self.descriptor(**{'構造': structure, **fields}), passed=True)
        self.check_descriptor(self.descriptor(**{'構成単位': 'page'}),
                              ['external_structure_components'])
        self.check_descriptor(self.descriptor() + '- 取得範囲: 本文全体\n',
                              ['external_v3_legacy_fields_absent'])

    def test_26_schema_metadata_and_single_resource_contract(self):
        self.project()
        cases = (
            (self.descriptor_v2().replace('- スキーマ版: 2\n', ''),
             ['external_schema_version', 'external_fields_present']),
            (self.descriptor().replace('- ワークスペース: test-workspace\n', ''),
             ['external_fields_present']),
            (self.descriptor() + self.descriptor(),
             ['external_single_resource_heading', 'external_fields_unique']),
        )
        for body, expected in cases:
            with self.subTest(expected=expected):
                self.check_descriptor(body, expected)

    def test_27_pinned_and_cache_policies(self):
        self.project()
        for fields, expected in (
            ({'取得モード': 'pinned'}, 'external_pinned_revision'),
            ({'鮮度確認方法': 'refetch'}, 'external_refetch_cache_policy'),
            ({'取得モード': 'snapshot'}, 'external_snapshot_freshness'),
            ({'キャッシュ再利用': '固定スナップショットのみ'}, 'external_snapshot_cache_policy'),
        ):
            with self.subTest(expected=expected):
                self.check_descriptor(self.descriptor(**fields), [expected])
        self.check_descriptor(self.descriptor(**{
            '鮮度確認方法': 'refetch', 'キャッシュ再利用': '禁止'}), passed=True)
        self.check_descriptor(self.descriptor(**{
            '取得モード': 'pinned', '期待するリビジョン': 'revision-1'}), passed=True)

    def test_28_snapshot_storage_mapping_and_approval_warnings(self):
        self.project()
        fields = {'取得モード': 'snapshot', '鮮度確認方法': 'not-applicable',
                  'キャッシュ再利用': '固定スナップショットのみ',
                  'ローカルスナップショット': 'reference/snapshot.txt'}
        self.check_descriptor(self.descriptor(**fields),
                              ['external_snapshot_exists', 'external_snapshot_mapped'])
        self.put('projects/P-001/reference/snapshot.txt', 'snapshot')
        for storage, git, passed in (('禁止', '禁止', False), ('許可', '禁止', True),
                                     ('要承認', '要承認', True)):
            with self.subTest(storage=storage, git=git):
                self.put('projects/P-001/current/report.remote.md',
                         self.descriptor(**{**fields, 'ローカル保存': storage, 'Git登録': git}))
                self.input(['current/report.remote.md', 'reference/snapshot.txt'])
                result = validate(self.root)
                self.assertEqual(result['passed'], passed, result)
                if not passed:
                    self.assertTrue(any(item['check'].startswith('external_snapshot_storage_not_forbidden:')
                                        for item in result['descriptor_failures']), result)
                else:
                    warnings = {item['warning'].split(':', 1)[0]
                                for item in result['warning_details']
                                if item['warning'].startswith('external_')}
                    expected = {'external_snapshot_storage_requires_approval',
                                'external_snapshot_git_requires_approval'} if storage == '要承認' else set()
                    self.assertEqual(warnings, expected)

    def test_30_same_scope_context_requires_relative_path(self):
        self.project()
        self.put('projects/P-001/current/input.txt', 'project input')
        self.put('_control/tasks.md', '# Tasks\n\n| Task ID | Name | Status | Detail |\n|---|---|---|---|\n| T-001 | 管理 | active | wip/T-001.md |\n')
        self.put('_control/wip/T-001.md', TASK)
        self.put('_control/wip/input.txt', 'management input')
        for context, logical, relative in (
            ('projects/P-001/_control/context.md',
             'workspace:projects/P-001/current/input.txt', 'current/input.txt'),
            ('_control/context.md', 'workspace:_control/wip/input.txt', 'wip/input.txt'),
        ):
            with self.subTest(context=context):
                header = '# Context\n\n| Task ID | File |\n|---|---|\n'
                self.put(context, header + f'| T-001 | {logical} |\n')
                before = {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
                result = validate(self.root)
                self.assertFalse(result['passed'], result)
                self.assertIn('同じ所有範囲内では相対パスが必要', result['reason'])
                self.assertIn(f'{logical} → {relative}', result['reason'])
                self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()})
                self.put(context, header + f'| T-001 | {relative} |\n')
                self.assertTrue(validate(self.root)['passed'])
                self.put(context, header)

    def test_31_cross_scope_workspace_paths_remain_allowed(self):
        self.project(); self.project('P-001-other')
        self.put('projects/P-001-other/current/input.txt', 'other project input')
        self.put('profiles/test-user/current/input.txt', 'profile input')
        self.put('_control/tasks.md', '# Tasks\n\n| Task ID | Name | Status | Detail |\n|---|---|---|---|\n| T-001 | 管理 | active | wip/T-001.md |\n')
        self.put('_control/wip/T-001.md', TASK)
        header = '# Context\n\n| Task ID | File |\n|---|---|\n'
        for context in ('projects/P-001/_control/context.md', '_control/context.md'):
            for logical in ('workspace:projects/P-001-other/current/input.txt',
                            'workspace:library/current/shared.md',
                            'workspace:profiles/test-user/current/input.txt'):
                with self.subTest(context=context, logical=logical):
                    self.put(context, header + f'| T-001 | {logical} |\n')
                    self.assertTrue(validate(self.root)['passed'])
                    self.put(context, header)

    def test_32_same_scope_path_safety_still_runs_first(self):
        self.project()
        self.put('projects/P-001/current/input.txt', 'input')
        for logical, reason in (
            ('workspace:projects/P-001/current/missing.txt', '参照先がない'),
            ('workspace:projects/P-001/current/../current/input.txt', '不正なパス'),
        ):
            with self.subTest(logical=logical):
                self.input(logical)
                result = validate(self.root)
                self.assertFalse(result['passed'], result)
                self.assertEqual(result['reason'], reason)

    def test_29_cross_schema_identity_and_obvious_secrets(self):
        self.project()
        self.put('projects/P-001/current/v2.remote.md', self.descriptor_v2())
        self.put('projects/P-001/current/v3.remote.md', self.descriptor())
        self.input(['current/v2.remote.md', 'current/v3.remote.md'])
        result = validate(self.root)
        self.assertTrue(any(item['check'].startswith('external_identity_unique:')
                            for item in result['descriptor_failures']), result)
        self.check_descriptor(self.descriptor(**{
            # 拒否動作の試験だけに使う架空のURLと値。
            'ロケーター': 'https://example.invalid/doc?X-Amz-Signature=test-signature'}),
            ['external_no_obvious_secret'])


if __name__ == '__main__':
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(DistributionTests))
    report = {'tests': result.testsRun, 'passed': result.wasSuccessful(),
              'failures': len(result.failures), 'errors': len(result.errors),
              'details': [str(t) + '\n' + message for t, message in result.failures + result.errors]}
    print(json.dumps(report, ensure_ascii=False))
    raise SystemExit(0 if report['passed'] else 1)
