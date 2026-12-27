"""Creates a clean, submission-ready ZIP archive of Twiggy Genie (frontend + backend + clean dataset + reports)."""

from __future__ import annotations

import os
import zipfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
OUTPUT_ZIP = PROJECT_ROOT.parent / "twiggy-genie-production-final.zip"

EXCLUDE_DIRS = {
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    "dist",
    ".vite",
    ".git",
}
EXCLUDE_FILES = {".env", ".env.local"}
EXCLUDE_EXTS = {".pyc", ".pyo", ".db", ".sqlite3", ".zip"}


def build_zip() -> Path:
    file_count = 0
    with zipfile.ZipFile(OUTPUT_ZIP, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(PROJECT_ROOT):
            dirs[:] = [d for d in sorted(dirs) if d not in EXCLUDE_DIRS]
            for name in sorted(files):
                if name in EXCLUDE_FILES or Path(name).suffix.lower() in EXCLUDE_EXTS:
                    continue
                full_path = Path(root) / name
                rel_path = Path("twiggy-genie") / full_path.relative_to(PROJECT_ROOT)
                zf.write(full_path, rel_path.as_posix())
                file_count += 1
    size_mb = OUTPUT_ZIP.stat().st_size / (1024 * 1024)
    print(f"Created {OUTPUT_ZIP} ({file_count} files, {size_mb:.2f} MB)")
    return OUTPUT_ZIP


if __name__ == "__main__":
    build_zip()
