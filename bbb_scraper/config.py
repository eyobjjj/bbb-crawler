import os

# --- Target Configuration ---
BASE_URL = "https://www.bbb.org"
SEARCH_URL = f"{BASE_URL}/search"

# --- Crawling Pacing Parameters ---
MIN_DELAY_SECONDS = 1.5
MAX_DELAY_SECONDS = 4.0
RATE_LIMIT_RPS = 1.0  # Max requests per second
MAX_RETRIES = 3

# --- Selectors for Phase 1 (Metadata Extraction) ---
# Note: These may need adjustments depending on actual dynamic DOM changes.
METADATA_SELECTORS = {
    # e.g., We might grab JSON from window.__PRELOADED_STATE__ or similar
    "cities": "script#__NEXT_DATA__", 
    "categories": "script#__NEXT_DATA__",
    "sorting": "script#__NEXT_DATA__"
}

# --- Selectors for Phase 3 (Scraping Business Data) ---
BUSINESS_SELECTORS = {
    "list_item": "div.result-item", # placeholder
    "name": "a.business-name",
    "rating": "div.dtm-rating span",
    "review_count": "a.review-count",
    "address": "p.address",
    "phone": "a.dtm-phone",
    "website": "a.dtm-url",
    "profile_url": "a.business-name",
}

# --- Output Configuration ---
DEFAULT_OUTPUT_FORMAT = "csv"
SUPPORTED_FORMATS = ["csv", "json", "xlsx"]
OUTPUT_DIR = os.path.join(os.getcwd(), "output")

if not os.path.exists(OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR)
