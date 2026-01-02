# LaTeX Image Purger

**Remove unused images from LaTeX projects with a single command.**

LaTeX Image Purger scans your LaTeX project for `\includegraphics` commands and removes any image files that aren't referenced. Perfect for cleaning up Overleaf projects before submission or archiving.

## Features

- 🔍 **Smart Detection**: Parses `\includegraphics` and `\graphicspath` commands
- 📦 **ZIP Support**: Works directly with Overleaf exports (ZIP files)
- 🔒 **Safe**: Dry-run mode to preview changes before deletion
- 🚀 **Fast**: No external dependencies, pure Python
- 📝 **Verbose Mode**: Detailed output for debugging

## Installation

### From PyPI (recommended)

```bash
pip install latex-image-purger
```

### From Source

```bash
git clone https://github.com/tomasrojasc/Latex-Image-Purger.git
cd Latex-Image-Purger
pip install -e .
```

## Quick Start

```bash
# Basic usage
latex-image-purger input_project.zip output_cleaned.zip

# Preview what would be removed (dry-run)
latex-image-purger input_project.zip output_cleaned.zip --dry-run

# Verbose output
latex-image-purger input_project.zip output_cleaned.zip --verbose
```

## Usage

```
latex-image-purger [-h] [--dry-run] [--verbose] [--version] input_zip output_zip

Purge unused figures and images from a LaTeX project ZIP.

positional arguments:
  input_zip      Path to input LaTeX project ZIP (e.g., from Overleaf)
  output_zip     Path to write the purged ZIP

options:
  -h, --help     Show this help message and exit
  --dry-run      Don't delete files; just show what would be removed
  --verbose, -v  Print detailed progress information
  --version      Show program's version number and exit
```

## How It Works

1. **Extract**: Unzips your LaTeX project to a temporary directory
2. **Scan**: Parses all TeX and template files for:
   - `\includegraphics` commands (with or without options)
   - `\graphicspath` declarations
   
   **Scanned file types:**
   - TeX files: `.tex`, `.pdf_tex`
   - Template files: `.cls`, `.sty`, `.def`, `.clo`, `.lco`, `.bbx`, `.cbx`, `.dtx`
   
3. **Resolve**: Maps each reference to actual files, handling:
   - Relative paths from the TeX file location
   - `\graphicspath` prefixes
   - Missing extensions (tries common formats: `.pdf`, `.png`, `.jpg`, etc.)
4. **Purge**: Removes image files not referenced by any `\includegraphics`
5. **Repack**: Creates a new ZIP with the cleaned project

### Supported Image Formats

LaTeX Image Purger recognizes these image extensions:
- `.pdf`, `.png`, `.jpg`, `.jpeg`
- `.eps`, `.svg`
- `.tif`, `.tiff`, `.bmp`, `.gif`

## Examples

### Basic Cleanup

```bash
# Download your project from Overleaf as a ZIP
# Then run:
latex-image-purger my-paper.zip my-paper-cleaned.zip
```

### Check Before Deleting

```bash
# See what would be removed without actually deleting
latex-image-purger my-paper.zip my-paper-cleaned.zip --dry-run --verbose
```

### Verbose Output

```bash
$ latex-image-purger project.zip cleaned.zip --verbose
Extracting: project.zip
Project root: /tmp/latex_purge_xxx/project
Found 5 TeX-like files to scan.
Found 23 \includegraphics references.

Unresolved \includegraphics refs (may be macros or generated paths):
  - \logopath  (in header.tex)

Removing: old_figures/draft_v1.png
Removing: unused/experiment_backup.pdf

Summary:
  Used images:    18
  Total images:   20
  Removed:        2

Done. 2 unused images removed. Output written to: cleaned.zip
```

## Python API

You can also use LaTeX Image Purger as a library:

```python
from pathlib import Path
from latex_purger import purge_unused_images

# Purge a project directory
result = purge_unused_images(
    project_root=Path("./my-latex-project"),
    dry_run=False,
    verbose=True,
)

print(f"Kept {result.kept_count} images")
print(f"Removed {result.removal_count} images")

# Check unresolved references (might be macros)
for ref in result.unresolved_refs:
    print(f"Could not resolve: {ref}")
```

## Project Structure

```
latex_purger/
├── __init__.py      # Package exports
├── cli.py           # Command-line interface
├── constants.py     # File extensions, regex patterns
├── models.py        # Data classes (FoundReference, PurgeResult)
├── parser.py        # TeX file parsing
├── resolver.py      # Path resolution logic
├── archive.py       # ZIP handling
└── purger.py        # Core purging algorithm
```

## How Template Assets Are Protected

LaTeX Image Purger uses a **conservative approach** to avoid deleting template assets:

- **Only images in "figures" directories are candidates for removal**
- Images at the project root or in other directories are **preserved by default**
- This protects template logos, placeholders, and other assets that might not be explicitly referenced

Recognized figures directories (case-insensitive):
- `images`, `image`, `img`, `imgs`
- `figures`, `figure`, `fig`, `figs`
- `graphics`, `gfx`
- `assets`, `media`
- `plots`, `diagrams`
- `pictures`, `pics`

## Limitations

- **Best-effort parsing**: LaTeX Image Purger uses regex, not a full TeX parser. It handles most common cases but may miss:
  - Dynamically generated paths (e.g., `\includegraphics{\mypath}`)
  - Complex macro expansions
  - Paths constructed with `\input` or custom commands

- **Comments**: Lines commented with `%` are ignored, but complex comment patterns might not be detected.

- **No BibTeX**: Bibliography files (`.bib`) are not scanned for image references.

- **Case sensitivity**: File matching is case-insensitive to handle macOS/Windows filesystems.

## Development

### Setup

```bash
# Clone the repository
git clone https://github.com/tomasrojasc/Latex-Image-Purger.git
cd Latex-Image-Purger

# Install with development dependencies
pip install -e ".[dev]"
```

### Running Tests

```bash
pytest
```

### Code Quality

```bash
# Linting
ruff check .

# Type checking
mypy latex_purger
```

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

MIT License - see [LICENSE](LICENSE) for details.

## Acknowledgments

Built for researchers and academics who need to clean up their LaTeX projects before journal submission.

