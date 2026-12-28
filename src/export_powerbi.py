"""Builds a small star schema for Power BI from the gold tables.

    python src/export_powerbi.py

Output (powerbi/data/):
    dim_district.csv  district, division, lat/long   (33 rows)
    dim_date.csv      calendar with Indian seasons
    fact_daily.csv    one row per district per day
    fact_alerts.csv   heat / poor-air alert days
Also prints the headline numbers to quote in the report and README.
"""
from __future__ import annotations

import csv
from collections import defaultdict
from datetime import date, timedelta

from common import GOLD, ROOT, load_districts

OUT = ROOT / "powerbi" / "data"

# Rajasthan's 7 administrative divisions (33-district map).
DIVISIONS = {
    "Jaipur": ["Jaipur", "Alwar", "Dausa", "Jhunjhunu", "Sikar"],
    "Ajmer": ["Ajmer", "Bhilwara", "Nagaur", "Tonk"],
    "Jodhpur": ["Jodhpur", "Barmer", "Jaisalmer", "Jalore", "Pali", "Sirohi"],
    "Bikaner": ["Bikaner", "Churu", "Hanumangarh", "Sri Ganganagar"],
    "Udaipur": ["Udaipur", "Banswara", "Chittorgarh", "Dungarpur", "Pratapgarh", "Rajsamand"],
    "Kota": ["Kota", "Baran", "Bundi", "Jhalawar"],
    "Bharatpur": ["Bharatpur", "Dholpur", "Karauli", "Sawai Madhopur"],
}
DIVISION_OF = {d: div for div, ds in DIVISIONS.items() for d in ds}

AQI_ORDER = {"Good": 1, "Satisfactory": 2, "Moderate": 3, "Poor": 4, "Very Poor": 5, "Severe": 6}
HEAT_ORDER = {"Normal": 1, "Hot": 2, "Heatwave": 3, "Severe Heatwave": 4}


def season(m: int) -> tuple[str, int]:
    if m in (12, 1, 2):
        return "Winter", 1
    if m in (3, 4, 5, 6):
        return "Summer", 2
    if m in (7, 8, 9):
        return "Monsoon", 3
    return "Post-monsoon", 4


def read(name: str) -> list[dict]:
    with open(GOLD / f"{name}.csv", newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def write(name: str, rows: list[dict]) -> None:
    with open(OUT / f"{name}.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"  {name}.csv  {len(rows):,} rows")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    districts = load_districts()
    missing = [d["district"] for d in districts if d["district"] not in DIVISION_OF]
    if missing:
        raise SystemExit(f"No division mapped for: {missing}")

    write("dim_district", [
        {"district": d["district"], "division": DIVISION_OF[d["district"]],
         "latitude": d["latitude"], "longitude": d["longitude"],
         "location": f"{d['district']}, Rajasthan, India"}
        for d in districts
    ])

    daily = read("gold_daily")
    for r in daily:
        r["aqi_rank"] = AQI_ORDER.get(r["aqi_category"], "")
        r["heat_rank"] = HEAT_ORDER.get(r["heat_level"], "")
        poor = r["aqi_rank"] != "" and r["aqi_rank"] >= 4
        heat = r["heat_rank"] != "" and r["heat_rank"] >= 3
        r["poor_air_day"] = int(poor)
        r["heatwave_day"] = int(heat)
    write("fact_daily", daily)

    days = sorted({r["day"] for r in daily})
    d0, d1 = date.fromisoformat(days[0]), date.fromisoformat(days[-1])
    cal, d = [], d0
    while d <= d1:
        s, s_order = season(d.month)
        cal.append({"date": d.isoformat(), "year": d.year, "month_no": d.month,
                    "month": d.strftime("%b %Y"), "month_sort": d.year * 100 + d.month,
                    "week_start": (d - timedelta(days=d.weekday())).isoformat(),
                    "weekday": d.strftime("%a"), "weekday_no": d.isoweekday(),
                    "season": s, "season_order": s_order})
        d += timedelta(days=1)
    write("dim_date", cal)

    alerts = read("gold_alerts")
    if alerts:
        for r in alerts:
            r["division"] = DIVISION_OF.get(r["district"], "")
        write("fact_alerts", alerts)

    # ---- headline numbers for your report text ----
    aqi = [(float(r["india_aqi"]), r) for r in daily if r["india_aqi"]]
    worst_v, worst = max(aqi, key=lambda x: x[0])
    hot = max(daily, key=lambda r: float(r["temp_max_c"] or -99))
    poor_by = defaultdict(int)
    both = defaultdict(int)
    for r in daily:
        poor_by[r["district"]] += r["poor_air_day"]
        both[r["district"]] += r["poor_air_day"] & r["heatwave_day"]
    top_poor = sorted(poor_by.items(), key=lambda x: -x[1])[:3]
    print("\nHeadlines (write these in your own words on the report):")
    print(f"  Period: {d0} to {d1}, {len(districts)} districts, {len(daily):,} district-days")
    print(f"  Worst air: {worst['district']} on {worst['day']}, India AQI {worst_v:.0f} ({worst['aqi_category']})")
    print(f"  Hottest: {hot['district']} on {hot['day']}, {hot['temp_max_c']} C")
    print("  Most poor-air days: " + ", ".join(f"{k} ({v})" for k, v in top_poor))
    b = max(both.items(), key=lambda x: x[1])
    if b[1]:
        print(f"  Most heatwave + poor-air days together: {b[0]} ({b[1]})")
    else:
        print("  No district had a heatwave and poor air on the same day")


if __name__ == "__main__":
    main()
