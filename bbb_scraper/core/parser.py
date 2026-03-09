from typing import List
from playwright.async_api import Page, Locator
from bs4 import BeautifulSoup

from bbb_scraper.models import Business
from bbb_scraper.logger import logger

class BBBParser:
    """Handles extraction logic from Playwright Locators or BeautifulSoup."""
    
    @staticmethod
    async def extract_text_safe(locator: Locator) -> str:
        try:
            if await locator.count() > 0:
                text = await locator.first.inner_text(timeout=1000)
                return text.strip() if text else ""
        except Exception:
            pass
        return ""

    @staticmethod
    async def extract_attribute_safe(locator: Locator, attr: str) -> str:
        try:
            if await locator.count() > 0:
                val = await locator.first.get_attribute(attr, timeout=1000)
                return val.strip() if val else ""
        except Exception:
            pass
        return ""

    @staticmethod
    async def parse_business_item(item_locator: Locator) -> Business:
        """Parses a single business result item from the new search page format."""
        
        # Name and Profile URL
        title_loc = item_locator.locator("h3.result-business-name a")
        name = await BBBParser.extract_text_safe(title_loc)
        profile_url = await BBBParser.extract_attribute_safe(title_loc, "href")
        if profile_url and not profile_url.startswith("http"):
            profile_url = "https://www.bbb.org" + profile_url
            
        # Rating
        rating = await BBBParser.extract_text_safe(item_locator.locator("span.result-rating"))
        
        # Reviews (often distinct in new DOM, or appended)
        
        # Category Tags (Usually the first paragraph with text-gray-70)
        tags = await BBBParser.extract_text_safe(item_locator.locator("p.text-gray-70").first)
        
        # Phone
        phone = await BBBParser.extract_text_safe(item_locator.locator("a[href^='tel:']"))
        
        # Address
        address = await BBBParser.extract_text_safe(item_locator.locator("p.text-gray-70[translate='no']"))
        
        # Map Link generated from location/address
        map_link = None
        if address:
            formatted_loc = address.replace('\n', ' ').strip().replace(' ', '+').replace(',', '%2C')
            map_link = f"https://www.google.com/maps?q={formatted_loc}"
        
        # Extract City + State heuristically from address block
        city_state = ""
        if address: 
            address = address.replace("\n", ", ").strip()
            parts = address.split(",")
            if len(parts) >= 2:
                # E.g. "8312 13th Ave, Brooklyn, NY 11228-3018"
                c_s = parts[-2].strip() + ", " + parts[-1].strip().split(" ")[0]
                city_state = c_s

        if name: name = name.replace("\n", " ").strip()
        
        return Business(
            name=name or "Unknown",
            rating=rating.replace("BBB Rating: ", "") if rating else None,
            address=address or None,
            phone=phone or None,
            profile_url=profile_url or None,
            category_tags=tags or None,
            city_state=city_state or None,
            map=map_link
        )

    @staticmethod
    async def get_total_results(page: Page) -> int:
        locator = page.locator("p.dtm-search-results-count")
        text = await BBBParser.extract_text_safe(locator)
        import re
        match = re.search(r"of\s+([0-9,]+)", text)
        if match:
            return int(match.group(1).replace(",", ""))
        return 0
