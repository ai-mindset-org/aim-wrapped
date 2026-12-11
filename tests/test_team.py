"""v0.8.0: командный срез из личных файлов двух форматов."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import team  # noqa: E402

WALL = {'version': 1, 'tool': 'aim-wrapped', 'name': 'Миша', 'hours': {'you': 120},
        'talk': {'prompts': 900, 'agentWords': 1_200_000},
        'days': {'active': 40, 'longestStreak': 12, 'heat': {'2026-11-02': 30, '2026-11-03': 10}},
        'biggestDay': {'prompts': 77}, 'longestSession': {'minutes': 600},
        'clock': {'hours': [5] + [0] * 22 + [5]}, 'firstPrompt': {'text': 'секретный промпт'}}


class TeamCut(unittest.TestCase):
    def test_two_formats_merge(self):
        with tempfile.TemporaryDirectory() as tmp:
            wall = Path(tmp, 'misha.json')
            wall.write_text(json.dumps(WALL, ensure_ascii=False), encoding='utf-8')
            cut = team.merge([wall, ROOT / 'examples/mira/wrapped.json'], 'команда')
        self.assertEqual([p['name'] for p in cut['people']], ['Миша', 'Мира Вельт'])
        self.assertEqual(cut['people'][0]['marathon'], 10.0)
        self.assertEqual(cut['people'][0]['night'], 100.0)

    def test_only_numbers_leave_the_machine(self):
        with tempfile.TemporaryDirectory() as tmp:
            wall = Path(tmp, 'misha.json')
            wall.write_text(json.dumps(WALL, ensure_ascii=False), encoding='utf-8')
            cut = team.merge([wall])
        text = json.dumps(cut, ensure_ascii=False)
        self.assertNotIn('секретный', text)
        self.assertEqual(set(cut['people'][0]), {'name', 'hours', 'prompts', 'days', 'streak', 'bigday',
                                                  'marathon', 'words', 'night', 'months'})

    def test_slide_plurals_and_records(self):
        cut = team.merge([ROOT / 'examples/team/team.json'])
        s = team.slide(cut)
        self.assertEqual(s['type'], 'team')
        self.assertEqual(len(s['board']), len(cut['people']))
        self.assertTrue(s['label'].startswith(('час ', 'часа ', 'часов ')))
        self.assertLessEqual(len(s['records']), 3)
        self.assertEqual(len(s['values']), 12)

    def test_build_inserts_team_before_closing(self):
        import build
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp, 'deck.html')
            build.main([str(ROOT / 'examples/mira/wrapped.json'), str(ROOT / 'examples/mira/story.json'),
                        '--team', str(ROOT / 'examples/team/team.json'), '-o', str(out)])
            page = out.read_text(encoding='utf-8')
        self.assertIn('"type":"team"', page)
        self.assertLess(page.index('"id":"team"'), page.index('"id":"share"'))

    def test_plural(self):
        self.assertEqual([team.plural(n, 'час', 'часа', 'часов') for n in (1, 3, 5, 11, 21, 112)],
                         ['час', 'часа', 'часов', 'часов', 'час', 'часов'])


if __name__ == '__main__':
    unittest.main()
