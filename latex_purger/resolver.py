"""
File path resolution for LaTeX image references.

This module handles the complex task of resolving \\includegraphics paths
to actual files on disk, considering:
- Relative paths from the TeX file location
- \\graphicspath prefixes
- Extension inference when not specified
- Case-insensitive matching (for macOS/Windows compatibility)
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

from latex_purger.constants import EXTENSION_SEARCH_ORDER
from latex_purger.models import FoundReference


def find_case_insensitive_match(directory: Path, filename: str) -> Path | None:
    """
    Find a file in a directory with case-insensitive matching.
    
    This handles the case where LaTeX references 'vch-logo.png' but the
    actual file is 'VCH-logo.png'. Common on case-insensitive filesystems
    like macOS HFS+ or Windows NTFS.
    
    Args:
        directory: The directory to search in.
        filename: The filename to find (case-insensitive).
        
    Returns:
        The actual Path with correct case, or None if not found.
    """
    if not directory.exists() or not directory.is_dir():
        return None
    
    filename_lower = filename.lower()
    try:
        for entry in directory.iterdir():
            if entry.is_file() and entry.name.lower() == filename_lower:
                return entry.resolve()
    except (OSError, PermissionError):
        pass
    
    return None


def normalize_tex_path(raw: str) -> str:
    """
    Normalize a LaTeX path fragment for filesystem operations.
    
    Handles:
    - Stripping whitespace
    - Removing surrounding quotes
    - Converting backslashes to forward slashes
    
    Args:
        raw: The raw path string from \\includegraphics.
        
    Returns:
        Normalized path string.
        
    Example:
        >>> normalize_tex_path('"figures\\\\my fig.pdf"')
        'figures/my fig.pdf'
    """
    path = raw.strip().strip('"').strip("'")
    path = path.replace("\\", "/")
    return path


def resolve_reference_to_files(
    project_root: Path,
    ref: FoundReference,
    graphicspaths: list[str],
    try_extensions: Iterable[str] = EXTENSION_SEARCH_ORDER,
) -> set[Path]:
    """
    Resolve an \\includegraphics reference to actual file(s) on disk.
    
    This function attempts to find the actual file(s) that a LaTeX reference
    points to. It uses a best-effort approach considering:
    
    1. If the path has an extension, try it directly
    2. If no extension, try appending common image extensions
    3. Search in multiple locations:
       - Relative to the TeX file's directory
       - In each \\graphicspath directory (relative to TeX file)
       - Relative to the project root
    
    Args:
        project_root: Root directory of the LaTeX project.
        ref: The FoundReference to resolve.
        graphicspaths: List of \\graphicspath prefixes for this file.
        try_extensions: Extensions to try if none specified in the path.
        
    Returns:
        Set of resolved Path objects for existing files. May be empty if
        the reference cannot be resolved, or contain multiple files if
        ambiguous.
    """
    raw = normalize_tex_path(ref.raw)
    tex_dir = ref.source_file.parent.resolve()
    raw_path = Path(raw)
    
    found_files: set[Path] = set()
    project_root_resolved = project_root.resolve()
    
    def is_within_project(path: Path) -> bool:
        """Check if a path is within the project root."""
        try:
            path.relative_to(project_root_resolved)
            return True
        except ValueError:
            return False
    
    def try_find_file(base_dir: Path, relative_path: Path) -> None:
        """Try to find a file, using case-insensitive matching."""
        # We need to handle nested paths like "images/fig.pdf"
        # Always use case-insensitive matching to get the correct file path
        parts = relative_path.parts
        current_dir = base_dir
        
        # Navigate through directory parts
        for part in parts[:-1]:
            # Find directory case-insensitively
            found_dir = None
            try:
                for entry in current_dir.iterdir():
                    if entry.is_dir() and entry.name.lower() == part.lower():
                        found_dir = entry.resolve()
                        break
            except (OSError, PermissionError):
                return
            
            if found_dir is None:
                return  # Directory not found
            current_dir = found_dir
        
        # Now find the file (last part) case-insensitively
        filename = parts[-1]
        match = find_case_insensitive_match(current_dir, filename)
        if match and is_within_project(match):
            found_files.add(match)
    
    # Build list of base directories to search
    base_dirs: list[Path] = [tex_dir]
    
    # Add graphicspath directories (relative to TeX file location)
    for gp in graphicspaths:
        gp_normalized = normalize_tex_path(gp)
        if gp_normalized:
            base_dirs.append((tex_dir / gp_normalized).resolve())
    
    # Add graphicspath directories relative to project root as well
    # (some projects use paths relative to the main .tex file location)
    for gp in graphicspaths:
        gp_normalized = normalize_tex_path(gp)
        if gp_normalized:
            base_dirs.append((project_root_resolved / gp_normalized).resolve())
    
    # Also try project root (for project-relative paths)
    base_dirs.append(project_root_resolved)
    
    # Search for the file
    if raw_path.suffix:
        # Path has an extension - try it directly in each base directory
        for base_dir in base_dirs:
            try_find_file(base_dir, raw_path)
    else:
        # No extension - try the path as-is and with common extensions
        for base_dir in base_dirs:
            # Try without extension (rare, but some projects do this)
            try_find_file(base_dir, raw_path)
            # Try with each common extension
            for ext in try_extensions:
                try_find_file(base_dir, Path(f"{raw}{ext}"))
    
    return found_files

