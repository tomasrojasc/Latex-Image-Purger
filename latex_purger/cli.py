"""
Command-line interface for LaTeX Image Purger.

This module provides the main entry point for the latex-image-purger command.
"""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

from latex_purger import __version__
from latex_purger.archive import create_zip, extract_zip, find_project_root
from latex_purger.purger import purge_unused_images
from latex_purger.renamer import rename_figures, write_mapping_file


def create_parser() -> argparse.ArgumentParser:
    """Create and configure the argument parser."""
    parser = argparse.ArgumentParser(
        prog="latex-image-purger",
        description=(
            "Purge unused figures and images from a LaTeX project ZIP. "
            "Scans all .tex files for \\includegraphics commands and removes "
            "any image files that are not referenced. Optionally rename figures "
            "to match their figure numbers (fig1.pdf, fig2.pdf, etc.)."
        ),
        epilog=(
            "Examples:\n"
            "  %(prog)s input.zip output.zip\n"
            "  %(prog)s input.zip output.zip --dry-run\n"
            "  %(prog)s input.zip output.zip --rename\n"
            "  %(prog)s input.zip output.zip --rename --verbose"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    
    parser.add_argument(
        "input_zip",
        type=Path,
        help="Path to input LaTeX project ZIP (e.g., from Overleaf).",
    )
    
    parser.add_argument(
        "output_zip",
        type=Path,
        help="Path to write the purged ZIP.",
    )
    
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Don't make changes; just show what would be done.",
    )
    
    parser.add_argument(
        "--rename", "-r",
        action="store_true",
        help=(
            "Rename images to match figure numbers (fig1.pdf, fig2.pdf, etc.). "
            "Updates TeX files and creates a mapping file."
        ),
    )
    
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Print detailed progress information.",
    )
    
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    
    return parser


def main(argv: list[str] | None = None) -> int:
    """
    Main entry point for the CLI.
    
    Args:
        argv: Command-line arguments (defaults to sys.argv[1:]).
        
    Returns:
        Exit code (0 for success, non-zero for errors).
    """
    parser = create_parser()
    args = parser.parse_args(argv)
    
    # Validate input
    if not args.input_zip.exists():
        print(f"Error: Input ZIP not found: {args.input_zip}", file=sys.stderr)
        return 1
    
    if not args.input_zip.is_file():
        print(f"Error: Input path is not a file: {args.input_zip}", file=sys.stderr)
        return 1
    
    try:
        with tempfile.TemporaryDirectory(prefix="latex_purge_") as temp_dir:
            work_dir = Path(temp_dir) / "project"
            work_dir.mkdir(parents=True, exist_ok=True)
            
            # Extract ZIP
            if args.verbose:
                print(f"Extracting: {args.input_zip}")
            extract_zip(args.input_zip, work_dir)
            
            # Find project root (handle nested directories)
            project_root = find_project_root(work_dir)
            if args.verbose:
                print(f"Project root: {project_root}")
            
            # Purge unused images
            purge_result = purge_unused_images(
                project_root,
                dry_run=args.dry_run,
                verbose=args.verbose,
            )
            
            # Rename figures if requested
            rename_result = None
            if args.rename:
                if args.verbose:
                    print("\n" + "=" * 50)
                    print("Renaming figures to match figure numbers...")
                    print("=" * 50)
                
                rename_result = rename_figures(
                    project_root,
                    dry_run=args.dry_run,
                    verbose=args.verbose,
                )
                
                # Write mapping file
                if rename_result.mappings and not args.dry_run:
                    mapping_file = project_root / "figure_rename_mapping.txt"
                    write_mapping_file(rename_result.mappings, mapping_file)
                    if args.verbose:
                        print(f"\nMapping file written to: {mapping_file.name}")
            
            # Create output ZIP
            if args.verbose:
                print(f"\nWriting output ZIP: {args.output_zip}")
            create_zip(project_root, args.output_zip)
            
            # Final summary
            action = "would be removed" if args.dry_run else "removed"
            summary_parts = [f"{purge_result.removal_count} unused images {action}"]
            
            if rename_result and rename_result.mappings:
                rename_action = "would be renamed" if args.dry_run else "renamed"
                summary_parts.append(f"{len(rename_result.mappings)} figures {rename_action}")
            
            print(f"Done. {', '.join(summary_parts)}. Output written to: {args.output_zip}")
            
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())

