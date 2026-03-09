import asyncio
import time
from typing import List, Optional
from urllib.parse import urlencode
from playwright.async_api import async_playwright, Page, TimeoutError

from bbb_scraper.models import City, Category, SortingOption, Business
from bbb_scraper.config import SEARCH_URL, RATE_LIMIT_RPS, MAX_RETRIES
from bbb_scraper.logger import logger
from bbb_scraper.utils.stealth import setup_stealth_context, human_delay_async
from bbb_scraper.core.parser import BBBParser

class BBBCrawler:
    def __init__(self, city: City, category: Category, sort: SortingOption):
        self.city = city
        self.category = category
        self.sort = sort
        self.results: List[Business] = []
        self._session_start = time.time()
        self._request_count = 0
        self._interrupted = False

    def _build_search_url(self, page_num: int = 1) -> str:
        """Constructs the target URL dynamically based on user choices."""
        params = {
            "find_loc": self.city.name,
            "find_text": self.category.name,
            "sort": self.sort.value,
            "page": page_num
        }
        return f"{SEARCH_URL}?{urlencode(params)}"

    async def _throttle(self):
        """Enforces a maximum request rate globally."""
        self._request_count += 1
        elapsed = time.time() - self._session_start
        expected_elapsed = self._request_count / RATE_LIMIT_RPS
        if expected_elapsed > elapsed:
            sleep_for = expected_elapsed - elapsed
            logger.debug(f"[crawler] Rate throttling {sleep_for:.2f}s")
            await asyncio.sleep(sleep_for)

    async def _scrape_page(self, page: Page, url: str) -> List[Business]:
        """Scrapes a single paginated results page."""
        businesses = []
        for attempt in range(MAX_RETRIES):
            try:
                await self._throttle()
                logger.info(f"[crawler] Navigating to {url}")
                
                # Navigate and wait for items to load
                await page.goto(url, wait_until="domcontentloaded", timeout=20000)
                await human_delay_async(2.0, 4.0)
                
                # Detect structural items (adjust selector as needed per BBB architecture)
                items_locator = page.locator('div.stack:has(h3.result-business-name)')
                count = await items_locator.count()
                
                if count == 0:
                    logger.warning("[crawler] No result items found on this page. Structure might have changed or end of pagination.")
                    break
                    
                logger.info(f"[crawler] Found {count} results on page.")
                
                for i in range(count):
                    if self._interrupted: break
                    b_locator = items_locator.nth(i)
                    business = await BBBParser.parse_business_item(b_locator)
                    businesses.append(business)
                
                break # Success, escape retry loop
                
            except TimeoutError:
                logger.error(f"[crawler] Timeout on attempt {attempt+1}/{MAX_RETRIES}.")
                await human_delay_async(5.0, 10.0)
                
        return businesses

    async def run(self):
        """Executes the controlled crawl loop."""
        logger.info(f"Starting crawl for '{self.category.name}' in '{self.city.name}' sorted by '{self.sort.name}'")
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await setup_stealth_context(browser)
            page = await context.new_page()

            page_num = 1
            consecutive_empty = 0
            
            try:
                while True:
                    if self._interrupted:
                        logger.warning("Crawl safely interrupted by user.")
                        break
                        
                    url = self._build_search_url(page_num)
                    page_results = await self._scrape_page(page, url)
                    
                    if not page_results:
                        consecutive_empty += 1
                        if consecutive_empty >= 2:
                            logger.info("Reached end of pagination.")
                            break
                    else:
                        consecutive_empty = 0
                        self.results.extend(page_results)
                        logger.info(f"Scraped {len(page_results)} items on page {page_num}. Total: {len(self.results)}")
                        
                    page_num += 1
                    
            except asyncio.CancelledError:
                logger.warning("Crawl cancelled.")
            except Exception as e:
                logger.error(f"Unexpected error during crawl: {e}")
            finally:
                await browser.close()
                self.record_summary()

    def stop(self):
        """Signals the crawler to stop cleanly."""
        self._interrupted = True

    def record_summary(self):
        duration = time.time() - self._session_start
        logger.info("--- Execution Summary ---")
        logger.info(f"Total Requests: {self._request_count}")
        logger.info(f"Execution Duration: {duration:.2f} seconds")
        logger.info(f"Total Records Scraped: {len(self.results)}")
