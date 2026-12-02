from __future__ import annotations

from typing import Any

from fontTools.ttLib import TTFont

from fontbro.utils import read_json

# registered font vendors list maintained by Microsoft (updated by scripts/update_vendors_data.py):
# https://learn.microsoft.com/en-us/typography/vendors/
_REGISTERED_VENDORS_BY_KEY: dict[str, dict[str, str]] = {
    vendor["id"].lower(): vendor for vendor in read_json("data/vendors.json")
}

# vendor ids written by default by font software when the vendor is not set,
# keyed by id as written by the software, with the software name
# when the id identifies a single software, otherwise an empty string
_SOFTWARE_DEFAULT_VENDOR_NAMES_BY_ID: dict[str, str] = {
    "????": "fontTools",
    "ALTS": "Fontographer",
    "Bird": "BirdFont",
    "HL": "FontCreator",
    "KBnP": "Bits'n'Picas",
    "MACR": "Fontographer",
    "NONE": "",
    # written by FontForge, and by svg2ttf too
    "PfEd": "",
    "PYRS": "FontLab",
    "UKWN": "",
    "UNKN": "",
    "XXXX": "opentype.js",
}
_SOFTWARE_DEFAULT_VENDOR_IDS_BY_KEY: dict[str, str] = {
    software_vendor_id.lower(): software_vendor_id
    for software_vendor_id in _SOFTWARE_DEFAULT_VENDOR_NAMES_BY_ID
}


def _is_vendor_id_match(
    vendor_id: str,
    known_vendor_id: str,
) -> bool:
    """
    Determines if the known id (a registered id or a software default id)
    matches the given id: it has the same case, or it is equal ignoring the case
    and only one of the two lists has an id equal ignoring the case.
    """
    if vendor_id == known_vendor_id:
        return True
    vendor_id_key = vendor_id.lower()
    if vendor_id_key != known_vendor_id.lower():
        return False
    # each list has at most one id per key, eg. "BIRD" is registered by Magpie
    # Paper Works and "Bird" is written by BirdFont, "PYRS" is both registered
    # and written by FontLab, so "bird" and "pyrs" match none
    ignore_case_matches_count = sum(
        vendor_id_key in known_vendor_ids_by_key
        for known_vendor_ids_by_key in (
            _REGISTERED_VENDORS_BY_KEY,
            _SOFTWARE_DEFAULT_VENDOR_IDS_BY_KEY,
        )
    )
    return ignore_case_matches_count <= 1


def get_vendor(
    ttfont: TTFont,
) -> dict[str, Any] | None:
    """
    Gets the vendor of the given font reading the OS/2.achVendID field,
    None is returned if the font has no OS/2 table.
    """
    os2 = ttfont.get("OS/2")
    if not os2:
        return None
    vendor_id = os2.achVendID
    # fonttools keeps the value as bytes when it is not ascii,
    # latin-1 decodes each byte to the character with the same code
    if isinstance(vendor_id, bytes):
        vendor_id = vendor_id.decode("latin-1")
    # the id is padded with trailing spaces or null bytes
    vendor_id = vendor_id.rstrip(" \x00")
    vendor_id_key = vendor_id.lower()
    registered_vendor = _REGISTERED_VENDORS_BY_KEY.get(vendor_id_key)
    if registered_vendor and not _is_vendor_id_match(
        vendor_id, registered_vendor["id"]
    ):
        registered_vendor = None
    software_vendor_id = _SOFTWARE_DEFAULT_VENDOR_IDS_BY_KEY.get(vendor_id_key)
    if software_vendor_id and not _is_vendor_id_match(vendor_id, software_vendor_id):
        software_vendor_id = None
    software_name = (
        _SOFTWARE_DEFAULT_VENDOR_NAMES_BY_ID[software_vendor_id]
        if software_vendor_id
        else ""
    )
    return {
        "id": vendor_id,
        "id_is_software_default": software_vendor_id is not None,
        "name": registered_vendor["name"] if registered_vendor else software_name,
        "url": registered_vendor["url"] if registered_vendor else "",
        "registered": registered_vendor is not None,
    }
