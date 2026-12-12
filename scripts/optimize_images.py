
import argparse
import hashlib
import json
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps, features


# ==================================================
# LEELA KSHETRA 2.0
# Automated Image Optimization Engine
# ==================================================

ROOT = Path(__file__).resolve().parents[1]

SOURCE = ROOT / 'image_originals'
OUTPUT = ROOT / 'static' / 'images' / 'optimized'
MANIFEST = OUTPUT / 'manifest.json'

EXTENSIONS = {'.jpg', '.jpeg', '.png', '.jfif'}

# Responsive image widths and size targets in KiB
BUDGETS = {
    320: 45,
    480: 80,
    768: 180,
    1024: 250,
    1440: 350,
    1920: 500
}

QUALITIES = (84, 80, 76, 72, 68)
POLICY = 'webp-v1'


# ==================================================
# File utilities
# ==================================================

def digest(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def write_atomic(path, data):
    temporary = path.with_name(path.name + '.tmp')

    temporary.write_bytes(data)
    temporary.replace(path)


# ==================================================
# Adaptive WebP compression
# ==================================================

def encode(image, budget):
    for quality in QUALITIES:
        buffer = BytesIO()

        image.save(
            buffer,
            'WEBP',
            quality=quality,
            method=4
        )

        data = buffer.getvalue()

        if len(data) <= budget * 1024:
            break

    return data, quality


# ==================================================
# Responsive image generation
# ==================================================

def convert(path, checksum):
    variants = []

    with Image.open(path) as original:

        # Correct camera orientation
        image = ImageOps.exif_transpose(original)

        # Preserve transparency where available
        transparent = (
            'A' in image.getbands()
            or 'transparency' in image.info
        )

        image = image.convert(
            'RGBA' if transparent else 'RGB'
        )

        # Remove unnecessary image metadata
        image.info.clear()

        # Never upscale smaller photographs
        widths = sorted({
            min(width, image.width)
            for width in BUDGETS
        })

        for width in widths:

            # Preserve original aspect ratio
            height = max(
                1,
                round(image.height * width / image.width)
            )

            resized = image.resize(
                (width, height),
                Image.Resampling.LANCZOS
            )

            limit = next(
                BUDGETS[w]
                for w in BUDGETS
                if w >= width
            )

            data, quality = encode(resized, limit)

            name = f'{path.stem}-{width}.webp'

            write_atomic(OUTPUT / name, data)

            variants.append(dict(
                file=f'images/optimized/{name}',
                width=width,
                height=height,
                bytes=len(data),
                quality=quality,
                over_budget=len(data) > limit * 1024
            ))

    return dict(
        source_sha256=checksum,
        canonical=path.name,
        variants=variants
    )


# ==================================================
# Existing optimization cache
# ==================================================

def cached(entry, checksum, name):
    return (
        entry.get('source_sha256') == checksum
        and entry.get('canonical') == name
        and bool(entry.get('variants'))
        and all(
            (ROOT / 'static' / v['file']).is_file()
            and (
                ROOT / 'static' / v['file']
            ).stat().st_size == v['bytes']
            for v in entry['variants']
        )
    )


# ==================================================
# Main optimization pipeline
# ==================================================

def main():

    parser = argparse.ArgumentParser(
        description='Optimize temple photographs.'
    )

    parser.add_argument(
        '--dry-run',
        action='store_true'
    )

    args = parser.parse_args()

    if not features.check('webp'):
        raise SystemExit(
            'Pillow WebP support is unavailable.'
        )

    if not SOURCE.is_dir():
        raise SystemExit(
            f'Missing original image backup: {SOURCE}'
        )

    # Scan only main website photographs.
    # Exclude favicon and documentation screenshots.
    paths = sorted(
        (
            p for p in SOURCE.iterdir()
            if p.is_file()
            and p.suffix.lower() in EXTENSIONS
            and p.name.lower() != 'favicon.png'
        ),
        key=lambda p: p.name.casefold()
    )

    if not paths:
        raise SystemExit(
            'No source photographs found.'
        )

    # Prevent output filename collisions
    if len({p.stem.casefold() for p in paths}) != len(paths):
        raise SystemExit(
            'Conflicting image names; resolve before optimizing.'
        )

    checksums = {
        p: digest(p)
        for p in paths
    }

    original_bytes = sum(
        p.stat().st_size for p in paths
    )

    print(f'Source photographs: {len(paths)}')

    print(
        f'Unique photographs: '
        f'{len(set(checksums.values()))}'
    )

    print(
        f'Original size: '
        f'{original_bytes / 1024**2:.2f} MiB'
    )

    # Preview without creating or modifying files
    if args.dry_run:
        print(
            'Dry run complete. No files created or modified.'
        )
        return

    # Create output directory automatically
    OUTPUT.mkdir(
        parents=True,
        exist_ok=True
    )

    old = (
        json.loads(MANIFEST.read_text(encoding='utf-8'))
        if MANIFEST.exists()
        else {}
    )

    old_images = (
        old.get('images', {})
        if old.get('policy') == POLICY
        else {}
    )

    images, unique = {}, {}

    for path, checksum in checksums.items():

        # Reuse optimized variants for identical photographs
        if checksum in unique:

            entry = unique[checksum]

            print(
                f'ALIAS {path.name} -> {entry["canonical"]}'
            )

        else:
            entry = old_images.get(path.name, {})

            # Skip unchanged, previously optimized files
            if cached(entry, checksum, path.name):

                print(f'SKIP  {path.name}')

            else:

                entry = convert(path, checksum)

                print(
                    f'WEBP  {path.name} '
                    f'({len(entry["variants"])} variants)'
                )

            unique[checksum] = entry

        images[path.name] = entry

    # Save responsive image metadata
    manifest = dict(
        policy=POLICY,
        images=images
    )

    write_atomic(
        MANIFEST,
        (
            json.dumps(
                manifest,
                indent=2,
                ensure_ascii=False
            ) + '\n'
        ).encode('utf-8')
    )

    # Calculate optimization statistics
    variants = [
        v
        for entry in unique.values()
        for v in entry['variants']
    ]

    optimized_bytes = sum(
        v['bytes'] for v in variants
    )

    print(
        f'WebP files referenced: {len(variants)}'
    )

    print(
        f'Optimized size: '
        f'{optimized_bytes / 1024**2:.2f} MiB'
    )

    print(
        f'Storage reduction: '
        f'{100 * (1 - optimized_bytes / original_bytes):.2f}%'
    )

    print(
        f'Variants above target: '
        f'{sum(v["over_budget"] for v in variants)}'
    )

    print(f'Manifest: {MANIFEST}')

    print('Original files unchanged.')


if __name__ == '__main__':
    main()
