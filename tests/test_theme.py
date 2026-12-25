import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET
import manage


class FakeSettings:
    def __init__(self):
        self.changes = {}
        self.restored = None

    def snapshot(self, plan):
        return {"org.onboard": {"theme": "'Classic'"}}

    def apply(self, plan):
        self.changes = plan

    def restore(self, saved):
        self.restored = saved


class SlateTouchTests(unittest.TestCase):
    def test_theme_and_geometry(self):
        root = manage.ROOT
        theme = ET.parse(root / manage.ASSETS[0]).getroot()
        palette = ET.parse(root / manage.ASSETS[1]).getroot()
        layout = ET.parse(root / manage.ASSETS[2]).getroot()
        svg = ET.parse(root / manage.ASSETS[3]).getroot()
        self.assertEqual(theme.attrib["format"], "1.3")
        self.assertEqual(theme.findtext("color_scheme"), "SlateTouch")
        self.assertEqual(palette.attrib["format"], "2.1")
        self.assertEqual(layout.attrib["format"], "3.2")
        ids = [item.attrib["id"] for item in layout.findall(".//key")]
        rects = list(svg)
        self.assertEqual(set(ids), {item.attrib["id"] for item in rects})
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(rects), len(ids))
        for item in rects:
            x, y, w, h = (float(item.attrib[i]) for i in ("x", "y", "width", "height"))
            self.assertTrue(x >= 0 and y >= 0 and w > 0 and h > 0)
            self.assertLessEqual(x + w, 1560.001)
            self.assertLessEqual(y + h, 400.001)
        self.assertTrue({"HANGUL", "SPCE", "RTRN", "BKSP", "hide"} <= set(ids))

    def test_display_scaling_and_safe_options(self):
        size = manage.monitor_size("HDMI-1 connected 1920x1080+0+0\neDP-1 connected primary 1600x900+1920+0")
        self.assertEqual(size, (1600, 900))
        self.assertEqual(manage.dock_heights(*size), (297, 528))
        self.assertEqual(manage.dock_heights(1920, 1080), (356, 634))
        self.assertEqual(manage.dock_heights(900, 1600), (297, 528))
        self.assertEqual(set(manage.settings_plan(theme_only=True)), {"org.onboard"})
        plan = manage.settings_plan(height=300)
        self.assertNotIn(manage.AUTO, plan)
        self.assertEqual(plan[manage.WINDOW + ".landscape"]["dock-height"], 300)

    def test_install_restore_and_protect_modified_assets(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            fake = FakeSettings()
            installer = manage.Installer(fake, root / "data", root / "state")
            plan = manage.settings_plan(height=300)
            installer.install(plan, False)
            self.assertEqual(fake.changes, plan)
            self.assertTrue(installer.manifest.exists())
            for rel in manage.ASSETS:
                self.assertTrue((installer.data / rel).is_file())
            with self.assertRaises(RuntimeError):
                installer.install(plan, False)
            custom = installer.data / manage.ASSETS[0]
            custom.write_text("local edit")
            installer.uninstall()
            self.assertEqual(fake.restored["org.onboard"]["theme"], "'Classic'")
            self.assertEqual(custom.read_text(), "local edit")
            self.assertFalse(installer.manifest.exists())
            self.assertFalse((installer.data / manage.ASSETS[1]).exists())
            with self.assertRaises(RuntimeError):
                installer.install(plan, False)


if __name__ == "__main__":
    unittest.main()
