"""
Generate the placeholder artwork that ships with the repository.

The store has no licensed photography, so hero banners, gallery tiles and
product shots are drawn locally: flat SVG scenes for the decorative slots and
PNG product shots (via Pillow) so `Product.ap_image` points at a real file.

Usage:  python tools/generate_assets.py
"""

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_IMAGES = BASE_DIR / "static" / "images"
PRODUCT_IMAGES = BASE_DIR / "media" / "products"

# name -> (background gradient, petal colour, leaf colour)
PALETTES = {
    "blush": ("#ffe3ec", "#ff8fab", "#7bb661"),
    "sunrise": ("#fff3d6", "#ffb703", "#8ab17d"),
    "lavender": ("#ece4ff", "#9d7bea", "#6a994e"),
    "coral": ("#ffe8e0", "#f4795b", "#5f8d4e"),
    "cream": ("#fdf6ec", "#e5989b", "#84a98c"),
    "mint": ("#e3f5ef", "#4cb5a5", "#5c8d4e"),
}


def _hex_to_rgb(value):
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def _flower_svg(cx, cy, radius, petal, centre="#ffd166", petals=8):
    """Return the SVG markup for one stylised flower head."""
    parts = []
    for index in range(petals):
        angle = (360 / petals) * index
        parts.append(
            f'<ellipse cx="{cx}" cy="{cy - radius * 0.55:.1f}" rx="{radius * 0.28:.1f}" '
            f'ry="{radius * 0.55:.1f}" fill="{petal}" fill-opacity="0.9" '
            f'transform="rotate({angle:.1f} {cx} {cy})"/>'
        )
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="{radius * 0.22:.1f}" fill="{centre}"/>')
    return "".join(parts)


def write_hero(path, title_palette, width=1600, height=640, seed=1):
    """A wide banner: gradient sky, soft hills and a scattering of flowers."""
    random.seed(seed)
    background, petal, leaf = PALETTES[title_palette]
    flowers = "".join(
        _flower_svg(
            random.randint(60, width - 60),
            random.randint(int(height * 0.45), height - 40),
            random.randint(28, 62),
            petal,
        )
        for _ in range(18)
    )
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">
  <defs>
    <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="100%" stop-color="{background}"/>
    </linearGradient>
  </defs>
  <rect width="{width}" height="{height}" fill="url(#sky)"/>
  <path d="M0 {height * 0.72:.0f} Q {width * 0.25:.0f} {height * 0.58:.0f} {width * 0.5:.0f} {height * 0.7:.0f}
           T {width} {height * 0.66:.0f} L {width} {height} L 0 {height} Z" fill="{leaf}" fill-opacity="0.35"/>
  <path d="M0 {height * 0.84:.0f} Q {width * 0.3:.0f} {height * 0.74:.0f} {width * 0.6:.0f} {height * 0.86:.0f}
           T {width} {height * 0.82:.0f} L {width} {height} L 0 {height} Z" fill="{leaf}" fill-opacity="0.55"/>
  {flowers}
</svg>
"""
    path.write_text(svg, encoding="utf-8")


def write_gallery_tile(path, palette, index, size=520):
    """A square studio tile with three overlapping flower heads."""
    background, petal, leaf = PALETTES[palette]
    heads = "".join(
        _flower_svg(
            size * cx,
            size * cy,
            size * r,
            petal if i % 2 == 0 else leaf,
            petals=6 + i,
        )
        for i, (cx, cy, r) in enumerate([(0.32, 0.38, 0.2), (0.66, 0.55, 0.26), (0.44, 0.74, 0.16)])
    )
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" width="{size}" height="{size}">
  <rect width="{size}" height="{size}" fill="{background}"/>
  <circle cx="{size * 0.8:.0f}" cy="{size * 0.2:.0f}" r="{size * 0.18:.0f}" fill="#ffffff" fill-opacity="0.55"/>
  {heads}
  <text x="{size / 2:.0f}" y="{size - 24}" text-anchor="middle" font-family="Segoe UI, sans-serif"
        font-size="20" fill="#2f2a32" fill-opacity="0.55">BLOOM studio {index}</text>
</svg>
"""
    path.write_text(svg, encoding="utf-8")


def write_placeholder(path, size=600):
    background, petal, leaf = PALETTES["cream"]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" width="{size}" height="{size}">
  <rect width="{size}" height="{size}" fill="{background}"/>
  {_flower_svg(size / 2, size / 2 - 20, size * 0.24, petal)}
  <rect x="{size / 2 - 6:.0f}" y="{size / 2 + 20:.0f}" width="12" height="{size * 0.22:.0f}" fill="{leaf}"/>
  <text x="{size / 2:.0f}" y="{size - 40}" text-anchor="middle" font-family="Segoe UI, sans-serif"
        font-size="26" fill="#2f2a32" fill-opacity="0.5">Image coming soon</text>
</svg>
"""
    path.write_text(svg, encoding="utf-8")


def write_favicon(path):
    svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">
  <rect width="64" height="64" rx="14" fill="#fff7f9"/>
  <g>%s</g>
</svg>
""" % _flower_svg(32, 30, 20, "#d6336c")
    path.write_text(svg, encoding="utf-8")


def write_product_png(path, palette, seed):
    """Draw a soft bouquet-style product shot with Pillow."""
    random.seed(seed)
    background, petal, leaf = (_hex_to_rgb(c) for c in PALETTES[palette])
    size = (800, 800)
    image = Image.new("RGB", size, background)
    draw = ImageDraw.Draw(image, "RGBA")

    # Vase
    draw.polygon(
        [(320, 560), (480, 560), (452, 760), (348, 760)],
        fill=(255, 255, 255, 235),
        outline=(0, 0, 0, 25),
    )

    # Stems + flower heads arranged in a fan.
    heads = []
    for i in range(9):
        angle = math.radians(-110 + i * 14)
        length = random.randint(210, 300)
        x = 400 + math.cos(angle) * length
        y = 570 + math.sin(angle) * length
        draw.line([(400, 570), (x, y)], fill=leaf + (230,), width=9)
        heads.append((x, y, random.randint(52, 78)))

    for x, y, radius in heads:
        shade = tuple(min(255, c + random.randint(-25, 35)) for c in petal)
        for index in range(7):
            a = math.radians((360 / 7) * index)
            px, py = x + math.cos(a) * radius * 0.55, y + math.sin(a) * radius * 0.55
            draw.ellipse(
                [px - radius * 0.45, py - radius * 0.45, px + radius * 0.45, py + radius * 0.45],
                fill=shade + (235,),
            )
        draw.ellipse([x - radius * 0.24, y - radius * 0.24, x + radius * 0.24, y + radius * 0.24],
                     fill=(255, 209, 102, 255))

    image = image.filter(ImageFilter.SMOOTH_MORE)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, "PNG", optimize=True)


# Product slug -> palette; consumed by the `seed_demo_data` command.
PRODUCT_ART = {
    "rose-romance": "blush",
    "sunlit-tulips": "sunrise",
    "lavender-dream": "lavender",
    "coral-peonies": "coral",
    "white-lily-grace": "cream",
    "eucalyptus-mint": "mint",
    "sunflower-burst": "sunrise",
    "orchid-elegance": "lavender",
    "wildflower-basket": "blush",
    "succulent-trio": "mint",
    "birthday-brights": "coral",
    "everyday-posy": "cream",
}


def main():
    STATIC_IMAGES.mkdir(parents=True, exist_ok=True)
    PRODUCT_IMAGES.mkdir(parents=True, exist_ok=True)

    write_hero(STATIC_IMAGES / "hero-1.svg", "blush", seed=7)
    write_hero(STATIC_IMAGES / "hero-2.svg", "sunrise", seed=21)
    for i, palette in enumerate(["blush", "sunrise", "lavender", "coral", "cream", "mint"], start=1):
        write_gallery_tile(STATIC_IMAGES / f"gallery-{i}.svg", palette, i)
    write_placeholder(STATIC_IMAGES / "placeholder.svg")
    write_favicon(STATIC_IMAGES / "favicon.svg")

    for seed, (slug, palette) in enumerate(PRODUCT_ART.items(), start=1):
        write_product_png(PRODUCT_IMAGES / f"{slug}.png", palette, seed)

    print(f"Wrote artwork to {STATIC_IMAGES} and {PRODUCT_IMAGES}")


if __name__ == "__main__":
    main()
