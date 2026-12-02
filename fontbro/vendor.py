from __future__ import annotations

from typing import Any

from fontTools.ttLib import TTFont

from fontbro.utils import read_json

# registered font vendors list maintained by Microsoft (updated by scripts/update_vendors_data.py):
# https://learn.microsoft.com/en-us/typography/vendors/
_VENDORS_BY_ID: dict[str, dict[str, str]] = {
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
    known_vendor_ids: set[str],
) -> bool:
    """
    Determines if the known id (empty if missing) matches the given id:
    it has the same case, or it is the only known id equal to it ignoring the case.
    """
    if not known_vendor_id:
        return False
    return vendor_id == known_vendor_id or len(known_vendor_ids) == 1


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
    registered_vendor = _VENDORS_BY_ID.get(vendor_id_key, {})
    registered_vendor_id = registered_vendor.get("id", "")
    software_vendor_id = _SOFTWARE_DEFAULT_VENDOR_IDS_BY_KEY.get(vendor_id_key, "")
    # the known ids equal to the given id ignoring the case, when they are more
    # than one only the exact case matches, eg. for the font ids "Bird", "BIRD"
    # and "bird": "Bird" is written by BirdFont, "BIRD" is registered by Magpie
    # Paper Works, "bird" matches none
    known_vendor_ids = {registered_vendor_id, software_vendor_id} - {""}
    registered = _is_vendor_id_match(vendor_id, registered_vendor_id, known_vendor_ids)
    id_is_software_default = _is_vendor_id_match(
        vendor_id, software_vendor_id, known_vendor_ids
    )
    software_name = (
        _SOFTWARE_DEFAULT_VENDOR_NAMES_BY_ID[software_vendor_id]
        if id_is_software_default
        else ""
    )
    return {
        "id": vendor_id,
        "id_is_software_default": id_is_software_default,
        "name": registered_vendor["name"] if registered else software_name,
        "url": registered_vendor["url"] if registered else "",
        "registered": registered,
    }
