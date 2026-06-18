# Global Datacenter Web Scraper

A robust Python-based web scraper that collects global datacenter information (Name, Location, Contact) from public directories for sales outreach purposes.

## Requirements

- Python 3.9+
- Pip (Python Package Installer)

## Installation

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. (Optional) Install Playwright Chromium dependencies (used for JavaScript rendering fallbacks):
   ```bash
   playwright install chromium
   ```

## Usage

Run the scraper using the command-line interface.

### Options:
- `--source`: Select target database (`datacentermap`, `datacenterhub`, `datacenterplanet`, `all`). Default: `all`
- `--country`: Filter results by country name (case-insensitive) (e.g. `--country India`).
- `--format`: Output format (`csv`, `excel`, `both`). Default: `both`
- `--use-mock`: Run in offline mock mode using pre-generated realistic datacenter lists. **Highly recommended for fast testing and validation to avoid rate limits or IP blocking.**

### Examples:

```bash
# Run in test/mock mode (fast and offline)
python main.py --use-mock --format both

# Run live scraping across all sources
python main.py --source all

# Scrape datacenters in India from DataCenterMap
python main.py --source datacentermap --country "India"
```

## Output files

Output files are exported to the `output/` directory with a run date timestamp (e.g., `output/datacenters_2026-06-18.csv`).
- CSV format is UTF-8 encoded.
- Excel format features auto-fitted column widths, bold headers, and frozen headers for easy reading.
