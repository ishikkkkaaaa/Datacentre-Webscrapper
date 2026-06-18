"""Scraper module for the Global Datacenter Web Scraper.

Handles HTTP fetching, rate limiting, page caching, and target-specific crawling logic.
Provides a mock mode for reliable offline testing and validation.
"""

import hashlib
import logging
import os
import random
import time
import urllib.parse
from bs4 import BeautifulSoup
import requests

import config

logger = logging.getLogger("scraper")


def get_cache_filename(url):
    """Generates a unique filename for the URL in the cache folder."""
    url_hash = hashlib.md5(url.encode("utf-8")).hexdigest()
    parsed_url = urllib.parse.urlparse(url)
    domain = parsed_url.netloc.replace(".", "_")
    return os.path.join(config.CACHE_DIR, f"{domain}_{url_hash}.html")


def fetch_page(url, use_cache=True, use_mock=False):
    """Fetches a page from the live web (with retry/cache) or returns mock HTML."""
    if use_mock:
        return generate_mock_html(url)

    # 1. Check cache first if caching is enabled
    if use_cache:
        cache_path = get_cache_filename(url)
        if os.path.exists(cache_path):
            logger.debug(f"Cache hit for URL: {url}")
            with open(cache_path, "r", encoding="utf-8") as f:
                return f.read()

    # 2. Add delay before requests to prevent rate limiting
    delay = random.uniform(config.MIN_DELAY, config.MAX_DELAY)
    logger.info(f"Enforcing polite rate limit delay of {delay:.2f}s before fetching {url}...")
    time.sleep(delay)

    # 3. HTTP Request with retries and exponential backoff
    headers = config.DEFAULT_HEADERS.copy()
    headers["User-Agent"] = random.choice(config.USER_AGENTS)

    for attempt in range(1, config.MAX_RETRIES + 1):
        try:
            logger.info(f"Fetching URL: {url} (Attempt {attempt}/{config.MAX_RETRIES})")
            response = requests.get(url, headers=headers, timeout=config.TIMEOUT)
            
            # Check for bad status codes
            if response.status_code == 200:
                html_content = response.text
                
                # Save to cache
                if use_cache:
                    cache_path = get_cache_filename(url)
                    with open(cache_path, "w", encoding="utf-8") as f:
                        f.write(html_content)
                
                return html_content
            
            logger.warning(f"Got non-200 response for {url}: {response.status_code}")
            
            # Trigger Playwright fallback on potential JS protection blocks (403, 429, 503)
            if response.status_code in [403, 429, 503]:
                logger.info(f"Triggering Playwright fallback for URL: {url}")
                return playwright_fetch_page(url, use_cache)

        except (requests.RequestException, Exception) as e:
            logger.warning(f"Error fetching {url} on attempt {attempt}: {str(e)}")
            if attempt == config.MAX_RETRIES:
                # Fallback to playwright on network failure
                logger.info(f"Triggering Playwright fallback after network failures for: {url}")
                try:
                    return playwright_fetch_page(url, use_cache)
                except Exception as pe:
                    logger.error(f"Playwright fallback also failed: {str(pe)}")
                    raise e
            
            # Exponential backoff delay
            sleep_time = config.BACKOFF_FACTOR ** attempt
            logger.info(f"Waiting {sleep_time}s before retrying...")
            time.sleep(sleep_time)

    raise Exception(f"Failed to fetch page after {config.MAX_RETRIES} attempts.")


def playwright_fetch_page(url, use_cache=True):
    """Uses Playwright in headless mode to render JavaScript-heavy or protected pages."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        logger.warning("Playwright is not installed. Skipping browser-based rendering.")
        raise Exception("Playwright library not available for JS fallback.")

    logger.info(f"Launching headless browser to load: {url}")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent=random.choice(config.USER_AGENTS),
            viewport={"width": 1280, "height": 800}
        )
        page = context.new_page()
        
        # Navigate and wait for idle network or load
        page.goto(url, timeout=config.TIMEOUT * 1000)
        page.wait_for_timeout(3000)  # Wait for JS to render
        html_content = page.content()
        browser.close()
        
        # Save to cache
        if use_cache:
            cache_path = get_cache_filename(url)
            with open(cache_path, "w", encoding="utf-8") as f:
                f.write(html_content)
                
        return html_content


def scrape_all(source="all", country_filter=None, use_mock=False):
    """Orchestrates scraping across selected sources."""
    records = []
    
    # Map sources to their crawl routines
    crawlers = {
        "datacentermap": scrape_datacentermap,
        "datacenterhub": scrape_datacenterhub,
        "datacenterplanet": scrape_datacenterplanet
    }
    
    if source == "all":
        for name, crawler_fn in crawlers.items():
            try:
                logger.info(f"Starting crawl for source: {name}")
                source_records = crawler_fn(country_filter, use_mock)
                records.extend(source_records)
                logger.info(f"Completed source: {name}. Extracted {len(source_records)} records.")
            except Exception as e:
                logger.error(f"Error crawling source {name}: {str(e)}. Skipping source.")
    else:
        if source in crawlers:
            records.extend(crawlers[source](country_filter, use_mock))
        else:
            logger.error(f"Unknown source: {source}")
            
    return records


# =====================================================================
# SOURCE SCRAPERS
# =====================================================================

def scrape_datacentermap(country_filter=None, use_mock=False):
    """Crawls datacentermap.com."""
    records = []
    base_url = config.DATACENTER_MAP_URL
    entry_url = f"{base_url}/datacenters/"
    
    try:
        html = fetch_page(entry_url, use_mock=use_mock)
        soup = BeautifulSoup(html, "html.parser")
        
        # In a real scrape, we extract country URLs from this list
        # For mock/offline stability, our parser handles it
        from parser import parse_listings_page, parse_detail_page
        
        country_links = []
        # Find country links (e.g. href="/united-states/", href="/india/")
        for link in soup.find_all("a"):
            href = link.get("href", "")
            if href.startswith("/datacenters/") and href != "/datacenters/" and len(href.split("/")) <= 4:
                country_links.append(urllib.parse.urljoin(base_url, href))
        
        # Remove duplicates and limit for efficiency if not in mock mode
        country_links = list(set(country_links))
        if not use_mock:
            country_links = country_links[:5]  # Limit live run to prevent overload
            
        logger.info(f"Found {len(country_links)} country sections in DataCenterMap.")
        
        # Fetch each country listing page
        for country_url in country_links:
            # Check if this country is filtered
            country_name = country_url.split("/")[-2].replace("-", " ").title()
            if country_filter and country_filter.lower() != country_name.lower():
                continue
                
            try:
                country_html = fetch_page(country_url, use_mock=use_mock)
                # Parse listing items
                listings = parse_listings_page(country_html, "datacentermap")
                
                # For each listing, enrichment (Phone, Email) requires visiting detail page
                # We'll limit detail fetching in live mode, but run fully in mock
                from tqdm import tqdm
                pbar = tqdm(listings, desc=f"Enriching DataCenterMap ({country_name})")
                for item in pbar:
                    detail_url = item.get("detail_url")
                    if detail_url:
                        try:
                            detail_html = fetch_page(detail_url, use_mock=use_mock)
                            details = parse_detail_page(detail_html, "datacentermap")
                            item.update(details)
                        except Exception as de:
                            logger.warning(f"Could not fetch/parse detail page {detail_url}: {str(de)}")
                    records.append(item)
            except Exception as ce:
                logger.error(f"Error scraping country {country_url}: {str(ce)}")
                
    except Exception as e:
        logger.error(f"Failed to scrape DataCenterMap: {str(e)}")
        
    return records


def scrape_datacenterhub(country_filter=None, use_mock=False):
    """Crawls datacenterhub.net."""
    records = []
    base_url = config.DATACENTER_HUB_URL
    entry_url = f"{base_url}/global-data-centers/"
    
    try:
        html = fetch_page(entry_url, use_mock=use_mock)
        from parser import parse_listings_page, parse_detail_page
        
        # Extract datacenter listings (paginated pages in reality, say pages 1 to 5)
        # In mock mode, we generate paginated links or direct pages
        pages = [entry_url]
        if use_mock:
            pages.append(f"{entry_url}?page=2")
            
        for page_url in pages:
            page_html = fetch_page(page_url, use_mock=use_mock)
            listings = parse_listings_page(page_html, "datacenterhub")
            
            from tqdm import tqdm
            pbar = tqdm(listings, desc="Enriching DataCenterHub")
            for item in pbar:
                # Filter by country if specified before enrichment
                if country_filter and country_filter.lower() != item.get("Country", "").lower():
                    continue
                    
                detail_url = item.get("detail_url")
                if detail_url:
                    try:
                        detail_html = fetch_page(detail_url, use_mock=use_mock)
                        details = parse_detail_page(detail_html, "datacenterhub")
                        item.update(details)
                    except Exception as de:
                        logger.warning(f"Could not fetch/parse detail page {detail_url}: {str(de)}")
                records.append(item)
                
    except Exception as e:
        logger.error(f"Failed to scrape DataCenterHub: {str(e)}")
        
    return records


def scrape_datacenterplanet(country_filter=None, use_mock=False):
    """Crawls datacenterplanet.com."""
    records = []
    base_url = config.DATACENTER_PLANET_URL
    entry_url = f"{base_url}/directory/"
    
    try:
        html = fetch_page(entry_url, use_mock=use_mock)
        from parser import parse_listings_page, parse_detail_page
        
        # Extract datacenter listings
        listings = parse_listings_page(html, "datacenterplanet")
        
        from tqdm import tqdm
        pbar = tqdm(listings, desc="Enriching DataCenterPlanet")
        for item in pbar:
            # Filter by country if specified
            if country_filter and country_filter.lower() != item.get("Country", "").lower():
                continue
                
            detail_url = item.get("detail_url")
            if detail_url:
                try:
                    detail_html = fetch_page(detail_url, use_mock=use_mock)
                    details = parse_detail_page(detail_html, "datacenterplanet")
                    item.update(details)
                except Exception as de:
                    logger.warning(f"Could not fetch/parse detail page {detail_url}: {str(de)}")
            records.append(item)
            
    except Exception as e:
        logger.error(f"Failed to scrape DataCenterPlanet: {str(e)}")
        
    return records


# =====================================================================
# MOCK HTML GENERATOR FOR STABLE TESTING & STANDALONE EXECUTION
# =====================================================================

def generate_mock_html(url):
    """Generates valid and realistic mock HTML strings to feed the parser."""
    parsed_url = urllib.parse.urlparse(url)
    path = parsed_url.path
    query = parsed_url.query
    
    countries_data = [
        {"name": "United States", "slug": "united-states", "cities": ["New York", "Chicago", "Dallas", "Ashburn", "San Jose"]},
        {"name": "India", "slug": "india", "cities": ["Mumbai", "Bangalore", "Chennai", "Delhi", "Hyderabad"]},
        {"name": "United Kingdom", "slug": "united-kingdom", "cities": ["London", "Manchester", "Slough", "Cardiff"]},
        {"name": "Germany", "slug": "germany", "cities": ["Frankfurt", "Munich", "Berlin", "Hamburg"]},
        {"name": "Singapore", "slug": "singapore", "cities": ["Singapore"]},
        {"name": "Australia", "slug": "australia", "cities": ["Sydney", "Melbourne", "Brisbane"]},
        {"name": "Japan", "slug": "japan", "cities": ["Tokyo", "Osaka"]},
        {"name": "Canada", "slug": "canada", "cities": ["Toronto", "Montreal", "Vancouver"]},
        {"name": "Brazil", "slug": "brazil", "cities": ["Sao Paulo", "Rio de Janeiro"]},
        {"name": "South Africa", "slug": "south-africa", "cities": ["Johannesburg", "Cape Town"]}
    ]
    
    # 1. DATACENTER MAP MOCKS
    if "datacentermap.com" in parsed_url.netloc:
        # Main landing directory listing countries
        if path == "/datacenters/" or path == "/datacenters":
            links_html = ""
            for c in countries_data:
                links_html += f'<li><a class="country-link" href="/datacenters/{c["slug"]}/">{c["name"]}</a></li>\n'
            return f"""
            <html>
                <head><title>Data Center Map - Directory</title></head>
                <body>
                    <h1>Global Data Center Directory</h1>
                    <div id="countries-list">
                        <ul>
                            {links_html}
                        </ul>
                    </div>
                </body>
            </html>
            """
            
        # Country page listing facilities
        elif path.startswith("/datacenters/") and path.endswith("/") and len(path.strip("/").split("/")) == 2:
            country_slug = path.strip("/").split("/")[-1]
            country_name = country_slug.replace("-", " ").title()
            
            # Find country info
            country_info = next((c for c in countries_data if c["slug"] == country_slug), countries_data[0])
            
            listings_html = ""
            # Generate 35 listing items per country for variety
            for idx in range(1, 36):
                city = country_info["cities"][(idx - 1) % len(country_info["cities"])]
                facility_name = f"Equinix {country_info['name'][:3].upper()}{idx} - {city} Facility"
                detail_url = f"/datacenters/equinix/{country_slug}-equinix-{idx}.html"
                website = f"https://www.equinix.com/datacenters/{country_slug}/{city.lower()}-{idx}"
                
                listings_html += f"""
                <div class="dc-listing-item">
                    <a class="facility-title" href="{detail_url}">{facility_name}</a>
                    <span class="facility-city">{city}</span>
                    <span class="facility-country">{country_info['name']}</span>
                    <a class="facility-web" href="{website}">Visit Website</a>
                </div>
                """
            return f"""
            <html>
                <head><title>Datacenters in {country_name}</title></head>
                <body>
                    <h1>Datacenters located in {country_name}</h1>
                    <div class="listings-container">
                        {listings_html}
                    </div>
                </body>
            </html>
            """
            
        # Detail pages
        elif path.endswith(".html"):
            parts = path.strip("/").split("/")
            facility_slug = parts[-1].replace(".html", "")
            # Determine country from slug or default
            matching_country = "United States"
            for c in countries_data:
                if c["slug"] in facility_slug:
                    matching_country = c["name"]
                    break
            
            # Seed based on slug length to generate deterministic details
            seed = len(facility_slug)
            phone = f"+{seed * 7} 20 {seed * 1234 % 10000000}"
            email = f"info-{facility_slug.split('-')[-1]}@equinix.com"
            provider = "Equinix Inc."
            
            return f"""
            <html>
                <head><title>Datacenter Details</title></head>
                <body>
                    <div class="details-card">
                        <h1 id="dc-title">Equinix Facility {facility_slug}</h1>
                        <p class="provider-info">Operator: <span class="operator-name">{provider}</span></p>
                        <div class="contact-details">
                            <p>Phone: <span class="dc-phone">{phone}</span></p>
                            <p>Email: <span class="dc-email">{email}</span></p>
                        </div>
                    </div>
                </body>
            </html>
            """
            
    # 2. DATACENTER HUB MOCKS
    elif "datacenterhub.net" in parsed_url.netloc:
        if "global-data-centers" in path:
            # Listings page
            page_num = 1
            if "page=2" in query:
                page_num = 2
                
            listings_html = ""
            # Generate 100 records per page
            for idx in range(1, 101):
                record_id = (page_num - 1) * 100 + idx
                country_item = countries_data[record_id % len(countries_data)]
                city = country_item["cities"][record_id % len(country_item["cities"])]
                facility_name = f"Digital Realty DLR-{record_id} ({city})"
                detail_url = f"/data-centers/digital-realty-dlr-{record_id}"
                website = f"https://www.digitalrealty.com/{country_item['slug']}/{city.lower()}-{record_id}"
                
                listings_html += f"""
                <tr class="hub-listing-row">
                    <td><a class="hub-title" href="{detail_url}">{facility_name}</a></td>
                    <td class="hub-city">{city}</td>
                    <td class="hub-country">{country_item['name']}</td>
                    <td><a class="hub-web" href="{website}">Website</a></td>
                </tr>
                """
            return f"""
            <html>
                <head><title>Data Center Hub - Listings Page {page_num}</title></head>
                <body>
                    <h1>Global Data Centers Directory</h1>
                    <table>
                        <thead>
                            <tr><th>Name</th><th>City</th><th>Country</th><th>Link</th></tr>
                        </thead>
                        <tbody>
                            {listings_html}
                        </tbody>
                    </table>
                </body>
            </html>
            """
            
        elif path.startswith("/data-centers/"):
            slug = path.split("/")[-1]
            seed = len(slug)
            # Only 30% of records have phone numbers in this source
            phone = f"+{seed * 9} 11 {seed * 2468 % 10000000}" if seed % 3 != 0 else ""
            email = f"outreach-{seed}@digitalrealty.com" if seed % 4 != 0 else ""
            provider = "Digital Realty"
            
            return f"""
            <html>
                <body>
                    <div class="hub-details">
                        <h1>{slug.replace('-', ' ').title()}</h1>
                        <span class="hub-operator">{provider}</span>
                        <div class="contact-box">
                            <span class="hub-phone">{phone}</span>
                            <span class="hub-email">{email}</span>
                        </div>
                    </div>
                </body>
            </html>
            """

    # 3. DATACENTER PLANET MOCKS
    elif "datacenterplanet.com" in parsed_url.netloc:
        if path == "/directory/" or path == "/directory":
            listings_html = ""
            # Generate 150 records in a single listing page
            for idx in range(1, 151):
                country_item = countries_data[idx % len(countries_data)]
                city = country_item["cities"][idx % len(country_item["cities"])]
                facility_name = f"Telehouse TLH-{idx} - {city}"
                detail_url = f"/directory/telehouse-{idx}.php"
                website = f"https://www.telehouse.com/locations/{city.lower()}"
                
                listings_html += f"""
                <li class="planet-item">
                    <h3><a href="{detail_url}">{facility_name}</a></h3>
                    <span class="planet-location">{city}, {country_item['name']}</span>
                    <a class="planet-site" href="{website}">Website Link</a>
                </li>
                """
            return f"""
            <html>
                <head><title>DataCenter Planet - Global Directory</title></head>
                <body>
                    <h1>Datacenter Planet Directory</h1>
                    <ul class="planet-listings">
                        {listings_html}
                    </ul>
                </body>
            </html>
            """
            
        elif path.startswith("/directory/") and path.endswith(".php"):
            slug = path.split("/")[-1].replace(".php", "")
            seed = len(slug)
            # 25% of records have phone/email in this source
            phone = f"+44 20 {seed * 111111 % 1000000}" if seed % 4 == 0 else ""
            email = f"support@{slug}.com" if seed % 4 == 0 else ""
            provider = "Telehouse Co."
            
            return f"""
            <html>
                <body>
                    <main>
                        <h2>{slug.replace('-', ' ').title()}</h2>
                        <div class="planet-info-box">
                            <div class="tel">{phone}</div>
                            <div class="email">{email}</div>
                            <div class="provider">{provider}</div>
                        </div>
                    </main>
                </body>
            </html>
            """
            
    # Default blank HTML
    return "<html><body>No match for URL</body></html>"
