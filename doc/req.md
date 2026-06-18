# 📋 Requirements — Global Datacenter Web Scraper

## 1. Project Overview

A Python-based web scraper that extracts structured datacenter information (Name, Location, Contact/Phone) from public directories such as `datacentermap.com` and `datacenterhub.net`, and exports the results into a clean CSV/Excel file for sales outreach.

---

## 2. Goals

- Scrape publicly available datacenter listings from one or more directories
- Extract key fields: **Name**, **Location** (City, Country), **Phone Number** (where available), **Website URL**
- Export data into a structured format (CSV + optionally Excel)
- Handle pagination, rate limiting, and dynamic content gracefully
- Be reusable and configurable (e.g. filter by region/country)

---

## 3. Target Data Sources

| Priority | Source | URL | Notes |
|----------|--------|-----|-------|
| Primary | DataCenterMap | https://www.datacentermap.com/datacenters/ | Largest global directory |
| Secondary | DataCenterHub | https://datacenterhub.net/global-data-centers/ | 762 DCs, 31 countries |
| Optional | DataCenterPlanet | https://datacenterplanet.com/ | Additional coverage |

---

## 4. Data Fields to Extract

| Field | Required | Notes |
|-------|----------|-------|
| Datacenter Name | ✅ Yes | Full legal/brand name |
| City | ✅ Yes | City of the facility |
| Country | ✅ Yes | Country of the facility |
| Phone Number | ⚠️ Best effort | Often not publicly listed |
| Website URL | ✅ Yes | Company website or listing URL |
| Email | ⚠️ Best effort | If publicly available |
| Provider/Operator | ⚠️ Optional | Parent company if applicable |

---

## 5. Technical Requirements

### Language & Libraries
- **Python 3.9+**
- `requests` — HTTP requests
- `BeautifulSoup4` — HTML parsing
- `playwright` or `selenium` — for JavaScript-rendered pages (if needed)
- `pandas` — data manipulation and export
- `openpyxl` — Excel export
- `tqdm` — progress bar
- `time` / `random` — rate limiting/delays

### Install Command
```bash
pip install requests beautifulsoup4 playwright pandas openpyxl tqdm
playwright install chromium
```

---

## 6. Functional Requirements

| ID | Requirement |
|----|-------------|
| FR-01 | Scrape datacenter listings from at least one target source |
| FR-02 | Extract Name, City, Country, Website URL per listing |
| FR-03 | Extract Phone/Email where available (best effort) |
| FR-04 | Handle multi-page pagination automatically |
| FR-05 | Add configurable delay between requests (default: 2–5 seconds) |
| FR-06 | Export results to `datacenters_output.csv` |
| FR-07 | Optionally export to `datacenters_output.xlsx` |
| FR-08 | Support optional filtering by country or region via CLI argument |
| FR-09 | Log scraping progress and errors to console |
| FR-10 | Skip and log failed pages without crashing |

---

## 7. Non-Functional Requirements

| ID | Requirement |
|----|-------------|
| NFR-01 | Must respect `robots.txt` and add polite delays |
| NFR-02 | Must not overload target servers (max 1 req/2 sec) |
| NFR-03 | Should be runnable on Windows, macOS, and Linux |
| NFR-04 | Code must be modular (separate scraper, parser, exporter) |
| NFR-05 | Must handle network timeouts and retry up to 3 times |

---

## 8. Output Format

### CSV (`datacenters_output.csv`)
```
Name, City, Country, Phone, Email, Website
Equinix SG1, Singapore, Singapore, +65 6876 2000, info@equinix.com, https://equinix.com
Digital Realty LHR, London, United Kingdom, , , https://digitalrealty.com
...
```

### Excel (`datacenters_output.xlsx`)
- Same columns as CSV
- Auto-formatted headers (bold, frozen top row)
- One sheet: `Datacenters`

---

## 9. Project Structure

```
datacenter-scraper/
│
├── main.py               # Entry point, CLI args
├── scraper.py            # Fetches pages, handles pagination
├── parser.py             # Extracts fields from HTML
├── exporter.py           # Saves to CSV / Excel
├── config.py             # URLs, delays, headers config
├── requirements.txt      # Python dependencies
└── output/
    ├── datacenters_output.csv
    └── datacenters_output.xlsx
```

---

## 10. Usage

```bash
# Scrape all datacenters
python main.py

# Filter by country
python main.py --country "India"

# Choose output format
python main.py --format excel

# Scrape specific source
python main.py --source datacentermap
```

---

## 11. Limitations & Known Constraints

- Phone numbers are **not consistently public** across directories — expect ~20–40% coverage
- Some pages use JavaScript rendering — may require Playwright for full data
- Websites may change their HTML structure — parser may need occasional updates
- Scraping is subject to each site's Terms of Service — use responsibly

---

## 12. Out of Scope

- Login-gated or paywalled data
- Real-time monitoring or scheduled scraping (v1 is one-time run)
- CRM integration (e.g. pushing to Salesforce, HubSpot) — planned for v2

---

## 13. Success Criteria

- [ ] Minimum **500+ datacenter records** extracted globally
- [ ] CSV exported with correct structure and no duplicate entries
- [ ] Script runs end-to-end without manual intervention
- [ ] Phone/Email populated for at least **20% of records**

---

*Version: 1.0 | Status: Draft | Owner: Ishika Kesarwani*