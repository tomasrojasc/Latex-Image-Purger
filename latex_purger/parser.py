"""
TeX file parsing utilities.

This module handles parsing LaTeX files to extract:
- \\graphicspath declarations
- \\includegraphics references
"""

from __future__ import annotations

from pathlib import Path

from latex_purger.constants import (
    COMMENT_PATTERN,
    GRAPHICSPATH_ITEM_PATTERN,
    GRAPHICSPATH_PATTERN,
    INCLUDEGRAPHICS_PATTERN,
)
from latex_purger.models import FoundReference


def read_tex_file(path: Path) -> str:
    """
    Read a TeX file with best-effort encoding handling.
    
    Overleaf projects are typically UTF-8, but we handle encoding errors
    gracefully by ignoring problematic characters.
    
    Args:
        path: Path to the TeX file to read.
        
    Returns:
        The file contents as a string.
    """
    return path.read_text(encoding="utf-8", errors="ignore")


def strip_comments(tex_content: str) -> str:
    """
    Remove LaTeX comments from the content.
    
    Comments in LaTeX start with an unescaped % and continue to end of line.
    This is a best-effort approach that handles most common cases.
    
    Args:
        tex_content: The raw TeX file content.
        
    Returns:
        The content with comments stripped.
    """
    return COMMENT_PATTERN.sub("", tex_content)


def extract_graphicspaths(tex_content: str) -> list[str]:
    """
    Extract path prefixes from \\graphicspath commands.
    
    LaTeX's \\graphicspath command specifies directories where LaTeX
    should look for images. The syntax is:
        \\graphicspath{{path1/}{path2/}...}
    
    Args:
        tex_content: The TeX file content (preferably with comments stripped).
        
    Returns:
        List of path prefixes found in \\graphicspath declarations.
        
    Example:
        >>> extract_graphicspaths(r"\\graphicspath{{figures/}{images/}}")
        ['figures/', 'images/']
    """
    paths: list[str] = []
    
    for match in GRAPHICSPATH_PATTERN.finditer(tex_content):
        paths_block = match.group("paths")
        for item_match in GRAPHICSPATH_ITEM_PATTERN.finditer(paths_block):
            path = item_match.group(1).strip()
            if path:
                paths.append(path)
    
    return paths


def extract_includegraphics_refs(
    tex_content: str,
    source_file: Path,
) -> list[FoundReference]:
    """
    Extract all \\includegraphics references from TeX content.
    
    Matches both \\includegraphics and \\includegraphics* commands,
    with optional [options] blocks.
    
    Args:
        tex_content: The TeX file content (preferably with comments stripped).
        source_file: Path to the source file (for reference tracking).
        
    Returns:
        List of FoundReference objects for each \\includegraphics command.
        
    Example:
        >>> refs = extract_includegraphics_refs(
        ...     r"\\includegraphics[width=0.5\\textwidth]{fig1.pdf}",
        ...     Path("main.tex")
        ... )
        >>> refs[0].raw
        'fig1.pdf'
    """
    refs: list[FoundReference] = []
    
    for match in INCLUDEGRAPHICS_PATTERN.finditer(tex_content):
        raw_path = match.group("path").strip()
        if raw_path:
            refs.append(FoundReference(raw=raw_path, source_file=source_file))
    
    return refs

