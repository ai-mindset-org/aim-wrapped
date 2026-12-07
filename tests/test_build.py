import json
from pathlib import Path
import re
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


if __name__ == '__main__':
    unittest.main()
