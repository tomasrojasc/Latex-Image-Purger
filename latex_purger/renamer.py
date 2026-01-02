"""
Figure renaming utilities.

This module handles renaming image files to match their figure numbers
in the LaTeX document, and updating the TeX files accordingly.
"""

from __future__ import annotations

import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from latex_purger.constants import IMAGE_EXTENSIONS, TEX_LIKE_EXTENSIONS
from latex_purger.parser import read_tex_file


@dataclass
class FigureInfo:
    """Information about a figure in the document."""
    figure_number: int
    image_path: str  # The path as written in \includegraphics
    source_file: Path  # The TeX file containing this figure
    start_pos: int  # Position in file where \includegraphics starts
    end_pos: int  # Position in file where \includegraphics ends
    full_match: str  # The full \includegraphics command


@dataclass
class RenameMapping:
    """Mapping from old filename to new filename."""
    old_path: Path
    new_path: Path
    figure_number: int
    
    def __str__(self) -> str:
        return f"Figure {self.figure_number}: {self.old_path.name} -> {self.new_path.name}"


@dataclass
class RenameResult:
    """Result of the rename operation."""
    mappings: list[RenameMapping] = field(default_factory=list)
    modified_files: list[Path] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


# Pattern to match figure environments and extract their content
# Matches \begin{figure} ... \end{figure} including nested content
FIGURE_ENV_PATTERN = re.compile(
    r"\\begin\{figure\*?\}.*?\\end\{figure\*?\}",
    re.DOTALL
)

# Pattern to match \includegraphics with position tracking
INCLUDEGRAPHICS_WITH_POS_PATTERN = re.compile(
    r"(\\includegraphics\*?\s*(?:\[[^\]]*\])?\s*\{)([^{}]+)(\})",
)

# Pattern to detect subfigures
SUBFIGURE_PATTERN = re.compile(
    r"\\begin\{subfigure\}",
)


def extract_figures_with_numbers(
    tex_files: list[Path],
    project_root: Path,
) -> list[FigureInfo]:
    """
    Extract all figures from TeX files with their figure numbers.
    
    This function parses TeX files to find figure environments and
    tracks the figure counter to determine figure numbers.
    
    Args:
        tex_files: List of TeX files to scan.
        project_root: Root directory of the project.
        
    Returns:
        List of FigureInfo objects with figure numbers assigned.
    """
    figures: list[FigureInfo] = []
    figure_counter = 0
    
    # Sort tex files to process main file first (heuristic: shortest name or "main")
    sorted_files = sorted(tex_files, key=lambda p: (
        0 if "main" in p.name.lower() else 1,
        len(p.name),
        p.name
    ))
    
    for tex_file in sorted_files:
        content = read_tex_file(tex_file)
        
        # Find all figure environments
        for fig_match in FIGURE_ENV_PATTERN.finditer(content):
            fig_content = fig_match.group(0)
            fig_start = fig_match.start()
            
            # Check if this figure has subfigures
            has_subfigures = bool(SUBFIGURE_PATTERN.search(fig_content))
            
            if has_subfigures:
                # For subfigures, increment counter once for the whole figure
                figure_counter += 1
                subfig_counter = 0
                
                # Find all includegraphics in this figure
                for img_match in INCLUDEGRAPHICS_WITH_POS_PATTERN.finditer(fig_content):
                    subfig_counter += 1
                    image_path = img_match.group(2).strip()
                    
                    # Calculate absolute position in file
                    abs_start = fig_start + img_match.start()
                    abs_end = fig_start + img_match.end()
                    
                    figures.append(FigureInfo(
                        figure_number=figure_counter,
                        image_path=image_path,
                        source_file=tex_file,
                        start_pos=abs_start,
                        end_pos=abs_end,
                        full_match=img_match.group(0),
                    ))
            else:
                # Regular figure - each includegraphics gets its own number
                for img_match in INCLUDEGRAPHICS_WITH_POS_PATTERN.finditer(fig_content):
                    figure_counter += 1
                    image_path = img_match.group(2).strip()
                    
                    # Calculate absolute position in file
                    abs_start = fig_start + img_match.start()
                    abs_end = fig_start + img_match.end()
                    
                    figures.append(FigureInfo(
                        figure_number=figure_counter,
                        image_path=image_path,
                        source_file=tex_file,
                        start_pos=abs_start,
                        end_pos=abs_end,
                        full_match=img_match.group(0),
                    ))
    
    return figures


def generate_new_filename(
    figure_info: FigureInfo,
    original_path: Path,
    subfig_index: int | None = None,
) -> str:
    """
    Generate a new filename based on figure number.
    
    Args:
        figure_info: The figure information.
        original_path: The original file path.
        subfig_index: Optional subfigure index (a, b, c, ...).
        
    Returns:
        New filename like "fig1.pdf" or "fig1a.pdf".
    """
    ext = original_path.suffix.lower()
    
    if subfig_index is not None:
        # Convert index to letter (0 -> a, 1 -> b, etc.)
        letter = chr(ord('a') + subfig_index)
        return f"fig{figure_info.figure_number}{letter}{ext}"
    else:
        return f"fig{figure_info.figure_number}{ext}"


def resolve_image_path(
    image_path: str,
    source_file: Path,
    project_root: Path,
) -> Path | None:
    """
    Resolve an image path to an actual file.
    
    Args:
        image_path: The path as written in \\includegraphics.
        source_file: The TeX file containing the reference.
        project_root: Root directory of the project.
        
    Returns:
        Resolved Path or None if not found.
    """
    # Normalize path
    image_path = image_path.strip().strip('"').strip("'").replace("\\", "/")
    
    # Try different base directories
    base_dirs = [
        source_file.parent,
        project_root,
    ]
    
    # Try with and without extension
    extensions_to_try = [""] + list(IMAGE_EXTENSIONS)
    
    for base_dir in base_dirs:
        for ext in extensions_to_try:
            candidate = base_dir / (image_path + ext) if ext else base_dir / image_path
            
            # Case-insensitive search
            if candidate.parent.exists():
                target_name = candidate.name.lower()
                for entry in candidate.parent.iterdir():
                    if entry.is_file() and entry.name.lower() == target_name:
                        return entry.resolve()
            
            if candidate.exists():
                return candidate.resolve()
    
    return None


def rename_figures(
    project_root: Path,
    dry_run: bool = False,
    verbose: bool = False,
) -> RenameResult:
    """
    Rename image files to match their figure numbers and update TeX files.
    
    This function:
    1. Scans TeX files for figure environments
    2. Assigns figure numbers based on document order
    3. Renames image files to fig1.pdf, fig2.pdf, etc.
    4. Updates TeX files with new filenames
    5. Creates a mapping file
    
    Args:
        project_root: Root directory of the LaTeX project.
        dry_run: If True, don't make changes, just report.
        verbose: If True, print detailed progress.
        
    Returns:
        RenameResult with mappings and modified files.
    """
    result = RenameResult()
    project_root = project_root.resolve()
    
    # Find all TeX files
    tex_files = [
        p.resolve() for p in project_root.rglob("*")
        if p.is_file() and p.suffix.lower() in TEX_LIKE_EXTENSIONS
    ]
    
    if verbose:
        print(f"Found {len(tex_files)} TeX files to scan for figures.")
    
    # Extract figures with numbers
    figures = extract_figures_with_numbers(tex_files, project_root)
    
    if verbose:
        print(f"Found {len(figures)} figures in the document.")
    
    if not figures:
        return result
    
    # Group figures by figure number (for subfigures)
    figures_by_number: dict[int, list[FigureInfo]] = {}
    for fig in figures:
        if fig.figure_number not in figures_by_number:
            figures_by_number[fig.figure_number] = []
        figures_by_number[fig.figure_number].append(fig)
    
    # Track file modifications by source file
    file_modifications: dict[Path, list[tuple[int, int, str, str]]] = {}
    
    # Process each figure
    for fig_num, fig_list in sorted(figures_by_number.items()):
        is_subfigure = len(fig_list) > 1
        
        for idx, fig in enumerate(fig_list):
            # Resolve the actual file
            resolved_path = resolve_image_path(
                fig.image_path,
                fig.source_file,
                project_root,
            )
            
            if resolved_path is None:
                if verbose:
                    print(f"  Warning: Could not resolve {fig.image_path}")
                result.errors.append(f"Could not resolve: {fig.image_path}")
                continue
            
            # Generate new filename
            subfig_idx = idx if is_subfigure else None
            new_filename = generate_new_filename(fig, resolved_path, subfig_idx)
            new_path = resolved_path.parent / new_filename
            
            # Skip if already named correctly
            if resolved_path.name.lower() == new_filename.lower():
                if verbose:
                    print(f"  Figure {fig_num}: {resolved_path.name} (already correct)")
                continue
            
            # Create mapping
            mapping = RenameMapping(
                old_path=resolved_path,
                new_path=new_path,
                figure_number=fig_num,
            )
            result.mappings.append(mapping)
            
            if verbose:
                action = "Would rename" if dry_run else "Renaming"
                subfig_label = chr(ord('a') + idx) if is_subfigure else ""
                print(f"  {action} Figure {fig_num}{subfig_label}: {resolved_path.name} -> {new_filename}")
            
            # Track TeX file modification
            # Calculate new path relative to how it was referenced
            old_ref = fig.image_path
            
            # Determine the new reference path
            if "/" in old_ref or "\\" in old_ref:
                # Path includes directory
                old_dir = str(Path(old_ref).parent)
                new_ref = f"{old_dir}/{new_filename}"
            else:
                new_ref = new_filename
            
            # Remove extension if original didn't have one
            original_has_ext = Path(old_ref).suffix.lower() in IMAGE_EXTENSIONS
            if not original_has_ext:
                new_ref = str(Path(new_ref).with_suffix(""))
            
            if fig.source_file not in file_modifications:
                file_modifications[fig.source_file] = []
            
            file_modifications[fig.source_file].append((
                fig.start_pos,
                fig.end_pos,
                fig.full_match,
                fig.full_match.replace(old_ref, new_ref),
            ))
            
            # Rename the file
            if not dry_run:
                try:
                    shutil.move(str(resolved_path), str(new_path))
                except Exception as e:
                    result.errors.append(f"Failed to rename {resolved_path}: {e}")
    
    # Apply TeX file modifications
    for tex_file, modifications in file_modifications.items():
        if tex_file not in result.modified_files:
            result.modified_files.append(tex_file)
        
        if not dry_run:
            try:
                content = read_tex_file(tex_file)
                
                # Sort modifications by position (reverse order to preserve positions)
                modifications.sort(key=lambda x: x[0], reverse=True)
                
                for start, end, old_text, new_text in modifications:
                    content = content[:start] + new_text + content[end:]
                
                tex_file.write_text(content, encoding="utf-8")
            except Exception as e:
                result.errors.append(f"Failed to update {tex_file}: {e}")
    
    return result


def write_mapping_file(
    mappings: list[RenameMapping],
    output_path: Path,
) -> None:
    """
    Write a mapping file showing old names to new names.
    
    Args:
        mappings: List of rename mappings.
        output_path: Path for the output file.
    """
    lines = [
        "# Figure Rename Mapping",
        "# Generated by LaTeX Image Purger",
        "#",
        "# Format: figure_number | old_filename | new_filename",
        "#" + "=" * 60,
        "",
    ]
    
    for mapping in sorted(mappings, key=lambda m: m.figure_number):
        lines.append(
            f"Figure {mapping.figure_number:3d} | {mapping.old_path.name:40s} | {mapping.new_path.name}"
        )
    
    lines.append("")
    lines.append(f"# Total: {len(mappings)} files renamed")
    
    output_path.write_text("\n".join(lines), encoding="utf-8")

