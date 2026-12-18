import io

from fontTools.ttLib.tables import _n_a_m_e

from fontbro import Font
from fontbro.exceptions import ArgumentError
from fontbro.names import _WINDOWS_LANGUAGES_NOT_IN_FONTTOOLS
from tests import AbstractTestCase


class NamesTestCase(AbstractTestCase):
    """
    Test case for the methods related to the font names.
    """

    def _get_compiled_font(self, font):
        # setName stores str values, compiling the font encodes each record
        # to bytes in its own encoding, so reading it back decodes them
        buffer = io.BytesIO()
        font.get_ttfont().save(buffer)
        buffer.seek(0)
        return Font(buffer)

    def test_get_name_by_id(self):
        font = self._get_font("/Roboto_Mono/static/RobotoMono-Regular.ttf")
        family_name = font.get_name(Font.NAME_FAMILY_NAME)
        self.assertEqual(family_name, "Roboto Mono")

    def test_get_name_by_key(self):
        font = self._get_font("/Roboto_Mono/static/RobotoMono-Regular.ttf")
        family_name = font.get_name("family_name")
        self.assertEqual(family_name, "Roboto Mono")

    def test_get_name_by_invalid_type(self):
        font = self._get_font("/Roboto_Mono/static/RobotoMono-Regular.ttf")
        with self.assertRaises(ValueError):
            font.get_name(font)

    def test_get_name_by_invalid_key(self):
        font = self._get_font("/Roboto_Mono/static/RobotoMono-Regular.ttf")
        with self.assertRaises(KeyError):
            font.get_name("invalid_key")

    def test_get_name_by_invalid_id(self):
        font = self._get_font("/Roboto_Mono/static/RobotoMono-Regular.ttf")
        name = font.get_name(999999999)
        self.assertEqual(name, None)

    def test_get_names(self):
        font = self._get_font("/Roboto_Mono/static/RobotoMono-Regular.ttf")
        font_names = font.get_names()
        # self._print(font_names)
        expected_keys = [
            "copyright_notice",
            "designer",
            "designer_url",
            "family_name",
            "full_name",
            "license_description",
            "license_info_url",
            "postscript_name",
            "subfamily_name",
            "trademark",
            "unique_identifier",
            "vendor_url",
            "version",
        ]
        expected_keys_in = [key in font_names for key in expected_keys]
        self.assertTrue(all(expected_keys_in))
        self.assertEqual(font_names["family_name"], "Roboto Mono")
        self.assertEqual(font_names["subfamily_name"], "Regular")
        self.assertEqual(font_names["full_name"], "Roboto Mono Regular")
        self.assertEqual(font_names["postscript_name"], "RobotoMono-Regular")

    def test_set_name(self):
        font = self._get_font("/Roboto_Mono/static/RobotoMono-Regular.ttf")
        font.set_name(Font.NAME_FAMILY_NAME, "Roboto Mono Renamed")
        self.assertEqual(font.get_name(Font.NAME_FAMILY_NAME), "Roboto Mono Renamed")

    def _get_name_records_by_platform(self, font, name_id):
        return {
            record.platformID: record.toUnicode()
            for record in font.get_ttfont()["name"].names
            if record.nameID == name_id
        }

    def test_set_name_not_encodable_in_mac_roman(self):
        # regression: the mac name record (mac roman encoding) can't encode
        # greek, cyrillic, cjk... so it's not written, otherwise the font
        # would raise UnicodeEncodeError when saved
        for value in ["Ψ Sans", "Шрифт", "思源黑体"]:
            with self.subTest(value=value):
                font = self._get_font("/Roboto_Mono/static/RobotoMono-Regular.ttf")
                font.set_name(Font.NAME_FAMILY_NAME, value)
                self.assertEqual(font.get_name(Font.NAME_FAMILY_NAME), value)
                self.assertEqual(
                    self._get_name_records_by_platform(font, 1), {3: value}
                )
                font_saved = Font(font.save_to_fileobject())
                self.assertEqual(font_saved.get_name(Font.NAME_FAMILY_NAME), value)

    def _add_mac_name_record(self, font):
        # the fixtures fonts have only windows name records
        name_table = font.get_ttfont()["name"]
        name_table.setName("Roboto Mono", 1, 1, 0, 0)

    def test_set_name_without_mac_records(self):
        # mac records are legacy (modern tools don't produce them anymore),
        # so they are not added to fonts having only windows records
        font = self._get_font("/Roboto_Mono/static/RobotoMono-Regular.ttf")
        font.set_name(Font.NAME_FAMILY_NAME, "Café Sans")
        self.assertEqual(self._get_name_records_by_platform(font, 1), {3: "Café Sans"})
        platforms = {record.platformID for record in font.get_ttfont()["name"].names}
        self.assertEqual(platforms, {3})

    def test_set_name_encodable_in_mac_roman(self):
        # values encodable in mac roman are written in both windows and mac records
        # if the font already has mac records
        font = self._get_font("/Roboto_Mono/static/RobotoMono-Regular.ttf")
        self._add_mac_name_record(font)
        font.set_name(Font.NAME_FAMILY_NAME, "Café Sans")
        self.assertEqual(
            self._get_name_records_by_platform(font, 1),
            {1: "Café Sans", 3: "Café Sans"},
        )

    def test_set_name_not_encodable_in_mac_roman_removes_mac_record(self):
        # an existing mac name record is removed to not keep an outdated value,
        # the name is still readable from the windows record
        font = self._get_font("/Roboto_Mono/static/RobotoMono-Regular.ttf")
        self._add_mac_name_record(font)
        self.assertEqual(
            self._get_name_records_by_platform(font, 1),
            {1: "Roboto Mono", 3: "Roboto Mono"},
        )
        font.set_name(Font.NAME_FAMILY_NAME, "Шрифт")
        self.assertEqual(self._get_name_records_by_platform(font, 1), {3: "Шрифт"})
        self.assertEqual(font.get_name(Font.NAME_FAMILY_NAME), "Шрифт")

    def _get_name_records_by_encoding(self, font, name_id, platform_id):
        return {
            (record.platEncID, record.langID): record.toUnicode()
            for record in font.get_ttfont()["name"].names
            if record.nameID == name_id and record.platformID == platform_id
        }

    def test_set_name_with_unicode_records(self):
        # unicode records are updated if the font has them, otherwise they
        # would keep an outdated value contradicting the other records
        font = self._get_font("/issues/issue-0051/ANASTCN.ttf")
        self.assertEqual(
            self._get_name_records_by_encoding(font, 1, 0),
            {(0, 0): "AG_Anastasia_C"},
        )
        font.set_name(Font.NAME_FAMILY_NAME, "Anastasia Renamed")
        self.assertEqual(
            self._get_name_records_by_encoding(font, 1, 0),
            {(0, 0): "Anastasia Renamed"},
        )

    def test_set_name_with_multiple_unicode_records(self):
        # the same name id can have more than one unicode record, with
        # different encoding ids (eg. cambria.ttc), all of them are updated
        font = self._get_font("/issues/issue-0051/ANASTCN.ttf")
        font.get_ttfont()["name"].setName("AG_Anastasia_C", 1, 0, 3, 0)
        font.set_name(Font.NAME_FAMILY_NAME, "Anastasia Renamed")
        self.assertEqual(
            self._get_name_records_by_encoding(font, 1, 0),
            {(0, 0): "Anastasia Renamed", (3, 0): "Anastasia Renamed"},
        )

    def test_set_name_with_windows_symbol_record(self):
        # the windows record of a symbol font uses the encoding id 0, it is
        # updated as well, otherwise it would keep an outdated value
        font = self._get_font("/issues/issue-0051/ANASTCN.ttf")
        self.assertEqual(
            self._get_name_records_by_encoding(font, 1, 3),
            {(0, 0x409): "AG_Anastasia_C"},
        )
        font.set_name(Font.NAME_FAMILY_NAME, "Anastasia Renamed")
        self.assertEqual(
            self._get_name_records_by_encoding(font, 1, 3),
            {(0, 0x409): "Anastasia Renamed", (1, 0x409): "Anastasia Renamed"},
        )

    def test_set_name_with_name_records_in_other_languages(self):
        # records in other languages hold localized names, they are not touched
        font = self._get_font("/Roboto_Mono/static/RobotoMono-Regular.ttf")
        font.get_ttfont()["name"].setName("ロボトモノ", 1, 3, 1, 0x411)
        font.set_name(Font.NAME_FAMILY_NAME, "Roboto Mono Renamed")
        self.assertEqual(
            self._get_name_records_by_encoding(font, 1, 3),
            {(1, 0x409): "Roboto Mono Renamed", (1, 0x411): "ロボトモノ"},
        )

    def test_set_name_with_mac_record_with_other_encoding(self):
        # the mac records of the font are updated whatever their encoding is,
        # no record with the canonical mac roman encoding is added
        font = self._get_font("/Roboto_Mono/static/RobotoMono-Regular.ttf")
        font.get_ttfont()["name"].setName("Ρομπότο", 1, 1, 6, 0)
        font.set_name(Font.NAME_FAMILY_NAME, "Ρομπότο Μόνο")
        self.assertEqual(
            self._get_name_records_by_encoding(font, 1, 1),
            {(6, 0): "Ρομπότο Μόνο"},
        )

    def test_set_name_with_name_records_with_unknown_encoding(self):
        # the macintosh "uninterpreted" script has no known encoding, the value
        # can't be written to it, so the record is removed
        font = self._get_font("/Roboto_Mono/static/RobotoMono-Regular.ttf")
        font.get_ttfont()["name"].setName("Roboto Mono", 1, 1, 32, 0)
        font.set_name(Font.NAME_FAMILY_NAME, "Roboto Mono Renamed")
        self.assertEqual(self._get_name_records_by_encoding(font, 1, 1), {})

    def test_set_name_without_unicode_records(self):
        # unicode records are not added to fonts that don't have them
        font = self._get_font("/Roboto_Mono/static/RobotoMono-Regular.ttf")
        font.set_name(Font.NAME_FAMILY_NAME, "Roboto Mono Renamed")
        platforms = {record.platformID for record in font.get_ttfont()["name"].names}
        self.assertEqual(platforms, {3})

    def test_set_name_with_unicode_records_with_language_tag(self):
        # unicode records using a language-tag (langID >= 0x8000) hold names
        # in other languages, so they are not overwritten
        font = self._get_font("/issues/issue-0051/ANASTCN.ttf")
        font.get_ttfont()["name"].setName("Anastasia (localized)", 1, 0, 3, 0x8000)
        font.set_name(Font.NAME_FAMILY_NAME, "Anastasia Renamed")
        self.assertEqual(
            self._get_name_records_by_encoding(font, 1, 0),
            {(0, 0): "Anastasia Renamed", (3, 0x8000): "Anastasia (localized)"},
        )

    def test_rename_not_encodable_in_mac_roman(self):
        # regression: renaming with non-latin names must not prevent saving
        font = self._get_font("/Roboto_Mono/static/RobotoMono-Regular.ttf")
        font.rename(family_name="思源黑体", style_name="Bold")
        font_saved = Font(font.save_to_fileobject())
        self.assertEqual(font_saved.get_family_name(), "思源黑体")
        self.assertEqual(font_saved.get_name(Font.NAME_FULL_NAME), "思源黑体 Bold")

    def test_set_name_by_invalid_key(self):
        font = self._get_font("/Roboto_Mono/static/RobotoMono-Regular.ttf")
        with self.assertRaises(KeyError):
            font.set_name("invalid_family_name_key", "Roboto Mono Renamed")

    def test_set_names(self):
        font = self._get_font("/Roboto_Mono/static/RobotoMono-Regular.ttf")
        font.set_names(
            {
                Font.NAME_FAMILY_NAME: "Roboto Mono Renamed",
                Font.NAME_SUBFAMILY_NAME: "Regular Renamed",
            }
        )
        family_name = font.get_name(Font.NAME_FAMILY_NAME)
        self.assertEqual(family_name, "Roboto Mono Renamed")
        subfamily_name = font.get_name(Font.NAME_SUBFAMILY_NAME)
        self.assertEqual(subfamily_name, "Regular Renamed")

    def test_get_names_consistent_with_get_name(self):
        # regression: get_names returned the last name record found for each name id,
        # (eg. the japanese family name), instead of the same value of get_name
        font = self._get_font("/DotGothic16/DotGothic16-Regular.ttf")
        font_names = font.get_names()
        self.assertEqual(font_names["family_name"], "DotGothic16")
        for key, value in font_names.items():
            with self.subTest(key=key):
                self.assertEqual(font.get_name(key), value)

    def _replace_name_records(self, font, platform_id, plat_enc_id, lang_id):
        # replace all the name records with records of the given platform/language
        name_table = font.get_ttfont()["name"]
        for record in list(name_table.names):
            name_table.setName(
                record.toUnicode(), record.nameID, platform_id, plat_enc_id, lang_id
            )
        for record in list(name_table.names):
            if (record.platformID, record.platEncID, record.langID) != (
                platform_id,
                plat_enc_id,
                lang_id,
            ):
                name_table.names.remove(record)

    def test_get_name_without_windows_english_records(self):
        # regression: names were not found without windows english name records
        platforms_ids = {
            "unicode": (0, 3, 0),
            "windows japanese": (3, 1, 0x411),
            "mac english": (1, 0, 0),
        }
        for label, (platform_id, plat_enc_id, lang_id) in platforms_ids.items():
            with self.subTest(records=label):
                font = self._get_font("/Roboto_Mono/static/RobotoMono-Regular.ttf")
                self._replace_name_records(font, platform_id, plat_enc_id, lang_id)
                self.assertEqual(font.get_name(Font.NAME_FAMILY_NAME), "Roboto Mono")
                self.assertEqual(font.get_family_name(), "Roboto Mono")
                self.assertEqual(font.get_names()["family_name"], "Roboto Mono")

    def test_get_name_with_undecodable_windows_record(self):
        # an undecodable windows record is skipped, the other records are read
        font = self._get_font("/Roboto_Mono/static/RobotoMono-Regular.ttf")
        self._add_mac_name_record(font)
        name_table = font.get_ttfont()["name"]
        # lone utf-16 surrogate
        name_table.getName(1, 3, 1, 0x409).string = b"\xd8\x00"
        self.assertEqual(font.get_name(Font.NAME_FAMILY_NAME), "Roboto Mono")

    def test_get_name_without_name_table(self):
        font = self._get_font("/Roboto_Mono/static/RobotoMono-Regular.ttf")
        del font.get_ttfont()["name"]
        self.assertIsNone(font.get_name(Font.NAME_FAMILY_NAME))
        self.assertEqual(font.get_names(), {})
        self.assertEqual(font.get_family_name(), "")

    def test_get_name_records(self):
        font = self._get_font("/DotGothic16/DotGothic16-Regular.ttf")
        name_records = font.get_name_records(Font.NAME_FAMILY_NAME)
        self.assertEqual(
            name_records,
            [
                {
                    "value": "DotGothic16",
                    "language": "en",
                    "platform_id": 3,
                    "encoding_id": 1,
                    "language_id": 0x409,
                },
                {
                    "value": "ドットゴシック16",
                    "language": "ja",
                    "platform_id": 3,
                    "encoding_id": 1,
                    "language_id": 0x411,
                },
            ],
        )

    def test_get_name_records_by_id(self):
        font = self._get_font("/DotGothic16/DotGothic16-Regular.ttf")
        self.assertEqual(
            font.get_name_records(1),
            font.get_name_records(Font.NAME_FAMILY_NAME),
        )

    def test_get_name_records_with_languages_and_platforms(self):
        font = self._get_font("/Roboto_Mono/static/RobotoMono-Regular.ttf")
        name_table = font.get_ttfont()["name"]
        name_table.removeNames(nameID=1)
        records = [
            # windows: arabic (saudi arabia), mapped by fontTools
            ("روبوتو", 3, 1, 0x0401),
            # windows: persian, not mapped by fontTools
            ("روبوتو فارسی", 3, 1, 0x0429),
            # windows: sindhi (pakistan), not mapped by fontTools
            ("روبوتو سنڌي", 3, 1, 0x0859),
            # macintosh: french, mac roman encoding
            ("Robôto", 1, 0, 1),
            # macintosh: japanese, mac japanese encoding
            ("ロボト", 1, 1, 11),
            # windows: japanese, shift-jis encoding
            ("ロボト標準", 3, 2, 0x0411),
            # windows: chinese (taiwan), big5 encoding
            ("羅博托", 3, 4, 0x0404),
            # unicode: no language
            ("Roboto Unicode", 0, 3, 0),
        ]
        for value, platform_id, encoding_id, language_id in records:
            name_table.setName(value, 1, platform_id, encoding_id, language_id)
        font = self._get_compiled_font(font)
        for name_record in font.get_ttfont()["name"].names:
            self.assertIsInstance(name_record.string, bytes)
        name_records = font.get_name_records(Font.NAME_FAMILY_NAME)
        name_records_by_value = {
            name_record["value"]: name_record for name_record in name_records
        }
        expected_languages = {
            "روبوتو": "ar-SA",
            "روبوتو فارسی": "fa",
            "روبوتو سنڌي": "sd-Arab",
            "Robôto": "fr",
            "ロボト": "ja",
            "ロボト標準": "ja",
            "羅博托": "zh-TW",
            "Roboto Unicode": "",
        }
        self.assertEqual(len(name_records), len(records))
        for value, platform_id, encoding_id, language_id in records:
            with self.subTest(value=value):
                self.assertEqual(
                    name_records_by_value[value],
                    {
                        "value": value,
                        "language": expected_languages[value],
                        "platform_id": platform_id,
                        "encoding_id": encoding_id,
                        "language_id": language_id,
                    },
                )

    def test_get_name_records_with_unmapped_language_ids(self):
        # language ids without a known BCP 47 tag have an empty language:
        # an unassigned windows id, a windows id pointing to a language tag
        # record (name table format 1), an unassigned mac id, a unicode id
        font = self._get_font("/Roboto_Mono/static/RobotoMono-Regular.ttf")
        name_table = font.get_ttfont()["name"]
        name_table.removeNames(nameID=1)
        records = [
            ("Windows Unassigned", 3, 1, 0x0FFF),
            ("Windows Language Tag", 3, 1, 0x8000),
            ("Mac Unassigned", 1, 0, 200),
            ("Unicode Language", 0, 4, 1),
        ]
        for value, platform_id, encoding_id, language_id in records:
            name_table.setName(value, 1, platform_id, encoding_id, language_id)
        font = self._get_compiled_font(font)
        name_records = font.get_name_records(Font.NAME_FAMILY_NAME)
        self.assertEqual(
            sorted(name_record["value"] for name_record in name_records),
            sorted(value for value, _, _, _ in records),
        )
        for name_record in name_records:
            with self.subTest(value=name_record["value"]):
                self.assertEqual(name_record["language"], "")

    def test_get_name_records_with_macintosh_record(self):
        font = self._get_font("/issues/issue-0052/Bobbiefreebie.ttf")
        self.assertEqual(
            font.get_name_records(Font.NAME_FAMILY_NAME)[0],
            {
                "value": "Bobbiefreebie",
                "language": "en",
                "platform_id": 1,
                "encoding_id": 0,
                "language_id": 0,
            },
        )

    def test_get_name_records_with_undecodable_record(self):
        # an undecodable record is skipped, the other records are read
        font = self._get_font("/Roboto_Mono/static/RobotoMono-Regular.ttf")
        name_table = font.get_ttfont()["name"]
        name_table.setName("روبوتو", 1, 3, 1, 0x0401)
        # utf-16 string with an odd length (not recoverable by fontTools)
        name_table.getName(1, 3, 1, 0x0401).string = b"\x06\x31\x06"
        name_records = font.get_name_records(Font.NAME_FAMILY_NAME)
        self.assertEqual(
            [name_record["value"] for name_record in name_records],
            ["Roboto Mono"],
        )

    def test_get_name_records_without_records(self):
        font = self._get_font("/Roboto_Mono/static/RobotoMono-Regular.ttf")
        self.assertEqual(font.get_name_records(Font.NAME_SAMPLE_TEXT), [])
        self.assertEqual(font.get_name_records(999999999), [])

    def test_get_name_records_without_name_table(self):
        font = self._get_font("/Roboto_Mono/static/RobotoMono-Regular.ttf")
        del font.get_ttfont()["name"]
        self.assertEqual(font.get_name_records(Font.NAME_FAMILY_NAME), [])

    def test_get_name_records_by_invalid_key(self):
        font = self._get_font("/Roboto_Mono/static/RobotoMono-Regular.ttf")
        with self.assertRaises(KeyError):
            font.get_name_records("invalid_key")
        with self.assertRaises(ArgumentError):
            font.get_name_records(font)

    def test_fonttools_languages_maps(self):
        # the private fontTools maps used to get the name records languages:
        # this test fails if an update moves or changes them
        self.assertIsInstance(_n_a_m_e._WINDOWS_LANGUAGES, dict)
        self.assertIsInstance(_n_a_m_e._MAC_LANGUAGES, dict)
        self.assertEqual(_n_a_m_e._WINDOWS_LANGUAGES[0x0409], "en")
        self.assertEqual(_n_a_m_e._WINDOWS_LANGUAGES[0x0401], "ar-SA")
        self.assertEqual(_n_a_m_e._MAC_LANGUAGES[0], "en")
        self.assertEqual(_n_a_m_e._MAC_LANGUAGES[11], "ja")
        # the windows ids added by fontbro, if fontTools maps them too
        # it must be with the same tag (else the fontTools one is returned)
        for language_id, language in _WINDOWS_LANGUAGES_NOT_IN_FONTTOOLS.items():
            with self.subTest(language_id=hex(language_id)):
                self.assertEqual(
                    _n_a_m_e._WINDOWS_LANGUAGES.get(language_id, language),
                    language,
                )
