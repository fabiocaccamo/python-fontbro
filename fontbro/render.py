from __future__ import annotations

import math
import os
import tempfile
from typing import Any

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont
from PIL import features as pil_features

from fontbro.exceptions import ArgumentError
from fontbro.tables import get_table_or_raise
from fontbro.unicode import get_best_cmap_or_raise

_DIRECTIONS: tuple[str, ...] = ("ltr", "rtl", "ttb")


def _is_raqm_available() -> bool:
    """
    Determines if Pillow has the raqm layout engine (text shaping with
    HarfBuzz and bidi), required to set the language, the direction and
    the features of the text.
    """
    return bool(pil_features.check_feature("raqm"))


def get_image(
    ttfont: TTFont,
    *,
    text: str,
    size: int,
    color: tuple[int, int, int, int] = (0, 0, 0, 255),
    background_color: tuple[int, int, int, int] = (255, 255, 255, 255),
    language: str | None = None,
    direction: str | None = None,
    features: list[str] | None = None,
) -> Any:
    """
    Gets an image representation of the given font rendering some text.
    The language, the direction and the features are passed to the raqm
    layout engine of Pillow, which is required to use them.
    The lines of a multiline text are aligned to the right only if the
    direction is "rtl", otherwise to the left (also for a detected rtl).
    The direction is case-insensitive (eg. "RTL" is the same as "rtl").
    An empty value ("" or []) is the same as None.
    """
    if language is not None and not isinstance(language, str):
        raise ArgumentError(f"Invalid language: {language!r}, expected a str.")
    if direction is not None and not isinstance(direction, str):
        raise ArgumentError(f"Invalid direction: {direction!r}, expected a str.")
    # case-insensitive, as in Pillow
    direction = direction.lower() if direction else None
    if direction and direction not in _DIRECTIONS:
        raise ArgumentError(
            f"Invalid direction: {direction!r}, expected one of {_DIRECTIONS}."
        )
    # a str would be split by Pillow into 1-letter feature tags
    if features is not None and (
        not isinstance(features, (list, tuple))
        or not all(isinstance(feature, str) for feature in features)
    ):
        raise ArgumentError(f"Invalid features: {features!r}, expected a list of str.")
    # Pillow fails without raqm even for empty values
    language = language or None
    direction = direction or None
    features = features or None
    layout_options_names = [
        name
        for name, value in (
            ("language", language),
            ("direction", direction),
            ("features", features),
        )
        if value is not None
    ]
    if layout_options_names and not _is_raqm_available():
        # the basic layout engine of Pillow can't apply them,
        # so they are never silently ignored
        raise ArgumentError(
            f"Unsupported options: {', '.join(layout_options_names)}, they require"
            " the raqm layout engine of Pillow (libraqm and FriBiDi),"
            " which is not available."
        )
    align = "right" if direction == "rtl" else "left"
    with tempfile.TemporaryDirectory() as dest:
        # the font format is detected by its content, not by the file extension
        filepath = os.path.join(dest, "font")
        ttfont.save(filepath)
        img = Image.new("RGBA", (2, 2), background_color)
        draw = ImageDraw.Draw(img)
        img_font = ImageFont.truetype(filepath, size)
        text_bbox = draw.textbbox(
            (0, 0),
            text,
            font=img_font,
            align=align,
            language=language,
            direction=direction,
            features=features,
        )
        # the bbox of a multiline text aligned to the right can have floats
        img_bbox = (
            math.floor(text_bbox[0]),
            math.floor(text_bbox[1]),
            math.ceil(text_bbox[2]),
            math.ceil(text_bbox[3]),
        )
        img_width = img_bbox[2] - img_bbox[0]
        img_height = img_bbox[3] - img_bbox[1]
        img_size = (img_width, img_height)
        img = img.resize(img_size)
        draw = ImageDraw.Draw(img)
        draw.text(
            (-img_bbox[0], -img_bbox[1]),
            text,
            font=img_font,
            fill=color,
            align=align,
            language=language,
            direction=direction,
            features=features,
        )
        del img_font
        return img


def get_svg(
    ttfont: TTFont,
    *,
    text: str,
    size: int,
) -> str:
    """
    Gets an SVG representation of the given font rendering some text.
    """
    # get font metrics
    units_per_em = get_table_or_raise(ttfont, "head").unitsPerEm
    scale = size / units_per_em
    hhea = get_table_or_raise(ttfont, "hhea")
    ascent = hhea.ascent * scale
    descent = hhea.descent * scale
    width = 0
    height = ascent - descent

    # get glyph set and character map
    glyphset = ttfont.getGlyphSet()
    cmap = get_best_cmap_or_raise(ttfont)

    # generate svg path for each glyph in text
    glyphs: list[str] = list(filter(None, [cmap.get(ord(char)) for char in text]))
    paths = ""
    for glyph_name in glyphs:
        glyph = glyphset[glyph_name]
        pen = SVGPathPen(glyphset)
        glyph.draw(pen)
        commands = pen.getCommands()
        transform = f"translate({width:.2f} {ascent:.2f}) scale({scale} -{scale})"
        paths += f"""<path d="{commands}" transform="{transform}" />"""
        width += glyph.width * scale

    # round width and height
    width = int(math.ceil(width))
    height = int(math.ceil(height))
    viewbox = f"0 0 {width} {height}"
    xmlns = "http://www.w3.org/2000/svg"

    # generate svg string
    svg_str = f"""<svg width="{width}" height="{height}" viewBox="{viewbox}" xmlns="{xmlns}">{paths}</svg>"""
    return svg_str
