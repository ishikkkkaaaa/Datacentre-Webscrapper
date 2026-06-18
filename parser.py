"""Parser module for the Global Datacenter Web Scraper.

Extracts structured details from target source HTML.
Provides target-specific selectors and regex-based fallbacks for phone/email.
"""

import logging
import re
import urllib.parse
from bs4 import BeautifulSoup

logger = logging.getLogger("parser")

# Regular expression patterns for generic contact parsing fallback
EMAIL_REGEX = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
# Matches standard global phone formats
PHONE_REGEX = re.compile(r"\+?[0-9]{1,3}[-. ]?\(?[0-9]{1,4}?\)?[-. ]?[0-9]{1,4}[-. ]?[0-9]{1,9}")


def parse_listings_page(html, source):
    """Parses a directory listings page and extracts basic datacenter entries."""
    soup = BeautifulSoup(html, "html.parser")
    records = []
    
    if source == "datacentermap":
        # Check for our mock structure selectors first
        items = soup.select(".dc-listing-item")
        if not items:
            # Fallback to standard DataCenterMap structure if running live
            # DataCenterMap listings are typically under .dl-horizontal or simple lists of links
            items = soup.select(".dl-horizontal, .listing, li")
            
        for item in items:
            title_el = item.select_one(".facility-title") or item.find("a")
            if not title_el:
                continue
                
            name = title_el.get_text(strip=True)
            href = title_el.get("href", "")
            
            # Skip non-datacenter links
            if "/datacenters/" not in href or href == "/datacenters/":
                continue
                
            # City and Country extraction
            city_el = item.select_one(".facility-city")
            country_el = item.select_one(".facility-country")
            
            city = city_el.get_text(strip=True) if city_el else ""
            country = country_el.get_text(strip=True) if country_el else ""
            
            # Live site details extraction fallback
            if not city and not country:
                # Often listed as "City, Country" in a text element or span
                text = item.get_text(" ", strip=True)
                # Try to search for location patterns
                parts = [p.strip() for p in text.split(",") if p.strip()]
                if len(parts) >= 2:
                    city = parts[0]
                    country = parts[1]
            
            web_el = item.select_one(".facility-web") or item.find("a", class_="web")
            website = web_el.get("href", "") if web_el else ""
            
            # Standardize Detail Link
            detail_url = urllib.parse.urljoin("https://www.datacentermap.com", href)
            
            records.append({
                "Name": name,
                "City": city,
                "Country": country,
                "Website": website,
                "Phone": "",
                "Email": "",
                "Provider": "DataCenterMap",
                "detail_url": detail_url
            })
            
    elif source == "datacenterhub":
        rows = soup.select(".hub-listing-row") or soup.select("table tr")
        for row in rows:
            title_el = row.select_one(".hub-title") or row.find("a")
            if not title_el:
                continue
                
            name = title_el.get_text(strip=True)
            href = title_el.get("href", "")
            
            city_el = row.select_one(".hub-city") or row.find_all("td")[1] if len(row.find_all("td")) > 1 else None
            country_el = row.select_one(".hub-country") or row.find_all("td")[2] if len(row.find_all("td")) > 2 else None
            
            city = city_el.get_text(strip=True) if city_el else ""
            country = country_el.get_text(strip=True) if country_el else ""
            
            web_el = row.select_one(".hub-web") or (row.find_all("td")[3].find("a") if len(row.find_all("td")) > 3 else None)
            website = web_el.get("href", "") if web_el else ""
            
            detail_url = urllib.parse.urljoin("https://datacenterhub.net", href)
            
            records.append({
                "Name": name,
                "City": city,
                "Country": country,
                "Website": website,
                "Phone": "",
                "Email": "",
                "Provider": "DataCenterHub",
                "detail_url": detail_url
            })
            
    elif source == "datacenterplanet":
        items = soup.select(".planet-item") or soup.select("li")
        for item in items:
            title_el = item.select_one("h3 a") or item.find("a")
            if not title_el:
                continue
                
            name = title_el.get_text(strip=True)
            href = title_el.get("href", "")
            
            if "directory" not in href:
                continue
                
            loc_el = item.select_one(".planet-location") or item.find("span")
            city, country = "", ""
            if loc_el:
                loc_text = loc_el.get_text(strip=True)
                if "," in loc_text:
                    parts = loc_text.split(",")
                    city = parts[0].strip()
                    country = parts[1].strip()
                else:
                    city = loc_text
                    
            web_el = item.select_one(".planet-site") or item.find("a", text="Website")
            website = web_el.get("href", "") if web_el else ""
            
            detail_url = urllib.parse.urljoin("https://datacenterplanet.com", href)
            
            records.append({
                "Name": name,
                "City": city,
                "Country": country,
                "Website": website,
                "Phone": "",
                "Email": "",
                "Provider": "DataCenterPlanet",
                "detail_url": detail_url
            })
            
    return records


def parse_detail_page(html, source):
    """Parses a datacenter detail page and extracts contact information."""
    soup = BeautifulSoup(html, "html.parser")
    details = {"Phone": "", "Email": "", "Provider": ""}
    
    if source == "datacentermap":
        phone_el = soup.select_one(".dc-phone")
        email_el = soup.select_one(".dc-email")
        operator_el = soup.select_one(".operator-name")
        
        details["Phone"] = phone_el.get_text(strip=True) if phone_el else ""
        details["Email"] = email_el.get_text(strip=True) if email_el else ""
        details["Provider"] = operator_el.get_text(strip=True) if operator_el else "DataCenterMap"
        
    elif source == "datacenterhub":
        phone_el = soup.select_one(".hub-phone")
        email_el = soup.select_one(".hub-email")
        operator_el = soup.select_one(".hub-operator")
        
        details["Phone"] = phone_el.get_text(strip=True) if phone_el else ""
        details["Email"] = email_el.get_text(strip=True) if email_el else ""
        details["Provider"] = operator_el.get_text(strip=True) if operator_el else "DataCenterHub"
        
    elif source == "datacenterplanet":
        phone_el = soup.select_one(".tel")
        email_el = soup.select_one(".email")
        operator_el = soup.select_one(".provider")
        
        details["Phone"] = phone_el.get_text(strip=True) if phone_el else ""
        details["Email"] = email_el.get_text(strip=True) if email_el else ""
        details["Provider"] = operator_el.get_text(strip=True) if operator_el else "DataCenterPlanet"
        
    # --- REGEX FALLBACKS FOR LIVE PAGES ---
    # If the standard selectors yielded empty results, run regex search on whole document text
    full_text = soup.get_text(" ")
    
    if not details["Phone"]:
        # Match potential phone numbers
        phone_matches = PHONE_REGEX.findall(full_text)
        # Filter for typical phone length to avoid parsing random ID numbers
        valid_phones = [p.strip() for p in phone_matches if len(re.sub(r"\D", "", p)) >= 8]
        if valid_phones:
            details["Phone"] = valid_phones[0]
            
    if not details["Email"]:
        email_matches = EMAIL_REGEX.findall(full_text)
        if email_matches:
            details["Email"] = email_matches[0]
            
    return details
