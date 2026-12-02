from unittest import mock

import fsutil

from scripts import update_vendors_data as update_vendors_data_module
from scripts.update_vendors_data import (
    _VENDORS_SECTIONS_IDS,
    parse_vendors_html,
    update_vendors_data,
)
from tests import AbstractTestCase


def _get_row_html(vendor_id, vendor_name_html):
    return f"<tr>\n<td>{vendor_id}</td>\n<td>{vendor_name_html}</td>\n</tr>\n"


def _get_vendors_html(rows_by_section_id=None, sections_ids=_VENDORS_SECTIONS_IDS):
    """
    Builds a page with the same layout of the registered vendors page:
    one h2 per section followed by a table, with the rows given by section id.
    """
    rows_by_section_id = rows_by_section_id or {}
    sections_html = []
    for section_id in sections_ids:
        rows_html = "".join(rows_by_section_id.get(section_id, []))
        sections_html.append(
            f'<h2 id="{section_id}">{section_id.upper()}</h2>\n'
            "<table>\n<thead>\n<tr>\n<th>ID</th>\n<th>Foundry Name</th>\n"
            f"</tr>\n</thead>\n<tbody>\n{rows_html}</tbody>\n</table>\n"
        )
    return (
        '<h2 id="ms--in-this-article">In this article</h2>\n'
        f"{''.join(sections_html)}"
        '<h2 id="external-links-disclaimer">External links disclaimer</h2>\n'
        "<table><tr><td>NOPE</td><td>Not a vendor</td></tr></table>\n"
    )


class UpdateVendorsDataTestCase(AbstractTestCase):
    """
    Test case for parsing and updating the registered vendors data.
    """

    def test_parse_vendors_html(self):
        content = _get_vendors_html(
            {
                "a": [
                    _get_row_html(
                        "ADBE",
                        '<a href="http://www.adobe.com/type/" '
                        'data-linktype="external">Adobe</a>',
                    ),
                    _get_row_html("AB", "Antonin Bertrand"),
                ],
                "0-9-": [
                    _get_row_html("!666", "Agyei Archer"),
                    _get_row_html("A&amp;S", "Ampersand"),
                ],
            }
        )
        self.assertEqual(
            parse_vendors_html(content),
            [
                {"id": "!666", "name": "Agyei Archer", "url": ""},
                {"id": "A&S", "name": "Ampersand", "url": ""},
                {"id": "AB", "name": "Antonin Bertrand", "url": ""},
                {
                    "id": "ADBE",
                    "name": "Adobe",
                    "url": "http://www.adobe.com/type/",
                },
            ],
        )

    def test_parse_vendors_html_normalizes_ids(self):
        content = _get_vendors_html(
            {
                "c": [_get_row_html("CLP ", "Trailing space")],
                "j": [_get_row_html("JO M", "Inner space")],
                "x": [_get_row_html("XXL ", "No-break space")],
                "z": [_get_row_html("  ", "Empty id")],
            }
        )
        self.assertEqual(
            [vendor["id"] for vendor in parse_vendors_html(content)],
            ["CLP", "JO M", "XXL"],
        )

    def test_parse_vendors_html_normalizes_names(self):
        content = _get_vendors_html(
            {"m": [_get_row_html("MLKT", "\nMallik&#257;type  Foundry\n")]}
        )
        self.assertEqual(
            parse_vendors_html(content)[0]["name"],
            "Mallikātype Foundry",
        )

    def test_parse_vendors_html_normalizes_urls(self):
        content = _get_vendors_html(
            {
                "h": [_get_row_html("HLLF", '<a href="">Empty link</a>')],
                "m": [_get_row_html("MS", '<a href="../">Microsoft Corp.</a>')],
            }
        )
        self.assertEqual(
            parse_vendors_html(content),
            [
                {"id": "HLLF", "name": "Empty link", "url": ""},
                {
                    "id": "MS",
                    "name": "Microsoft Corp.",
                    "url": "https://learn.microsoft.com/en-us/typography/",
                },
            ],
        )

    def test_parse_vendors_html_with_duplicated_ids(self):
        content = _get_vendors_html(
            {
                "b": [
                    _get_row_html("BONE", "Bonneville Electronics"),
                    _get_row_html("BONE", "Bonneville Electronics"),
                ],
                "i": [
                    _get_row_html(
                        "ITF", '<a href="https://roosterfonts.com/">Red Rooster</a>'
                    ),
                    _get_row_html(
                        "ITF",
                        '<a href="http://www.roostertypes.com/">Red Rooster Old</a>',
                    ),
                ],
            }
        )
        self.assertEqual(
            parse_vendors_html(content),
            [
                {"id": "BONE", "name": "Bonneville Electronics", "url": ""},
                {
                    "id": "ITF",
                    "name": "Red Rooster",
                    "url": "https://roosterfonts.com/",
                },
            ],
        )

    def test_parse_vendors_html_ignores_rows_outside_sections(self):
        content = _get_vendors_html()
        self.assertEqual(parse_vendors_html(content), [])

    def test_parse_vendors_html_with_missing_section(self):
        sections_ids = [
            section_id for section_id in _VENDORS_SECTIONS_IDS if section_id != "q"
        ]
        content = _get_vendors_html(sections_ids=sections_ids)
        with self.assertRaisesRegex(ValueError, "Missing vendors sections"):
            parse_vendors_html(content)

    def test_parse_vendors_html_with_ids_equal_ignoring_case(self):
        content = _get_vendors_html(
            {
                "b": [
                    _get_row_html("BIRD", "Magpie Paper Works"),
                    _get_row_html("Bird", "Another vendor"),
                ],
            }
        )
        with self.assertRaisesRegex(ValueError, "equal ignoring the case"):
            parse_vendors_html(content)

    def test_update_vendors_data(self):
        rows = [
            _get_row_html(f"V{index:03d}", f"Vendor {index}") for index in range(1000)
        ]
        content = _get_vendors_html({"v": rows})
        dirpath = self._get_font_temp_path()
        with mock.patch.object(
            update_vendors_data_module, "_fetch_vendors_html", return_value=content
        ):
            update_vendors_data(dirpath=dirpath)
        vendors = fsutil.read_file_json(fsutil.join_path(dirpath, "vendors.json"))
        self.assertEqual(len(vendors), 1000)
        self.assertEqual(vendors[0], {"id": "V000", "name": "Vendor 0", "url": ""})

    def test_update_vendors_data_with_too_few_vendors(self):
        content = _get_vendors_html({"v": [_get_row_html("V000", "Vendor 0")]})
        dirpath = self._get_font_temp_path()
        with mock.patch.object(
            update_vendors_data_module, "_fetch_vendors_html", return_value=content
        ):
            with self.assertRaisesRegex(ValueError, "Too few vendors parsed"):
                update_vendors_data(dirpath=dirpath)
        self.assertFalse(fsutil.exists(fsutil.join_path(dirpath, "vendors.json")))
