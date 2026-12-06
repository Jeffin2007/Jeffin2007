import os
from html import escape
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "source-prepped.png"
OUT = ROOT / "jeffin-ascii.svg"
STATIC = os.environ.get("STATIC", "0") == "1"

# bright (sparse) -> dark (dense); leading space clears white background
RAMP = " .`:-=+*cs#%@"

WIDTH = 370
HEIGHT = 400
COLS = 82
ROWS = 48
PAD_X = 14
TOP_Y = 48
LINE_H = 7.1
FONT_SIZE = 6.8


def image_to_ascii_rows(img_path: Path, cols: int, rows: int) -> list[str]:
    img = Image.open(img_path).convert("L")
    img = img.resize((cols, rows), Image.Resampling.LANCZOS)
    arr = np.asarray(img, dtype=np.float32)

    # Map brightness 255 (white) -> index 0 (' '), 0 (black) -> len(RAMP)-1 ('@')
    ramp_len = len(RAMP) - 1
    ascii_rows = []
    for r in range(rows):
        chars = []
        for c in range(cols):
            val = arr[r, c]
            if val >= 242:
                chars.append(" ")
            else:
                idx = int(round((1.0 - val / 242.0) * ramp_len))
                idx = max(1, min(ramp_len, idx))
                chars.append(RAMP[idx])
        ascii_rows.append("".join(chars).rstrip())
    return ascii_rows


def build_svg(ascii_rows: list[str]) -> str:
    defs = [
        f'    <clipPath id="ascii-card-clip"><rect x="0" y="0" width="{WIDTH}" height="{HEIGHT}" rx="10" /></clipPath>'
    ]
    text_nodes = []
    cursors = []

    wipe_w = WIDTH - PAD_X * 2
    row_dur = 0.16
    row_stagger = 0.042
    active_idx = 0

    for i, line in enumerate(ascii_rows):
        if not line.strip():
            continue
        y = TOP_Y + i * LINE_H
        escaped = escape(line).replace(" ", "&#160;")

        if STATIC:
            text_nodes.append(
                f'    <text x="{PAD_X}" y="{y:.1f}" font-size="{FONT_SIZE}" fill="#c9d1d9" xml:space="preserve">{escaped}</text>'
            )
        else:
            begin = 0.10 + active_idx * row_stagger
            clip_id = f"r{i}"
            clip_y = y - FONT_SIZE
            defs.append(
                f'    <clipPath id="{clip_id}">'
                f'<rect x="{PAD_X}" y="{clip_y:.1f}" width="0" height="{LINE_H + 2:.1f}">'
                f'<animate attributeName="width" from="0" to="{wipe_w}" begin="{begin:.3f}s" dur="{row_dur:.2f}s" fill="freeze" />'
                f'</rect></clipPath>'
            )
            text_nodes.append(
                f'    <text x="{PAD_X}" y="{y:.1f}" font-size="{FONT_SIZE}" fill="#c9d1d9" '
                f'clip-path="url(#{clip_id})" xml:space="preserve">{escaped}</text>'
            )
            cursors.append(
                f'    <rect x="{PAD_X}" y="{clip_y + 1:.1f}" width="4.2" height="{FONT_SIZE:.1f}" fill="#38bdf8" opacity="0">'
                f'<set attributeName="opacity" to="0.9" begin="{begin:.3f}s" dur="{row_dur:.2f}s" />'
                f'<animate attributeName="x" from="{PAD_X}" to="{PAD_X + wipe_w}" begin="{begin:.3f}s" dur="{row_dur:.2f}s" fill="freeze" />'
                f'</rect>'
            )
            active_idx += 1

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="Monochrome ASCII portrait of Jeffin Josva S">
  <defs>
{chr(10).join(defs)}
  </defs>
  <g clip-path="url(#ascii-card-clip)" font-family="'JetBrains Mono', 'Fira Code', 'SFMono-Regular', Consolas, monospace">
    <!-- Terminal background -->
    <rect x="0" y="0" width="{WIDTH}" height="{HEIGHT}" fill="#0d1117" />
    <!-- Title bar -->
    <rect x="0" y="0" width="{WIDTH}" height="34" fill="#161b22" />
    <line x1="0" y1="34" x2="{WIDTH}" y2="34" stroke="#21262d" stroke-width="1" />
    <circle cx="18" cy="17" r="5" fill="#ff5f56" opacity="0.85" />
    <circle cx="34" cy="17" r="5" fill="#ffbd2e" opacity="0.85" />
    <circle cx="50" cy="17" r="5" fill="#27c93f" opacity="0.85" />
    <text x="{WIDTH // 2}" y="21" text-anchor="middle" font-size="11.5" fill="#8b949e">jeffin@trichy — portrait</text>
    <!-- ASCII rows -->
{chr(10).join(text_nodes)}
    <!-- Typing cursors -->
{chr(10).join(cursors)}
  </g>
  <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{HEIGHT - 1}" rx="10" fill="none" stroke="#21262d" stroke-width="1" />
</svg>
'''


def main() -> None:
    ascii_rows = image_to_ascii_rows(SRC, COLS, ROWS)
    OUT.write_text(build_svg(ascii_rows), encoding="utf-8")
    print(f"Wrote {OUT} ({OUT.stat().st_size} bytes, {len(ascii_rows)} rows)")


if __name__ == "__main__":
    main()
