"""
ZIP archive utilities for LaTeX projects.

This module handles extracting and creating ZIP archives for LaTeX projects,
typically downloaded from Overleaf or similar services.
"""

from __future__ import annotations

import zipfile
from pathlib import Path


def extract_zip(zip_path: Path, output_dir: Path) -> None:
    """
    Extract a ZIP archive to a directory.
    
    Args:
        zip_path: Path to the ZIP file to extract.
        output_dir: Directory to extract contents into.
        
    Raises:
        zipfile.BadZipFile: If the file is not a valid ZIP archive.
        FileNotFoundError: If the ZIP file doesn't exist.
    """
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(output_dir)


def create_zip(source_dir: Path, zip_path: Path) -> None:
    """
    Create a ZIP archive from a directory.
    
    All files in the source directory are added to the archive with
    paths relative to the source directory. Files are sorted for
    reproducible output.
    
    Args:
        source_dir: Directory to archive.
        zip_path: Path for the output ZIP file.
    """
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(source_dir.rglob("*")):
            if file_path.is_file():
                arcname = file_path.relative_to(source_dir).as_posix()
                zf.write(file_path, arcname)


def find_project_root(extracted_dir: Path) -> Path:
    """
    Find the actual project root within an extracted ZIP.
    
    Some ZIP files (especially from Overleaf) include a single top-level
    directory containing all project files. This function detects that
    case and returns the inner directory as the project root.
    
    Args:
        extracted_dir: The directory where the ZIP was extracted.
        
    Returns:
        The actual project root (either the extracted_dir or a single
        subdirectory if that's the only content).
        
    Example:
        If the ZIP contains:
            project/
                main.tex
                figures/
        
        This returns the path to 'project/', not the extraction directory.
    """
    entries = list(extracted_dir.iterdir())
    
    # If there's exactly one entry and it's a directory, use that as root
    if len(entries) == 1 and entries[0].is_dir():
        return entries[0]
    
    return extracted_dir

