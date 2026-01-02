"""
Core purging logic for removing unused images from LaTeX projects.

This module contains the main algorithm for:
1. Scanning TeX files for image references
2. Resolving references to actual files
3. Identifying and removing unused images
"""

from __future__ import annotations

from pathlib import Path

from latex_purger.constants import (
    ALL_SCANNABLE_EXTENSIONS,
    EXTENSION_SEARCH_ORDER,
    IMAGE_EXTENSIONS,
)
from latex_purger.models import FoundReference, PurgeResult
from latex_purger.parser import (
    extract_graphicspaths,
    extract_includegraphics_refs,
    read_tex_file,
    strip_comments,
)
from latex_purger.resolver import resolve_reference_to_files


def find_scannable_files(project_root: Path) -> list[Path]:
    """
    Find all files that should be scanned for image references.
    
    This includes:
    - TeX files (.tex, .pdf_tex)
    - Template files (.cls, .sty, .def, etc.)
    
    Args:
        project_root: Root directory of the LaTeX project.
        
    Returns:
        List of resolved absolute paths to scannable files.
    """
    return [
        path.resolve()
        for path in project_root.rglob("*")
        if path.is_file() and path.suffix.lower() in ALL_SCANNABLE_EXTENSIONS
    ]


def find_all_images(project_root: Path) -> set[Path]:
    """
    Find all image files in the project.
    
    Args:
        project_root: Root directory of the LaTeX project.
        
    Returns:
        Set of resolved absolute paths to all image files.
    """
    return {
        path.resolve()
        for path in project_root.rglob("*")
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
    }


def is_in_figures_directory(image_path: Path, project_root: Path) -> bool:
    """
    Check if an image is in a directory that's clearly meant for user figures.
    
    We only consider images "safe to remove" if they're in directories that
    are conventionally used for user-created figures. Images at the project
    root or in other directories might be template assets.
    
    Common figure directory names (case-insensitive):
    - images, image, img, imgs
    - figures, figure, fig, figs  
    - graphics, gfx
    - assets, media
    - plots, diagrams
    
    Args:
        image_path: Path to the image file.
        project_root: Root directory of the LaTeX project.
        
    Returns:
        True if the image is in a figures directory, False otherwise.
    """
    # Common directory names for user figures
    figure_dir_names = {
        "images", "image", "img", "imgs",
        "figures", "figure", "fig", "figs",
        "graphics", "gfx",
        "assets", "media",
        "plots", "diagrams",
        "pictures", "pics",
    }
    
    try:
        rel_path = image_path.relative_to(project_root)
    except ValueError:
        return False
    
    # Check if any parent directory has a figure-like name
    for part in rel_path.parts[:-1]:  # Exclude the filename itself
        if part.lower() in figure_dir_names:
            return True
    
    return False


def find_safe_to_remove_images(
    project_root: Path,
    all_images: set[Path],
    protected_images: set[Path],
) -> set[Path]:
    """
    Determine which images are safe to remove.
    
    An image is safe to remove if:
    1. It's NOT in the protected set (not referenced)
    2. It IS in a figures directory (not a potential template asset)
    
    Images at the project root or in non-figure directories are preserved
    by default, as they might be template assets (logos, placeholders, etc.).
    
    Args:
        project_root: Root directory of the LaTeX project.
        all_images: Set of all image files in the project.
        protected_images: Set of images that are referenced and must be kept.
        
    Returns:
        Set of images that are safe to remove.
    """
    safe_to_remove: set[Path] = set()
    
    for img in all_images:
        if img in protected_images:
            continue  # Referenced, keep it
        
        if is_in_figures_directory(img, project_root):
            safe_to_remove.add(img)
        # else: not in a figures dir, might be template asset, keep it
    
    return safe_to_remove


def collect_references(
    scannable_files: list[Path],
) -> tuple[list[FoundReference], dict[Path, list[str]]]:
    """
    Collect all image references from scannable files.
    
    Args:
        scannable_files: List of files to scan (TeX, templates, etc.).
        
    Returns:
        Tuple of:
        - List of all FoundReference objects
        - Dict mapping each file to its graphicspath declarations
    """
    all_refs: list[FoundReference] = []
    file_graphicspaths: dict[Path, list[str]] = {}
    
    for tex_file in scannable_files:
        content = strip_comments(read_tex_file(tex_file))
        
        # Extract graphicspath declarations
        graphicspaths = extract_graphicspaths(content)
        file_graphicspaths[tex_file] = graphicspaths
        
        # Extract includegraphics references
        refs = extract_includegraphics_refs(content, tex_file)
        all_refs.extend(refs)
    
    return all_refs, file_graphicspaths


def resolve_all_references(
    project_root: Path,
    refs: list[FoundReference],
    file_graphicspaths: dict[Path, list[str]],
) -> tuple[set[Path], list[FoundReference]]:
    """
    Resolve all references to actual files.
    
    Args:
        project_root: Root directory of the LaTeX project.
        refs: List of references to resolve.
        file_graphicspaths: Dict mapping TeX files to their graphicspath declarations.
        
    Returns:
        Tuple of:
        - Set of resolved file paths
        - List of unresolved references
    """
    used_files: set[Path] = set()
    unresolved: list[FoundReference] = []
    
    for ref in refs:
        graphicspaths = file_graphicspaths.get(ref.source_file, [])
        resolved = resolve_reference_to_files(
            project_root,
            ref,
            graphicspaths,
            EXTENSION_SEARCH_ORDER,
        )
        
        if resolved:
            used_files |= resolved
        else:
            unresolved.append(ref)
    
    return used_files, unresolved


def purge_unused_images(
    project_root: Path,
    dry_run: bool = False,
    verbose: bool = False,
) -> PurgeResult:
    """
    Remove unused images from a LaTeX project.
    
    This function scans all TeX files in the project for \\includegraphics
    commands, resolves them to actual files, and removes any image files
    that are not referenced.
    
    Args:
        project_root: Root directory of the LaTeX project.
        dry_run: If True, don't actually delete files, just report what
            would be deleted.
        verbose: If True, print detailed progress information.
        
    Returns:
        PurgeResult containing information about used and removed images.
        
    Example:
        >>> result = purge_unused_images(Path("./my_project"))
        >>> print(f"Removed {result.removal_count} unused images")
    """
    # Resolve project_root to handle symlinks (e.g., /var -> /private/var on macOS)
    project_root = project_root.resolve()
    
    # Find all scannable files (TeX + templates)
    scannable_files = find_scannable_files(project_root)
    if verbose:
        print(f"Found {len(scannable_files)} files to scan (TeX + templates).")
    
    # Collect references from all scannable files
    all_refs, file_graphicspaths = collect_references(scannable_files)
    if verbose:
        print(f"Found {len(all_refs)} \\includegraphics references.")
    
    # Resolve references to actual files
    used_files, unresolved = resolve_all_references(
        project_root,
        all_refs,
        file_graphicspaths,
    )
    
    # Filter to just image files
    used_images = {p for p in used_files if p.suffix.lower() in IMAGE_EXTENSIONS}
    
    # Find all images
    all_images = find_all_images(project_root)
    
    # Determine which images are safe to remove
    # Only remove unreferenced images that are in "figures" directories
    # Images at project root or other locations are preserved (might be template assets)
    to_remove = find_safe_to_remove_images(project_root, all_images, used_images)
    
    # Images preserved because they're not in figures directories
    preserved_non_figure_images = all_images - used_images - to_remove
    
    # Debug: show what's happening
    if verbose:
        if used_images:
            print(f"\nReferenced images ({len(used_images)}):")
            for img in sorted(used_images):
                try:
                    rel_path = img.relative_to(project_root)
                    print(f"  + {rel_path}")
                except ValueError:
                    print(f"  + {img}")
        
        if preserved_non_figure_images:
            print(f"\nPreserved (not in figures directory, might be template assets): {len(preserved_non_figure_images)}")
            for img in sorted(preserved_non_figure_images):
                try:
                    rel_path = img.relative_to(project_root)
                    print(f"  * {rel_path}")
                except ValueError:
                    print(f"  * {img}")
    
    # Report unresolved references
    if verbose and unresolved:
        print("\nUnresolved \\includegraphics refs (may be macros or generated paths):")
        for ref in unresolved[:50]:
            rel_path = ref.source_file.relative_to(project_root)
            print(f"  - {ref.raw}  (in {rel_path})")
        if len(unresolved) > 50:
            print(f"  ... and {len(unresolved) - 50} more")
    
    # Perform deletion
    removed: set[Path] = set()
    for image_path in sorted(to_remove):
        if verbose:
            rel_path = image_path.relative_to(project_root)
            print(f"{'Would remove' if dry_run else 'Removing'}: {rel_path}")
        
        if not dry_run:
            try:
                image_path.unlink()
                removed.add(image_path)
            except OSError as e:
                print(f"WARNING: Could not remove {image_path}: {e}")
    
    # Summary
    if verbose:
        print(f"\nSummary:")
        print(f"  Referenced images:     {len(used_images)}")
        print(f"  Preserved (non-fig):   {len(preserved_non_figure_images)}")
        print(f"  Total images:          {len(all_images)}")
        print(f"  Removed:               {len(to_remove)}")
    
    return PurgeResult(
        used_images=used_images,
        removed_images=to_remove if dry_run else removed,
        unresolved_refs=unresolved,
    )

