# BBB Playwright Asynchronous Web Scraper

A robust, enterprise-grade Python application leveraging Asynchronous Playwright to scrape business data from the Better Business Bureau (bbb.org). It features dynamic command-line interaction, stealth strategies, persistent contexts, pagination controls, and multiple output format exports.

---

## 🏗️ Architecture Overview

The application follows clean architectural principles with separated layers of responsibility:

- **cli.py**: Handles CLI arguments via `argparse` and interactive input gathering.
- **models.py**: Contains deterministic `dataclass` representations of Businesses, Cities, and Sorting Rules.
- **core/metadata.py**: The Phase 1 crawler. Executes exactly 1 request to bootstrap the initial search form state for offline interactive mode.
- **core/crawler.py**: The Phase 3 crawler. A state-machine orchestration script initializing a Playwright persistent context dynamically executing sequential pagination requests. Uses human-like pacer (`_throttle`), and graceful signal interruption controls (`KeyboardInterrupt`).
- **core/parser.py**: Separated selector and item extraction logic, providing Safe-Locators resilience.
- **utils/export.py**: Data output transformation to JSON, CSV, and XLSX using `pandas`.
- **utils/stealth.py**: Advanced `fake-useragent` and custom header injections mimicking normal desktop traffic.

---

## 🛠️ Project Setup Configuration

Ensure you have Python 3.9+ installed.

```bash
# Clone and enter the directory
cd bbb

# Install dependencies
pip install -r requirements.txt

# Install Playwright browser binaries
playwright install chromium
```

---

## 🚀 Execution Walkthrough

The CLI allows you to execute with pre-filled arguments or via an interactive session.

### 1. Interactive Mode
If no arguments are provided, the CLI will guide you step-by-step:
```bash
python main.py
```
**Example Flow**:
- Fetches real-time cities from BBB (or uses fallback robust list).
- Prompts you dynamically: Select City -> Select Category -> Select Sort -> Select Output Type.
- Safely initializes crawler.

### 2. Argument Mode (Automated/Cron)
Override the interactive prompts using explicit arguments.

```bash
# Scrape Plumbers in Chicago sorted by Best Match and dump to JSON
python main.py -c "Chicago" -f "Plumbers" -s "recommended" -o json

# Scrape Beauty Salons in Los Angeles sorted by highest rating and dump to Excel
python main.py -c "Los Angeles, CA" -f "Beauty Salons" -s "rating" -o xlsx
```

### 3. Graceful Exits
The crawler intercepts `Ctrl+C`. Once caught, it concludes the active action gracefully, dumps all currently fetched records in memory into your requested file, formats the termination block, and cleanly closes the internal Chromium session preventing memory leaks.

### 4. Data Post-Processing & Exports
The exported dataset undergoes strict Pandas `DataFrame` cleaning natively before outputting:
- **Deduplication:** Structurally identical businesses are dropped from the buffer to ensure uniqueness.
- **Data Validation:** Results strictly missing phone numbers are filtered out.
- **Dynamic Routing:** Outputs are stamped logically under `output/YYYY-MM-DD/<Category>_<City>.<format>` maintaining multi-session organization instead of overwriting a single output payload.

---

## 🛡️ Production Hardening Suggestions

While this implements robust delays and a high level of stealth, scaling to 10k+ pages requires deeper infrastructural considerations:
1. **BrightData / Oxylabs IP Proxy Rotations**: Assign `proxy={"server": "http://user:pass@IP"}` dynamically to `browser.new_context` each `X` paginations to hide volumetric tracks.
2. **Scraping-Browser Cloud Offload**: Swap `async_playwright` to connect to a WebSocket hosted managed-stealth cluster (`browserType.connect_over_cdp()`).
3. **Database Integration**: Swap `pandas` static export with an Active-Record insert (e.g., SQLAlchemy) directly streaming items per-page loop allowing recovery without memory overload.
4. **CAPTCHA Integrations**: Inject an extension like `puppeteer-extra-plugin-recaptcha` (ported for playwright) to intercept arbitrary cloudflare/datadome puzzles automatically.
