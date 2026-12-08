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
            ('mira', 'dev', 'terminal', 'коммиты', 'сборщик систем'),
            ('lev', 'marketing', 'native', 'тексты', 'редактор смыслов'),
            ('taya', 'founder', 'classic', 'решения', 'связующий'),
        ]
        for person, profile, style, first_metric, archetype in cases:
            with self.subTest(profile=profile):
                example = ROOT / 'examples' / person / 'wrapped.json'
                data = self.read_deck(self.build(example, '--profile', profile))
                self.assertEqual((data['profile'], data['style']), (profile, style))
                self.assertEqual(len(data['slides']), 14)
                self.assertEqual(data['slides'][0]['number_label'], first_metric)
                self.assertEqual(data['slides'][3]['id'], 'profile')
                self.assertEqual(data['slides'][3]['entries'][0]['title'], first_metric)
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

        self.read_deck(self.build('--demo', '--profile', 'dev'))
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
            ('1440,900', '?view=board', 'true|14|true|04/14|#s=4'),
            ('1440,900', '', 'true|14|true|04/14|#s=4'),
            ('1440,900', '?s=8', 'false|0|true|08/14|'),
            ('390,844', '?view=board', 'false|0|true|01/14|'),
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
