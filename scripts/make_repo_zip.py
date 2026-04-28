#!/usr/bin/env python3
import os
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "repo_export.zip"
EXCLUDE_DIRS = {".venv", "venv", "build", "dist", ".git"}

def should_exclude(path: Path) -> bool:
    parts = set(path.parts)
    return any(p in EXCLUDE_DIRS for p in parts)

with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as zf:
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirpath = Path(dirpath)
        if should_exclude(dirpath.relative_to(ROOT)):
            # skip this entire directory
            dirnames[:] = []
            continue
        for fname in filenames:
            fp = dirpath / fname
            # skip the output archive if placed inside the workspace
            if fp.resolve() == OUT.resolve():
                continue
            arcname = fp.relative_to(ROOT)
            zf.write(fp, arcname)

print(f"Created: {OUT}")
