#!/usr/bin/env python3
"""Main entry point for the Global Datacenter Web Scraper.

Handles CLI arguments, sets up logging, and runs the scraping pipeline.
"""

import argparse
import logging
import os
import sys
import time
from datetime import datetime

# Import local modules
import config
from scraper import scrape_all
from exporter import deduplicate_records, export_data


def setup_logging():
    """Configures logging to output to console with timestamps."""
    log_format = "%(asctime)s [%(levelname)s] %(message)s"
    logging.basicConfig(
        level=logging.INFO,
        format=log_format,
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )


def main():
    """CLI execution wrapper."""
    setup_logging()
    logger = logging.getLogger("main")
    logger.info("Initializing Global Datacenter Web Scraper...")

    # Parser setup
    parser = argparse.ArgumentParser(
        description="Scrape global datacenter listings from directories like DataCenterMap, DataCenterHub, and DataCenterPlanet."
    )
    parser.add_argument(
        "--source",
        choices=["datacentermap", "datacenterhub", "datacenterplanet", "all"],
        default="all",
        help="Target data source to scrape (default: all)"
    )
    parser.add_argument(
        "--country",
        type=str,
        default=None,
        help="Filter results by country name (case-insensitive)"
    )
    parser.add_argument(
        "--format",
        choices=["csv", "excel", "both"],
        default="both",
        help="Output format (default: both)"
    )
    parser.add_argument(
        "--use-mock",
        action="store_true",
        help="Use generated/offline mock HTML pages for stable verification and testing (bypasses network/anti-bot)"
    )

    args = parser.parse_args()

    # Create directories if they do not exist
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    os.makedirs(config.CACHE_DIR, exist_ok=True)

    start_time = time.time()
    logger.info(f"Configuration: Source={args.source}, Country={args.country or 'All'}, Format={args.format}, Mock Mode={args.use_mock}")

    try:
        # 1. Scraping and parsing phase
        raw_records = scrape_all(
            source=args.source,
            country_filter=args.country,
            use_mock=args.use_mock
        )

        logger.info(f"Scraping completed. Found {len(raw_records)} raw records.")

        # 2. Deduplication phase
        df_clean = deduplicate_records(raw_records)
        logger.info(f"Deduplication completed. {len(df_clean)} unique datacenters remaining.")

        # Filter by country (case-insensitive double-check)
        if args.country:
            country_lower = args.country.strip().lower()
            df_clean = df_clean[df_clean["Country"].str.strip().str.lower() == country_lower]
            logger.info(f"Filtered by country '{args.country}'. {len(df_clean)} records matching.")

        # 3. Export phase
        timestamp = datetime.now().strftime("%Y-%m-%d")
        csv_path = os.path.join(config.OUTPUT_DIR, f"datacenters_{timestamp}.csv")
        excel_path = os.path.join(config.OUTPUT_DIR, f"datacenters_{timestamp}.xlsx")

        export_data(df_clean, args.format, csv_path, excel_path)

        # 4. Print Summary
        time_taken = time.time() - start_time
        mins, secs = divmod(int(time_taken), 60)
        time_str = f"{mins}m {secs}s" if mins > 0 else f"{secs}s"

        # Calculate phone coverage
        phone_count = df_clean["Phone"].dropna().str.strip().ne("").sum()
        total_count = len(df_clean)
        phone_cov = (phone_count / total_count * 100) if total_count > 0 else 0.0

        logger.info("==================================================")
        logger.info(f"✅ Done. {total_count} records | "
                    f"{'3' if args.source == 'all' else '1'} sources | "
                    f"{phone_cov:.1f}% phone coverage | {time_str}")
        logger.info("==================================================")

    except Exception as e:
        logger.exception(f"Scraper execution failed: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
