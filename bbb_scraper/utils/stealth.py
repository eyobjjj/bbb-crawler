import logging
import random
import time
import hashlib
from typing import Optional, Dict
from fake_useragent import UserAgent
from playwright.async_api import BrowserContext, Browser

from bbb_scraper.logger import logger

ua = UserAgent()

# ─── Browser Fingerprint Profiles ────────────────────────────────────────────
BROWSER_PROFILES = [
    {
        "browser": "chrome",
        "os": "windows",
        "viewport": {"width": 1920, "height": 1080},
        "platform": "Win32",
        "vendor": "Google Inc.",
        "languages": ["en-US", "en"],
        "timezone": "America/New_York",
    },
    {
        "browser": "chrome",
        "os": "macos",
        "viewport": {"width": 1440, "height": 900},
        "platform": "MacIntel",
        "vendor": "Google Inc.",
        "languages": ["en-US", "en"],
        "timezone": "America/Los_Angeles",
    },
    {
        "browser": "firefox",
        "os": "windows",
        "viewport": {"width": 1366, "height": 768},
        "platform": "Win32",
        "vendor": "",
        "languages": ["en-US", "en"],
        "timezone": "Europe/London",
    },
    {
        "browser": "safari",
        "os": "macos",
        "viewport": {"width": 1280, "height": 800},
        "platform": "MacIntel",
        "vendor": "Apple Computer, Inc.",
        "languages": ["en-gb", "en"],
        "timezone": "Europe/Berlin",
    },
]

ACCEPT_LANGUAGES = [
    "en-US,en;q=0.9",
    "en-GB,en;q=0.9,en-US;q=0.8",
    "en-CA,en;q=0.9",
]

REFERERS = [
    "https://www.google.com/",
    "https://www.bing.com/",
    "https://duckduckgo.com/",
    ""
]

_session_profile: Optional[dict] = None

def _pick_profile() -> dict:
    global _session_profile
    if _session_profile is None:
        _session_profile = random.choice(BROWSER_PROFILES)
    return _session_profile

def get_random_user_agent(browser: str = None) -> str:
    try:
        if browser: return ua[browser]
        return ua[_pick_profile()["browser"]]
    except Exception:
        return "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

def get_random_headers(include_referer: bool = True) -> Dict[str, str]:
    profile = _pick_profile()
    user_agent = get_random_user_agent(profile["browser"])
    
    headers = {
        "User-Agent": user_agent,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": random.choice(ACCEPT_LANGUAGES),
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1"
    }

    if profile["browser"] in ("chrome", "edge"):
        headers.update({
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none" if not include_referer else "cross-site",
            "Sec-Fetch-User": "?1",
            "Sec-Ch-Ua-Mobile": "?0",
            "Sec-Ch-Ua-Platform": f'"{profile["os"].capitalize()}"',
        })

    if include_referer and (ref := random.choice(REFERERS)):
        headers["Referer"] = ref

    return headers

async def human_delay_async(min_seconds: float = 1.5, max_seconds: float = 5.0):
    import asyncio
    delay = random.uniform(min_seconds, max_seconds)
    if random.random() < 0.05:
        delay += random.uniform(3.0, 8.0)
    logger.debug(f"[undetectable] Async sleeping {delay:.2f}s")
    await asyncio.sleep(delay)

async def setup_stealth_context(browser: Browser) -> BrowserContext:
    """Creates a new browser context initialized with stealth properties."""
    profile = _pick_profile()
    headers = get_random_headers()
    
    context = await browser.new_context(
        user_agent=headers["User-Agent"],
        viewport=profile["viewport"],
        locale=random.choice(ACCEPT_LANGUAGES).split(",")[0],
        timezone_id=profile["timezone"],
        extra_http_headers=headers,
        has_touch=False,
        is_mobile=False,
        color_scheme="light",
        device_scale_factor=random.choice([1, 1.5, 2]),
        bypass_csp=True
    )
    
    # Inject stealth scripts (e.g., overriding navigator properties)
    await context.add_init_script("""
        Object.defineProperty(navigator, 'webdriver', {
            get: () => undefined
        });
        window.chrome = { runtime: {} };
    """)
    
    return context
