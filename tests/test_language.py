"""Every system language must get a complete set of UI texts.

YtModel fills TEXT_MAP while it is imported, depending on the locale. It used
to test for "en" and "de" only, which failed in two ways:

1. any other language (fr_FR, or the plain C locale) left TEXT_MAP empty, so
   the window showed the internal keys - TITLE, BUTTON_OK, ...
2. a locale that is not set up makes locale.getlocale() return (None, None),
   and `"en" in None` crashed the app at startup

German systems get German, everyone else gets English.

runpy executes YtModel.py in a fresh namespace for every locale, so the module
the other tests have imported stays untouched:

    cd /home/matze/git/YoutubeDownloader && python3 -m unittest discover -s tests
"""
import os
import runpy
import unittest
from unittest import mock

import support

support.setupPath()

MODEL = os.path.join(support.SRC, 'YtModel.py')


def textsFor(language, encoding='UTF-8'):
    with mock.patch('locale.getlocale', return_value=(language, encoding)):
        return runpy.run_path(MODEL)['TEXT_MAP']


class LanguageTest(unittest.TestCase):
    ENGLISH = "Remove"
    GERMAN_LOCALES = ("de_DE", "de_AT", "de_CH")
    #en_DE is an english desktop with german formats
    ENGLISH_LOCALES = ("en_US", "en_GB", "en_DE")
    OTHER_LOCALES = ("fr_FR", "es_ES", "sv_SE", "C")

    def test_germanGetsGerman(self):
        english = textsFor("en_US")
        for name in self.GERMAN_LOCALES:
            with self.subTest(locale=name):
                self.assertNotEqual(textsFor(name)["LABEL_DROP_AREA"], english["LABEL_DROP_AREA"])

    def test_englishGetsEnglish(self):
        for name in self.ENGLISH_LOCALES:
            with self.subTest(locale=name):
                self.assertEqual(textsFor(name)["MENU_DEL"], self.ENGLISH)

    def test_otherLanguagesFallBackToEnglish(self):
        for name in self.OTHER_LOCALES:
            with self.subTest(locale=name):
                self.assertEqual(textsFor(name)["MENU_DEL"], self.ENGLISH)

    def test_noLanguageSetFallsBackToEnglish(self):
        self.assertEqual(textsFor(None, None)["MENU_DEL"], self.ENGLISH)

    def test_bothLanguagesHaveTheSameKeys(self):
        self.assertEqual(set(textsFor("en_US")), set(textsFor("de_DE")))


if __name__ == '__main__':
    unittest.main()
