"""Bounded, non-extracting CBZ access."""
import re
import stat
import zipfile
from pathlib import Path
from io import BytesIO
from PIL import Image

IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp', '.bmp', '.gif'}
MAX_PAGE = 64 * 1024**2
MAX_TOTAL = 8 * 1024**3
MAX_ENTRIES = 10000
MAX_PIXELS = 40_000_000
MAX_RATIO = 1000


def validate_archive(archive):
    entries = archive.infolist()
    if len(entries) > MAX_ENTRIES:
        raise ValueError('Too many archive entries')
    total = 0
    seen = set()
    pages = []
    for entry in entries:
        name = entry.filename
        normalized = name.replace('\\', '/')
        if normalized.startswith('/') or ':' in normalized.split('/')[0] or '..' in normalized.split('/'):
            raise ValueError('Unsafe archive path')
        if name in seen:
            raise ValueError('Duplicate archive entry')
        seen.add(name)
        if entry.flag_bits & 1 or stat.S_ISLNK(entry.external_attr >> 16):
            raise ValueError('Encrypted or symbolic-link entry is unsupported')
        total += entry.file_size
        if total > MAX_TOTAL or entry.file_size > MAX_PAGE:
            raise ValueError('Archive exceeds uncompressed size limit')
        if entry.file_size > 1024**2 and entry.file_size > MAX_RATIO * max(1, entry.compress_size):
            raise ValueError('Suspicious compression ratio')
        if not entry.is_dir() and Path(name).suffix.lower() in IMAGE_EXTENSIONS:
            pages.append(name)
    return sorted(pages, key=lambda n: [int(p) if p.isdigit() else p.casefold() for p in re.split(r'(\d+)', n)])


def get_pages(cbz_path):
    with zipfile.ZipFile(cbz_path) as archive:
        return validate_archive(archive)


def image_size(stream):
    with Image.open(stream) as image:
        w, h = image.size
        if w * h > MAX_PIXELS or max(w, h) > 20000:
            raise ValueError('Image exceeds dimension limit')
        if image.format not in {'JPEG','PNG','WEBP','BMP','GIF'}:
            raise ValueError('Unsupported image format')
        return w, h


def read_page(cbz_path, member_name):
    with zipfile.ZipFile(cbz_path) as archive:
        info = archive.getinfo(member_name)
        if info.file_size > MAX_PAGE or info.flag_bits & 1 or (info.file_size > 1024**2 and info.file_size > MAX_RATIO * max(1, info.compress_size)):
            raise ValueError('Unsafe page size or compression')
        with archive.open(info) as stream:
            data = stream.read(MAX_PAGE + 1)
        if len(data) > MAX_PAGE:
            raise ValueError('Page exceeds size limit')
    image_size(BytesIO(data))
    return data


def read_cover(cbz_path):
    pages = get_pages(cbz_path)
    if not pages:
        raise ValueError('No supported image pages found in this CBZ.')
    return read_page(cbz_path, pages[0]), len(pages)
