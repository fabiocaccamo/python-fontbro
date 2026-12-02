from __future__ import annotations

from typing import Any

import fsutil
from fontTools import unicodedata

from fontbro.unicode import _populate_unicode_items_set

_DATA_DIRPATH: str = fsutil.join_path(__file__, "../fontbro/data")


def update_unicode_data(dirpath: str = _DATA_DIRPATH) -> None:
    blocks: list[dict[str, Any]] = []
    blocks_cache: dict[str, Any] = {}
    scripts: list[dict[str, Any]] = []
    scripts_cache: dict[str, Any] = {}
    for code in range(0, 0x110000):
        block_name = unicodedata.block(code)
        if block_name == "No_Block":
            continue
        block = {
            "name": block_name,
        }
        _populate_unicode_items_set(blocks, blocks_cache, block)
        script_tag = unicodedata.script(code)
        script_name = unicodedata.script_name(script_tag)
        script = {
            "name": script_name,
            "tag": script_tag,
        }
        _populate_unicode_items_set(scripts, scripts_cache, script)

    for block in blocks:
        block["characters_total"] = block["characters_count"]
        block.pop("characters_count", None)

    for script in scripts:
        script["characters_total"] = script["characters_count"]
        script.pop("characters_count", None)

    fsutil.write_file_json(
        fsutil.join_path(dirpath, "unicode-blocks.json"),
        blocks,
        indent=4,
        sort_keys=True,
    )
    fsutil.write_file_json(
        fsutil.join_path(dirpath, "unicode-scripts.json"),
        scripts,
        indent=4,
        sort_keys=True,
    )


def main() -> None:
    update_unicode_data()


if __name__ == "__main__":
    main()
