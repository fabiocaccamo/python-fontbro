from unittest import mock

from fontbro import Font, vendor
from tests import AbstractTestCase

FONT_PATH = "/Roboto_Mono/static/RobotoMono-Regular.ttf"

# fake registered vendors, so the tests don't depend on the registry data
# that is updated monthly (see VendorsDataTestCase for the real data)
FAKE_VENDORS = (
    {"id": "!666", "name": "Exclamation Vendor", "url": ""},
    {"id": "AB", "name": "AB Vendor", "url": ""},
    {"id": "ADBE", "name": "ADBE Vendor", "url": "https://adbe.test/"},
    {"id": "BIRD", "name": "BIRD Vendor", "url": "https://bird.test/"},
    {"id": "GOOG", "name": "GOOG Vendor", "url": "https://goog.test/"},
    {"id": "HL", "name": "HL Vendor", "url": "https://hl.test/"},
    {"id": "MACR", "name": "MACR Vendor", "url": "https://macr.test/"},
    {"id": "Meit", "name": "Meit Vendor", "url": ""},
    {"id": "PYRS", "name": "PYRS Vendor", "url": "https://pyrs.test/"},
)

EMPTY_VENDOR = {
    "id": "",
    "id_is_software_default": False,
    "name": "",
    "url": "",
    "registered": False,
}


class VendorTestCase(AbstractTestCase):
    """
    Test case for the methods related to the font vendor.
    """

    def setUp(self):
        super().setUp()
        fake_vendors_by_id = {
            fake_vendor["id"].lower(): fake_vendor for fake_vendor in FAKE_VENDORS
        }
        vendors_patcher = mock.patch.dict(
            vendor._VENDORS_BY_ID, fake_vendors_by_id, clear=True
        )
        vendors_patcher.start()
        self.addCleanup(vendors_patcher.stop)

    def _get_font_with_vendor_id(self, vendor_id):
        font = self._get_font(FONT_PATH)
        font.get_ttfont()["OS/2"].achVendID = vendor_id
        return font

    def _assert_vendor(self, vendor_id, expected_vendor):
        with self._get_font_with_vendor_id(vendor_id) as font:
            self.assertEqual(font.get_vendor(), expected_vendor)

    def test_get_vendor(self):
        with self._get_font(FONT_PATH) as font:
            self.assertEqual(font.get_ttfont()["OS/2"].achVendID, "GOOG")
            self.assertEqual(
                font.get_vendor(),
                {
                    "id": "GOOG",
                    "id_is_software_default": False,
                    "name": "GOOG Vendor",
                    "url": "https://goog.test/",
                    "registered": True,
                },
            )

    def test_get_vendor_without_os2_table(self):
        with self._get_font(FONT_PATH) as font:
            del font.get_ttfont()["OS/2"]
            self.assertIsNone(font.get_vendor())

    def test_get_vendor_with_empty_id(self):
        # the field can be left blank with spaces or null bytes
        self._assert_vendor("    ", EMPTY_VENDOR)
        self._assert_vendor("\x00\x00\x00\x00", EMPTY_VENDOR)

    def test_get_vendor_with_padded_id(self):
        expected_vendor = {
            "id": "AB",
            "id_is_software_default": False,
            "name": "AB Vendor",
            "url": "",
            "registered": True,
        }
        self._assert_vendor("AB  ", expected_vendor)
        self._assert_vendor("AB\x00\x00", expected_vendor)

    def test_get_vendor_with_not_ascii_id(self):
        # fonttools keeps a not ascii id as bytes when it reads the font file
        font_path = self._get_font_temp_path("RobotoMono-Regular.ttf")
        with self._get_font_with_vendor_id(b"\xa9AB ") as font:
            font.save(font_path)
        with Font(filepath=font_path) as font:
            self.assertEqual(font.get_ttfont()["OS/2"].achVendID, b"\xa9AB ")
            self.assertEqual(
                font.get_vendor(),
                {
                    "id": "©AB",
                    "id_is_software_default": False,
                    "name": "",
                    "url": "",
                    "registered": False,
                },
            )

    def test_get_vendor_with_registered_id_without_url(self):
        self._assert_vendor(
            "!666",
            {
                "id": "!666",
                "id_is_software_default": False,
                "name": "Exclamation Vendor",
                "url": "",
                "registered": True,
            },
        )

    def test_get_vendor_with_not_registered_id(self):
        self._assert_vendor(
            "ZZQ9",
            {
                "id": "ZZQ9",
                "id_is_software_default": False,
                "name": "",
                "url": "",
                "registered": False,
            },
        )

    def test_get_vendor_with_registered_id_ignores_case(self):
        # the id is returned as it is in the font
        self._assert_vendor(
            "adbe",
            {
                "id": "adbe",
                "id_is_software_default": False,
                "name": "ADBE Vendor",
                "url": "https://adbe.test/",
                "registered": True,
            },
        )
        self._assert_vendor(
            "MEIT",
            {
                "id": "MEIT",
                "id_is_software_default": False,
                "name": "Meit Vendor",
                "url": "",
                "registered": True,
            },
        )

    def test_get_vendor_with_software_default_id(self):
        self._assert_vendor(
            "????",
            {
                "id": "????",
                "id_is_software_default": True,
                "name": "fontTools",
                "url": "",
                "registered": False,
            },
        )
        self._assert_vendor(
            "XXXX",
            {
                "id": "XXXX",
                "id_is_software_default": True,
                "name": "opentype.js",
                "url": "",
                "registered": False,
            },
        )
        self._assert_vendor(
            "KBnP",
            {
                "id": "KBnP",
                "id_is_software_default": True,
                "name": "Bits'n'Picas",
                "url": "",
                "registered": False,
            },
        )

    def test_get_vendor_with_registered_software_default_id(self):
        # the registry name wins over the software name
        self._assert_vendor(
            "PYRS",
            {
                "id": "PYRS",
                "id_is_software_default": True,
                "name": "PYRS Vendor",
                "url": "https://pyrs.test/",
                "registered": True,
            },
        )
        self._assert_vendor(
            "pyrs",
            {
                "id": "pyrs",
                "id_is_software_default": True,
                "name": "PYRS Vendor",
                "url": "https://pyrs.test/",
                "registered": True,
            },
        )
        self._assert_vendor(
            "HL",
            {
                "id": "HL",
                "id_is_software_default": True,
                "name": "HL Vendor",
                "url": "https://hl.test/",
                "registered": True,
            },
        )

    def test_get_vendor_with_registered_and_software_default_ids_with_different_case(
        self,
    ):
        # "BIRD" is registered and "Bird" is written by BirdFont:
        # only the exact case matches, "bird" matches none
        self._assert_vendor(
            "Bird",
            {
                "id": "Bird",
                "id_is_software_default": True,
                "name": "BirdFont",
                "url": "",
                "registered": False,
            },
        )
        self._assert_vendor(
            "BIRD",
            {
                "id": "BIRD",
                "id_is_software_default": False,
                "name": "BIRD Vendor",
                "url": "https://bird.test/",
                "registered": True,
            },
        )
        self._assert_vendor(
            "bird",
            {
                "id": "bird",
                "id_is_software_default": False,
                "name": "",
                "url": "",
                "registered": False,
            },
        )

    def test_get_vendor_with_software_default_id_without_software_name(self):
        # "PfEd" is written by FontForge and by svg2ttf too
        for vendor_id in ("UKWN", "ukwn", "UNKN", "NONE", "PfEd"):
            with self.subTest(vendor_id=vendor_id):
                self._assert_vendor(
                    vendor_id,
                    {
                        "id": vendor_id,
                        "id_is_software_default": True,
                        "name": "",
                        "url": "",
                        "registered": False,
                    },
                )

    def test_get_vendor_with_real_fonts(self):
        fonts_vendors = (
            (
                "/issues/issue-0051/ANASTCN.ttf",
                {
                    "id": "MACR",
                    "id_is_software_default": True,
                    "name": "MACR Vendor",
                    "url": "https://macr.test/",
                    "registered": True,
                },
            ),
            (
                "/Silkscreen/Silkscreen-Regular.ttf",
                {
                    "id": "UNKN",
                    "id_is_software_default": True,
                    "name": "",
                    "url": "",
                    "registered": False,
                },
            ),
            # lowercase id of the FontLab default "PYRS"
            (
                "/Roboto_Mono/RobotoMono-Italic-VariableFont_wght.ttf",
                {
                    "id": "pyrs",
                    "id_is_software_default": True,
                    "name": "PYRS Vendor",
                    "url": "https://pyrs.test/",
                    "registered": True,
                },
            ),
            # AFDKO makeotf default
            (
                "/issues/issue-0050/LeagueGothic-Regular.otf",
                {
                    "id": "UKWN",
                    "id_is_software_default": True,
                    "name": "",
                    "url": "",
                    "registered": False,
                },
            ),
            # ufo2ft default before October 2026
            (
                "/Pixelify_Sans/PixelifySans-VariableFont_wght.ttf",
                {
                    "id": "NONE",
                    "id_is_software_default": True,
                    "name": "",
                    "url": "",
                    "registered": False,
                },
            ),
        )
        for font_path, expected_vendor in fonts_vendors:
            with self.subTest(font_path=font_path):
                with self._get_font(font_path) as font:
                    self.assertEqual(font.get_vendor(), expected_vendor)


class VendorsDataTestCase(AbstractTestCase):
    """
    Test case for the shape of the registered vendors data,
    the values change with the monthly updates so they are not checked.
    """

    def test_vendors_data(self):
        self.assertGreaterEqual(len(vendor._VENDORS_BY_ID), 1000)
        for vendor_id_key, registered_vendor in vendor._VENDORS_BY_ID.items():
            with self.subTest(vendor_id_key=vendor_id_key):
                self.assertEqual(
                    sorted(registered_vendor.keys()), ["id", "name", "url"]
                )
                self.assertTrue(registered_vendor["id"])
                self.assertEqual(registered_vendor["id"].lower(), vendor_id_key)
                self.assertLessEqual(len(registered_vendor["id"]), 4)
                self.assertTrue(registered_vendor["name"])
                self.assertIsInstance(registered_vendor["url"], str)
