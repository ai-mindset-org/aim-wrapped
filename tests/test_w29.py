import json
import argparse
from datetime import date
import shutil
import subprocess
import unittest

from tests import test_build
from tests import test_collect


class DeckContract(test_build.BuildFixture, unittest.TestCase):
    def test_examples_are_distinct_and_have_branches(self):
        for person, profile in [('mira', 'dev'), ('lev', 'marketing'), ('taya', 'founder')]:
            source = test_build.ROOT / 'examples' / person / 'wrapped.json'
            deck = self.profile_deck(source, profile, source.with_name('story.json'))
            cards = deck['slides']
            self.assertTrue(10 <= len(cards) <= 15)
            self.assertEqual(cards[-1]['type'], 'share')
            for left, right in zip(cards, cards[1:]):
                self.assertNotEqual(left['type'], right['type'])
            for card in cards:
                self.assertTrue(card.get('tree', {}).get('nodes'), card['id'])
                self.assertLessEqual(len(card.get('stickers', [])), 2)

    def test_unapproved_first_prompt_and_hook_do_not_enter_payload(self):
        fields = dict(first_prompt={'text': 'synthetic-first-prompt', 'date': '2026-02-02'},
                      profile_details={'marketing': {'hook': {'text': 'synthetic-hook'}}})
        data = self.profile_deck(self.report('lev', **fields), 'marketing')
        self.assertNotIn('synthetic-first-prompt', json.dumps(data))
        self.assertNotIn('synthetic-hook', json.dumps(data))
        fields['first_prompt']['consent'] = True
        fields['profile_details']['marketing']['hook']['consent'] = True
        cards = {card['id']: card for card in self.profile_deck(self.report('lev', **fields), 'marketing')['slides']}
        self.assertEqual(cards['first-prompt']['quote'], 'synthetic-first-prompt')
        self.assertEqual(cards['hook']['quote'], 'synthetic-hook')
        self.assertTrue(cards['first-prompt']['localOnly'])
        self.assertTrue(cards['hook']['localOnly'])

    @unittest.skipUnless(shutil.which('node'), 'Node is required for the JavaScript runtime check')
    def test_runtime_opens_in_order_and_redacts_png_preview(self):
        for person, profile, style in [('mira', 'dev', 'terminal'), ('lev', 'marketing', 'native'), ('taya', 'founder', 'classic')]:
            with self.subTest(profile=profile):
                source = test_build.ROOT / 'examples' / person / 'wrapped.json'
                self.read_deck(self.build(source, source.with_name('story.json'), '--profile', profile,
                                          '--style', style, '--names'))
                result = subprocess.run(['node', str(test_build.ROOT / 'tests/check_runtime.js'), str(self.output)],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_marketing_metrics_preserve_exact_counts_from_input(self):
        data = self.profile_deck(self.report('lev', profile_counts={'marketing': {
            'thoughts': 17, 'texts': 419, 'campaigns': 11, 'channels': 3,
        }}), 'marketing', '--lang', 'en')
        slides = {s['id']: s for s in data['slides']}
        self.assertEqual(slides['surprise']['num'], 419)
        self.assertEqual(slides['profile']['ratio']['value'], '38.09')
        path = slides['profile']['tree']['nodes'][0]
        self.assertEqual((path['t'], path['v']), ('ideas', '17'))
        path = path['nodes'][0]
        self.assertEqual((path['t'], path['v']), ('texts', '419'))
        path = path['nodes'][0]
        self.assertEqual((path['t'], path['v']), ('campaigns', '11'))
        self.assertEqual(path['nodes'][0], {'t': 'channels', 'v': '3'})


class MarketingCollection(test_collect.CollectFixture, unittest.TestCase):
    def test_collector_includes_first_observed_prompt_only_when_requested(self):
        logfile = self.home / 'claude/projects/example/demo.jsonl'
        test_collect.save_rows(logfile, [
            test_collect.claude('user', '2026-04-04T10:00:00', message={'content': 'FIRST synthetic prompt'}),
            test_collect.claude('user', '2026-04-04T11:00:00', message={'content': 'SECOND synthetic prompt'}),
        ])
        self.assertNotIn('FIRST synthetic', json.dumps(self.aggregate()))
        data = test_collect.collect.aggregate(argparse.Namespace(source='claude-code', name='Demo',
            since=date(2026, 1, 1), until=date(2026, 12, 31), first_prompt=True))
        self.assertEqual(data['first_prompt'], {'text': 'FIRST synthetic prompt', 'date': '2026-04-04', 'consent': True})
        self.assertNotIn('SECOND synthetic', json.dumps(data))

    def test_marketing_metrics_are_deduplicated_and_private(self):
        logfile = self.home / 'claude/projects/example/demo.jsonl'
        def tool(i, name, path):
            return test_collect.claude('assistant', f'2026-04-04T10:0{i}:00Z', cwd='/project',
                          message={'content': [{'type': 'tool_use', 'id': str(i), 'name': name,
                                                'input': {'file_path': path}}]})
        def done(i, error=False):
            return test_collect.claude('user', f'2026-04-04T10:0{i}:01Z',
                          message={'content': [{'type': 'tool_result', 'tool_use_id': str(i), 'is_error': error}]})
        post = 'campaigns/synthetic-campaign/channels/synthetic-channel/published/{post} entry.md'
        test_collect.save_rows(logfile, [
            tool(1, 'Write', '{context} brief.md'), done(1),
            tool(2, 'Write', post), done(2),
            tool(3, 'Edit', post), done(3),
            tool(4, 'Write', 'channels/failed/{post} spam.md'), done(4, True),
            tool(5, 'Read', 'editorial/voice.md'), done(5),
        ])
        result = self.aggregate()
        self.assertEqual(result['profile_counts']['marketing'],
                         {'thoughts': 1, 'texts': 1, 'campaigns': 1, 'channels': 1})
        marketing = result['profile_details']['marketing']
        self.assertEqual(marketing['voice'][0]['reads'], 1)
        self.assertEqual(marketing['content_days'], {'2026-04-04': 1})
        self.assertEqual(marketing['channels'][0]['publications'], 1)
        self.assertNotIn('synthetic-campaign', json.dumps(result))
        self.assertNotIn('synthetic-channel', json.dumps(result))
