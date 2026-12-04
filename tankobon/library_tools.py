"""Filesystem discovery and portable custom cover encoding."""
import os
from pathlib import Path
from io import BytesIO
from PIL import Image
from .archive import image_size, MAX_PAGE


def discover_archives(paths):
    found = set()
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            for root, dirs, files in os.walk(path, followlinks=False):
                dirs[:] = [d for d in dirs if not (Path(root)/d).is_symlink()]
                for name in files:
                    candidate = Path(root)/name
                    if not candidate.is_symlink() and candidate.suffix.lower() in ('.cbz', '.zip'):
                        found.add(str(candidate.resolve()))
        elif path.is_file() and path.suffix.lower() in ('.cbz', '.zip'):
            found.add(str(path.resolve()))
    return sorted(found)


def encode_cover(path):
    with open(path, 'rb') as stream:
        data = stream.read(MAX_PAGE + 1)
    if len(data) > MAX_PAGE:
        raise ValueError('Cover exceeds size limit')
    image_size(BytesIO(data))
    with Image.open(BytesIO(data)) as image:
        image.thumbnail((400, 600))
        out = BytesIO()
        image.convert('RGBA').save(out, format='PNG')
        return out.getvalue()
