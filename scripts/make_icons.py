"""Draw the PWA app icons (192, 512 and a maskable 512) with Pillow.

Same design as web/img/logo.svg: asphalt tile, amber road with a dip, two signal arcs.
Run: python scripts/make_icons.py   (needs Pillow: pip install pillow)
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "web" / "img"
ASPHALT = (20, 22, 26, 255)
AMBER = (242, 169, 0, 255)
WHITE = (244, 244, 242, 255)


def quad(p0, p1, p2, n=40):
    """Points on a quadratic Bezier curve."""
    pts = []
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t**2 * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t**2 * p2[1]
        pts.append((x, y))
    return pts


def stroke(d: ImageDraw.ImageDraw, pts, width: float, fill) -> None:
    """Round-capped thick line: stamp discs densely along the path (no joint artefacts)."""
    r = width / 2
    for (x0, y0), (x1, y1) in zip(pts, pts[1:], strict=False):
        n = max(1, int(((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5 / (r / 4)))
        for i in range(n + 1):
            x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
            d.ellipse([x - r, y - r, x + r, y + r], fill=fill)


def draw(size: int, maskable: bool) -> Image.Image:
    """Icon at `size` px. Maskable icons keep the art inside the central 80 % safe zone."""
    scale = 4  # draw large, then downsample for smooth edges
    s = size * scale
    img = Image.new("RGBA", (s, s), ASPHALT if maskable else (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if not maskable:
        d.rounded_rectangle([0, 0, s - 1, s - 1], radius=int(s * 14 / 64), fill=ASPHALT)
    k = s / 64 * (0.78 if maskable else 1.0)
    off = (s - 64 * k) / 2

    def P(x, y):
        return (off + x * k, off + y * k)

    road = [P(8, 43), P(24, 43)] + quad(P(24, 43), P(32, 55), P(40, 43)) + [P(56, 43)]
    stroke(d, road, 5.5 * k, AMBER)
    for p0, p1, p2 in (((21, 27), (32, 14), (43, 27)), ((26.5, 32.5), (32, 26), (37.5, 32.5))):
        stroke(d, quad(P(*p0), P(*p1), P(*p2)), 4.5 * k, WHITE)
    return img.resize((size, size), Image.LANCZOS)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    draw(192, False).save(OUT / "icon-192.png")
    draw(512, False).save(OUT / "icon-512.png")
    draw(512, True).save(OUT / "icon-maskable-512.png")
    print("wrote icon-192.png, icon-512.png, icon-maskable-512.png in", OUT)


if __name__ == "__main__":
    main()
