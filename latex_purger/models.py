"""
Data models for LaTeX Purger.

This module contains dataclasses and type definitions used throughout the package.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class FoundReference:
    """
    Represents a found \\includegraphics reference in a TeX file.
    
    Attributes:
        raw: The raw path string as written in the TeX file.
        source_file: The Path to the TeX file where this reference was found.
    """
    raw: str
    source_file: Path

    def __str__(self) -> str:
        return f"'{self.raw}' (in {self.source_file.name})"


@dataclass
class PurgeResult:
    """
    Result of a purge operation.
    
    Attributes:
        used_images: Set of image paths that are referenced and kept.
        removed_images: Set of image paths that were removed (or would be in dry-run).
        unresolved_refs: List of references that could not be resolved to files.
    """
    used_images: set[Path]
    removed_images: set[Path]
    unresolved_refs: list[FoundReference]

    @property
    def total_images(self) -> int:
        """Total number of images in the project."""
        return len(self.used_images) + len(self.removed_images)

    @property
    def removal_count(self) -> int:
        """Number of images removed."""
        return len(self.removed_images)

    @property
    def kept_count(self) -> int:
        """Number of images kept."""
        return len(self.used_images)

