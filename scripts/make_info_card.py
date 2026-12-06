import os
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "info-card.svg"
STATIC = os.environ.get("STATIC", "0") == "1"

WIDTH = 490
HEIGHT = 400

ROWS = [
    ("Now", "GovTech Initiative Lead @ TCC"),
    ("Location", "Tiruchirappalli, India"),
    ("Focus", "CivicTech, Voice-First AI, MCP"),
    ("Stack", "TypeScript, Python, React, Firebase"),
    ("Infra", "Next.js, FastAPI, Docker, Turborepo"),
    ("Public", "ReleaseGate, Vibe2Ship, 3D-UNO"),
    ("Web", "jeffinjosva.vercel.app"),
    ("LinkedIn", "linkedin.com/in/jeffinjosva"),
    ("Email", "jeffinjosva03@gmail.com"),
]

SWATCHES = [
    "#161b22",
    "#f85149",
    "#39d353",
    "#d29922",
    "#38bdf8",
    "#a371f7",
    "#56d4dd",
    "#e6edf3",
]


def build_svg() -> str:
    lines = []
    style_block = ""
    if not STATIC:
        style_block = """
  <style>
    @keyframes fadeSlide {
      from { opacity: 0; transform: translateX(-8px); }
      to   { opacity: 1; transform: translateX(0); }
    }
    .row {
      opacity: 0;
      animation: fadeSlide 0.38s cubic-bezier(0.22, 1, 0.36, 1) forwards;
    }
  </style>"""

    def row_attr(idx: int) -> str:
        if STATIC:
            return ""
        delay = 0.15 + idx * 0.08
        return f' class="row" style="animation-delay:{delay:.2f}s"'

    # Header inside terminal body
    y = 68
    lines.append(
        f'  <g{row_attr(0)}>'
        f'<text x="24" y="{y}" font-size="14" font-weight="700">'
        f'<tspan fill="#38bdf8">jeffin</tspan>'
        f'<tspan fill="#8b949e">@</tspan>'
        f'<tspan fill="#39d353">github</tspan>'
        f'</text></g>'
    )
    y += 18
    lines.append(
        f'  <g{row_attr(1)}>'
        f'<text x="24" y="{y}" font-size="12" fill="#30363d">'
        f'{"─" * 44}'
        f'</text></g>'
    )

    y += 26
    for i, (key, val) in enumerate(ROWS, start=2):
        lines.append(
            f'  <g{row_attr(i)}>'
            f'<text x="24" y="{y}" font-size="12.5">'
            f'<tspan fill="#38bdf8" font-weight="600">{escape(key.ljust(10))}</tspan>'
            f'<tspan fill="#484f58"> : </tspan>'
            f'<tspan fill="#e6edf3">{escape(val)}</tspan>'
            f'</text></g>'
        )
        y += 24

    # Color swatches at bottom (classic neofetch palette bar)
    swatch_y = HEIGHT - 46
    swatch_rects = []
    for idx, color in enumerate(SWATCHES):
        sx = 24 + idx * 28
        stroke = ' stroke="#30363d" stroke-width="1"' if idx == 0 else ""
        swatch_rects.append(
            f'<rect x="{sx}" y="{swatch_y}" width="22" height="14" rx="3" fill="{color}"{stroke} />'
        )
    lines.append(f'  <g{row_attr(len(ROWS) + 2)}>{"".join(swatch_rects)}</g>')

    body = "\n".join(lines)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="Jeffin Josva S neofetch info card">{style_block}
  <defs>
    <clipPath id="card-clip">
      <rect x="0" y="0" width="{WIDTH}" height="{HEIGHT}" rx="10" />
    </clipPath>
  </defs>
  <g clip-path="url(#card-clip)" font-family="'JetBrains Mono', 'Fira Code', 'SFMono-Regular', Consolas, monospace">
    <!-- Terminal background -->
    <rect x="0" y="0" width="{WIDTH}" height="{HEIGHT}" fill="#0d1117" />
    <!-- Title bar -->
    <rect x="0" y="0" width="{WIDTH}" height="34" fill="#161b22" />
    <line x1="0" y1="34" x2="{WIDTH}" y2="34" stroke="#21262d" stroke-width="1" />
    <circle cx="18" cy="17" r="5" fill="#ff5f56" opacity="0.85" />
    <circle cx="34" cy="17" r="5" fill="#ffbd2e" opacity="0.85" />
    <circle cx="50" cy="17" r="5" fill="#27c93f" opacity="0.85" />
    <text x="{WIDTH // 2}" y="21" text-anchor="middle" font-size="11.5" fill="#8b949e">jeffin@trichy — neofetch</text>
{body}
  </g>
  <!-- Outer border -->
  <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{HEIGHT - 1}" rx="10" fill="none" stroke="#21262d" stroke-width="1" />
</svg>
'''


def main() -> None:
    OUT.write_text(build_svg(), encoding="utf-8")
    print(f"Wrote {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
