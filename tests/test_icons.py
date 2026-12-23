"""The icons this app ships itself must exist and be loadable.

The GIT/distro switch used the theme icons package-remove and
package-reinstall. Only some themes (Mint-X, Papirus) have them - Adwaita,
elementary and HighContrast do not, and GTK then draws its "missing image"
placeholder. The switch now uses PNGs from src/icons, like the playlist button.

Two things are nailed down here:

1. every PNG named in YtGui.py is really in src/icons and can be decoded -
   a missing file would raise while the window is being built
2. the theme icons that caused the placeholder do not come back

YtGui.py is read as text, so no display is needed:

    cd /home/matze/git/YoutubeDownloader && python3 -m unittest discover -s tests
"""
import os
import re
import unittest

import support

try:
    import gi
    gi.require_version('GdkPixbuf', '2.0')
    from gi.repository import GdkPixbuf
except (ImportError, ValueError):
    GdkPixbuf = None

ICONS = os.path.join(support.SRC, 'icons')


def guiSource():
    with open(os.path.join(support.SRC, 'YtGui.py'), encoding='utf-8') as f:
        return f.read()


class BundledIconTest(unittest.TestCase):

    def setUp(self):
        self.source = guiSource()
        self.names = set(re.findall(r'"([^"/]+\.png)"', self.source))

    def test_switchIconsAreBundled(self):
        self.assertIn("BackendDistro.png", self.names)
        self.assertIn("BackendGit.png", self.names)

    def test_everyIconExists(self):
        for name in sorted(self.names):
            with self.subTest(icon=name):
                self.assertTrue(os.path.isfile(os.path.join(ICONS, name)))

    @unittest.skipIf(GdkPixbuf is None, "GdkPixbuf not available")
    def test_everyIconLoads(self):
        for name in sorted(self.names):
            with self.subTest(icon=name):
                pixbuf = GdkPixbuf.Pixbuf.new_from_file(os.path.join(ICONS, name))
                self.assertGreater(pixbuf.get_width(), 0)

    def test_noThemeDependentPackageIcons(self):
        self.assertNotIn("package-remove", self.source)
        self.assertNotIn("package-reinstall", self.source)


if __name__ == '__main__':
    unittest.main()
