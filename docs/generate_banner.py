#!/usr/bin/env python3
"""Generate docs/flux-banner.svg: the README banner.

Draws short light strokes on a grid that follow a smooth flow field, colored
with the same formula as Flux's "Original" palette (place_lines.comp.wgsl):
red = 0.5 + vx, green = 0.665 * (0.5 + vy), blue = 0.5, opacity ~ speed.

Standard library only and deterministic:  python3 docs/generate_banner.py
"""

import math
from pathlib import Path

WIDTH, HEIGHT = 1200, 400
SPACING = 13  # grid spacing in pixels, like Flux's line grid
LINE_LENGTH = 26  # stroke length at full speed
LINE_WIDTH = 2.6

# A few vortices (x, y, strength, radius) give the field its swirls.
VORTICES = [
    (560, 120, 0.85, 150),
    (760, 300, -1.0, 170),
    (980, 110, 0.75, 140),
    (1120, 330, -0.65, 120),
    (380, 330, -0.5, 160),
]


def flow(x: float, y: float) -> tuple[float, float]:
    """Velocity at (x, y), roughly in -1..1 like the simulation output."""
    # Gentle diagonal drift with a slow wave, so calm areas still move.
    vx = 0.35 + 0.25 * math.sin(y / 70 + x / 260)
    vy = 0.18 * math.cos(x / 90 - y / 140)
    for cx, cy, strength, radius in VORTICES:
        dx, dy = x - cx, y - cy
        falloff = math.exp(-(dx * dx + dy * dy) / (2 * radius * radius))
        # Rotate around the center: perpendicular to the radius vector.
        vx += -dy / radius * strength * falloff
        vy += dx / radius * strength * falloff
    return vx, vy


def original_color(vx: float, vy: float) -> str:
    """Flux's "Original" palette: color follows the direction of motion."""
    clamp = lambda v: min(max(v, 0.0), 1.0)
    r = clamp(1.0 * (0.5 + vx))
    g = clamp(0.665 * (0.5 + vy))
    b = 0.5
    # Short #rgb form: 4 bits per channel is plenty for thin strokes.
    return "#{:x}{:x}{:x}".format(round(r * 15), round(g * 15), round(b * 15))


def strokes() -> list[str]:
    paths = []
    for row in range(-1, HEIGHT // SPACING + 2):
        for col in range(-1, WIDTH // SPACING + 2):
            # Offset every other row, so the grid reads less mechanical.
            x = col * SPACING + (SPACING / 2 if row % 2 else 0)
            y = row * SPACING
            vx, vy = flow(x, y)
            speed = math.hypot(vx, vy)
            opacity = min(2.5 * speed, 1.0) * 0.9
            if opacity < 0.08:
                continue
            # The text side (left) fades out so the title stays readable.
            fade = min(max((x - 250) / 420, 0.0), 1.0)
            opacity *= 0.12 + 0.88 * fade
            length = LINE_LENGTH * min(speed, 1.2) / 1.2
            ux, uy = vx / speed, vy / speed
            x2, y2 = x + ux * length, y + uy * length
            # Whole pixels and relative line ends keep the file small.
            dx, dy = round(x2 - x), round(y2 - y)
            paths.append(
                f'<path d="M{x:g} {y:g}l{dx} {dy}" '
                f'stroke="{original_color(vx, vy)}" opacity="{opacity:.1f}"/>'
            )
    return paths


def banner() -> str:
    lines = "\n".join(strokes())
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-labelledby="title desc">
<title id="title">Flux — Windows screensaver</title>
<desc id="desc">Flux Windows screensaver: short strokes of light in pink, orange, green and violet follow a swirling flow field on a dark background.</desc>
<defs>
<clipPath id="clip"><rect width="{WIDTH}" height="{HEIGHT}" rx="20"/></clipPath>
<linearGradient id="shade" x1="0" x2="1"><stop offset="0" stop-color="#0b0b12" stop-opacity=".95"/><stop offset=".42" stop-color="#0b0b12" stop-opacity=".55"/><stop offset=".6" stop-color="#0b0b12" stop-opacity="0"/></linearGradient>
</defs>
<g clip-path="url(#clip)">
<rect width="{WIDTH}" height="{HEIGHT}" fill="#0b0b12"/>
<g fill="none" stroke-width="{LINE_WIDTH}" stroke-linecap="round">
{lines}
</g>
<rect width="{WIDTH}" height="{HEIGHT}" fill="url(#shade)"/>
<g font-family="'Segoe UI', system-ui, -apple-system, sans-serif">
<text x="64" y="160" fill="#e9a07a" font-size="14" letter-spacing="3.5">WINDOWS SCREENSAVER</text>
<text x="58" y="268" fill="#f4f1ee" font-size="112" font-weight="600" letter-spacing="-4">Flux</text>
</g>
</g>
</svg>
"""


if __name__ == "__main__":
    out = Path(__file__).with_name("flux-banner.svg")
    out.write_text(banner(), encoding="utf-8")
    print(f"Wrote {out} ({out.stat().st_size // 1024} KB)")
