"""
Apple II (AppleSoft BASIC) low-res image converter
- Input: JPG/PNG/etc
- Output:
  1) 40x40 grid quantized + Floyd–Steinberg dithered to Apple II lo-res 16-color palette
  2) An AppleSoft BASIC program that draws it in GR mode using DATA statements

Usage:
  pip install pillow
  python a2_lores_dither.py input.jpg output.bas
"""

from __future__ import annotations
import sys
import math
from dataclasses import dataclass
from typing import List, Tuple
from PIL import Image


# Apple II lo-res color indices (as you listed)
# 0=black, 1=red, 2=dark blue, 3=purple, 4=dark green, 5=dark gray, 6=medium blue,
# 7=light blue, 8=brown, 9=orange, 10=light gray, 11=pink, 12=light green,
# 13=yellow, 14=aquamarine, 15=white

# Reasonable RGB approximations for Apple II lo-res colors.
# (There are multiple “right” answers depending on monitor/NTSC artifacts; this is a practical palette.)
A2_LORES_PALETTE: List[Tuple[int, int, int]] = [
    (0, 0, 0),         # 0 black
    (227, 30, 96),     # 1 red
    (96, 78, 189),     # 2 dark blue
    (255, 68, 253),    # 3 purple
    (0, 163, 96),      # 4 dark green
    (156, 156, 156),   # 5 dark gray
    (20, 207, 253),    # 6 medium blue
    (208, 195, 255),   # 7 light blue
    (96, 114, 3),      # 8 brown
    (255, 106, 60),    # 9 orange
    (156, 156, 156),   # 10 light gray (often close to “gray” on many palettes)
    (255, 160, 208),   # 11 pink
    (20, 245, 60),     # 12 light green
    (255, 235, 60),    # 13 yellow
    (20, 255, 208),    # 14 aquamarine
    (255, 255, 255),   # 15 white
]


def nearest_palette_index(r: float, g: float, b: float) -> int:
    """Return palette index with minimum squared Euclidean distance."""
    best_i = 0
    best_d = float("inf")
    for i, (pr, pg, pb) in enumerate(A2_LORES_PALETTE):
        dr = r - pr
        dg = g - pg
        db = b - pb
        d = dr * dr + dg * dg + db * db
        if d < best_d:
            best_d = d
            best_i = i
    return best_i


def floyd_steinberg_dither_to_40x40(img: Image.Image) -> List[List[int]]:
    """
    Convert image -> 40x40, then Floyd–Steinberg dither into 16-color Apple II lo-res palette.
    Returns a 40x40 grid of palette indices: grid[y][x] in 0..15
    """
    # Convert to RGB and resize to 40x40.
    # LANCZOS is good for downsampling; you can change to BILINEAR if you prefer.
    im = img.convert("RGB").resize((40, 40), Image.Resampling.LANCZOS)

    # Work buffer as floats for error diffusion
    w, h = im.size
    buf = [[list(im.getpixel((x, y))) for x in range(w)] for y in range(h)]  # [y][x] = [r,g,b] floats-ish

    out: List[List[int]] = [[0] * w for _ in range(h)]

    def clamp(v: float) -> float:
        return 0.0 if v < 0.0 else 255.0 if v > 255.0 else v

    for y in range(h):
        for x in range(w):
            r, g, b = buf[y][x]
            r = float(r); g = float(g); b = float(b)

            idx = nearest_palette_index(r, g, b)
            pr, pg, pb = A2_LORES_PALETTE[idx]
            out[y][x] = idx

            # Quantization error
            er = r - pr
            eg = g - pg
            eb = b - pb

            # Floyd–Steinberg weights:
            #   x+1,y   : 7/16
            #   x-1,y+1 : 3/16
            #   x,  y+1 : 5/16
            #   x+1,y+1 : 1/16
            def add_error(nx: int, ny: int, factor: float) -> None:
                if 0 <= nx < w and 0 <= ny < h:
                    nr, ng, nb = buf[ny][nx]
                    nr = clamp(float(nr) + er * factor)
                    ng = clamp(float(ng) + eg * factor)
                    nb = clamp(float(nb) + eb * factor)
                    buf[ny][nx] = [nr, ng, nb]

            add_error(x + 1, y,     7.0 / 16.0)
            add_error(x - 1, y + 1, 3.0 / 16.0)
            add_error(x,     y + 1, 5.0 / 16.0)
            add_error(x + 1, y + 1, 1.0 / 16.0)

    return out


def write_applesoft_bas(grid: List[List[int]], out_path: str) -> None:
    """
    Writes an AppleSoft BASIC program that draws the 40x40 grid in GR mode.
    Uses DATA statements to avoid 1600 explicit PLOT lines.
    """
    if len(grid) != 40 or any(len(row) != 40 for row in grid):
        raise ValueError("Grid must be 40x40")

    lines: List[str] = []

    # Main program
    lines.append("10 GR:HOME")
    lines.append("20 FOR Y=0 TO 39")
    lines.append("30 FOR X=0 TO 39")
    lines.append("40 READ C:COLOR= C:PLOT X,Y")
    lines.append("50 NEXT X:NEXT Y")
    lines.append("60 END")

    # DATA statements: 40*40 = 1600 values
    # Pack 20 values per DATA line to keep lines shorter.
    data_vals: List[int] = []
    for y in range(40):
        for x in range(40):
            v = int(grid[y][x])
            if v < 0 or v > 15:
                v = max(0, min(15, v))
            data_vals.append(v)

    line_no = 1000
    per_line = 20
    for i in range(0, len(data_vals), per_line):
        chunk = data_vals[i:i + per_line]
        lines.append(f"{line_no} DATA " + ",".join(str(v) for v in chunk))
        line_no += 10

    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def main(argv: List[str]) -> int:
    if len(argv) < 3:
        print("Usage: python a2_lores_dither.py input.jpg output.bas")
        return 2

    in_path = argv[1]
    out_bas = argv[2]

    img = Image.open(in_path)
    grid = floyd_steinberg_dither_to_40x40(img)
    write_applesoft_bas(grid, out_bas)

    print(f"Wrote AppleSoft BASIC program: {out_bas}")
    print("Tip: In AppleSoft, run it; it will GR+HOME then plot the image from DATA.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
