"""
LaTeX Image Purger - Remove unused images from LaTeX projects.

A command-line tool that scans LaTeX projects for \\includegraphics commands
and removes any image files that are not referenced.
"""

__version__ = "0.1.0"
__author__ = "NanoLab"

from latex_purger.purger import purge_unused_images

__all__ = ["purge_unused_images", "__version__"]

