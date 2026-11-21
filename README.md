# DC Scorecard

**A report card for DC, block by block.**

DC Scorecard grades the District of Columbia and each of its 8 wards, 46 Advisory Neighborhood Commissions (ANCs) and 345 single-member districts using the city's own public data. Each grade shows where an area stands today and whether it is getting better or worse.

**Live site:** https://dcscorecard.org

The first scorecard covers **traffic safety**. Others are planned: public safety, city services (311), affordability, growth, land use, fiscal health and, eventually, resident satisfaction.

DC Scorecard is an independent, nonpartisan volunteer project. It is not affiliated with the DC government.

---

## The traffic safety scorecard

For every area, the scorecard shows:

- **A safety grade (A to F) with a plus or minus.** The letter compares an area's harm with DC as a whole. The sign shows whether it is improving or worsening faster than DC over the last two years.
- **Four measures**, as 2023 to 2025 yearly averages:
  - crashes
  - people seriously injured or killed
  - pedestrians injured or killed
  - cyclists injured or killed
- **Traffic deaths**, for wards and the city only. There are too few deaths to compare smaller areas fairly.
- **Four ways to compare:**
  - per district (about 2,000 residents, so effectively per resident)
  - in total
  - per square mile
  - per 100 million vehicle miles driven
- **Trends since 2016**, with a line for the average area at the same level (or the typical peer city, for city traffic deaths), plus 2026 so far compared with the same months of 2025.
- **A city grade** comparing DC's traffic deaths per resident with the other US cities of 500,000 to 1 million people, using the latest three years of federal fatality data (currently 2022 to 2024).

### How the grades work

| Grade | Harm compared with DC |
|---|---|
| A | Half the DC rate or less |
| B | 50% to 80% of the DC rate |
| C | Within 25% of the DC average |
| D | 1.25 to 2 times the DC rate |
| F | More than twice the DC rate |

Harm combines three measures:

| Measure | Weight |
|---|---|
| Serious injuries and deaths per district | 40% |
| Pedestrians and cyclists injured or killed per district | 40% |
| Crashes per vehicle mile on DDOT-counted streets, excluding freeways | 20% |

Crashes per vehicle mile divide each year's crashes by that year's DDOT traffic. (Before November 2026, 2025 traffic was used for every year. Switching to each year's own traffic, and correcting overlapping records in DDOT's 2025 file, moved five district grades: 2F01 and 4E04 up, and 6C02, 6E04 and 7F03 down.)

Cutoffs are fixed, not curved, so every area can earn an A as DC gets safer. Areas with only a few cases are pulled partway toward the DC average, so a single bad crash can't sink a grade.

The **plus or minus** compares crashes and people hurt in the latest 24 months of data with the 24 months before, so it can change with each data update:
- **Plus:** at least 8% better than DC's change.
- **Minus:** at least 8% worse than DC's change.

The 8% line is fixed and the same at every level. Trends for areas with few crashes are smoothed toward DC's change, so small districts need no wider line.

The full method, with its limits, is on the site's **About this scorecard** tab.

---

## Data sources

| Data | Source |
|---|---|
| Crashes in DC (Metropolitan Police Department crash reports) | [DC Open Data](https://opendata.dc.gov) |
| Single Member District 2023 boundaries | DC Open Data |
| Ward 2022 boundaries | DC Open Data |
| Traffic Volume 2018 to 2025 (average annual daily traffic) | DDOT via DC Open Data |
| Roadway Functional Classification | DDOT via DC Open Data |
| Traffic deaths in every US city, 2018 to 2024 | [Fatality Analysis Reporting System (FARS)](https://www.nhtsa.gov/research-data/fatality-analysis-reporting-system-fars), National Highway Traffic Safety Administration |
| City populations, 2018 to 2025 | [City and Town Population Totals](https://www.census.gov/data/datasets/time-series/demo/popest/2020s-total-cities-and-towns.html), US Census Bureau |
| Method check for the city grade | Schneider, Barbee, Nelson and Gu, "[Examining a Lost Decade for Traffic Safety in Large US Cities](https://findingspress.org/article/155976-examining-a-lost-decade-for-traffic-safety-in-large-us-cities)," *Findings* (2026). Rebuilt with the same method, the 2018 to 2022 city rates match the study's to within 0.1 deaths per 100,000 on average. |

Crash data was downloaded from DC's map server on November 21, 2026, and runs through November 19, 2026.

---

## What's in this repository

```
index.html                 Home page
traffic-safety/            The traffic safety scorecard
about/                     About the project
assets/                    Styles, fonts (Public Sans), d3 charting library, data loader
data/traffic-safety/       The scorecard's data as CSV and JSON files, free to download and reuse
pipeline/                  Python scripts that turn the source downloads into the data files
```

The site is plain HTML, CSS and JavaScript, with no build step or server. GitHub Pages serves the files as they are.

### Using the data

The CSV files in `data/traffic-safety/` hold every number on the site:

| File | Contents |
|---|---|
| `dc-crashes-by-smd.csv` | One row per single-member district |
| `dc-crashes-by-anc.csv` | One row per ANC |
| `dc-crashes-by-ward.csv` | One row per ward |
| `dc-crashes-city.csv` and `dc-crashes-citywide.csv` | DC as a whole |
| `dc-peer-cities.csv` | Traffic deaths per 100,000 residents for DC and its peer cities, latest three years and the three before |
| `dc-peer-years.csv` | Traffic deaths per 100,000 residents each year since 2018, for DC and the typical peer city. Years after the latest federal release are preliminary DC figures from police crash reports (`source` = police) |

Each area file includes grades, measures, ranks and yearly counts. If you use them, please credit DC Open Data and DDOT as the sources and DC Scorecard as the compiler.

### Viewing the site on your computer

Download or clone the repository, then open `index.html` in a browser. It works straight from the folder. To preview it exactly as it runs online, start a local server in the folder:

```
python3 -m http.server
```

Then visit http://localhost:8000.

### Rebuilding the data

The scripts in `pipeline/` need Python 3 with the `shapely` package (`pip install shapely`). Source downloads go in a work folder outside the repository (by default `dc-scorecard-work` in your home folder). The first lines of `run_pipeline.py` list the files it expects and where each comes from. Then one command runs every step:

```
python pipeline/run_pipeline.py
```

Add `--no-fetch` to reuse the crash file you already downloaded, or `--no-peers` to skip the peer-city step. The steps run in this order:

| Script | What it does |
|---|---|
| `fetch_crashes.py` | Downloads the full Crashes in DC table from DC's map server, in the same format as the Open Data CSV |
| `smd_ward.py` | Matches each single-member district to its ward, using the 2022 ward boundaries |
| `process.py` | Places each crash in its district and computes traffic volume per district |
| `trend.py` | Counts crashes in the last two years and the two years before, for the plus or minus |
| `build.py` | Builds the ward, ANC, district and city tables, and the map outlines |
| `peers.py` | Builds peer-city death rates from FARS and Census population files |
| `grade.py` | Computes the letter grades, including the city grade |
| `publish_data.py` | Copies the new data into `data/traffic-safety/` and updates the data dates on the site |

`build_site.py` is the older script that first assembled the whole site. The pages are now edited directly, so it is kept only for reference and is not part of a data refresh.

---

## Limits

- Only police-reported crashes are included, so minor crashes are undercounted.
- A crash within about 20 yards of a district line (usually on a border street) is split evenly between the districts on each side, so some counts are fractions.
- Yearly charts start in 2016. Earlier records in DC's crash file are incomplete and code serious injuries differently, so they can't be compared with later years. Police death counts for 2016 and 2017 run above DC's official totals, so death averages use 2019 to 2025.
- Police records can miss someone who dies days after a crash, so death counts may run slightly below DC's official totals.
- Busy commuter roads raise an area's counts no matter what residents do. The per vehicle mile view helps separate road risk from traffic volume.
- Per vehicle mile figures divide each year's crashes by DDOT's traffic for the same year, 2018 to 2025. DDOT's 2016 and 2017 files give values for many more side streets and can't be compared, so those years use 2018 traffic, and 2026 uses 2025 traffic until a 2026 file is published. Side streets listed with no count are left out, so every year covers about the same 410 to 450 miles of counted streets.
- DDOT recounts each street about every three years and carries the last count forward in between, so changes in traffic show up gradually.
- Where a DDOT file lists more than one traffic value for the same stretch of street, the lower one is used. DDOT's 2025 file labels records from about 15 freeway ramps as 1st Street NW (values up to 212,884 vehicles a day); this rule restores that street's earlier counts.
- The city grade uses federal fatality data, which runs about two years behind.
- Grades show where harm happens, not why.

---

## Contact

Questions, corrections or ideas for new measures are welcome. Email **[contact@dcscorecard.org](mailto:contact@dcscorecard.org)** or [open an issue](https://github.com/madella1/dc-scorecard/issues) on this repository.
