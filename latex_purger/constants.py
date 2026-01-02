"""
Constants and configuration for LaTeX Purger.

This module contains all the shared constants used throughout the package,
including file extensions, regex patterns, and other configuration values.
"""

from __future__ import annotations

import re

# =============================================================================
# FILE EXTENSIONS
# =============================================================================

# Common LaTeX image extensions that can be included via \includegraphics
IMAGE_EXTENSIONS: frozenset[str] = frozenset({
    ".pdf",
    ".png",
    ".jpg",
    ".jpeg",
    ".eps",
    ".svg",
    ".tif",
    ".tiff",
    ".bmp",
    ".gif",
})

# Extensions to try when \includegraphics is called without an extension
# Ordered by commonality in LaTeX projects
EXTENSION_SEARCH_ORDER: tuple[str, ...] = (
    ".pdf",
    ".png",
    ".jpg",
    ".jpeg",
    ".eps",
    ".svg",
    ".tif",
    ".tiff",
)

# TeX-like file extensions that should be scanned for \includegraphics commands
# Includes .pdf_tex for Inkscape exports which contain \includegraphics inside
TEX_LIKE_EXTENSIONS: frozenset[str] = frozenset({
    ".tex",
    ".pdf_tex",
})

# Template and style file extensions that may also include images
# These are class files, style files, and other LaTeX packages that often
# contain logos, headers, footers, and other template graphics
TEMPLATE_EXTENSIONS: frozenset[str] = frozenset({
    ".cls",      # LaTeX class files (e.g., journal templates)
    ".sty",      # LaTeX style/package files
    ".def",      # Definition files (often used for themes)
    ".clo",      # Class option files
    ".lco",      # Letter class option files (KOMA-Script)
    ".bbx",      # BibLaTeX bibliography styles
    ".cbx",      # BibLaTeX citation styles
    ".dtx",      # Documented LaTeX sources
})

# All scannable extensions (TeX files + templates)
ALL_SCANNABLE_EXTENSIONS: frozenset[str] = TEX_LIKE_EXTENSIONS | TEMPLATE_EXTENSIONS

# =============================================================================
# REGEX PATTERNS
# =============================================================================

# Pattern to match \graphicspath{{path1/}{path2/}...}
# Captures the entire paths block for further parsing
GRAPHICSPATH_PATTERN: re.Pattern[str] = re.compile(
    r"\\graphicspath\s*\{\s*(?P<paths>(\{[^{}]*\}\s*)+)\}",
    re.MULTILINE,
)

# Pattern to extract individual paths from the graphicspath block
GRAPHICSPATH_ITEM_PATTERN: re.Pattern[str] = re.compile(r"\{([^{}]*)\}")

# Pattern to match \includegraphics or \includegraphics* commands
# Supports optional [options] block and captures the path in braces
INCLUDEGRAPHICS_PATTERN: re.Pattern[str] = re.compile(
    r"\\includegraphics\*?\s*(\[[^\]]*\])?\s*\{(?P<path>[^{}]+)\}",
    re.MULTILINE,
)

# Pattern to strip LaTeX comments (anything after unescaped %)
COMMENT_PATTERN: re.Pattern[str] = re.compile(r"(?<!\\)%.*?$", re.MULTILINE)

