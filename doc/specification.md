# 🗂️ Technical Specification — Global Datacenter Web Scraper
**Version:** 1.0
**Status:** Draft
**Owner:** Ishika Kesarwani
**Last Updated:** June 2026

---

## Overview

This specification defines the phased delivery plan for a Python-based web scraper that collects global datacenter information (Name, Location, Contact) from public directories for sales outreach purposes. It is divided into 4 phases: Foundation, Core Scraping, Data Enrichment, and Output & Polish.

---

## Phase 1 — Foundation & Project Setup

**Goal:** Establish the project skeleton, configuration, and a working HTTP client before any scraping logic is written.

### Deliverables

- Project folder structure created as defined in requirements
- `config.py` with all target URLs, request headers, and delay settings
- `requirements.txt` with pinned dependency versions
- Basic CLI entry point (`main.py`) with `--source`, `--country`, `--format` arguments
- Logging configured (console output with timestamps)
- README with setup instructions

### Tasks

| ID | Task |
|----|------|
| 1.1 | Scaffold project directory (`scraper/`, `parser/`, `exporter/`, `output/`) |
| 1.2 | Create `config.py` with base URLs, User-Agent headers, and timeout values |
| 1.3 | Create `requirements.txt` with: `requests`, `beautifulsoup4`, `playwright`, `pandas`, `openpyxl`, `tqdm` |
| 1.4 | Implement CLI argument parser in `main.py` using `argparse` |
| 1.5 | Set up Python `logging` module with INFO and ERROR levels |
| 1.6 | Write `README.md` with install + run instructions |

### Acceptance Criteria

- [ ] Running `python main.py --help` displays all available CLI options without errors
- [ ] `pip install -r requirements.txt` completes without conflicts on Python 3.9+
- [ ] Project runs on Windows, macOS, and Linux without environment-specific changes
- [ ] All config values (URLs, delays, headers) are centralized in `config.py` — no hardcoding elsewhere
- [ ] Logger prints timestamped INFO messages to console on startup

---

## Phase 2 — Core Scraping Engine

**Goal:** Build the scraper and parser modules that can fetch, paginate, and extract structured data from at least one target source (`datacentermap.com`).

### Deliverables

- `scraper.py` — fetches pages with retry logic, rate limiting, and pagination
- `parser.py` — extracts Name, City, Country, Website from HTML
- Working end-to-end run against `datacentermap.com` producing raw data

### Tasks

| ID | Task |
|----|------|
| 2.1 | Implement `fetch_page(url)` in `scraper.py` with retry (max 3) and exponential backoff |
| 2.2 | Add configurable delay between requests (`random.uniform(2, 5)` seconds) |
| 2.3 | Implement `get_all_pages(base_url)` to auto-detect and follow pagination |
| 2.4 | Implement `parse_listing(html)` in `parser.py` to extract Name, City, Country, Website |
| 2.5 | Detect JavaScript-rendered pages and route to Playwright fallback |
| 2.6 | Handle HTTP errors (4xx, 5xx), timeouts, and connection errors gracefully |
| 2.7 | Log each page fetch (URL, status code, records found) |

### Acceptance Criteria

- [ ] Scraper successfully fetches and paginates through all pages of `datacentermap.com/datacenters/`
- [ ] Parser extracts at minimum: **Name**, **City**, **Country**, **Website URL** per listing
- [ ] Failed pages are logged with error reason and skipped — script does not crash
- [ ] Request delay of 2–5 seconds is enforced between every page fetch (verifiable in logs)
- [ ] Retry logic re-attempts failed requests up to 3 times before skipping
- [ ] At least **300 raw records** extracted from DataCenterMap in a single run
- [ ] No duplicate records in raw output (deduplicated by Name + City)

---

## Phase 3 — Data Enrichment & Multi-Source Support

**Goal:** Extend scraping to additional sources, attempt to extract phone/email, and enrich records by visiting individual datacenter detail pages.

### Deliverables

- Support for `datacenterhub.net` and `datacenterplanet.com` as additional sources
- Detail-page scraper to extract Phone, Email from individual listing pages
- Deduplication logic across multiple sources
- `--country` filter working correctly

### Tasks

| ID | Task |
|----|------|
| 3.1 | Add `datacenterhub.net` scraper in `scraper.py` (separate method per source) |
| 3.2 | Add `datacenterplanet.com` scraper |
| 3.3 | Implement `scrape_detail_page(url)` to visit each listing and extract Phone, Email |
| 3.4 | Implement cross-source deduplication (match on Name + Country, case-insensitive) |
| 3.5 | Implement `--country` CLI filter to limit results by country name |
| 3.6 | Add `Provider/Operator` field extraction where available |
| 3.7 | Add `tqdm` progress bar for detail-page enrichment loop |

### Acceptance Criteria

- [ ] Running `python main.py --source all` scrapes all 3 sources and merges results
- [ ] Running `python main.py --country "India"` returns only Indian datacenters
- [ ] Phone number populated for at least **20% of total records**
- [ ] Email populated for at least **15% of total records**
- [ ] No duplicate entries in final merged dataset (same datacenter from 2 sources = 1 row)
- [ ] Progress bar visible during detail-page scraping phase
- [ ] Total record count across all sources: **500+ unique datacenters**

---

## Phase 4 — Output, Export & Polish

**Goal:** Produce clean, sales-ready output files (CSV + Excel), add final error handling, and make the tool robust for repeated use.

### Deliverables

- `exporter.py` — exports to CSV and formatted Excel
- Final `datacenters_output.csv` and `datacenters_output.xlsx` in `/output` folder
- Run summary printed to console on completion
- Final code review: modular, commented, and clean

### Tasks

| ID | Task |
|----|------|
| 4.1 | Implement `export_csv(df, path)` in `exporter.py` using pandas |
| 4.2 | Implement `export_excel(df, path)` with bold headers, frozen top row, auto column width |
| 4.3 | Add `--format csv`, `--format excel`, `--format both` CLI option |
| 4.4 | Print run summary on completion: total records, sources scraped, phone coverage %, time taken |
| 4.5 | Add timestamp to output filenames to avoid overwriting (`datacenters_2026-06-18.csv`) |
| 4.6 | Write inline comments and docstrings across all modules |
| 4.7 | Final deduplication pass before export |
| 4.8 | Test full run end-to-end on clean Python environment |

### Acceptance Criteria

- [ ] `datacenters_output.csv` is well-formed, UTF-8 encoded, with correct headers
- [ ] `datacenters_output.xlsx` opens correctly in Excel/Google Sheets with formatted headers
- [ ] Running `python main.py --format both` produces both files in `/output`
- [ ] Console prints a summary like: `✅ Done. 512 records | 3 sources | 23% phone coverage | 4m 12s`
- [ ] Output filenames include the run date (no silent overwriting)
- [ ] All functions have docstrings; no uncommented magic values
- [ ] Full end-to-end run completes without manual intervention

---

## Phase Summary

| Phase | Focus | Key Output | Est. Effort |
|-------|-------|------------|-------------|
| 1 | Setup & Scaffolding | Project skeleton, CLI, config | 1–2 hours |
| 2 | Core Scraping | DataCenterMap data, raw CSV | 3–4 hours |
| 3 | Enrichment & Multi-source | 500+ records, phone/email | 4–6 hours |
| 4 | Export & Polish | Final CSV + Excel, run summary | 2–3 hours |

**Total Estimated Effort:** 10–15 hours

---

## Definition of Done (Overall)

The project is considered complete when all of the following are true:

- [ ] 500+ unique datacenter records extracted globally
- [ ] CSV and Excel outputs generated correctly
- [ ] Phone/email present for ≥20% of records
- [ ] Script runs end-to-end with a single command
- [ ] Code is modular, readable, and commented
- [ ] All Phase acceptance criteria are met

---

## Risks & Mitigations

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| Target site changes HTML structure | Medium | High | Use CSS selectors over XPath; add fallback parsers |
| Phone numbers not publicly listed | High | Medium | Supplement with Google Places API in v2 |
| JavaScript rendering blocks scraping | Medium | High | Playwright fallback already planned in Phase 2 |
| IP rate-limiting or blocking | Low | High | Add random delays; rotate User-Agent strings |
| Terms of Service violation | Low | High | Review each site's ToS before scraping |

---

*This specification is a living document. Update it as implementation decisions are made.*