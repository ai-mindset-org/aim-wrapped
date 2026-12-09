import argparse
from datetime import date, datetime
import io
import json
from pathlib import Path
import tempfile
import subprocess
import unittest
from unittest.mock import patch

from scripts import collect


def save_rows(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(''.join(
        (json.dumps(row, separators=(',', ':')) if isinstance(row, dict) else row) + '\n'
        for row in rows
    ), encoding='utf-8')
    return path


def claude(kind, when, **fields):
    # Older transcript writers placed the nested type before the envelope.
    return {**fields, 'type': kind, 'timestamp': when, 'sessionId': 'one',
            'cwd': '/synthetic/film-archive'}


def codex(kind, when, **payload):
    return {'timestamp': when, 'type': kind, 'payload': payload}


def event(kind, when, **payload):
    return codex('event_msg', when, type=kind, **payload)


def item(item_type, when, **fields):
    return event('item_completed', when, item={'type': item_type, **fields})


class CollectFixture:
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        env = patch.dict('os.environ', {'CLAUDE_CONFIG_DIR': str(self.home / 'claude')})
        env.start()
        self.addCleanup(env.stop)
        home = patch.object(collect.Path, 'home', return_value=self.home)
        home.start()
        self.addCleanup(home.stop)

    def aggregate(self, source='auto', since=date(2026, 1, 1), until=date(2026, 12, 31)):
        return collect.aggregate(argparse.Namespace(source=source, name='Demo', since=since, until=until))



class CollectorTests(CollectFixture, unittest.TestCase):
    def test_claude_old_order_and_history_mirror(self):
        start = '2026-03-05T10:00:00'
        answer = '2026-03-05T10:04:00'
        end = '2026-03-05T10:06:00'
        write = {'type': 'tool_use', 'id': 'w1', 'name': 'Write',
                 'input': {'file_path': 'demo.py', 'content': 'one\ntwo\n'}}
        assistant = {'type': 'message', 'id': 'answer1', 'model': 'sample-model',
                     'content': [{'type': 'text', 'text': 'Private response'}, write,
                                 {'type': 'tool_use', 'id': 's1', 'name': 'Skill', 'input': {'skill': 'organize'}},
                                 {'type': 'tool_use', 'id': 'm1', 'name': 'mcp__catalog__search'},
                                 {'type': 'tool_use', 'id': 'a1', 'name': 'Agent',
                                  'input': {'subagent_type': 'reviewer'}}]}
        save_rows(self.home / 'claude/projects/p/one.jsonl', [
            claude('user', start, message={'content': 'PRIVATE-PROMPT count these'}, uuid='request1'),
            claude('assistant', answer, message=assistant | {'usage': {'input_tokens': 5, 'output_tokens': 2}}),
            claude('assistant', answer, message=assistant | {'usage': {
                'input_tokens': 5, 'output_tokens': 7, 'cache_read_input_tokens': 3,
            }}),
            claude('user', end, message={'content': [{'type': 'tool_result', 'tool_use_id': 'w1'}]},
                   toolUseResult={'type': 'create'}),
            claude('system', '2026-03-05T10:24:00', subtype='compact_boundary'),
            claude('user', '2026-03-05T10:25:00',
                   message={'content': '[Request interrupted by user for tool use]'}),
            '{broken',
        ])
        history_only = '2026-03-06T09:00:00'
        save_rows(self.home / 'claude/history.jsonl', [
            {'timestamp': int(datetime.fromisoformat(start).timestamp() * 1000),
             'display': 'PRIVATE-PROMPT count these', 'sessionId': 'one'},
            {'timestamp': int(datetime.fromisoformat(history_only).timestamp() * 1000),
             'display': 'Private history words', 'sessionId': 'removed',
             'project': '/synthetic/film-archive'},
        ])
        data = self.aggregate('claude-code')
        totals = data['totals']
        self.assertEqual((totals['prompts'], totals['words'], totals['days'], totals['sessions']), (2, 6, 2, 2))
        self.assertEqual((totals['replies'], totals['tool_calls'], totals['skill_calls'],
                          totals['subagents'], totals['mcp_calls']), (1, 4, 1, 1, 1))
        self.assertEqual((totals['files_created'], totals['lines_added']), (1, 2))
        self.assertEqual((totals['compactions'], totals['interruptions']), (1, 1))
        self.assertAlmostEqual(totals['active_hours_estimate'], 0.12)
        self.assertEqual(data['coverage']['missing']['history_only_prompts'], 1)
        self.assertEqual(data['coverage']['missing']['malformed_rows'], 1)
        self.assertEqual(data['streak']['days'], 2)
        self.assertEqual(data['months']['2026-03'], {'days': 2, 'prompts': 2, 'words': 6})
        self.assertEqual(data['projects'], [{'name': 'проект A', 'count': 2, 'private': True, 'returns': 1}])
        self.assertEqual(data['project_returns'], 1)
        self.assertEqual(data['extensions'], [{'name': '.py', 'count': 1}])
        self.assertEqual(data['hours'][10], 1)
        self.assertEqual(data['weekdays'][3:5], [1, 1])
        self.assertEqual(data['longest_day'], {'date': '2026-03-05', 'hours': 0.12})
        self.assertNotIn('film-archive', json.dumps(data))
        self.assertEqual(data['languages'], [{'name': 'Python', 'count': 1}])
        self.assertEqual(data.get('file_activity'), [{'project': 0, 'count': 1}])
        self.assertEqual(data['tokens']['total'], 15)
        result = json.dumps(data)
        for private in ('PRIVATE-PROMPT', 'Private response', 'Private history words', '/synthetic/', 'demo.py'):
            self.assertNotIn(private, result)

    def test_codex_merges_mirrors_and_usage(self):
        t = '2026-03-05T09:00:00'
        t2 = '2026-03-05T09:01:00'
        t3 = '2026-03-05T09:02:00'
        usage = {'input_tokens': 20, 'cached_input_tokens': 7, 'output_tokens': 4}
        save_rows(self.home / '.codex/sessions/x.jsonl', [
            codex('session_meta', t, id='x', cwd='/synthetic/stage'),
            event('task_started', t, turn_id='turn1'),
            codex('turn_context', t, turn_id='turn1', model='demo-codex'),
            item('UserMessage', t, id='u1', content=[{'type': 'text', 'text': 'Real request'}]),
            event('user_message', t, message='Real request'),
            codex('response_item', t, type='message', role='user',
                  content=[{'type': 'input_text', 'text': 'Real request'}]),
            codex('response_item', t2, type='function_call', name='spawn_agent',
                  arguments='{"agent_type":"helper"}', call_id='agent'),
            item('SubAgentActivity', t2, kind='started', id='s01', agent_thread_id='child'),
            item('McpToolCall', t2, id='tool', server='calendar', tool='lookup'),
            item('FileChange', t2, id='change', status='completed',
                 changes={'script.ts': {'type': 'update', 'unified_diff': '--- old\n+++ new\n-old\n+new\n+another'}}),
            codex('response_item', t2, type='message', role='assistant', id='a1',
                  content=[{'type': 'output_text', 'text': 'Private result'}]),
            item('AgentMessage', t2, id='a2', content=[{'type': 'text', 'text': 'Private result'}]),
            codex('token_usage_record', t2, response_id='response1', usage=usage),
            event('token_count', t2, info={'total_token_usage': usage, 'last_token_usage': usage}),
            codex('compacted', t3),
            event('context_compacted', t3),
            event('turn_aborted', t3),
        ])
        # Synthetic compressed file is never decoded in the absence of zstd.
        save_rows(self.home / '.codex/archived_sessions/older.jsonl.zst', ['unused'])
        with patch.object(collect.shutil, 'which', return_value=None):
            data = self.aggregate('codex')
        self.assertEqual(data['totals']['prompts'], 1)
        self.assertEqual(data['totals']['replies'], 1)
        self.assertEqual(data['totals']['subagents'], 1)
        self.assertEqual(data['totals']['mcp_calls'], 1)
        self.assertEqual(data['totals']['files_modified'], 1)
        self.assertEqual((data['totals']['lines_added'], data['totals']['lines_removed']), (2, 1))
        self.assertEqual((data['totals']['compactions'], data['totals']['interruptions']), (1, 1))
        self.assertEqual(data['tokens']['total'], 24)
        self.assertEqual(data['models'], [{'name': 'demo-codex', 'count': 1, 'share': 1.0}])
        self.assertEqual(data['coverage']['files_total'], 2)
        self.assertEqual(data['coverage']['files_read'], 1)
        self.assertEqual(data['coverage']['missing']['zstd_missing_files'], 1)
        self.assertEqual(data['heatmap'][3][9], 1)
        self.assertEqual(data['peak_hour'], 9)
        self.assertNotIn('Private result', json.dumps(data))

    def test_codex_legacy_patch_tokens_and_date_filter(self):
        previous = '2026-03-04T20:00:00'
        now = '2026-03-05T09:00:00'
        baseline = {'input_tokens': 45, 'output_tokens': 5}
        current = {'input_tokens': 50, 'output_tokens': 11}
        save_rows(self.home / '.codex/archived_sessions/legacy.jsonl', [
            codex('session_meta', previous, id='legacy', cwd='/synthetic/stage'),
            event('user_message', previous, message='Outside requested date'),
            event('token_count', previous, info={'total_token_usage': baseline}),
            event('user_message', now, message='Update sketch'),
            codex('response_item', now, type='custom_tool_call', name='apply_patch', call_id='a',
                  input='*** Begin Patch\n*** Add File: sketch.css\n+body {}\n*** End Patch'),
            codex('response_item', now, type='custom_tool_call_output', call_id='a', output='Success.'),
            codex('response_item', now, type='custom_tool_call', name='apply_patch', call_id='b',
                  input='*** Begin Patch\n*** Add File: fail.css\n+body {}\n*** End Patch'),
            codex('response_item', now, type='custom_tool_call_output', call_id='b', output='Failure.'),
            event('token_count', now, info={'total_token_usage': current}),
            event('token_count', now, info={'total_token_usage': current}),
        ])
        data = self.aggregate('codex', since=date(2026, 3, 5), until=date(2026, 3, 5))
        self.assertEqual(data['totals']['prompts'], 1)
        self.assertEqual(data['totals']['files_created'], 1)
        self.assertEqual(data['totals']['lines_added'], 1)
        self.assertEqual(data['tokens']['total'], 11)
        self.assertEqual(data['coverage']['first_day'], '2026-03-05')

    def test_names_phrases_and_quarters(self):
        save_rows(self.home / 'claude/projects/p/one.jsonl', [
            claude('user', '2026-01-03T10:00:00', message={'content': 'Собери мои заметки'}, uuid='a'),
            claude('user', '2026-01-04T10:00:00', message={'content': 'Собери мои заметки'}, uuid='b'),
            claude('user', '2026-10-04T10:00:00', message={'content': 'Собери мои заметки'}, uuid='c'),
            claude('user', '2026-10-05T10:00:00', message={'content': 'пароль badsecret'}, uuid='d'),
            claude('user', '2026-10-06T10:00:00', message={'content': 'пароль badsecret'}, uuid='e'),
        ])
        args = argparse.Namespace(source='claude-code', name='Demo', since=date(2026, 1, 1),
                                  until=date(2026, 12, 31), names=True, phrases=True)
        data = collect.aggregate(args)
        self.assertEqual(data['projects'][0]['name'], 'film-archive')
        self.assertTrue(data['projects'][0]['private'])
        self.assertTrue(data['names'])
        self.assertEqual(data['phrases'], [{'name': 'собери мои заметки', 'count': 3}])
        self.assertEqual(data['quarters']['first']['prompts'], 2)
        self.assertEqual(data['quarters']['last']['prompts'], 3)
        self.assertNotIn('badsecret', json.dumps(data))
        for value in ('Пушкинская улица', 'почта user@example.test', 'секрет из заметки', 'текст /work/private'):
            self.assertEqual(collect.extract_phrases(value), set())

    def test_projects_with_the_same_basename_are_distinct(self):
        for index, cwd in enumerate(('/synthetic/a/studio', '/synthetic/b/studio', '/synthetic/a/studio')):
            row = claude('user', f'2026-03-05T1{index}:00:00', message={'content': 'sample prompt'})
            row.update(cwd=cwd, sessionId=str(index))
            save_rows(self.home / f'claude/projects/p/{index}.jsonl', [row])
        data = self.aggregate('claude-code')
        self.assertEqual([row['count'] for row in data['projects']], [2, 1])
        self.assertEqual(data['project_returns'], 1)
        self.assertNotIn('studio', json.dumps(data))

    def test_dry_run_does_not_write(self):
        output = self.home / 'out' / 'wrapped.json'
        with patch('sys.stdout', new=io.StringIO()) as stdout:
            collect.main(['--source', 'codex', '--dry-run', '-o', str(output)])
        self.assertFalse(output.exists())
        self.assertIn('codex: 0/0 files', stdout.getvalue())
        self.assertIn('Requested period:', stdout.getvalue())

    def test_git_is_local_and_counts_months(self):
        repo = self.home / 'synthetic-repo'
        repo.mkdir()
        def git(*args, env=None):
            subprocess.run(['git', '-C', str(repo), *args], check=True, capture_output=True, env=env)
        git('init')
        git('config', 'user.name', 'Synthetic')
        git('config', 'user.email', 'synthetic@example.test')
        (repo / 'dummy.txt').write_text('test')
        git('add', 'dummy.txt')
        import os
        env = os.environ | {'GIT_AUTHOR_DATE': '2026-03-05T10:00:00+00:00',
                            'GIT_COMMITTER_DATE': '2026-03-05T10:00:00+00:00'}
        git('commit', '-m', 'test', env=env)
        data = collect.git_counts([repo, repo], date(2026, 1, 1), date(2026, 12, 31))
        self.assertEqual(data['commits'], 1)
        self.assertEqual(data['months'], {'2026-03': 1})
        self.assertNotIn(str(repo), json.dumps(data))

    def test_no_logs_writes_a_valid_empty_report(self):
        output = self.home / 'output/wrapped.json'
        with patch('sys.stdout', new=io.StringIO()) as stdout:
            self.assertEqual(collect.main(['--source', 'codex', '-o', str(output)]), 0)
        data = json.loads(output.read_text())
        self.assertEqual(data['totals']['days'], 0)
        self.assertEqual(data['coverage']['missing']['missing_codex_logs'], 1)
        self.assertIn('0/0 files', stdout.getvalue())


if __name__ == '__main__':
    unittest.main()
