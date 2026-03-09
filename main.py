import asyncio
import sys
import signal

from bbb_scraper.logger import logger
from bbb_scraper.core.metadata import get_all_metadata
from bbb_scraper.cli import CLIHandler
from bbb_scraper.core.crawler import BBBCrawler
from bbb_scraper.utils.export import export_data

async def main():
    logger.info("Starting BBB Scraper Application...")

    # Phase 1: Ensure initial metadata is loaded
    try:
        metadata = await get_all_metadata()
    except Exception as e:
        logger.error(f"Failed to initialize metadata: {e}")
        sys.exit(1)

    # Phase 2: User interaction
    cli = CLIHandler(cities=metadata['cities'], categories=metadata['categories'], sorting_options=metadata['sorting'])
    city, category, sort, output_format = cli.get_user_selections()

    logger.info(f"Summary Selected - City: {city.name}, Category: {category.name}, Sort: {sort.name}, Output: {output_format}")

    # Phase 3 & 4: Scrape & Controlled Crawl
    crawler = BBBCrawler(city, category, sort)

    # Graceful exit handler
    def handle_interrupt(sig, frame):
        logger.warning("\nInterrupt received! Stopping crawler gracefully. Please wait...")
        crawler.stop()

    try:
        # Register the signal handler for SIGINT (Ctrl+C)
        signal.signal(signal.SIGINT, handle_interrupt)
    except NotImplementedError:
        # Windows handles signals differently, we will rely on KeyboardInterrupt catch below
        pass

    try:
        await crawler.run()
    except KeyboardInterrupt:
        logger.warning("\nCaught KeyboardInterrupt directly! Stopping gracefully...")
        crawler.stop()
        # Give crawler a moment to process the stop
        await asyncio.sleep(1) 

    # Phase 5: Exporting Data
    if crawler.results:
        filepath, final_count = export_data(crawler.results, output_format, category.name, city.name)
        if filepath:
            box_w = max(50, len(filepath) + 15)
            logger.info(f"┌─{'─'*box_w}─┐")
            logger.info(f"│ {'FINAL SUMMARY':^{box_w}} │")
            logger.info(f"├─{'─'*box_w}─┤")
            logger.info(f"│ {f'Total records exported: {final_count}':<{box_w}} │")
            logger.info(f"│ {'Duplicate data has been removed':<{box_w}} │")
            logger.info(f"│ {f'File Saved: {filepath}':<{box_w}} │")
            logger.info(f"└─{'─'*box_w}─┘")
    else:
        logger.warning("No data scraped. Skipping export.")

if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    asyncio.run(main())
