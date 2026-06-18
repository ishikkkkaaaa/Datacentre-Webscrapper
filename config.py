"""Central configuration for the Global Datacenter Web Scraper.

This module houses all target URLs, directories, request settings, delays, and headers.
"""

import os

# Target directories and URLs
DATACENTER_MAP_URL = "https://www.datacentermap.com"
DATACENTER_HUB_URL = "https://datacenterhub.net"
DATACENTER_PLANET_URL = "https://datacenterplanet.com"

# Directory paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
CACHE_DIR = os.path.join(BASE_DIR, ".cache")

# Request settings
TIMEOUT = 15
MAX_RETRIES = 3
BACKOFF_FACTOR = 2  # Exponential backoff factor (seconds)
MIN_DELAY = 2.0
MAX_DELAY = 5.0

# User-Agent pool for rotations to avoid blocklist
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/120.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
]

# Default Headers
DEFAULT_HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1"
}
