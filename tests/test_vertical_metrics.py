import io

from tests import AbstractTestCase


class VerticalMetricsTestCase(AbstractTestCase):
    """
    Test case for the font vertical-metrics.
    """

    def test_get_vertical_metrics(self):
        # font = self._get_font("/Roboto_Mono/static/RobotoMono-Regular.ttf")
        # font = self._get_font("/Noto_Sans_TC/NotoSansTC-Regular.otf")
        font = self._get_font("/Tourney/Tourney-VariableFont_wdth,wght.ttf")
        vertical_metrics = font.get_vertical_metrics()
        # print(vertical_metrics)
        expected_vertical_metrics = {
            "units_per_em": 2000,
            "y_max": 2102,
            "y_min": -533,
            "ascent": 1800,
            "descent": -400,
            "line_gap": 0,
            "typo_ascender": 1800,
            "typo_descender": -400,
            "typo_line_gap": 0,
            "cap_height": 1400,
            "x_height": 1080,
            "win_ascent": 2160,
            "win_descent": 540,
            "use_typo_metrics": True,
        }
        self.assertEqual(vertical_metrics, expected_vertical_metrics)

    def test_get_vertical_metrics_without_use_typo_metrics(self):
        font = self._get_font("/Roboto_Mono/RobotoMono-VariableFont_wght.ttf")
        vertical_metrics = font.get_vertical_metrics()
        self.assertFalse(vertical_metrics["use_typo_metrics"])

    def test_get_vertical_metrics_without_os2_table(self):
        font = self._get_font("/Tourney/Tourney-VariableFont_wdth,wght.ttf")
        del font.get_ttfont()["OS/2"]
        vertical_metrics = font.get_vertical_metrics()
        self.assertFalse(vertical_metrics["use_typo_metrics"])
        self.assertIsNone(vertical_metrics["typo_ascender"])

    def test_set_vertical_metrics_use_typo_metrics(self):
        font = self._get_font("/Tourney/Tourney-VariableFont_wdth,wght.ttf")
        fs_selection = font.get_ttfont()["OS/2"].fsSelection
        font.set_vertical_metrics(use_typo_metrics=False)
        self.assertFalse(font.get_vertical_metrics()["use_typo_metrics"])
        # only the bit of the flag changes
        self.assertEqual(
            font.get_ttfont()["OS/2"].fsSelection, fs_selection & ~(1 << 7)
        )
        font.set_vertical_metrics(use_typo_metrics=True)
        self.assertTrue(font.get_vertical_metrics()["use_typo_metrics"])
        self.assertEqual(font.get_ttfont()["OS/2"].fsSelection, fs_selection)

    def test_use_typo_metrics_on_os2_version_3(self):
        # the flag is defined from OS/2 version 4: read and written as it is,
        # fontTools warns when saving it set on an older table
        font = self._get_font("/Noto_Sans_TC/NotoSansTC-Regular.otf")
        ttfont = font.get_ttfont()
        self.assertEqual(ttfont["OS/2"].version, 3)
        self.assertFalse(font.get_vertical_metrics()["use_typo_metrics"])
        font.set_vertical_metrics(use_typo_metrics=True)
        self.assertTrue(font.get_vertical_metrics()["use_typo_metrics"])
        with self.assertLogs("fontTools.ttLib.tables.O_S_2f_2", "WARNING") as logs:
            ttfont.save(io.BytesIO())
        self.assertIn("fsSelection bits 7, 8 and 9", logs.output[0])

    def test_set_vertical_metrics(self):
        # font = self._get_font("/Roboto_Mono/static/RobotoMono-Regular.ttf")
        # font = self._get_font("/Noto_Sans_TC/NotoSansTC-Regular.otf")
        font = self._get_font("/Tourney/Tourney-VariableFont_wdth,wght.ttf")
        vertical_metrics = {
            "units_per_em": 2005,
            "y_max": 2105,
            "y_min": -535,
            "ascent": 1805,
            "descent": -405,
            "line_gap": 5,
            "typo_ascender": 1805,
            "typo_descender": -405,
            "typo_line_gap": 5,
            "cap_height": 1405,
            "x_height": 1085,
            "win_ascent": 2165,
            "win_descent": 545,
            "use_typo_metrics": False,
        }
        expected_vertical_metrics = vertical_metrics.copy()
        font.set_vertical_metrics(**vertical_metrics)
        vertical_metrics = font.get_vertical_metrics()
        # print(vertical_metrics)
        # print(expected_vertical_metrics)
        self.assertEqual(vertical_metrics, expected_vertical_metrics)
