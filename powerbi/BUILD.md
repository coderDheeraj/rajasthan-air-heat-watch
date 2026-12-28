# Power BI report: build guide (about 45 to 60 min)

Question the report answers:
**"Where and when do Rajasthan's people face bad air, extreme heat, or both?"**

## 0. Prepare data (2 min)
```
python src/export_powerbi.py
```
Note the headline numbers it prints. You will write them on page 1 in your own words.

## 1. Load and model (10 min)
1. Power BI Desktop > Get data > Text/CSV > load all 4 files from `powerbi/data/`.
2. Power Query (Transform data):
   - fact_daily: `day` to Date type; numbers to Decimal.
   - dim_date: `date` to Date type.
   - fact_alerts: `day` to Date type.
   - Close & Apply.
3. Model view: create relationships (one-to-many, single direction):
   - dim_district[district] 1 to * fact_daily[district]
   - dim_district[district] 1 to * fact_alerts[district]
   - dim_date[date] 1 to * fact_daily[day]
   - dim_date[date] 1 to * fact_alerts[day]
4. Select dim_date > Table tools > **Mark as date table** using `date`.
5. Sort by column: dim_date[month] by month_sort, season by season_order, weekday by weekday_no.
6. fact_daily[aqi_category] sort by aqi_rank, heat_level by heat_rank.
7. dim_district: latitude to Latitude and longitude to Longitude (Data category).
8. Hide the key columns in the fact tables (report view stays clean).
9. Home > Enter data > empty table named `_Measures`. Paste every measure from `measures.dax` into it.
10. View > Themes > Browse for themes > `theme.json`.

## 2. Page 1: Overview
| Visual | Fields |
|---|---|
| 5 cards | Avg India AQI, Poor Air %, Heatwave Days, Hottest Temp (C), PM2.5 x WHO Limit |
| Map (bubble) | Lat/Long from dim_district, Size = Avg India AQI, Tooltip = district, Poor Air Days |
| Line chart | X = dim_date[date], Y = Avg India AQI and Avg Max Temp (C) on secondary axis |
| Slicers | dim_date[season], dim_district[division] (tile style) |
| Text box | 3 bullets of findings in YOUR words + Data As Of card |

Bubble colour: Format > Bubbles > Colors > fx > Field value > `AQI Colour`.

## 3. Page 2: Air quality
| Visual | Fields |
|---|---|
| Matrix heatmap | Rows = district, Columns = dim_date[month], Values = Avg India AQI. Cell background fx = `AQI Colour` |
| 100% stacked bar | Y = division, X = District Days, Legend = aqi_category |
| Bar chart | Top 10 districts by Poor Air Days (Filter > Top N) |
| Table | district, day, india_aqi, aqi_category, pm25_24h; sort by india_aqi desc, Top 15 |

## 4. Page 3: Heat
| Visual | Fields |
|---|---|
| Column chart | X = district, Y = Heatwave Days, sort desc |
| Line chart | X = date, Y = Avg Max Temp (C), Legend = division |
| Scatter | X = Avg Max Temp (C), Y = Avg India AQI, Details = district, Size = Double Burden Days |
| Card | Double Burden Days |

The scatter is your "insight" visual: top-right districts are hot AND polluted.

## 5. Page 4: District drill-through
1. New page > Drill through > add dim_district[district].
2. Title card = `District Title`.
3. Cards: Avg India AQI, AQI vs State, District AQI Rank, Heatwave Days, Hottest Temp (C).
4. Line: date vs Avg India AQI + State Avg AQI (shows district vs state).
5. Table of fact_alerts for that district.
Now right-click any district on other pages > Drill through.

## 6. Polish (10 min, this is what makes it look like yours)
- Same position for slicers on every page (top bar). Sync slicers: View > Sync slicers.
- Page navigator: Insert > Buttons > Navigator > Page navigator.
- Rename every visual title to a question, e.g. "Which districts breathe the worst air?"
- Tooltips: add Poor Air Days and Hottest Temp to the map tooltip.
- Remove gridlines and axis titles that repeat the visual title.
- Add a small "Source: Open-Meteo (CAMS model estimates), CC BY 4.0" footer.

## 7. Publish for your portfolio
- Save as `powerbi/Rajasthan_Air_Heat_Watch.pbix`.
- File > Export > PDF, save `powerbi/report.pdf`.
- Screenshot each page into `docs/` and add them to README.md.
- Record a 30-sec screen GIF clicking slicers + drill-through (ShareX is free).
- Resume line idea: "Built a 4-page Power BI report on 850K+ hourly readings for 33 districts; found X had Y poor-air days." (use your real numbers)
