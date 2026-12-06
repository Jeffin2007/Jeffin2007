import json
import os
import re
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import requests
from bs4 import BeautifulSoup

USERNAME = os.environ.get("GITHUB_USERNAME", "Jeffin2007")
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "contributions.json"


def parse_count_from_tooltip(text: str) -> int:
    text = text.strip()
    if text.lower().startswith("no contributions"):
        return 0
    m = re.search(r"(\d[\d,]*)\s+contribution", text)
    if m:
        return int(m.group(1).replace(",", ""))
    return 0


def fetch_contributions(username: str) -> dict:
    url = f"https://github.com/users/{username}/contributions"
    resp = requests.get(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; profile-heatmap-bot/1.0)",
            "Accept": "text/html",
        },
        timeout=20,
    )
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    # Map td id -> tooltip text
    tooltips = {}
    for tip in soup.find_all("tool-tip"):
        target = tip.get("for")
        if target:
            tooltips[target] = tip.get_text(" ", strip=True)

    days = []
    for td in soup.find_all("td", class_="ContributionCalendar-day"):
        d = td.get("data-date")
        if not d:
            continue
        level = int(td.get("data-level", "0"))
        td_id = td.get("id", "")
        tip_text = tooltips.get(td_id, "")
        count = parse_count_from_tooltip(tip_text) if tip_text else level
        days.append({"date": d, "count": count, "level": level})

    days.sort(key=lambda x: x["date"])

    # Parse headline total if available
    total = sum(d["count"] for d in days)
    h2 = soup.find("h2", id="js-contribution-activity-description") or soup.find("h2")
    if h2:
        m = re.search(r"([\d,]+)\s+contribution", h2.get_text(" ", strip=True))
        if m:
            parsed_total = int(m.group(1).replace(",", ""))
            if parsed_total > 0:
                total = parsed_total

    # Derived stats: longest streak, current streak, best day, monthly totals
    longest_streak = 0
    run = 0
    prev_dt = None
    for item in days:
        cur_dt = date.fromisoformat(item["date"])
        if item["count"] > 0:
            if prev_dt is not None and (cur_dt - prev_dt).days == 1:
                run += 1
            else:
                run = 1
            if run > longest_streak:
                longest_streak = run
        else:
            run = 0
        prev_dt = cur_dt

    # Current streak ending today or yesterday
    by_date = {d["date"]: d["count"] for d in days}
    today = date.today()
    anchor = today if by_date.get(today.isoformat(), 0) > 0 else today - timedelta(days=1)
    current_streak = 0
    cursor = anchor
    while by_date.get(cursor.isoformat(), 0) > 0:
        current_streak += 1
        cursor -= timedelta(days=1)

    best_day = max(days, key=lambda x: x["count"], default={"date": "", "count": 0})
    monthly = defaultdict(int)
    for item in days:
        monthly[item["date"][:7]] += item["count"]

    return {
        "username": username,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "total": total,
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "best_day": {"date": best_day["date"], "count": best_day["count"]},
        "monthly_totals": dict(sorted(monthly.items())),
        "days": days,
    }


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    payload = fetch_contributions(USERNAME)
    OUT.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(
        f"Wrote {OUT}: {len(payload['days'])} days, "
        f"total={payload['total']}, longest_streak={payload['longest_streak']}d, "
        f"best_day={payload['best_day']['count']}"
    )


if __name__ == "__main__":
    main()
