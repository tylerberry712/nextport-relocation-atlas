# NEXTPORT

[Open the live NEXTPORT app](https://nextport-tylerberry.streamlit.app)

A relocation observatory for a new finance graduate. A three-question lifestyle quiz creates editable weights for rent, historical employed-resident growth, finance/insurance business locations, preferred weather and arts/recreation locations. Visitors get ranked counties, an interactive map, score explanations, any-two-county comparisons, county detail, a personal rent-budget scenario and downloadable data. A Decision lab tests preference sensitivity without changing the underlying data or eligible population, and a pinned route preserves a session shortlist.

Built by Tyler Berry for Financial Data Analytics I. Public repository: https://github.com/tylerberry712/nextport-relocation-atlas. The app helps visitors inspect relocation trade-offs; it does not guarantee employment or predict a best place for everyone.

## Run the actual app

Python 3.14 was used for development. From this folder:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

No API keys, accounts, raw-data folder or original class folder are needed to run the app. All required processed data ships with the repository. Google Fonts and Plotly's geographic basemap use the browser's internet connection; fallback fonts and data tables remain available without those assets.

## Files

- `app.py`: the Streamlit interface, six views, real-data charts and downloads.
- `design.py` and `assets/style.css`: original cobalt/lime observatory identity, normalized-weight orbit graphics, destination passes, animated decorative contours and reduced-motion support.
- `scoring.py`: quiz mapping, desirability scores, eligibility and ranking, independent of the UI.
- `data/counties.csv`: all 3,222 spine counties and processed factors.
- `data/rent_history.csv.gz`: 141 monthly columns for 1,358 matched rental markets.
- `data/noaa_crosswalk.txt`: all 3,107 published NOAA-to-Census county mappings, retrieved December 10, 2026. The table content is complete; introductory prose was omitted.
- `data/source_manifest.csv`: exact input names, sources, dates, byte counts and SHA-256 hashes.
- `data/join_audit.csv` and `data/audit.json`: reproducible join and coverage controls.
- `scripts/build_data.py`: read-only raw-input rebuild.
- `tests/`: scoring controls and real Streamlit AppTest integration tests.

## Data and method

The app reads the bundled processed files; it never changes the raw inputs or silently fetches fresh observations. It preserves county codes as five-character text and validates every left join as one-to-one. The original 3,222-county spine and population control total of 340,110,988 are preserved.

| Priority | Raw measure | Period | Favorable direction |
|---|---|---|---|
| Rent room | Zillow ZORI monthly rent, dollars | September 2026; October 26 course snapshot | Lower |
| Career momentum | 100 × (employed residents 2023 / 2018 − 1) | USDA ERS 2018 and 2023 | Higher |
| Finance footprint | NAICS 52 employer establishments / population × 10,000 | CBP 2023 and population 2024 | Higher |
| Your kind of weather | Number of ten-year monthly mean temperatures within the visitor's inclusive range | NOAA 2015–2024; December 7, 2026 release | Higher |
| Life after work | NAICS 71 employer establishments / population × 10,000 | CBP 2023 and population 2024 | Higher |

CBP 2023 uses 2017 NAICS. Only the two-digit sector rows are used. Business locations are proxies, not job openings, finance wages, unique firms, park access or quality. Monthly temperature means hide extremes and humidity. The ten-year means are not official 30-year climate normals.

Every factor gets a national desirability score: `100 × (average_rank − 1) / (nonmissing_n − 1)`. Larger favorable values receive larger ranks; rent reverses that direction. Exact ties get average ranks; an entirely tied factor or one valid value gets 50. Scores are calculated from all counties with that factor before eligibility or geographic filters. Fit is the sum of factor score times normalized weight. Positive-weight missing factors exclude a county; zero-weight missing factors do not. All-zero weights show a prompt. Ranks use unrounded fits; exact ties share the minimum rank and FIPS orders the display.

All five measures are available in 1,338 counties. Rent is available in 1,358 counties; temperature profiles in 3,096. Coverage is not nationally representative of all living options. Missing CBP sector rows stay missing, rather than assumed zero. NOAA state codes are converted through the official crosswalk. Historic counties are not reallocated to new Connecticut planning regions. Alaska, Hawaii, DC and Puerto Rico lack this weather match; other active data can be missing too.

The sidebar shows actual normalized weights. Geographic, metro, rent-cap and population filters change the selection, not national factor references. The default population floor is 25,000, with an option to remove it. Median household income, rent/income and migration appear as context, not graduate pay or additional score factors. Read the in-app **How this works** view for full quiz mapping, formulas, reference populations, source links and caveats.

## Rebuild from the original inputs

The rebuild is optional. The app-ready data is already included. Download the exact files in the manifest and retain the original class `data_clean/county_table.csv` and `data_raw` inputs. Then run:

```sh
python scripts/build_data.py --class-dir '/path/to/FINN DATA' --downloads '/path/to/downloads'
```

The downloads directory needs `cbp23co.zip` and `climdiv-tmpccy-v1.0.0-20261207`. The crosswalk is included in `data/`. The script checks original class raw-file hashes, parses the fixed-width NOAA identifier and aggregates 2015–2024 before joining. It requires ten observations for every calendar-month mean. Raw files are read only. The `source_manifest.csv` provides source URLs; the app is not dependent on the continued availability of a moving `current/` URL.

## Test

```sh
python -m unittest discover -s tests -v
```

The suite tests directions, ties, invalid weights, missing/zero-weight factors, quiz mappings, inclusive temperature boundaries, geography/coverage controls, independently calculated Benton and Washington County scores, filter stability, priority sensitivity, pinning, actual serialized chart totals versus the displayed table and the Streamlit flow across all six views. AppTest runs without starting a web server.

## Deployment

Deploy on Streamlit Community Cloud using this public repository, branch `main`, main file `app.py`, and Python 3.14. Commit processed `data/` files and assets. Raw inputs, environments, private review notes and secrets are excluded. The website does not fetch updated observations in the background.

Original code and visual design; AI assisted with research, implementation and tests. The author is responsible for reviewing the interpretation and calculations.
