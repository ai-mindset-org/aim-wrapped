"""v0.7.2: дека молчит под автотестом и звучит тише."""
import pathlib, re, unittest

SOUND = (pathlib.Path(__file__).resolve().parent.parent / 'assets' / 'sound.js').read_text(encoding='utf-8')


class QuietUnderAutomation(unittest.TestCase):
    def test_webdriver_zeroes_output(self):
        self.assertIn("typeof navigator !== 'undefined' && navigator.webdriver === true", SOUND)
        self.assertRegex(SOUND, r'master\.gain\.value = ROBOT \? 0 : 0\.\d+')
        self.assertIn('silentAudio.muted = ROBOT', SOUND)

    def test_master_is_softer(self):
        gain = float(re.search(r'ROBOT \? 0 : (0\.\d+)', SOUND).group(1))
        self.assertLess(gain, 0.9)


if __name__ == '__main__':
    unittest.main()
