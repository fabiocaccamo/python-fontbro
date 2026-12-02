from __future__ import annotations

import string
import urllib.request
from html.parser import HTMLParser
from urllib.parse import urljoin

import fsutil

_DATA_DIRPATH: str = fsutil.join_path(__file__, "../fontbro/data")

# registered font vendors list maintained by Microsoft:
# https://learn.microsoft.com/en-us/typography/vendors/
_VENDORS_URL: str = "https://learn.microsoft.com/en-us/typography/vendors/"
_VENDORS_USER_AGENT: str = "python-fontbro"
# the page lists the vendors in one section per initial (plus one for digits and symbols)
_VENDORS_SECTIONS_IDS: tuple[str, ...] = ("0-9-", *string.ascii_lowercase)
# a much lower count means that the page layout changed and the parser broke
_VENDORS_MIN_COUNT: int = 1000


class _VendorsHTMLParser(HTMLParser):
    """
    Collects the (id, name, href) rows of the vendors tables, by section id.
    """

    def __init__(self) -> None:
        super().__init__()
        self.sections_ids: set[str] = set()
        self.rows: list[tuple[str, str, str]] = []
        self._section_id: str = ""
        self._cells: list[str] | None = None
        self._cell_texts: list[str] | None = None
        self._href: str = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == "h2":
            self._section_id = attributes.get("id") or ""
            self.sections_ids.add(self._section_id)
        elif tag == "tr":
            self._cells = []
            self._href = ""
        elif tag == "td" and self._cells is not None:
            self._cell_texts = []
        elif tag == "a" and self._cell_texts is not None:
            self._href = attributes.get("href") or ""

    def handle_endtag(self, tag: str) -> None:
        if tag == "td" and self._cells is not None and self._cell_texts is not None:
            self._cells.append("".join(self._cell_texts))
            self._cell_texts = None
        elif tag == "tr" and self._cells is not None:
            if len(self._cells) == 2 and self._section_id in _VENDORS_SECTIONS_IDS:
                vendor_id, vendor_name = self._cells
                self.rows.append((vendor_id, vendor_name, self._href))
            self._cells = None

    def handle_data(self, data: str) -> None:
        if self._cell_texts is not None:
            self._cell_texts.append(data)


def parse_vendors_html(content: str) -> list[dict[str, str]]:
    """
    Parses the registered vendors page and returns the vendors sorted by id,
    each one as a dict with "id", "name" and "url" (empty string if missing).
    Identical rows are merged, among different rows with the same id the first wins.

    :raises ValueError: If a section is missing or if two different ids
        are equal ignoring the case (the vendor lookup ignores the case).
    """
    parser = _VendorsHTMLParser()
    parser.feed(content)
    parser.close()

    missing_sections_ids = sorted(set(_VENDORS_SECTIONS_IDS) - parser.sections_ids)
    if missing_sections_ids:
        raise ValueError(f"Missing vendors sections: {missing_sections_ids}.")

    vendors_by_id: dict[str, dict[str, str]] = {}
    vendors_by_id_key: dict[str, dict[str, str]] = {}
    for row_id, row_name, row_href in parser.rows:
        # strip also the no-break spaces, keep the inner spaces (eg. "JO M")
        vendor_id = row_id.strip()
        if not vendor_id:
            continue
        vendor_name = " ".join(row_name.split())
        # resolve the relative links on the page url, eg. "../"
        vendor_href = row_href.strip()
        vendor_url = urljoin(_VENDORS_URL, vendor_href) if vendor_href else ""
        vendor_id_key = vendor_id.lower()
        vendor_with_same_key = vendors_by_id_key.get(vendor_id_key)
        if vendor_with_same_key and vendor_with_same_key["id"] != vendor_id:
            raise ValueError(
                f"Vendors ids {vendor_with_same_key['id']!r} and {vendor_id!r} "
                "are equal ignoring the case."
            )
        if vendor_id in vendors_by_id:
            continue
        vendor = {
            "id": vendor_id,
            "name": vendor_name,
            "url": vendor_url,
        }
        vendors_by_id[vendor_id] = vendor
        vendors_by_id_key[vendor_id_key] = vendor

    return sorted(vendors_by_id.values(), key=lambda vendor: vendor["id"])


def _fetch_vendors_html() -> str:
    request = urllib.request.Request(
        _VENDORS_URL,
        headers={"User-Agent": _VENDORS_USER_AGENT},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        content: str = response.read().decode("utf-8")
    return content


def update_vendors_data(dirpath: str = _DATA_DIRPATH) -> None:
    content = _fetch_vendors_html()
    vendors = parse_vendors_html(content)
    if len(vendors) < _VENDORS_MIN_COUNT:
        raise ValueError(
            f"Too few vendors parsed: {len(vendors)} "
            f"(expected at least {_VENDORS_MIN_COUNT})."
        )
    fsutil.write_file_json(
        fsutil.join_path(dirpath, "vendors.json"),
        vendors,
        indent=4,
        sort_keys=True,
    )


def main() -> None:
    update_vendors_data()


if __name__ == "__main__":
    main()
