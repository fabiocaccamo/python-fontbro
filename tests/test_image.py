import unittest
from unittest import mock

from PIL import ImageFont, ImageOps
from PIL import features as pil_features

from fontbro.exceptions import ArgumentError
from tests import AbstractTestCase

# the extended arabic-indic digits four, six and seven,
# with localized forms (locl) for urdu in noto sans arabic
URDU_DIGITS = "۴۶۷"
# salam, in arabic
ARABIC_TEXT = "سلام"
# lam-alef, a ligature (rlig) in arabic
LAM_ALEF = "لا"

# pip-installed Pillow loads FriBiDi from the system for raqm
RAQM_AVAILABLE = pil_features.check_feature("raqm")
RAQM_SKIP_REASON = "raqm layout engine of Pillow not available"


class ImageTestCase(AbstractTestCase):
    """
    This class describes an image test case.
    """

    def _get_image_data(self, font, **kwargs):
        image = font.get_image(size=100, **kwargs)
        image_data = (image.size, image.tobytes())
        image.close()
        return image_data

    def test_get_image(self):
        font = self._get_font("/Noto_Sans_TC/NotoSansTC-Regular.otf")
        image = font.get_image(
            text="Hello World!",
            size=144,
            color=(255, 255, 255, 255),
            background_color=(0, 0, 0, 255),
        )
        # image.show()
        image.close()

    @unittest.skipUnless(RAQM_AVAILABLE, RAQM_SKIP_REASON)
    def test_get_image_with_language(self):
        font = self._get_font("/Noto_Sans_Arabic/NotoSansArabic-Regular.ttf")
        image_data = self._get_image_data(font, text=URDU_DIGITS)
        image_data_urdu = self._get_image_data(font, text=URDU_DIGITS, language="ur")
        # the font has no localized forms for arabic
        image_data_arabic = self._get_image_data(font, text=URDU_DIGITS, language="ar")
        self.assertNotEqual(image_data, image_data_urdu)
        self.assertEqual(image_data, image_data_arabic)

    @unittest.skipUnless(RAQM_AVAILABLE, RAQM_SKIP_REASON)
    def test_get_image_with_direction(self):
        font = self._get_font("/Noto_Sans_Arabic/NotoSansArabic-Regular.ttf")
        # without direction it's detected from the text
        image_data = self._get_image_data(font, text=ARABIC_TEXT)
        image_data_rtl = self._get_image_data(font, text=ARABIC_TEXT, direction="rtl")
        self.assertEqual(image_data, image_data_rtl)
        # the direction of the paragraph orders the runs of a mixed text
        mixed_text = f"{ARABIC_TEXT} abc"
        image_data_mixed_ltr = self._get_image_data(
            font, text=mixed_text, direction="ltr"
        )
        image_data_mixed_rtl = self._get_image_data(
            font, text=mixed_text, direction="rtl"
        )
        self.assertNotEqual(image_data_mixed_ltr, image_data_mixed_rtl)

    @unittest.skipUnless(RAQM_AVAILABLE, RAQM_SKIP_REASON)
    def test_get_image_with_direction_top_to_bottom(self):
        font = self._get_font("/Noto_Sans_Arabic/NotoSansArabic-Regular.ttf")
        image_size, _ = self._get_image_data(font, text="abc")
        image_size_ttb, _ = self._get_image_data(font, text="abc", direction="ttb")
        self.assertGreater(image_size[0], image_size[1])
        self.assertGreater(image_size_ttb[1], image_size_ttb[0])

    @unittest.skipUnless(RAQM_AVAILABLE, RAQM_SKIP_REASON)
    def test_get_image_with_direction_multiline(self):
        font = self._get_font("/Noto_Sans_Arabic/NotoSansArabic-Regular.ttf")
        text = f"{ARABIC_TEXT} {ARABIC_TEXT}\n{ARABIC_TEXT}"
        # the short last line is aligned to the right only with direction rtl
        for direction, is_aligned_right in (
            (None, False),
            ("ltr", False),
            ("rtl", True),
        ):
            with self.subTest(direction=direction):
                image = font.get_image(text=text, size=100, direction=direction)
                width, height = image.size
                last_line = image.crop((0, height // 2, width, height))
                # black ink on white, inverted to get the ink bbox
                ink_bbox = ImageOps.invert(last_line.convert("L")).getbbox()
                image.close()
                self.assertIsNotNone(ink_bbox)
                ink_left, ink_right = ink_bbox[0], ink_bbox[2]
                if is_aligned_right:
                    self.assertGreater(ink_left, width // 3)
                else:
                    self.assertLess(ink_right, width * 2 // 3)

    def test_get_image_with_invalid_direction(self):
        # checked before the layout engine, so also without raqm
        font = self._get_font("/Noto_Sans_Arabic/NotoSansArabic-Regular.ttf")
        for is_raqm_available in (True, False):
            for direction in ("invalid", b"rtl", 5):
                with self.subTest(
                    is_raqm_available=is_raqm_available, direction=direction
                ):
                    with mock.patch(
                        "fontbro.render._is_raqm_available",
                        return_value=is_raqm_available,
                    ):
                        with self.assertRaises(ArgumentError):
                            font.get_image(
                                text=ARABIC_TEXT, size=100, direction=direction
                            )

    @unittest.skipUnless(RAQM_AVAILABLE, RAQM_SKIP_REASON)
    def test_get_image_with_direction_in_any_case(self):
        font = self._get_font("/Noto_Sans_Arabic/NotoSansArabic-Regular.ttf")
        for direction in ("ltr", "rtl"):
            image_data = self._get_image_data(
                font, text=ARABIC_TEXT, direction=direction
            )
            for cased_direction in (direction.upper(), direction.capitalize()):
                with self.subTest(direction=cased_direction):
                    self.assertEqual(
                        image_data,
                        self._get_image_data(
                            font, text=ARABIC_TEXT, direction=cased_direction
                        ),
                    )

    def test_get_image_with_invalid_features(self):
        # a str would be split by Pillow into 1-letter feature tags,
        # checked before the layout engine, so also without raqm
        font = self._get_font("/Noto_Sans_Arabic/NotoSansArabic-Regular.ttf")
        for is_raqm_available in (True, False):
            for features in ("liga", ["liga", 1]):
                with self.subTest(
                    is_raqm_available=is_raqm_available, features=features
                ):
                    with mock.patch(
                        "fontbro.render._is_raqm_available",
                        return_value=is_raqm_available,
                    ):
                        with self.assertRaises(ArgumentError):
                            font.get_image(
                                text=ARABIC_TEXT, size=100, features=features
                            )

    def test_get_image_with_invalid_language(self):
        # checked before the layout engine, so also without raqm
        font = self._get_font("/Noto_Sans_Arabic/NotoSansArabic-Regular.ttf")
        for is_raqm_available in (True, False):
            for language in (b"ur", 5):
                with self.subTest(
                    is_raqm_available=is_raqm_available, language=language
                ):
                    with mock.patch(
                        "fontbro.render._is_raqm_available",
                        return_value=is_raqm_available,
                    ):
                        with self.assertRaises(ArgumentError):
                            font.get_image(
                                text=ARABIC_TEXT, size=100, language=language
                            )

    @unittest.skipUnless(RAQM_AVAILABLE, RAQM_SKIP_REASON)
    def test_get_image_with_features(self):
        font = self._get_font("/Noto_Sans_Arabic/NotoSansArabic-Regular.ttf")
        image_data = self._get_image_data(font, text=LAM_ALEF)
        image_data_rlig_on = self._get_image_data(
            font, text=LAM_ALEF, features=["rlig"]
        )
        image_data_rlig_off = self._get_image_data(
            font, text=LAM_ALEF, features=["-rlig"]
        )
        self.assertEqual(image_data, image_data_rlig_on)
        self.assertNotEqual(image_data, image_data_rlig_off)

    def test_get_image_without_raqm(self):
        # the layout options are never silently ignored without raqm
        font = self._get_font("/Noto_Sans_Arabic/NotoSansArabic-Regular.ttf")
        layout_options = [
            {"language": "ur"},
            {"direction": "rtl"},
            {"features": ["-rlig"]},
        ]
        with mock.patch("fontbro.render._is_raqm_available", return_value=False):
            for layout_option in layout_options:
                with self.subTest(layout_option=layout_option):
                    with self.assertRaises(ArgumentError):
                        font.get_image(text=ARABIC_TEXT, size=100, **layout_option)
            # without layout options the image is rendered as before
            image = font.get_image(text=ARABIC_TEXT, size=100)
            image.close()

    def test_get_image_with_empty_layout_options_without_raqm(self):
        # empty values are the same as None, so they don't need raqm
        font = self._get_font("/Noto_Sans_Arabic/NotoSansArabic-Regular.ttf")
        truetype = ImageFont.truetype

        def truetype_with_basic_layout(*args, **kwargs):
            return truetype(*args, layout_engine=ImageFont.Layout.BASIC, **kwargs)

        with (
            mock.patch("fontbro.render._is_raqm_available", return_value=False),
            mock.patch(
                "fontbro.render.ImageFont.truetype",
                side_effect=truetype_with_basic_layout,
            ),
        ):
            image_data = self._get_image_data(font, text=ARABIC_TEXT)
            for layout_option in (
                {"language": ""},
                {"direction": ""},
                {"features": []},
            ):
                with self.subTest(layout_option=layout_option):
                    self.assertEqual(
                        self._get_image_data(font, text=ARABIC_TEXT, **layout_option),
                        image_data,
                    )
