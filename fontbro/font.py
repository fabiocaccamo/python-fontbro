from __future__ import annotations

import os
from collections.abc import Generator
from io import BytesIO
from pathlib import Path
from typing import IO, Any, cast

import fsutil
from fontTools.ttLib import TTCollection, TTFont, TTLibError

from fontbro import bitmap as _bitmap
from fontbro import color as _color
from fontbro import embedding_permissions as _embedding_permissions
from fontbro import family_classification as _family_classification
from fontbro import features as _features
from fontbro import files as _files
from fontbro import fingerprint as _fingerprint
from fontbro import glyphs as _glyphs
from fontbro import metrics as _metrics
from fontbro import monospace as _monospace
from fontbro import names as _names
from fontbro import pixel as _pixel
from fontbro import render as _render
from fontbro import sanitize as _sanitize
from fontbro import style_flags as _style_flags
from fontbro import subset as _subset
from fontbro import support as _support
from fontbro import tables as _tables
from fontbro import unicode as _unicode
from fontbro import variable as _variable
from fontbro import vendor as _vendor
from fontbro import version as _version
from fontbro.exceptions import (
    ArgumentError,
    ClosedFontError,
    VariableFontRequiredError,
)


class Font:
    """
    friendly font operations on top of fontTools.
    """

    # Family Classification:
    # https://learn.microsoft.com/en-us/typography/opentype/spec/ibmfc
    # fmt: off
    FAMILY_CLASSIFICATION_NO_CLASSIFICATION: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_NO_CLASSIFICATION
    FAMILY_CLASSIFICATION_OLDSTYLE_SERIFS: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_OLDSTYLE_SERIFS
    FAMILY_CLASSIFICATION_OLDSTYLE_SERIFS_NO_CLASSIFICATION: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_OLDSTYLE_SERIFS_NO_CLASSIFICATION
    FAMILY_CLASSIFICATION_OLDSTYLE_SERIFS_IBM_ROUNDED_LEGIBILITY: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_OLDSTYLE_SERIFS_IBM_ROUNDED_LEGIBILITY
    FAMILY_CLASSIFICATION_OLDSTYLE_SERIFS_GARALDE: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_OLDSTYLE_SERIFS_GARALDE
    FAMILY_CLASSIFICATION_OLDSTYLE_SERIFS_VENETIAN: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_OLDSTYLE_SERIFS_VENETIAN
    FAMILY_CLASSIFICATION_OLDSTYLE_SERIFS_MODIFIED_VENETIAN: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_OLDSTYLE_SERIFS_MODIFIED_VENETIAN
    FAMILY_CLASSIFICATION_OLDSTYLE_SERIFS_DUTCH_MODERN: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_OLDSTYLE_SERIFS_DUTCH_MODERN
    FAMILY_CLASSIFICATION_OLDSTYLE_SERIFS_DUTCH_TRADITIONAL: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_OLDSTYLE_SERIFS_DUTCH_TRADITIONAL
    FAMILY_CLASSIFICATION_OLDSTYLE_SERIFS_CONTEMPORARY: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_OLDSTYLE_SERIFS_CONTEMPORARY
    FAMILY_CLASSIFICATION_OLDSTYLE_SERIFS_CALLIGRAPHIC: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_OLDSTYLE_SERIFS_CALLIGRAPHIC
    FAMILY_CLASSIFICATION_OLDSTYLE_SERIFS_MISCELLANEOUS: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_OLDSTYLE_SERIFS_MISCELLANEOUS
    FAMILY_CLASSIFICATION_TRANSITIONAL_SERIFS: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_TRANSITIONAL_SERIFS
    FAMILY_CLASSIFICATION_TRANSITIONAL_SERIFS_NO_CLASSIFICATION: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_TRANSITIONAL_SERIFS_NO_CLASSIFICATION
    FAMILY_CLASSIFICATION_TRANSITIONAL_SERIFS_DIRECT_LINE: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_TRANSITIONAL_SERIFS_DIRECT_LINE
    FAMILY_CLASSIFICATION_TRANSITIONAL_SERIFS_SCRIPT: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_TRANSITIONAL_SERIFS_SCRIPT
    FAMILY_CLASSIFICATION_TRANSITIONAL_SERIFS_MISCELLANEOUS: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_TRANSITIONAL_SERIFS_MISCELLANEOUS
    FAMILY_CLASSIFICATION_MODERN_SERIFS: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_MODERN_SERIFS
    FAMILY_CLASSIFICATION_MODERN_SERIFS_NO_CLASSIFICATION: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_MODERN_SERIFS_NO_CLASSIFICATION
    FAMILY_CLASSIFICATION_MODERN_SERIFS_ITALIAN: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_MODERN_SERIFS_ITALIAN
    FAMILY_CLASSIFICATION_MODERN_SERIFS_SCRIPT: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_MODERN_SERIFS_SCRIPT
    FAMILY_CLASSIFICATION_MODERN_SERIFS_MISCELLANEOUS: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_MODERN_SERIFS_MISCELLANEOUS
    FAMILY_CLASSIFICATION_CLARENDON_SERIFS: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_CLARENDON_SERIFS
    FAMILY_CLASSIFICATION_CLARENDON_SERIFS_NO_CLASSIFICATION: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_CLARENDON_SERIFS_NO_CLASSIFICATION
    FAMILY_CLASSIFICATION_CLARENDON_SERIFS_CLARENDON: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_CLARENDON_SERIFS_CLARENDON
    FAMILY_CLASSIFICATION_CLARENDON_SERIFS_MODERN: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_CLARENDON_SERIFS_MODERN
    FAMILY_CLASSIFICATION_CLARENDON_SERIFS_TRADITIONAL: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_CLARENDON_SERIFS_TRADITIONAL
    FAMILY_CLASSIFICATION_CLARENDON_SERIFS_NEWSPAPER: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_CLARENDON_SERIFS_NEWSPAPER
    FAMILY_CLASSIFICATION_CLARENDON_SERIFS_STUB_SERIF: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_CLARENDON_SERIFS_STUB_SERIF
    FAMILY_CLASSIFICATION_CLARENDON_SERIFS_MONOTONE: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_CLARENDON_SERIFS_MONOTONE
    FAMILY_CLASSIFICATION_CLARENDON_SERIFS_TYPEWRITER: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_CLARENDON_SERIFS_TYPEWRITER
    FAMILY_CLASSIFICATION_CLARENDON_SERIFS_MISCELLANEOUS: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_CLARENDON_SERIFS_MISCELLANEOUS
    FAMILY_CLASSIFICATION_SLAB_SERIFS: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SLAB_SERIFS
    FAMILY_CLASSIFICATION_SLAB_SERIFS_NO_CLASSIFICATION: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SLAB_SERIFS_NO_CLASSIFICATION
    FAMILY_CLASSIFICATION_SLAB_SERIFS_MONOTONE: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SLAB_SERIFS_MONOTONE
    FAMILY_CLASSIFICATION_SLAB_SERIFS_HUMANIST: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SLAB_SERIFS_HUMANIST
    FAMILY_CLASSIFICATION_SLAB_SERIFS_GEOMETRIC: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SLAB_SERIFS_GEOMETRIC
    FAMILY_CLASSIFICATION_SLAB_SERIFS_SWISS: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SLAB_SERIFS_SWISS
    FAMILY_CLASSIFICATION_SLAB_SERIFS_TYPEWRITER: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SLAB_SERIFS_TYPEWRITER
    FAMILY_CLASSIFICATION_SLAB_SERIFS_MISCELLANEOUS: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SLAB_SERIFS_MISCELLANEOUS
    FAMILY_CLASSIFICATION_FREEFORM_SERIFS: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_FREEFORM_SERIFS
    FAMILY_CLASSIFICATION_FREEFORM_SERIFS_NO_CLASSIFICATION: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_FREEFORM_SERIFS_NO_CLASSIFICATION
    FAMILY_CLASSIFICATION_FREEFORM_SERIFS_MODERN: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_FREEFORM_SERIFS_MODERN
    FAMILY_CLASSIFICATION_FREEFORM_SERIFS_MISCELLANEOUS: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_FREEFORM_SERIFS_MISCELLANEOUS
    FAMILY_CLASSIFICATION_SANS_SERIF: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SANS_SERIF
    FAMILY_CLASSIFICATION_SANS_SERIF_NO_CLASSIFICATION: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SANS_SERIF_NO_CLASSIFICATION
    FAMILY_CLASSIFICATION_SANS_SERIF_IBM_NEO_GROTESQUE_GOTHIC: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SANS_SERIF_IBM_NEO_GROTESQUE_GOTHIC
    FAMILY_CLASSIFICATION_SANS_SERIF_HUMANIST: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SANS_SERIF_HUMANIST
    FAMILY_CLASSIFICATION_SANS_SERIF_LOW_X_ROUND_GEOMETRIC: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SANS_SERIF_LOW_X_ROUND_GEOMETRIC
    FAMILY_CLASSIFICATION_SANS_SERIF_HIGH_X_ROUND_GEOMETRIC: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SANS_SERIF_HIGH_X_ROUND_GEOMETRIC
    FAMILY_CLASSIFICATION_SANS_SERIF_NEO_GROTESQUE_GOTHIC: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SANS_SERIF_NEO_GROTESQUE_GOTHIC
    FAMILY_CLASSIFICATION_SANS_SERIF_MODIFIED_NEO_GROTESQUE_GOTHIC: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SANS_SERIF_MODIFIED_NEO_GROTESQUE_GOTHIC
    FAMILY_CLASSIFICATION_SANS_SERIF_TYPEWRITER_GOTHIC: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SANS_SERIF_TYPEWRITER_GOTHIC
    FAMILY_CLASSIFICATION_SANS_SERIF_MATRIX: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SANS_SERIF_MATRIX
    FAMILY_CLASSIFICATION_SANS_SERIF_MISCELLANEOUS: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SANS_SERIF_MISCELLANEOUS
    FAMILY_CLASSIFICATION_ORNAMENTALS: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_ORNAMENTALS
    FAMILY_CLASSIFICATION_ORNAMENTALS_NO_CLASSIFICATION: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_ORNAMENTALS_NO_CLASSIFICATION
    FAMILY_CLASSIFICATION_ORNAMENTALS_ENGRAVER: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_ORNAMENTALS_ENGRAVER
    FAMILY_CLASSIFICATION_ORNAMENTALS_BLACK_LETTER: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_ORNAMENTALS_BLACK_LETTER
    FAMILY_CLASSIFICATION_ORNAMENTALS_DECORATIVE: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_ORNAMENTALS_DECORATIVE
    FAMILY_CLASSIFICATION_ORNAMENTALS_THREE_DIMENSIONAL: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_ORNAMENTALS_THREE_DIMENSIONAL
    FAMILY_CLASSIFICATION_ORNAMENTALS_MISCELLANEOUS: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_ORNAMENTALS_MISCELLANEOUS
    FAMILY_CLASSIFICATION_SCRIPTS: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SCRIPTS
    FAMILY_CLASSIFICATION_SCRIPTS_NO_CLASSIFICATION: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SCRIPTS_NO_CLASSIFICATION
    FAMILY_CLASSIFICATION_SCRIPTS_UNCIAL: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SCRIPTS_UNCIAL
    FAMILY_CLASSIFICATION_SCRIPTS_BRUSH_JOINED: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SCRIPTS_BRUSH_JOINED
    FAMILY_CLASSIFICATION_SCRIPTS_FORMAL_JOINED: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SCRIPTS_FORMAL_JOINED
    FAMILY_CLASSIFICATION_SCRIPTS_MONOTONE_JOINED: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SCRIPTS_MONOTONE_JOINED
    FAMILY_CLASSIFICATION_SCRIPTS_CALLIGRAPHIC: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SCRIPTS_CALLIGRAPHIC
    FAMILY_CLASSIFICATION_SCRIPTS_BRUSH_UNJOINED: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SCRIPTS_BRUSH_UNJOINED
    FAMILY_CLASSIFICATION_SCRIPTS_FORMAL_UNJOINED: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SCRIPTS_FORMAL_UNJOINED
    FAMILY_CLASSIFICATION_SCRIPTS_MONOTONE_UNJOINED: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SCRIPTS_MONOTONE_UNJOINED
    FAMILY_CLASSIFICATION_SCRIPTS_MISCELLANEOUS: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SCRIPTS_MISCELLANEOUS
    FAMILY_CLASSIFICATION_SYMBOLIC: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SYMBOLIC
    FAMILY_CLASSIFICATION_SYMBOLIC_NO_CLASSIFICATION: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SYMBOLIC_NO_CLASSIFICATION
    FAMILY_CLASSIFICATION_SYMBOLIC_MIXED_SERIF: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SYMBOLIC_MIXED_SERIF
    FAMILY_CLASSIFICATION_SYMBOLIC_OLDSTYLE_SERIF: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SYMBOLIC_OLDSTYLE_SERIF
    FAMILY_CLASSIFICATION_SYMBOLIC_NEO_GROTESQUE_SANS_SERIF: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SYMBOLIC_NEO_GROTESQUE_SANS_SERIF
    FAMILY_CLASSIFICATION_SYMBOLIC_MISCELLANEOUS: dict[str, int] = _family_classification.FAMILY_CLASSIFICATION_SYMBOLIC_MISCELLANEOUS
    # fmt: on

    # Formats:
    FORMAT_OTF: str = _files.FORMAT_OTF
    FORMAT_TTF: str = _files.FORMAT_TTF
    FORMAT_WOFF: str = _files.FORMAT_WOFF
    FORMAT_WOFF2: str = _files.FORMAT_WOFF2

    _FORMATS_LIST: list[str] = _files._FORMATS_LIST

    # Names:
    NAME_COPYRIGHT_NOTICE: str = _names.NAME_COPYRIGHT_NOTICE
    NAME_FAMILY_NAME: str = _names.NAME_FAMILY_NAME
    NAME_SUBFAMILY_NAME: str = _names.NAME_SUBFAMILY_NAME
    NAME_UNIQUE_IDENTIFIER: str = _names.NAME_UNIQUE_IDENTIFIER
    NAME_FULL_NAME: str = _names.NAME_FULL_NAME
    NAME_VERSION: str = _names.NAME_VERSION
    NAME_POSTSCRIPT_NAME: str = _names.NAME_POSTSCRIPT_NAME
    NAME_TRADEMARK: str = _names.NAME_TRADEMARK
    NAME_MANUFACTURER_NAME: str = _names.NAME_MANUFACTURER_NAME
    NAME_DESIGNER: str = _names.NAME_DESIGNER
    NAME_DESCRIPTION: str = _names.NAME_DESCRIPTION
    NAME_VENDOR_URL: str = _names.NAME_VENDOR_URL
    NAME_DESIGNER_URL: str = _names.NAME_DESIGNER_URL
    NAME_LICENSE_DESCRIPTION: str = _names.NAME_LICENSE_DESCRIPTION
    NAME_LICENSE_INFO_URL: str = _names.NAME_LICENSE_INFO_URL
    NAME_RESERVED: str = _names.NAME_RESERVED
    NAME_TYPOGRAPHIC_FAMILY_NAME: str = _names.NAME_TYPOGRAPHIC_FAMILY_NAME
    NAME_TYPOGRAPHIC_SUBFAMILY_NAME: str = _names.NAME_TYPOGRAPHIC_SUBFAMILY_NAME
    NAME_COMPATIBLE_FULL: str = _names.NAME_COMPATIBLE_FULL
    NAME_SAMPLE_TEXT: str = _names.NAME_SAMPLE_TEXT
    NAME_POSTSCRIPT_CID_FINDFONT_NAME: str = _names.NAME_POSTSCRIPT_CID_FINDFONT_NAME
    NAME_WWS_FAMILY_NAME: str = _names.NAME_WWS_FAMILY_NAME
    NAME_WWS_SUBFAMILY_NAME: str = _names.NAME_WWS_SUBFAMILY_NAME
    NAME_LIGHT_BACKGROUND_PALETTE: str = _names.NAME_LIGHT_BACKGROUND_PALETTE
    NAME_DARK_BACKGROUND_PALETTE: str = _names.NAME_DARK_BACKGROUND_PALETTE
    NAME_VARIATIONS_POSTSCRIPT_NAME_PREFIX: str = (
        _names.NAME_VARIATIONS_POSTSCRIPT_NAME_PREFIX
    )

    # Style Flags:
    STYLE_FLAG_REGULAR: str = _style_flags.STYLE_FLAG_REGULAR
    STYLE_FLAG_BOLD: str = _style_flags.STYLE_FLAG_BOLD
    STYLE_FLAG_ITALIC: str = _style_flags.STYLE_FLAG_ITALIC
    STYLE_FLAG_UNDERLINE: str = _style_flags.STYLE_FLAG_UNDERLINE
    STYLE_FLAG_OUTLINE: str = _style_flags.STYLE_FLAG_OUTLINE
    STYLE_FLAG_SHADOW: str = _style_flags.STYLE_FLAG_SHADOW
    STYLE_FLAG_CONDENSED: str = _style_flags.STYLE_FLAG_CONDENSED
    STYLE_FLAG_EXTENDED: str = _style_flags.STYLE_FLAG_EXTENDED

    # Vertical Metrics:
    VERTICAL_METRIC_UNITS_PER_EM: str = _metrics.VERTICAL_METRIC_UNITS_PER_EM
    VERTICAL_METRIC_Y_MAX: str = _metrics.VERTICAL_METRIC_Y_MAX
    VERTICAL_METRIC_Y_MIN: str = _metrics.VERTICAL_METRIC_Y_MIN
    VERTICAL_METRIC_ASCENT: str = _metrics.VERTICAL_METRIC_ASCENT
    VERTICAL_METRIC_DESCENT: str = _metrics.VERTICAL_METRIC_DESCENT
    VERTICAL_METRIC_LINE_GAP: str = _metrics.VERTICAL_METRIC_LINE_GAP
    VERTICAL_METRIC_TYPO_ASCENDER: str = _metrics.VERTICAL_METRIC_TYPO_ASCENDER
    VERTICAL_METRIC_TYPO_DESCENDER: str = _metrics.VERTICAL_METRIC_TYPO_DESCENDER
    VERTICAL_METRIC_TYPO_LINE_GAP: str = _metrics.VERTICAL_METRIC_TYPO_LINE_GAP
    VERTICAL_METRIC_CAP_HEIGHT: str = _metrics.VERTICAL_METRIC_CAP_HEIGHT
    VERTICAL_METRIC_X_HEIGHT: str = _metrics.VERTICAL_METRIC_X_HEIGHT
    VERTICAL_METRIC_WIN_ASCENT: str = _metrics.VERTICAL_METRIC_WIN_ASCENT
    VERTICAL_METRIC_WIN_DESCENT: str = _metrics.VERTICAL_METRIC_WIN_DESCENT
    VERTICAL_METRIC_USE_TYPO_METRICS: str = _metrics.VERTICAL_METRIC_USE_TYPO_METRICS

    # Weights:
    WEIGHT_EXTRA_THIN: str = _metrics.WEIGHT_EXTRA_THIN
    WEIGHT_THIN: str = _metrics.WEIGHT_THIN
    WEIGHT_EXTRA_LIGHT: str = _metrics.WEIGHT_EXTRA_LIGHT
    WEIGHT_LIGHT: str = _metrics.WEIGHT_LIGHT
    WEIGHT_REGULAR: str = _metrics.WEIGHT_REGULAR
    WEIGHT_BOOK: str = _metrics.WEIGHT_BOOK
    WEIGHT_MEDIUM: str = _metrics.WEIGHT_MEDIUM
    WEIGHT_SEMI_BOLD: str = _metrics.WEIGHT_SEMI_BOLD
    WEIGHT_BOLD: str = _metrics.WEIGHT_BOLD
    WEIGHT_EXTRA_BOLD: str = _metrics.WEIGHT_EXTRA_BOLD
    WEIGHT_BLACK: str = _metrics.WEIGHT_BLACK
    WEIGHT_EXTRA_BLACK: str = _metrics.WEIGHT_EXTRA_BLACK

    # Widths:
    WIDTH_ULTRA_CONDENSED: str = _metrics.WIDTH_ULTRA_CONDENSED
    WIDTH_EXTRA_CONDENSED: str = _metrics.WIDTH_EXTRA_CONDENSED
    WIDTH_CONDENSED: str = _metrics.WIDTH_CONDENSED
    WIDTH_SEMI_CONDENSED: str = _metrics.WIDTH_SEMI_CONDENSED
    WIDTH_MEDIUM: str = _metrics.WIDTH_MEDIUM
    WIDTH_SEMI_EXPANDED: str = _metrics.WIDTH_SEMI_EXPANDED
    WIDTH_EXPANDED: str = _metrics.WIDTH_EXPANDED
    WIDTH_EXTRA_EXPANDED: str = _metrics.WIDTH_EXTRA_EXPANDED
    WIDTH_ULTRA_EXPANDED: str = _metrics.WIDTH_ULTRA_EXPANDED

    def __init__(
        self,
        filepath: str | Path | IO[Any] | TTFont | Font,
        **kwargs: Any,
    ) -> None:
        """
        Constructs a new Font instance loading a font file from the given filepath.

        :param filepath: The filepath from which to load the font
        :type filepath: string or file object or TTFont or Font

        :raises ValueError: if the filepath is not a valid font
        """
        super().__init__()

        self._filepath: str | Path | None = None
        self._fileobject: IO[Any] | None = None
        self._ttfont: TTFont | None = None
        self._kwargs: dict[str, Any] = {}

        if isinstance(filepath, (Path, str)):
            self._init_with_filepath(str(filepath), **kwargs)
        elif hasattr(filepath, "read"):
            self._init_with_fileobject(cast(IO[Any], filepath), **kwargs)
        elif isinstance(filepath, Font):
            self._init_with_font(filepath, **kwargs)
        elif isinstance(filepath, TTFont):
            self._init_with_ttfont(filepath, **kwargs)
        else:
            filepath_type = type(filepath).__name__
            raise ArgumentError(
                "Invalid filepath type: "
                "expected str or pathlib.Path or file object or TTFont or Font, "
                f"found '{filepath_type}'."
            )

    def _init_with_filepath(
        self,
        filepath: str | Path,
        **kwargs: Any,
    ) -> None:
        try:
            self._filepath = filepath
            self._kwargs = kwargs
            self._ttfont = TTFont(self._filepath, **kwargs)

        except TTLibError as error:
            raise ArgumentError(f"Invalid font at filepath: '{filepath}'.") from error

    def _init_with_fileobject(
        self,
        fileobject: IO[Any],
        **kwargs: Any,
    ) -> None:
        try:
            self._fileobject = fileobject
            self._kwargs = kwargs
            self._ttfont = TTFont(self._fileobject, **kwargs)

        except TTLibError as error:
            raise ArgumentError(
                f"Invalid font at fileobject: '{fileobject}'."
            ) from error

    def _init_with_font(
        self,
        font: Font,
        **kwargs: Any,
    ) -> None:
        self._init_with_ttfont(font.get_ttfont())

    def _init_with_ttfont(
        self,
        ttfont: TTFont,
        **kwargs: Any,
    ) -> None:
        self._fileobject = BytesIO()
        ttfont.save(self._fileobject)
        self._fileobject.seek(0)
        self._ttfont = TTFont(self._fileobject, **kwargs)
        self._kwargs = kwargs

    def __enter__(
        self,
    ) -> Font:
        return self

    def __exit__(  # type: ignore
        self,
        e_type,
        e_value,
        e_traceback,
    ) -> None:
        self.close()

    def clone(
        self,
    ) -> Font:
        """
        Creates a new Font instance with the current in-memory state,
        including any modifications made to the current instance.
        """
        font = self.get_ttfont()
        font_clone = Font(font, **self._kwargs)
        font_clone._filepath = self._filepath
        return font_clone

    def close(
        self,
    ) -> None:
        """
        Close the wrapped TTFont instance.
        After closing, any operation on the font raises ClosedFontError,
        closing an already closed font does nothing.
        """
        # TTFont.close() is idempotent (it closes the reader and sets it to None)
        if self._ttfont is not None:
            self._ttfont.close()

    @classmethod
    def from_collection(
        cls,
        filepath: str | Path,
        **kwargs: Any,
    ) -> list[Font]:
        """
        Gets a list of Font objects from a font collection file (.ttc / .otc)

        :param filepath: The filepath
        :type filepath: str or pathlib.Path

        :returns: A list of Font objects.
        :rtype: list
        """
        filepath = str(filepath)
        fonts = []
        with TTCollection(filepath) as font_collection:
            fonts = [cls(font, **kwargs) for font in font_collection]
        return fonts

    def get_characters(
        self,
        *,
        ignore_blank: bool = False,
    ) -> Generator[dict[str, Any]]:
        """
        Gets the font characters.

        :param ignore_blank: If True, characters without contours will not be returned.
        :type ignore_blank: bool

        :returns: The characters.
        :rtype: generator of dicts

        :raises DataError: If it's not possible to find the 'best' unicode cmap dict.
        """
        ttfont = self.get_ttfont()
        return _unicode.get_characters(ttfont, ignore_blank=ignore_blank)

    def get_characters_count(
        self,
        *,
        ignore_blank: bool = False,
    ) -> int:
        """
        Gets the font characters count.

        :param ignore_blank: If True, characters without contours will not be counted.
        :type ignore_blank: bool

        :returns: The characters count.
        :rtype: int
        """
        ttfont = self.get_ttfont()
        return _unicode.get_characters_count(ttfont, ignore_blank=ignore_blank)

    def get_family_classification(
        self,
    ) -> dict[str, Any] | None:
        """
        Gets the font family classification info reading
        the sFamilyClass field from the OS/2 table.
        If the OS/2 table is not available None is returned.

        :returns: A dictionary containing the font family classification info, e.g.
            {
                "full_name": "Sans Serif / Neo-grotesque Gothic",
                "class_id": 8,
                "class_name": "Sans Serif",
                "subclass_id": 5,
                "subclass_name": "Neo-grotesque Gothic",
            }
        :rtype: dict
        """
        ttfont = self.get_ttfont()
        return _family_classification.get_family_classification(ttfont)

    def get_family_name(
        self,
    ) -> str:
        """
        Gets the family name reading the name records with priority order (16, 21, 1).

        :returns: The font family name.
        :rtype: str
        """
        ttfont = self.get_ttfont()
        return _names.get_family_name(ttfont)

    def get_features(
        self,
    ) -> list[dict[str, Any]]:
        """
        Gets the font opentype features.

        :returns: The features list.
        :rtype: list of dict
        """
        ttfont = self.get_ttfont()
        return _features.get_features(ttfont)

    def get_features_tags(
        self,
    ) -> list[str]:
        """
        Gets the font opentype features tags.

        :returns: The features tags list.
        :rtype: list of str
        """
        ttfont = self.get_ttfont()
        return _features.get_features_tags(ttfont)

    def get_filename(
        self,
        *,
        variable_suffix: str = "",
        variable_axes_tags: bool = True,
        variable_axes_values: bool = False,
    ) -> str:
        """
        Gets the filename to use for saving the font to file-system.

        :param variable_suffix: The variable suffix, default empty string (no suffix).
            Suffixes like 'Variable' or 'VF' or any other are not recommended
            per Google Fonts naming convention. Pass a custom suffix only if needed,
            e.g. variable_suffix='Variable' -> 'FamilyName-Variable[wght].ttf'.
        :type variable_suffix: str
        :param variable_axes_tags: The variable axes tags flag,
            if True, the axes tags will be appended, eg '[wdth,wght]'
        :type variable_axes_tags: bool
        :param variable_axes_values: The variable axes values flag,
            if True, each axis values will be appended, eg '[wdth(75,100,125),wght(100,400,900)]'
        :type variable_axes_values: bool

        :returns: The filename.
        :rtype: str
        """
        ttfont = self.get_ttfont()
        return _files.get_filename(
            ttfont,
            variable_suffix=variable_suffix,
            variable_axes_tags=variable_axes_tags,
            variable_axes_values=variable_axes_values,
        )

    def get_fingerprint(  # type: ignore
        self,
        *,
        text: str = "",
    ):
        """
        Gets the font fingerprint: an hash calculated from an image representation of the font.
        Changing the text option affects the returned fingerprint.

        :param text: The text used for generating the fingerprint,
        default value: "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789".
        :type text: str

        :returns: The fingerprint hash.
        :rtype: imagehash.ImageHash
        """
        ttfont = self.get_ttfont()
        return _fingerprint.get_fingerprint(ttfont, text=text)

    def get_fingerprint_match(  # type: ignore
        self,
        other: Font | str,
        *,
        tolerance: int = 10,
        text: str = "",
    ):
        """
        Gets the fingerprint match between this font and another one.
        by checking if their fingerprints are equal (difference <= tolerance).

        :param other: The other font, can be either a filepath or a Font instance.
        :type other: str or Font
        :param tolerance: The diff tolerance, default 3.
        :type tolerance: int
        :param text: The text used for generating the fingerprint,
        default value: "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789".
        :type text: str

        :returns: A tuple containing the match info (match, diff, hash, other_hash).
        :rtype: tuple
        """
        other_font = None
        if isinstance(other, str):
            other_font = Font(other)
        elif isinstance(other, Font):
            other_font = other
        else:
            other_type = type(other).__name__
            raise ArgumentError(
                "Invalid other filepath/font: expected str or Font instance, "
                f"found '{other_type}'."
            )
        return _fingerprint.get_fingerprint_match(
            self.get_ttfont(),
            other_font.get_ttfont(),
            tolerance=tolerance,
            text=text,
        )

    def get_format(
        self,
        *,
        ignore_flavor: bool = False,
    ) -> str:
        """
        Gets the font format: otf, ttf, woff, woff2.

        :param ignore_flavor: If True, the original format without compression will be returned.
        :type ignore_flavor: bool

        :returns: The format.
        :rtype: str
        """
        ttfont = self.get_ttfont()
        return _files.get_format(ttfont, ignore_flavor=ignore_flavor)

    def get_glyphs(
        self,
    ) -> Generator[dict[str, Any]]:
        """
        Gets the font glyphs and their own composition.

        :returns: The glyphs.
        :rtype: generator of dicts
        """
        ttfont = self.get_ttfont()
        return _glyphs.get_glyphs(ttfont)

    def get_glyphs_count(
        self,
    ) -> int:
        """
        Gets the font glyphs count.

        :returns: The glyphs count.
        :rtype: int
        """
        ttfont = self.get_ttfont()
        return _glyphs.get_glyphs_count(ttfont)

    def get_image(  # type: ignore
        self,
        *,
        text: str,
        size: int,
        color: tuple[int, int, int, int] = (0, 0, 0, 255),
        background_color: tuple[int, int, int, int] = (255, 255, 255, 255),
        language: str | None = None,
        direction: str | None = None,
        features: list[str] | None = None,
    ):
        """
        Gets an image representation of the font rendering
        some text using the given options.
        The language, direction and features options require
        the raqm layout engine of Pillow (libraqm), which also needs
        the FriBiDi library installed on the system.
        The lines of a multiline text are aligned to the right only
        if direction is "rtl", otherwise to the left.
        An empty language, direction or features ("" or [])
        is the same as None.

        :param text: The text rendered in the image
        :type text: str
        :param size: The font size
        :type size: int
        :param color: The text color
        :type color: tuple
        :param background_color: The background color
        :type background_color: tuple
        :param language: The language of the text as a BCP 47 tag (eg. "ur",
            "sr-Latn", case-insensitive), it applies the localized forms of the font
        :type language: str or None
        :param direction: The direction of the text ("ltr", "rtl" or "ttb",
            case-insensitive), if None it is detected from the text
        :type direction: str or None
        :param features: The OpenType features to turn on or off, as a list
            of feature tags: a tag turns on a feature that is off by default
            (eg. "ss01", "dlig"), a tag prefixed with "-" turns off a feature
            that is on by default (eg. "-liga", "-kern"), the other features
            keep their default state; the tags are case-sensitive, as in the font
            (the registered features are lowercase)
        :type features: list of str or None

        :returns: The image.
        :rtype: PIL.Image

        :raises ArgumentError: If language, direction or features are not valid,
            or if language, direction or features are set and the raqm
            layout engine of Pillow is not available.
        :raises ValueError: If features has an invalid tag (from Pillow).
        """
        ttfont = self.get_ttfont()
        return _render.get_image(
            ttfont,
            text=text,
            size=size,
            color=color,
            background_color=background_color,
            language=language,
            direction=direction,
            features=features,
        )

    def get_italic_angle(
        self,
    ) -> dict[str, Any] | None:
        """
        Gets the font italic angle.

        :returns: The angle value including backslant, italic and roman flags.
        :rtype: dict or None
        """
        ttfont = self.get_ttfont()
        return _metrics.get_italic_angle(ttfont)

    def get_name(
        self,
        key: str,
    ) -> str | None:
        """
        Gets the name by its identifier from the font name table.

        :param key: The name id or key (eg. 'family_name')
        :type key: int or str

        :returns: The name.
        :rtype: str or None

        :raises KeyError: if the key is not a valid name key/id
        """
        ttfont = self.get_ttfont()
        return _names.get_name(ttfont, key)

    def get_name_records(
        self,
        key: int | str,
    ) -> list[dict[str, Any]]:
        """
        Gets all the decodable records of the name by its identifier from the
        font name table, of every platform, encoding and language.
        Each record has value, language (BCP 47 tag, "" if unknown),
        platform_id, encoding_id and language_id.
        The records that can't be decoded are skipped, the records
        of an unknown encoding are decoded as ASCII.

        :param key: The name id or key (eg. 'family_name')
        :type key: int or str

        :returns: The name records.
        :rtype: list of dicts

        :raises KeyError: if the key is not a valid name key/id
        """
        ttfont = self.get_ttfont()
        return _names.get_name_records(ttfont, key)

    def get_names(
        self,
    ) -> dict[str, Any]:
        """
        Gets the names records mapped by their property name.

        :returns: The names.
        :rtype: dict
        """
        ttfont = self.get_ttfont()
        return _names.get_names(ttfont)

    def get_tables_tags(
        self,
        *,
        include_unknown: bool = True,
    ) -> list[str]:
        """
        Gets the table tags present in the font.
        Unknown tables are the ones not defined by the OpenType specification
        or by the Apple TrueType Reference Manual, eg. custom tables or tables
        stored by font editors / tools (eg. VTT "TSI0"..."TSI5", FontForge "FFTM").

        :param include_unknown: If False, unknown tables are excluded.
        :type include_unknown: bool

        :returns: The list of table tags.
        :rtype: list[str]
        """
        ttfont = self.get_ttfont()
        return _tables.get_tables_tags(ttfont, include_unknown=include_unknown)

    def get_tables(
        self,
        *,
        include_unknown: bool = True,
    ) -> list[dict[str, Any]]:
        """
        Gets the table metadata present in the font.
        Unknown tables are the ones not defined by the OpenType specification
        or by the Apple TrueType Reference Manual, their name is their tag.
        The length is the uncompressed table length (also for woff/woff2 fonts),
        the offset is the position of the table data in the loaded font file,
        it's None for woff2 fonts because tables are stored in a single
        compressed stream and have no individual offset in the file.
        Both length and offset are read from the originally loaded font file,
        so they will be None for tables added in-memory that haven't been saved.

        :param include_unknown: If False, unknown tables are excluded.
        :type include_unknown: bool

        :returns: The list of table metadata dicts.
        :rtype: list[dict]
        """
        ttfont = self.get_ttfont()
        return _tables.get_tables(ttfont, include_unknown=include_unknown)

    def get_style_flag(
        self,
        key: str,
    ) -> bool:
        """
        Gets the style flag reading OS/2 and macStyle tables.

        :param key: The key
        :type key: string

        :returns: The style flag.
        :rtype: bool
        """
        ttfont = self.get_ttfont()
        return _style_flags.get_style_flag(ttfont, key)

    def get_style_flags(
        self,
    ) -> dict[str, bool]:
        """
        Gets the style flags reading OS/2 and macStyle tables.

        :returns: The dict representing the style flags.
        :rtype: dict
        """
        ttfont = self.get_ttfont()
        return _style_flags.get_style_flags(ttfont)

    def get_embedding_permissions(
        self,
    ) -> dict[str, bool]:
        """
        Gets the embedding permissions from the OS/2 fsType field.
        "installable" is True only when none of "restricted", "preview_and_print"
        and "editable" is set, since they are mutually exclusive usage permissions.

        :returns: A dictionary representing the embedding permission flags.
        :rtype: dict
        """
        ttfont = self.get_ttfont()
        return _embedding_permissions.get_embedding_permissions(ttfont)

    def get_style_name(
        self,
    ) -> str:
        """
        Gets the style name reading the name records with priority order (17, 22, 2).

        :returns: The font style name.
        :rtype: str
        """
        ttfont = self.get_ttfont()
        return _names.get_style_name(ttfont)

    def get_supported_languages(
        self,
        *,
        coverage_threshold: float = 1.0,
    ) -> list[dict[str, Any]]:
        """
        Gets the languages supported by the font and their coverage.
        Only languages with coverage >= coverage_threshold
        (0.0 <= coverage_threshold <= 1.0) will be returned.
        The coverage is the ratio of the base characters of the language
        (as defined by the Google Fonts languages dataset) available in the font.

        :param coverage_threshold: The minumum required coverage for a language to be returned.
        :type coverage_threshold: float

        :returns: The list of supported languages.
        :rtype: list of dicts

        :raises DataError: If it's not possible to find the 'best' unicode cmap dict.
        """
        ttfont = self.get_ttfont()
        return _support.get_supported_languages(
            ttfont,
            coverage_threshold=coverage_threshold,
        )

    def get_supported_writing_systems(
        self,
        *,
        coverage_threshold: float = 1.0,
        include_uncommon: bool = True,
        prioritize_common: bool = True,
    ) -> list[dict[str, Any]]:
        """
        Gets the writing systems supported by the font and their coverage.
        A writing system is supported if at least one of its languages is supported,
        the coverage is the ratio of the base characters of all its languages
        (as defined by the Google Fonts languages dataset) available in the font.

        :param coverage_threshold: The minumum required coverage for a language to be
            considered supported.
        :type coverage_threshold: float
        :param include_uncommon: If False, only the most common writing systems
            are returned.
        :type include_uncommon: bool
        :param prioritize_common: If True, the most common writing systems are returned
            first in a predefined order, otherwise all of them are sorted by name.
        :type prioritize_common: bool

        :returns: The list of supported writing systems.
        :rtype: list of dicts

        :raises DataError: If it's not possible to find the 'best' unicode cmap dict.
        """
        ttfont = self.get_ttfont()
        return _support.get_supported_writing_systems(
            ttfont,
            coverage_threshold=coverage_threshold,
            include_uncommon=include_uncommon,
            prioritize_common=prioritize_common,
        )

    def get_svg(
        self,
        *,
        text: str,
        size: int,
    ) -> str:
        """
        Gets an SVG representation of the font rendering
        some text using the given options.

        :param text: The text to be rendered as SVG paths.
        :type text: str
        :param size: The size of the font to be used for rendering the text, in points.
        :type size: int

        :returns: An SVG string that represents the rendered text.
        :rtype: str

        :raises DataError: If it's not possible to find the 'best' unicode cmap dict.
        """
        ttfont = self.get_ttfont()
        return _render.get_svg(ttfont, text=text, size=size)

    def get_ttfont(
        self,
    ) -> TTFont:
        """
        Gets the wrapped TTFont instance.

        :returns: The TTFont instance.
        :rtype: TTFont

        :raises ClosedFontError: If the font has been closed.
        """
        # all the font operations get the TTFont instance through this method,
        # the TTFont can also be closed directly (bypassing this instance):
        # when closed, fontTools sets its reader to None
        if self._ttfont is None or self._ttfont.reader is None:
            raise ClosedFontError("Invalid operation, the font is closed.")
        return self._ttfont

    def get_unicode_block_by_name(
        self,
        name: str,
    ) -> dict[str, Any] | None:
        """
        Gets the unicode block by name (name is case-insensitive and ignores "-").

        :param name: The name
        :type name: str

        :returns: The unicode block dict if the name is valid, None otherwise.
        :rtype: dict or None
        """
        ttfont = self.get_ttfont()
        return _unicode.get_unicode_block_by_name(ttfont, name)

    def get_unicode_blocks(
        self,
        *,
        coverage_threshold: float = 0.00001,
    ) -> list[dict[str, Any]]:
        """
        Gets the unicode blocks and their coverage.
        Only blocks with coverage >= coverage_threshold
        (0.0 <= coverage_threshold <= 1.0) will be returned.

        :param coverage_threshold: The minumum required coverage for a block to be returned.
        :type coverage_threshold: float

        :returns: The list of unicode blocks.
        :rtype: list of dicts
        """
        ttfont = self.get_ttfont()
        return _unicode.get_unicode_blocks(
            ttfont,
            coverage_threshold=coverage_threshold,
        )

    def get_unicode_script_by_name(
        self,
        name: str,
    ) -> dict[str, Any] | None:
        """
        Gets the unicode script by name/tag (name/tag is case-insensitive and ignores "-").

        :param name: The name
        :type name: str

        :returns: The unicode script dict if the name/tag is valid, None otherwise.
        :rtype: dict or None
        """
        ttfont = self.get_ttfont()
        return _unicode.get_unicode_script_by_name(ttfont, name)

    def get_unicode_scripts(
        self,
        *,
        coverage_threshold: float = 0.00001,
    ) -> list[dict[str, Any]]:
        """
        Gets the unicode scripts and their coverage.
        Only scripts with coverage >= coverage_threshold
        (0.0 <= coverage_threshold <= 1.0) will be returned.

        :param coverage_threshold: The minumum required coverage for a script to be returned.
        :type coverage_threshold: float

        :returns: The list of unicode scripts.
        :rtype: list of dicts
        """
        ttfont = self.get_ttfont()
        return _unicode.get_unicode_scripts(
            ttfont,
            coverage_threshold=coverage_threshold,
        )

    def get_variable_axes(
        self,
        *,
        sort: bool = False,
        include_hidden: bool = True,
    ) -> list[dict[str, Any]] | None:
        """
        Gets the font variable axes.
        The axis name is read from the name table (fvar axisNameID), with the
        registered axis name as fallback.
        Each axis has a "hidden" key, True when the fvar flags mark it as hidden
        from user interfaces.

        :param sort: If True, axes are sorted following the Google Fonts naming convention:
            uppercase custom axes first, then lowercase standard axes, each group alphabetical.
        :type sort: bool
        :param include_hidden: If False, the hidden axes are skipped.
        :type include_hidden: bool

        :returns: The list of axes if the font is a variable font otherwise None.
        :rtype: list of dict or None
        """
        ttfont = self.get_ttfont()
        return _variable.get_variable_axes(
            ttfont,
            sort=sort,
            include_hidden=include_hidden,
        )

    def get_variable_axis_by_tag(
        self,
        tag: str,
    ) -> dict[str, Any] | None:
        """
        Gets a variable axis by tag.
        The axis has a "hidden" key, True when the fvar flags mark it as hidden
        from user interfaces.

        :param tag: The tag
        :type tag: string

        :returns: The variable axis by tag.
        :rtype: dict or None
        """
        ttfont = self.get_ttfont()
        return _variable.get_variable_axis_by_tag(ttfont, tag)

    def get_variable_axes_tags(
        self,
    ) -> list[str] | None:
        """
        Gets the variable axes tags.

        :returns: The variable axis tags.
        :rtype: list or None
        """
        ttfont = self.get_ttfont()
        return _variable.get_variable_axes_tags(ttfont)

    def get_variable_instances(
        self,
    ) -> list[dict[str, Any]] | None:
        """
        Gets the variable instances.

        :returns: The list of instances if the font is a variable font otherwise None.
        :rtype: list of dict or None
        """
        ttfont = self.get_ttfont()
        return _variable.get_variable_instances(ttfont)

    def get_variable_instance_by_style_name(
        self,
        style_name: str,
    ) -> dict[str, Any] | None:
        """
        Gets the variable instance by style name, eg. style_name = 'Bold'

        :param style_name: The style name
        :type style_name: str

        :returns: The variable instance matching the given style name.
        :rtype: dict or None
        """
        ttfont = self.get_ttfont()
        return _variable.get_variable_instance_by_style_name(ttfont, style_name)

    def get_variable_instance_closest_to_coordinates(
        self,
        coordinates: dict[str, Any],
    ) -> dict[str, Any] | None:
        """
        Gets the variable instance closest to coordinates.
        eg. coordinates = {'wght': 1000, 'slnt': 815, 'wdth': 775}
        If coordinates do not specify some axes, axes default value is used for lookup.

        :param coordinates: The coordinates
        :type coordinates: dict

        :returns: The variable instance closest to coordinates.
        :rtype: dict or None
        """
        ttfont = self.get_ttfont()
        return _variable.get_variable_instance_closest_to_coordinates(
            ttfont, coordinates
        )

    def get_vendor(
        self,
    ) -> dict[str, Any] | None:
        """
        Gets the font vendor info reading the achVendID field from the OS/2 table
        and looking it up in the vendors registered by Microsoft.
        If the OS/2 table is not available None is returned.

        :returns: A dictionary containing the font vendor info, e.g.
            {
                "id": "ADBE",
                "id_is_software_default": False,
                "name": "Adobe",
                "url": "http://www.adobe.com/type/",
                "registered": True,
            }
            "id_is_software_default" is True if the id is the default
            written by a font software, eg. "UKWN".
        :rtype: dict or None
        """
        ttfont = self.get_ttfont()
        return _vendor.get_vendor(ttfont)

    def get_version(
        self,
        *,
        use_head_revision: bool = True,
        use_name_record: bool = True,
    ) -> float:
        """
        Gets the font version reading it from head.fontRevision
        and from the version name record (name id 5) parsed value,
        eg. "Version 1.015;git-0a5106e0b" -> 1.015: the highest of the two
        (a tool can update only one of them), or the only one that can be read.

        :param use_head_revision: If True, the head.fontRevision value is used (if set).
        :type use_head_revision: bool
        :param use_name_record: If True, the version name record value is used (if valid).
        :type use_name_record: bool

        :returns: The font version value, 0.0 if the version cannot be read.
        :rtype: float

        :raises ArgumentError: If both options are False.
        """
        ttfont = self.get_ttfont()
        return _version.get_version(
            ttfont,
            use_head_revision=use_head_revision,
            use_name_record=use_name_record,
        )

    def get_version_formatted(
        self,
        *,
        use_head_revision: bool = True,
        use_name_record: bool = True,
        prefix: str = "v",
    ) -> str:
        """
        Gets the font version formatted using the version name record convention,
        with the given prefix and a minimum of 3 decimal digits, eg. "v1.015".

        :param use_head_revision: If True, the head.fontRevision value is used (if set).
        :type use_head_revision: bool
        :param use_name_record: If True, the version name record value is used (if valid).
        :type use_name_record: bool
        :param prefix: The prefix to prepend to the version value.
        :type prefix: str

        :returns: The formatted font version value, eg. "v0.000" if the version cannot be read.
        :rtype: str

        :raises ArgumentError: If both source options are False.
        """
        ttfont = self.get_ttfont()
        return _version.get_version_formatted(
            ttfont,
            use_head_revision=use_head_revision,
            use_name_record=use_name_record,
            prefix=prefix,
        )

    def get_vertical_metrics(
        self,
    ) -> dict[str, Any]:
        """
        Gets the font vertical metrics.

        :returns: A dictionary containing the following vertical metrics:
            "units_per_em", "y_max", "y_min", "ascent", "descent", "line_gap",
            "typo_ascender", "typo_descender", "typo_line_gap", "cap_height", "x_height",
            "win_ascent", "win_descent", "use_typo_metrics" (the USE_TYPO_METRICS
            flag of OS/2.fsSelection, defined from OS/2 version 4, read as it is,
            False without the OS/2 table)
        :rtype: dict
        """
        ttfont = self.get_ttfont()
        return _metrics.get_vertical_metrics(ttfont)

    def get_weight(
        self,
    ) -> dict[str, Any] | None:
        """
        Gets the font weight value and name.

        :returns: The weight name and value.
        :rtype: dict or None
        """
        ttfont = self.get_ttfont()
        return _metrics.get_weight(ttfont)

    def get_width(
        self,
    ) -> dict[str, Any] | None:
        """
        Gets the font width value and name.

        :returns: The width name and value.
        :rtype: dict or None
        """
        ttfont = self.get_ttfont()
        return _metrics.get_width(ttfont)

    def is_bitmap(
        self,
    ) -> bool:
        """
        Determines if the font is a bitmap font: glyphs are stored only as
        monochrome bitmaps (EBDT/EBLC or Apple bdat/bloc tables), without outlines.
        Color bitmap fonts (eg. emoji fonts with CBDT/CBLC or sbix tables)
        are not considered bitmap fonts.

        :returns: True if bitmap font, False otherwise.
        :rtype: bool
        """
        ttfont = self.get_ttfont()
        return _bitmap.is_bitmap(ttfont)

    def is_color(
        self,
    ) -> bool:
        """
        Determines if the font is a color font.

        :returns: True if color font, False otherwise.
        :rtype: bool
        """
        ttfont = self.get_ttfont()
        return _color.is_color(ttfont)

    def is_monospace(
        self,
        threshold: float = 0.8,
    ) -> bool:
        """
        Determines if the font is a monospace font (same criteria used by Fontbakery):
        if the font covers at least 80% of the printable ascii characters, at least
        threshold of their glyphs must have the same width, otherwise the glyphs of
        the characters (excluding marks) must have at most 2 different widths
        (eg. cjk monospace fonts with half-width and full-width characters).
        Zero-width glyphs are ignored.

        :param threshold: The threshold (0.0 <= n <= 1.0) of printable ascii characters glyphs with the same width to consider the font as monospace.
        :type threshold: float

        :returns: True if monospace font, False otherwise.
        :rtype: bool
        """
        ttfont = self.get_ttfont()
        return _monospace.is_monospace(ttfont, threshold=threshold)

    def is_pixel(
        self,
        threshold: float = 0.9,
    ) -> bool:
        """
        Determines if the font is a pixel font: glyphs outlines are drawn
        with pixels (square or rectangular) aligned to a grid
        (horizontal / vertical segments only).
        The check is done on the A-Z, a-z and 0-9 glyphs, or if the font has none
        of them, on the first 50 glyphs (by codepoint) that are not punctuation,
        glyphs without outlines (eg. space) are ignored.
        Bitmap fonts (without outlines) are not considered pixel fonts.

        :param threshold: The threshold (0.0 <= n <= 1.0) of glyphs drawn with pixels to consider the font as pixel font.
        :type threshold: float

        :returns: True if pixel font, False otherwise.
        :rtype: bool
        """
        ttfont = self.get_ttfont()
        return _pixel.is_pixel(ttfont, threshold=threshold)

    def is_static(
        self,
    ) -> bool:
        """
        Determines if the font is a static font.

        :returns: True if static font, False otherwise.
        :rtype: bool
        """
        return not self.is_variable()

    def is_variable(
        self,
    ) -> bool:
        """
        Determines if the font is a variable font.

        :returns: True if variable font, False otherwise.
        :rtype: bool
        """
        ttfont = self.get_ttfont()
        return _variable.is_variable(ttfont)

    def rename(
        self,
        *,
        family_name: str = "",
        style_name: str = "",
        update_style_flags: bool = True,
    ) -> None:
        """
        Renames the font names records (1, 2, 4, 6, 16, 17) according to
        the given family_name and style_name (subfamily_name).
        The names records (18, 25), the fvar named instances PostScript names
        and the CFF table names are updated too, only if already defined.

        If family_name is not defined it will be auto-detected.
        If style_name is not defined it will be auto-detected.

        :param family_name: The family name
        :type family_name: str
        :param style_name: The style name
        :type style_name: str
        :param update_style_flags: if True the style flags will be updated by subfamily name
        :type update_style_flags: bool

        :raises ValueError: if the computed PostScript-name is longer than 63 characters.
        :return: None
        """
        ttfont = self.get_ttfont()
        _names.rename(ttfont, family_name=family_name, style_name=style_name)

        if update_style_flags:
            self.set_style_flags_by_subfamily_name()

    def rename_variable_instances(
        self,
        *,
        family_name: str = "",
        style_names: dict[str, str] | None = None,
        update_style_flags: bool = True,
    ) -> None:
        """
        Renames the named instances of the variable font.

        The family_name replaces the family part of the instances PostScript names
        (and of the variations PostScript name prefix, if defined).
        The style_names replace the instances style names and the style part
        of their PostScript names. The axes names are unchanged.
        The default instance style name must match the font style name,
        so renaming it renames the font style too.

        If family_name is not defined it will be auto-detected.

        :param family_name: The family name
        :type family_name: str
        :param style_names: The new style names mapped by the old ones (case-insensitive),
            eg. {"Thin": "Hairline"}
        :type style_names: dict or None
        :param update_style_flags: if True the style flags will be updated by subfamily name
            (only if the default instance style name is renamed)
        :type update_style_flags: bool

        :raises VariableFontRequiredError: if the font is not a variable font.
        :return: None
        """
        ttfont = self.get_ttfont()
        style_name = self.get_style_name()
        _names.rename_variable_instances(
            ttfont,
            family_name=family_name,
            style_names=style_names,
        )

        if update_style_flags and self.get_style_name() != style_name:
            self.set_style_flags_by_subfamily_name()

    def sanitize(
        self,
        *,
        strict: bool = True,
    ) -> None:
        """
        Sanitize the font file using OpenType Sanitizer.
        https://github.com/googlefonts/ots-python

        :param strict: If True (default), raises an exception even on sanitizer warnings.
            If False, only raises an exception on sanitizer failure (non-zero exit code).
        :type strict: bool

        :raises Exception: If the OpenType Sanitizer reports an error during the sanitization process.
        :return: None

        :note: Uses OpenType Sanitizer (ots) to sanitize the font file.
            Saves the font to a temporary directory and invokes the sanitizer on the saved file.
            If `strict` is True (default), treats sanitizer warnings as errors.
            If `strict` is False, only checks for sanitizer errors.
        """
        ttfont = self.get_ttfont()
        _sanitize.sanitize(ttfont, strict=strict)

    def save(
        self,
        filepath: str | Path | None = None,
        *,
        overwrite: bool = False,
    ) -> str:
        """
        Saves the font at filepath.

        :param filepath: The filepath, if None the source filepath will be used
        :type filepath: str or None
        :param overwrite: The overwrite, if True the source font file can be overwritten
        :type overwrite: bool

        :returns: The filepath where the font has been saved to.
        :rtype: str

        :raises ValueError: If the filepath is the same of the source font
        and overwrite is not allowed.

        :raises ValueError: If the font was created from a file object, and filepath is
        not specififed.
        """
        if not filepath and not self._filepath:
            raise ArgumentError(
                "Font doesn't have a filepath. Please specify a filepath to save to."
            )

        if filepath is None:
            filepath = self._filepath

        filepath = str(filepath)
        filepath_is_dir = fsutil.is_dir(filepath) or filepath.endswith(os.sep)
        filepath_is_font_file = (
            fsutil.get_file_extension(filepath) in self._FORMATS_LIST
        )
        if filepath_is_dir or not filepath_is_font_file:
            dirpath = filepath
            basename = fsutil.get_file_basename(self.get_filename())
            extension = ""
        else:
            dirpath, filename = fsutil.split_filepath(filepath)
            basename, extension = fsutil.split_filename(filename)

        format_ = self.get_format()
        extension = format_
        filename = fsutil.join_filename(basename, extension)
        filepath = fsutil.join_filepath(dirpath, filename)
        filepath = str(filepath)
        if fsutil.is_file(filepath) and not overwrite:
            raise ArgumentError(
                f"Invalid filepath, a file already exists at '{filepath}' "
                "and 'overwrite' option is 'False' (consider using 'overwrite=True')."
            )
        fsutil.make_dirs_for_file(filepath)

        font = self.get_ttfont()
        font.save(filepath)
        return filepath

    def _save_with_flavor(
        self,
        *,
        flavor: str | None,
        filepath: str | Path | None = None,
        overwrite: bool = True,
    ) -> str:
        font = self.get_ttfont()
        presave_flavor = font.flavor
        font.flavor = flavor
        # save
        saved_font_filepath = self.save(
            filepath=filepath,
            overwrite=overwrite,
        )
        # revert changes
        font.flavor = presave_flavor
        # return file path
        return saved_font_filepath

    def save_as_ttf(
        self,
        filepath: str | Path | None = None,
        *,
        overwrite: bool = True,
    ) -> str:
        """
        Saves font without web compression (woff/woff2 flavor is removed).
        The resulting format will be ttf or otf depending on the source font.

        :param filepath: The filepath
        :type filepath: str or None
        :param overwrite: The overwrite, if True the source font file can be overwritten
        :type overwrite: bool

        :returns: The filepath where the font has been saved to.
        :rtype: str
        """
        return self._save_with_flavor(
            flavor=None,
            filepath=filepath,
            overwrite=overwrite,
        )

    def save_as_woff(
        self,
        filepath: str | Path | None = None,
        *,
        overwrite: bool = True,
    ) -> str:
        """
        Saves font as woff.

        :param filepath: The filepath
        :type filepath: str
        :param overwrite: The overwrite, if True the source font file can be overwritten
        :type overwrite: bool

        :returns: The filepath where the font has been saved to.
        :rtype: str
        """
        return self._save_with_flavor(
            flavor=self.FORMAT_WOFF,
            filepath=filepath,
            overwrite=overwrite,
        )

    def save_as_woff2(
        self,
        filepath: str | Path | None = None,
        *,
        overwrite: bool = True,
    ) -> str:
        """
        Saves font as woff2.

        :param filepath: The filepath
        :type filepath: str
        :param overwrite: The overwrite, if True the source font file can be overwritten
        :type overwrite: bool

        :returns: The filepath where the font has been saved to.
        :rtype: str
        """
        return self._save_with_flavor(
            flavor=self.FORMAT_WOFF2,
            filepath=filepath,
            overwrite=overwrite,
        )

    def save_to_fileobject(
        self,
        fileobject: IO[Any] | None = None,
    ) -> IO[Any]:
        """
        Writes the font to a file-like object. If no file-object is passed, an
        instance of `BytesIO` is created for the user.
        :param fileobject: A file-like object to write to.

        :returns: The file object that was originally pass, or a new BytesIO
        instance.
        :rtype: typing.io.IO
        """
        font = self.get_ttfont()
        if fileobject is None:
            fileobject = BytesIO()
        font.save(fileobject)
        fileobject.seek(0)
        return fileobject

    def save_variable_instances(
        self,
        dirpath: str | Path,
        *,
        woff2: bool = True,
        woff: bool = True,
        overwrite: bool = True,
        **options: Any,
    ) -> list[dict[str, Any]]:
        """
        Save all instances of a variable font to specified directory in one or more format(s).

        :param dirpath: The dirpath
        :type dirpath: The directory path where the instances will be saved.
        :param woff2: Whether to save instances also in WOFF2 format. Default is True.
        :type woff2: bool
        :param woff: Whether to save instances also in WOFF format. Default is True.
        :type woff: bool
        :param overwrite: Whether to overwrite existing files in the directory. Default is True.
        :type overwrite: bool
        :param options: Additional options to be passed to the instancer when generating static instances.
        :type options: dictionary

        :returns: A list containing dictionaries for each saved instance. Each dictionary
            includes 'instance' (containing instance metadata) and 'files' (a dictionary
            with file formats as keys and file-paths as values).

        :raises VariableFontRequiredError: If the font is not a variable font.
        """
        if not self.is_variable():
            raise VariableFontRequiredError("Only a variable font can be instantiated.")

        fsutil.assert_not_file(dirpath)
        fsutil.make_dirs(dirpath)

        instances_format = self.get_format(ignore_flavor=True)
        instances_saved = []
        instances = self.get_variable_instances() or []
        for instance in instances:
            # make instance
            instance_font = self.clone()
            instance_font.to_static(
                coordinates=instance["coordinates"],
                **options,
            )
            instance_font.rename(
                style_name=instance["style_name"],
            )
            instance_files: dict[str, Any] = {
                Font.FORMAT_OTF: None,
                Font.FORMAT_TTF: None,
                Font.FORMAT_WOFF2: None,
                Font.FORMAT_WOFF: None,
            }
            instance_files[instances_format] = instance_font.save_as_ttf(
                dirpath,
                overwrite=overwrite,
            )
            if woff2 and not instance_files[Font.FORMAT_WOFF2]:
                instance_files[Font.FORMAT_WOFF2] = instance_font.save_as_woff2(
                    dirpath,
                    overwrite=overwrite,
                )
            if woff and not instance_files[Font.FORMAT_WOFF]:
                instance_files[Font.FORMAT_WOFF] = instance_font.save_as_woff(
                    dirpath,
                    overwrite=overwrite,
                )
            instance_saved = {}
            instance_saved["files"] = instance_files.copy()
            instance_saved["instance"] = instance.copy()
            instances_saved.append(instance_saved)
        return instances_saved

    def set_family_classification(
        self,
        class_id: int,
        subclass_id: int = 0,
    ) -> None:
        """
        Sets font family classification (sFamilyClass in the OS/2 table)
        based on provided class_id and subclass_id.

        :param class_id: Numeric identifier of the font family class.
        :param subclass_id: Optional numeric identifier of the font family subclass (default is 0).
        :raises MissingTableError: If the OS/2 table is not available in the font.
        :raises ArgumentError: If class_id is invalid or subclass_id is specified but invalid.
        """
        ttfont = self.get_ttfont()
        _family_classification.set_family_classification(
            ttfont,
            class_id=class_id,
            subclass_id=subclass_id,
        )

    def set_family_name(
        self,
        name: str,
    ) -> None:
        """
        Sets the family name updating the related font names records.

        :param name: The name
        :type name: The new family name.
        """
        self.rename(
            family_name=name,
            style_name=self.get_style_name(),
        )

    def set_name(
        self,
        key: int | str,
        value: str,
    ) -> None:
        """
        Sets the name by its identifier in the font name table.

        :param key: The name id or key (eg. 'family_name')
        :type key: int or str
        :param value: The value
        :type value: str
        """
        ttfont = self.get_ttfont()
        _names.set_name(ttfont, key, value)

    def set_names(
        self,
        names: dict[str, str],
    ) -> None:
        """
        Sets the names by their identifier in the name table.

        :param names: The names
        :type names: dict
        """
        for key, value in names.items():
            self.set_name(key, value)

    def set_style_flag(
        self,
        key: str,
        value: bool,
    ) -> None:
        """
        Sets the style flag.

        :param key: The flag key
        :type key: str
        :param value: The value
        :type value: bool
        """
        ttfont = self.get_ttfont()
        _style_flags.set_style_flag(ttfont, key, value)

    def set_style_flags(
        self,
        *,
        regular: bool | None = None,
        bold: bool | None = None,
        italic: bool | None = None,
        underline: bool | None = None,
        outline: bool | None = None,
        shadow: bool | None = None,
        condensed: bool | None = None,
        extended: bool | None = None,
    ) -> None:
        """
        Sets the style flags, keys set to None will be ignored.

        :param regular: The regular style flag value
        :type regular: bool or None
        :param bold: The bold style flag value
        :type bold: bool or None
        :param italic: The italic style flag value
        :type italic: bool or None
        :param underline: The underline style flag value
        :type underline: bool or None
        :param outline: The outline style flag value
        :type outline: bool or None
        :param shadow: The shadow style flag value
        :type shadow: bool or None
        :param condensed: The condensed style flag value
        :type condensed: bool or None
        :param extended: The extended style flag value
        :type extended: bool or None

        :raises ArgumentError: If a value is not a bool or None.
        """
        ttfont = self.get_ttfont()
        _style_flags.set_style_flags(
            ttfont,
            regular=regular,
            bold=bold,
            italic=italic,
            underline=underline,
            outline=outline,
            shadow=shadow,
            condensed=condensed,
            extended=extended,
        )

    def set_embedding_permissions(
        self,
        *,
        installable: bool | None = None,
        restricted: bool | None = None,
        preview_and_print: bool | None = None,
        editable: bool | None = None,
        no_subsetting: bool | None = None,
        bitmap_embedding_only: bool | None = None,
    ) -> None:
        """
        Sets the embedding permissions in the OS/2 fsType field.
        Keys set to None will be ignored.
        "installable", "restricted", "preview_and_print" and "editable" are
        mutually exclusive usage permissions: exactly one of them is always
        in effect, so setting one of them to True replaces the current one,
        while setting the current one to False makes the font installable.
        The fsType field is left untouched if any argument is invalid.

        :param installable: The installable embedding permission flag,
            it can be False only if another usage permission is in effect.
        :type installable: bool or None
        :param restricted: The restricted license embedding permission flag.
        :type restricted: bool or None
        :param preview_and_print: The preview and print embedding permission flag.
        :type preview_and_print: bool or None
        :param editable: The editable embedding permission flag.
        :type editable: bool or None
        :param no_subsetting: The no subsetting embedding permission flag.
        :type no_subsetting: bool or None
        :param bitmap_embedding_only: The bitmap-only embedding permission flag.
        :type bitmap_embedding_only: bool or None

        :raises ArgumentError: If a value is not a bool or None, if more than one
            of the mutually exclusive usage permissions is set to True, or if
            installable is set to False while no other usage permission is in effect.
        :raises MissingTableError: If the OS/2 table is not available in the font.
        """
        ttfont = self.get_ttfont()
        _embedding_permissions.set_embedding_permissions(
            ttfont,
            installable=installable,
            restricted=restricted,
            preview_and_print=preview_and_print,
            editable=editable,
            no_subsetting=no_subsetting,
            bitmap_embedding_only=bitmap_embedding_only,
        )

    def set_style_flags_by_subfamily_name(
        self,
    ) -> None:
        """
        Sets the style flags by the subfamily name value.
        The subfamily values should be "regular", "italic", "bold" or "bold italic"
        to allow this method to work properly.
        """
        ttfont = self.get_ttfont()
        _style_flags.set_style_flags_by_subfamily_name(ttfont)

    def set_style_name(
        self,
        name: str,
    ) -> None:
        """
        Sets the style name updating the related font names records.

        :param name: The new style name
        :type name: str.
        """
        self.rename(
            family_name=self.get_family_name(),
            style_name=name,
        )

    def set_version(
        self,
        version: float | str,
    ) -> None:
        """
        Sets the font version, the version value can be a number (eg. 1.015)
        or a version string (eg. "Version 1.015"), parsed the same way the
        version name record value is parsed when read.
        The head.fontRevision and the version name record (name id 5) are
        updated, the latter is overwritten with the canonical "Version X.YYY"
        form (any extra info it contained is dropped).
        The unique identifier name record (name id 3) is updated only if its
        first ";" separated part holds the current version value, and only in
        that part. The CFF version is updated only if the font already has it.

        :param version: The version value, eg. 1.015 or "Version 1.015"
        :type version: float or str

        :raises ArgumentError: If the version value is not valid.
        """
        ttfont = self.get_ttfont()
        _version.set_version(ttfont, version)

    def set_vertical_metrics(
        self,
        **vertical_metrics: Any,
    ) -> None:
        """
        Sets the vertical metrics.

        :param vertical_metrics: Keyword arguments representing the vertical metrics that can be set:
            "units_per_em", "y_max", "y_min", "ascent", "descent", "line_gap",
            "typo_ascender", "typo_descender", "typo_line_gap", "cap_height", "x_height",
            "win_ascent", "win_descent", "use_typo_metrics" (written as it is: the
            flag is defined from OS/2 version 4, fontTools warns when saving it
            set on an older table)
        """
        ttfont = self.get_ttfont()
        _metrics.set_vertical_metrics(ttfont, **vertical_metrics)

    def subset(
        self,
        *,
        unicodes: list[str | int] | str = "",
        glyphs: list[str] | None = None,
        text: str = "",
        **options: Any,
    ) -> None:
        """
        Subsets the font using the given options (unicodes or glyphs or text),
        it is possible to pass also subsetter options, more info here:
        https://github.com/fonttools/fonttools/blob/main/Lib/fontTools/subset/__init__.py

        :param unicodes: The unicodes
        :type unicodes: str or list
        :param glyphs: The glyphs
        :type glyphs: list
        :param text: The text
        :type text: str
        :param options: The subsetter options
        :type options: dict
        """
        ttfont = self.get_ttfont()
        _subset.subset(
            ttfont,
            unicodes=unicodes,
            glyphs=glyphs,
            text=text,
            **options,
        )

    def to_sliced_variable(
        self,
        *,
        coordinates: dict[str, Any],
        update_names: bool = True,
        update_style_flags: bool = True,
        **options: Any,
    ) -> None:
        """
        Converts the variable font to a partial one slicing
        the variable axes at the given coordinates.
        If an axis value is not specified, the axis will be left untouched.
        If an axis min and max values are equal, the axis will be pinned.

        :param coordinates: The coordinates dictionary, each item value must be tuple/list/dict
            (with 'min', 'default' and 'max' keys) for slicing or float/int for pinning, eg.
            {'wdth':100, 'wght':(100,600), 'ital':(30,65,70)} or
            {'wdth':100, 'wght':[100,600], 'ital':[30,65,70]} or
            {'wdth':100, 'wght':{'min':100,'max':600}, 'ital':{'min':30,'default':65,'max':70}}
        :type coordinates: dict
        :param update_names: if True the name records will be updated based on
            the closest instance to the new default coordinates (only if changed)
        :type update_names: bool
        :param update_style_flags: if True the style flags will be updated based on
            the closest instance to the new default coordinates (only if changed)
        :type update_style_flags: bool
        :param options: The options for the fontTools.varLib.instancer
        :type options: dictionary

        :raises VariableFontRequiredError: If the font is not a variable font
        :raises ValueError: If the coordinates are not defined (blank)
        :raises ValueError: If the coordinates axes are all pinned
        """
        ttfont = self.get_ttfont()
        _variable.to_sliced_variable(
            ttfont,
            coordinates=coordinates,
            update_names=update_names,
            update_style_flags=update_style_flags,
            **options,
        )

    def to_static(
        self,
        *,
        coordinates: dict[str, Any] | None = None,
        style_name: str | None = None,
        update_names: bool = True,
        update_style_flags: bool = True,
        **options: Any,
    ) -> None:
        """
        Converts the variable font to a static one pinning
        the variable axes at the given coordinates.
        If an axis value is not specified, the axis will be pinned at its default value.
        If coordinates are not specified each axis will be pinned at its default value.

        :param coordinates: The coordinates, eg. {'wght':500, 'ital':50}
        :type coordinates: dict or None
        :param style_name: The existing instance style name, eg. 'Black'
        :type style_name: str or None
        :param update_names: if True the name records will be updated based on closest instance
        :type update_names: bool
        :param update_style_flags: if True the style flags will be updated based on closest instance
        :type update_style_flags: bool

        :param options: The options for the fontTools.varLib.instancer
        :type options: dictionary

        :raises VariableFontRequiredError: If the font is not a variable font
        :raises ValueError: If the coordinates axes are not all pinned
        """
        ttfont = self.get_ttfont()
        _variable.to_static(
            ttfont,
            coordinates=coordinates,
            style_name=style_name,
            update_names=update_names,
            update_style_flags=update_style_flags,
            **options,
        )

    def __str__(
        self,
    ) -> str:
        """
        Returns a string representation of the object.

        :returns: String representation of the object.
        :rtype: str
        """
        return f"{type(self).__name__}('{self._filepath}')"
