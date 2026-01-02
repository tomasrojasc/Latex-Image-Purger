"""
Command-line interface for LaTeX Purger.

This module provides the main entry point for the latex-purger command.
"""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

from latex_purger import __version__
from latex_purger.archive import create_zip, extract_zip, find_project_root
from latex_purger.purger import purge_unused_images


def create_parser() -> argparse.ArgumentParser:
    """Create and configure the argument parser."""
    parser = argparse.ArgumentParser(
        prog="latex-image-purger",
        description=(
            "Purge unused figures and images from a LaTeX project ZIP. "
            "Scans all .tex files for \\includegraphics commands and removes "
            "any image files that are not referenced."
        ),
        epilog=(
            "Examples:\n"
            "  %(prog)s input.zip output.zip\n"
            "  %(prog)s input.zip output.zip --dry-run\n"
            "  %(prog)s input.zip output.zip --verbose"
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
        help="Don't delete files; just show what would be removed.",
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
            result = purge_unused_images(
                project_root,
                dry_run=args.dry_run,
                verbose=args.verbose,
            )
            
            # Create output ZIP
            if args.verbose:
                print(f"\nWriting output ZIP: {args.output_zip}")
            create_zip(project_root, args.output_zip)
            
            # Final summary
            action = "would be removed" if args.dry_run else "removed"
            print(
                f"Done. {result.removal_count} unused images {action}. "
                f"Output written to: {args.output_zip}"
            )
            
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())

