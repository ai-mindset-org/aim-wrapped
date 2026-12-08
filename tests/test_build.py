import base64
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
MIRA = ROOT / 'examples/mira'


class BuilderTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.directory = Path(folder.name)
        self.output = self.directory / 'wrapped.html'

    def build(self, *args):
        return subprocess.run(
            [sys.executable, str(ROOT / 'scripts/build.py'), *map(str, args), '-o', str(self.output)],
            capture_output=True, text=True,
        )

    def read_deck(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        page = self.output.read_text(encoding='utf-8')
        return json.loads(re.search(r'window\.__WRAPPED__=(\{[^\n]+\});</script>', page)[1])

    def report(self, person='mira', **fields):
        source = self.directory / 'input.json'
        original = ROOT / 'examples' / person / 'wrapped.json'
        data = json.loads(original.read_text(encoding='utf-8'))
        source.write_text(json.dumps(data | fields), encoding='utf-8')
        return source

    def profile_deck(self, source, profile, *flags):
        return self.read_deck(self.build(source, '--profile', profile, *flags))

    def test_dev_dna_uses_all_tool_calls_as_denominator(self):
        source = self.report(tools=[{'name': 'Edit', 'count': 8}, {'name': 'Read', 'count': 2}])
        slides = {s['id']: s for s in self.profile_deck(source, 'dev')['slides']}
        self.assertIn('tools', slides)
        dna = slides['tools']
        self.assertEqual(dna['type'], 'dna')
        self.assertEqual([row['value'] for row in dna['entries']], ['2,4%', '0,6%', '96,9%'])
        self.assertEqual([row['count'] for row in dna['entries']], [8, 2, 317])
        self.assertEqual(slides['heat']['hours'][10], sum(row[10] for row in slides['heat']['heat']))

    def test_dev_file_ranking_redacts_relative_paths_in_default_exports(self):
        source = self.report(file_activity=[
            {'project': 0, 'count': 9, 'path': 'src/synthetic-private.ts'},
            {'project': None, 'count': 2, 'path': 'other.txt'},
        ])
        private = self.profile_deck(source, 'dev')
        self.assertNotIn('synthetic-private', json.dumps(private))
        redacted = next(s for s in private['slides'] if s['id'] == 'file-paths')
        self.assertEqual([row['value'] for row in redacted['entries']], ['9', '2'])
        self.assertIn('проект A', redacted['entries'][0]['title'])
        named = self.profile_deck(source, 'dev', '--names')
        files = next(s for s in named['slides'] if s['id'] == 'file-paths')
        self.assertEqual(files['entries'][0]['title'], 'src/synthetic-private.ts')
        self.assertEqual(files['share']['entries'], redacted['entries'])

    def test_marketing_funnel_ratio_and_months_use_observed_counts(self):
        source = self.report('lev', months={'2026-02': {'prompts': 21}, '2026-11': {'prompts': 0}})
        cards = {s['id']: s for s in self.profile_deck(source, 'marketing')['slides']}
        self.assertEqual(cards['profile']['type'], 'funnel')
        self.assertEqual([row['value'] for row in cards['profile']['entries']], ['64', '12', '5'])
        self.assertEqual(cards['profile']['ratio']['value'], '5,33')
        self.assertEqual(cards['months']['type'], 'month-map')
        self.assertEqual(cards['months']['values'], [None, 21] + [None] * 8 + [0, None])
        partial = self.report('lev', months={}, profile_counts={'marketing': {'texts': 4, 'campaigns': 0}})
        cards = {s['id']: s for s in self.profile_deck(partial, 'marketing')['slides']}
        self.assertEqual([row['value'] for row in cards['profile']['entries']], ['4', '0'])
        self.assertIsNone(cards['profile']['ratio'])
        self.assertNotIn('months', cards)

    def test_founder_register_needs_a_label_for_decision_of_year(self):
        source = self.report('taya', profile_details={})
        cards = {s['id']: s for s in self.profile_deck(source, 'founder')['slides']}
        self.assertEqual(cards['profile']['type'], 'register')
        self.assertEqual(cards['profile']['ratio']['value'], '0,5')
        self.assertNotIn('decision', cards)
        source = self.report('taya', profile_details={'founder': {'decision_log': [
            {'date': '2026-03-05', 'label': 'сначала проверять <спрос>'},
            {'date': '2026-05-07', 'label': 'собрать совет'},
            {'date': '2026-05-10', 'label': '  '},
            {'date': '2025-03-05', 'label': 'за пределами года'},
        ]}})
        cards = {s['id']: s for s in self.profile_deck(source, 'founder')['slides']}
        self.assertEqual(cards['decision']['label'], 'сначала проверять <спрос>')
        self.assertEqual(len(cards['profile']['decisions']), 2)
        self.assertFalse(cards['profile']['share']['decisions'])
        self.assertNotIn('<спрос>', json.dumps(cards['decision']['share']))

    def test_empty_report_skips_unavailable_screens(self):
        empty = self.directory / 'empty.json'
        result = subprocess.run(
            [sys.executable, str(ROOT / 'scripts/collect.py'), '--source', 'codex', '-o', str(empty)],
            capture_output=True, text=True, env={'HOME': str(self.directory), 'PATH': '/usr/bin:/bin'},
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        for profile in ('dev', 'marketing', 'founder'):
            with self.subTest(profile=profile):
                cards = self.profile_deck(empty, profile)['slides']
                self.assertEqual([s['id'] for s in cards], ['cover', 'share', 'next'])
                self.assertIsNone(cards[0]['number'])
                self.assertEqual(cards[0]['stickers'], [])
                self.assertEqual(cards[1]['stats'], [])

    def test_roast_changes_captions_only(self):
        labels = {'title', 'note', 'text', 'caption'}
        for person, profile in [('mira', 'dev'), ('lev', 'marketing'), ('taya', 'founder')]:
            with self.subTest(profile=profile):
                source = ROOT / 'examples' / person / 'wrapped.json'
                default = self.profile_deck(source, profile)
                self.assertEqual(default, self.profile_deck(source, profile, '--tone', 'warm'))
                roast = self.profile_deck(source, profile, '--tone', 'roast')
                warm_cards = default['slides']
                self.assertEqual([s['id'] for s in warm_cards], [s['id'] for s in roast['slides']])
                for warm, sharp in zip(warm_cards, roast['slides']):
                    self.assertEqual({k: v for k, v in warm.items() if k not in labels},
                                     {k: v for k, v in sharp.items() if k not in labels})
                warm_profile = next(s for s in warm_cards if s['id'] == 'profile')
                roast_profile = next(s for s in roast['slides'] if s['id'] == 'profile')
                self.assertNotEqual(warm_profile['note'], roast_profile['note'])

    def test_archetype_follows_profile_counts_and_night_hours(self):
        heat = [[0] * 24 for _ in range(7)]
        heat[0][23] = 780
        data = self.profile_deck(self.report(heatmap=heat), 'dev')
        self.assertEqual(next(s['head'] for s in data['slides'] if s['id'] == 'persona'), 'ночной разработчик')
        for profile, person, metrics, expected in [
            ('marketing', 'lev', {'texts': 6, 'campaigns': 4, 'channels': 4}, 'рассыльщик'),
            ('founder', 'taya', {'decisions': 9, 'meetings': 3}, 'фиксатор решений'),
        ]:
            with self.subTest(profile=profile):
                source = self.report(person, profile_counts={profile: metrics})
                a = self.profile_deck(source, profile)
                self.assertEqual(a, self.profile_deck(source, profile))
                self.assertEqual(next(s['head'] for s in a['slides'] if s['id'] == 'persona'), expected)

    def test_demo_uses_personal_art_and_keeps_last_link_without_brand(self):
        data = self.read_deck(self.build('--demo', '--no-brand'))
        self.assertFalse(data['credit'])
        self.assertEqual(len(data['slides']), 14)
        slides = {slide['id']: slide for slide in data['slides']}
        self.assertIsNotNone(slides['cover']['example'])
        self.assertEqual(len(slides['persona']['entries']), 3)
        self.assertEqual(len(slides['share']['stats']), 2)
        self.assertNotIn('cards', slides['share'])
        self.assertEqual(slides['next']['items'][-1]['url'], 'https://t.me/ai_mind_set')
        changed = self.read_deck(self.build(ROOT / 'examples/lev/wrapped.json', '--theme', 'paper'))
        self.assertNotEqual(data['slides'][0]['art'], changed['slides'][0]['art'])
        self.assertNotEqual(data['accent'], changed['accent'])

    def test_old_report_hides_names_in_html_by_default(self):
        source = self.directory / 'input.json'
        old = json.loads((MIRA / 'wrapped.json').read_text(encoding='utf-8'))
        old.pop('names')
        old['projects'][0]['name'] = 'synthetic-private-project'
        old['files'] = [{'name': 'synthetic-file.example', 'count': 1}]
        source.write_text(json.dumps(old), encoding='utf-8')
        data = self.read_deck(self.build(source, '--lang', 'en'))
        self.assertNotIn('synthetic-private-project', json.dumps(data))
        self.assertNotIn('synthetic-file.example', json.dumps(data))
        data = self.read_deck(self.build(source, '--names'))
        slides = {slide['id']: slide for slide in data['slides']}
        self.assertIn('synthetic-private-project', json.dumps(slides['projects']['entries']))
        self.assertNotIn('synthetic-private-project', json.dumps(slides['projects']['share']))
        self.assertNotIn('synthetic-file.example', json.dumps(slides['files']['share']))

    def test_cards_writes_caption_and_configured_address(self):
        folder = self.directory / 'cards'
        data = self.read_deck_from_cards(folder)
        caption = (folder / 'share.txt').read_text(encoding='utf-8')
        self.assertIn(data['caption'], caption)
        self.assertIn('https://t.me/example/42', caption)
        self.assertNotIn('synthetic-private-project', caption)
        self.assertFalse(list(folder.glob('*.png')))

    def read_deck_from_cards(self, folder):
        result = self.build('--demo', '--cards', folder, '--share-url', 'https://t.me/example/42')
        self.assertEqual(result.returncode, 0, result.stderr)
        page = (folder / self.output.name).read_text(encoding='utf-8')
        return json.loads(re.search(r'window\.__WRAPPED__=(\{[^\n]+\});</script>', page)[1])

    def test_quote_requires_explicit_consent(self):
        story = self.directory / 'story.json'
        example = json.loads((MIRA / 'story.json').read_text(encoding='utf-8'))
        example['cards'][-1].pop('consent')
        story.write_text(json.dumps(example), encoding='utf-8')
        result = self.build(MIRA / 'wrapped.json', story)
        self.assertEqual(result.returncode, 2)
        self.assertIn('requires consent', result.stderr)
        self.assertFalse(self.output.exists())

    def test_styles_accents_and_legacy_theme_aliases(self):
        cases = [('aim', None), ('terminal', '#7CFFB2'), ('blue', '#9fdcff'), ('paper', None),
                 ('native', '#78cff0'), ('classic', '#D92027')]
        for style, fixed_accent in cases:
            with self.subTest(style=style):
                data = self.read_deck(self.build('--demo', '--style', style))
                self.assertEqual(data['style'], style)
                if fixed_accent:
                    self.assertEqual(data['accent'], fixed_accent)
        for theme, style in [('dark', 'aim'), ('paper', 'paper')]:
            with self.subTest(theme=theme):
                self.assertEqual(self.read_deck(self.build('--demo', '--theme', theme)),
                                 self.read_deck(self.build('--demo', '--style', style)))
        for style in ('blue', 'native', 'classic'):
            with self.subTest(override=style):
                data = self.read_deck(self.build('--demo', '--profile', 'dev', '--theme', 'paper',
                                                 '--style', style, '--accent', '#123ABC', '--tone', 'dry'))
                self.assertEqual((data['style'], data['accent']), (style, '#123ABC'))
                self.assertIn('за выбранный период', data['slides'][1]['text'])

    def test_profiles_choose_style_priority_and_archetype(self):
        cases = [
            ('mira', 'dev', 'terminal', 'коммиты', 'рефакторщик'),
            ('lev', 'marketing', 'native', 'тексты', 'тихий редактор'),
            ('taya', 'founder', 'classic', 'решения', 'собиратель встреч'),
        ]
        for person, profile, style, first_metric, archetype in cases:
            with self.subTest(profile=profile):
                example = ROOT / 'examples' / person / 'wrapped.json'
                data = self.read_deck(self.build(example, '--profile', profile))
                self.assertEqual((data['profile'], data['style']), (profile, style))
                self.assertEqual(data['slides'][0]['number_label'], first_metric)
                profile_index = 2 if profile == 'marketing' else 3
                self.assertEqual(data['slides'][profile_index]['id'], 'profile')
                self.assertEqual(data['slides'][profile_index]['entries'][0]['title'], first_metric)
                self.assertEqual(next(card['head'] for card in data['slides'] if card['id'] == 'persona'), archetype)
        legacy = self.read_deck(self.build(MIRA / 'wrapped.json', '--profile', 'founder', '--theme', 'paper'))
        self.assertEqual(legacy['style'], 'paper')
        self.assertNotIn('profile', [card['id'] for card in legacy['slides']])

    def test_new_styles_embed_their_own_offline_fonts(self):
        fonts = ROOT / 'assets/fonts'
        cases = [('native', 'manrope-', 'Manrope'), ('classic', 'golos-ui', "'Golos UI'")]
        for style, prefix, family in cases:
            with self.subTest(style=style):
                self.read_deck(self.build('--demo', '--style', style))
                html = self.output.read_text(encoding='utf-8')
                css = re.search(r'<style>(.*?)</style>', html, re.S)[1]
                urls = [next(filter(None, match)) for match in
                        re.findall(r'''url\((?:"([^"]*)"|'([^']*)'|([^'"\)]+))\)''', css)]
                self.assertTrue(all(url.startswith('data:') for url in urls))
                embedded = {base64.b64decode(url.split(',', 1)[1])
                            for url in urls if url.startswith('data:font/woff2;base64,')}
                expected = {font.read_bytes() for font in fonts.glob(f'{prefix}*.woff2')}
                self.assertTrue(expected)
                self.assertTrue(expected.issubset(embedded))
                other_prefix = 'golos-' if style == 'native' else 'manrope-'
                self.assertTrue(embedded.isdisjoint(font.read_bytes()
                                                    for font in fonts.glob(f'{other_prefix}*.woff2')))
                self.assertIn(f'font-family: {family};', css)
                self.assertIn(f'.th-{style}', css)

    def test_board_query_and_example_defaults_in_browser(self):
        chrome = next((p for name in ('chromium', 'chromium-browser', 'google-chrome')
                       if (p := shutil.which(name))), None)
        if chrome is None and sys.platform == 'darwin':
            app = Path('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
            chrome = str(app) if app.is_file() else None
        if chrome is None:
            self.skipTest('Chromium is required for the browser test')

        data = self.read_deck(self.build('--demo', '--profile', 'dev'))
        count = len(data['slides'])
        html = self.output.read_text(encoding='utf-8')
        probe = """<script>
        const probe = setInterval(() => {
          if (!window.wrappedReady) return;
          clearInterval(probe);
          const board = document.querySelector('#board');
          const wasBoard = !board.hidden;
          const tiles = board.querySelectorAll('button[data-i]');
          if (wasBoard) tiles[3].click();
          const state = [wasBoard, tiles.length, board.hidden,
            document.querySelector('#position').textContent,
            location.hash].join('|');
          document.documentElement.dataset.boardTest = state;
        }, 20);
        </script>"""
        self.output.write_text(html.replace('</body>', probe + '</body>'), encoding='utf-8')
        cases = [
            ('1440,900', '?view=board', f'true|{count}|true|04/{count}|#s=4'),
            ('1440,900', '', f'true|{count}|true|04/{count}|#s=4'),
            ('1440,900', '?s=8', f'false|0|true|08/{count}|'),
            ('390,844', '?view=board', f'false|0|true|01/{count}|'),
        ]
        for size, query, expected in cases:
            with self.subTest(size=size, query=query):
                url = self.output.as_uri() + (query + '&' if query else '?') + 'sound=0&still=1'
                args = [chrome, '--headless', '--mute-audio', '--disable-background-networking',
                        '--no-first-run', '--dump-dom', '--virtual-time-budget=2000',
                        f'--user-data-dir={self.directory / "browser"}', f'--window-size={size}']
                if sys.platform.startswith('linux') and self.directory.stat().st_uid == 0:
                    args.append('--no-sandbox')
                result = subprocess.run([*args, url], capture_output=True, text=True, timeout=30)
                self.assertEqual(result.returncode, 0, result.stderr)
                state = re.search(r'data-board-test="([^"]+)"', result.stdout)
                self.assertIsNotNone(state, 'the generated deck did not report its browser state')
                self.assertEqual(state.group(1), expected)


if __name__ == '__main__':
    unittest.main()
