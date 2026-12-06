import json
import os
from datetime import date
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "contributions.json"
OUT = ROOT / "contrib-heatmap.svg"
STATIC = os.environ.get("STATIC", "0") == "1"

# none -> brightest (level 5 is a neon top end)
PALETTE = [
    "#161b22",
    "#0e4429",
    "#006d32",
    "#26a641",
    "#39d353",
    "#69f0a0",
]

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

WIDTH = 860
HEIGHT = 196
CELL = 11.5
GAP = 3.2
STEP = CELL + GAP
GRID_X = 52
GRID_Y = 56


def render_svg(data: dict) -> str:
    days = data.get("days", [])
    total = data.get("total", 0)
    longest_streak = data.get("longest_streak", 0)
    best_day = data.get("best_day", {"date": "", "count": 0})
    peak_threshold = max(8, int(best_day.get("count", 0) * 0.75)) if best_day.get("count", 0) > 0 else 999

    # Group days into Sunday-first columns (0=Sun .. 6=Sat)
    weeks = []
    if days:
        first_dt = date.fromisoformat(days[0]["date"])
        # Python weekday(): Mon=0..Sun=6 -> GitHub Sun=0..Sat=6
        first_dow = (first_dt.weekday() + 1) % 7
        current_week = [None] * first_dow
        for item in days:
            current_week.append(item)
            if len(current_week) == 7:
                weeks.append(current_week)
                current_week = []
        if current_week:
            while len(current_week) < 7:
                current_week.append(None)
            weeks.append(current_week)

    # Keep at most the last 53 weeks
    weeks = weeks[-53:]

    # Month labels across the top
    month_labels = []
    last_month = None
    for w_idx, week in enumerate(weeks):
        first_valid = next((d for d in week if d is not None), None)
        if not first_valid:
            continue
        dt = date.fromisoformat(first_valid["date"])
        if dt.month != last_month and (w_idx == 0 or dt.day <= 7):
            x = GRID_X + w_idx * STEP
            month_labels.append(
                f'<text x="{x:.1f}" y="{GRID_Y - 10}" font-size="10" fill="#8b949e">{MONTHS[dt.month - 1]}</text>'
            )
            last_month = dt.month

    # Weekday labels on the left
    day_labels = []
    for row_idx, label in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        y = GRID_Y + row_idx * STEP + 9
        day_labels.append(
            f'<text x="{GRID_X - 10}" y="{y:.1f}" text-anchor="end" font-size="10" fill="#8b949e">{label}</text>'
        )

    # Cells with diagonal reveal animation
    rects = []
    for w_idx, week in enumerate(weeks):
        x = GRID_X + w_idx * STEP
        for d_idx, item in enumerate(week):
            if item is None:
                continue
            y = GRID_Y + d_idx * STEP
            level = min(max(int(item.get("level", 0)), 0), 4)
            count = int(item.get("count", 0))
            if count >= peak_threshold and level >= 4:
                level = 5
            color = PALETTE[level]
            stroke = "#21262d" if level == 0 else "none"
            stroke_attr = f' stroke="{stroke}" stroke-width="0.6"' if level == 0 else ""

            if STATIC:
                anim_attr = ""
            else:
                delay = (w_idx * 0.022) + (d_idx * 0.03)
                anim_attr = f' class="cell" style="animation-delay:{delay:.3f}s"'

            title = f'{item["date"]}: {count} contribution{"s" if count != 1 else ""}'
            rects.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{CELL:.1f}" height="{CELL:.1f}" '
                f'rx="2.5" fill="{color}"{stroke_attr}{anim_attr}><title>{escape(title)}</title></rect>'
            )

    # Footer stats & legend
    footer_y = HEIGHT - 18
    stats_text = (
        f"{total:,} contributions in the last year"
        f"  ·  longest streak {longest_streak}d"
        f"  ·  best day {best_day.get('count', 0)}"
    )

    legend_x = WIDTH - 156
    legend_parts = [f'<text x="{legend_x - 8}" y="{footer_y}" text-anchor="end" font-size="10" fill="#8b949e">Less</text>']
    for i, col in enumerate(PALETTE):
        lx = legend_x + i * 14
        st = ' stroke="#21262d" stroke-width="0.6"' if i == 0 else ""
        legend_parts.append(f'<rect x="{lx}" y="{footer_y - 9}" width="10" height="10" rx="2" fill="{col}"{st} />')
    legend_parts.append(
        f'<text x="{legend_x + len(PALETTE) * 14 + 4}" y="{footer_y}" font-size="10" fill="#8b949e">More</text>'
    )

    style_block = ""
    if not STATIC:
        style_block = """
  <style>
    @keyframes dropIn {
      from { opacity: 0; transform: translateY(-6px); }
      to   { opacity: 1; transform: translateY(0); }
    }
    .cell {
      opacity: 0;
      animation: dropIn 0.32s cubic-bezier(0.22, 1, 0.36, 1) forwards;
    }
  </style>"""

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="GitHub contribution heatmap for {escape(data.get('username', 'Jeffin2007'))}">{style_block}
  <defs>
    <clipPath id="hm-clip">
      <rect x="0" y="0" width="{WIDTH}" height="{HEIGHT}" rx="10" />
    </clipPath>
  </defs>
  <g clip-path="url(#hm-clip)" font-family="'JetBrains Mono', 'Fira Code', 'SFMono-Regular', Consolas, monospace">
    <rect x="0" y="0" width="{WIDTH}" height="{HEIGHT}" fill="#0d1117" />
    <!-- Terminal title bar -->
    <rect x="0" y="0" width="{WIDTH}" height="32" fill="#161b22" />
    <line x1="0" y1="32" x2="{WIDTH}" y2="32" stroke="#21262d" stroke-width="1" />
    <circle cx="18" cy="16" r="4.5" fill="#ff5f56" opacity="0.85" />
    <circle cx="33" cy="16" r="4.5" fill="#ffbd2e" opacity="0.85" />
    <circle cx="48" cy="16" r="4.5" fill="#27c93f" opacity="0.85" />
    <text x="{WIDTH // 2}" y="20" text-anchor="middle" font-size="11" fill="#8b949e">contributions — {escape(data.get('username', 'Jeffin2007'))} (last 53 weeks)</text>
    <!-- Month & day labels -->
    {"".join(month_labels)}
    {"".join(day_labels)}
    <!-- Heatmap cells -->
    {"".join(rects)}
    <!-- Footer -->
    <text x="{GRID_X}" y="{footer_y}" font-size="10.5" fill="#8b949e">{escape(stats_text)}</text>
    {"".join(legend_parts)}
  </g>
  <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{HEIGHT - 1}" rx="10" fill="none" stroke="#21262d" stroke-width="1" />
</svg>
'''


def main() -> None:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    OUT.write_text(render_svg(data), encoding="utf-8")
    print(f"Wrote {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
