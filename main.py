#!/usr/bin/env python3
"""
Backwards-compatible entry point for LaTeX Image Purger.

This file is kept for backwards compatibility. For new installations,
use the `latex-image-purger` command or import from the `latex_purger` package.

Usage:
    python main.py input_project.zip output_purged.zip
    python main.py input_project.zip output_purged.zip --dry-run
    python main.py input_project.zip output_purged.zip --verbose
"""

import sys

from latex_purger.cli import main

if __name__ == "__main__":
    sys.exit(main())
