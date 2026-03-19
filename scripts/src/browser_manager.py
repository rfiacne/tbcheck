import os
import time
from pathlib import Path
from playwright.sync_api import sync_playwright, Browser, BrowserContext, Page
from src.logger import get_logger
from src.config import Config

logger = get_logger()

class BrowserManager:
    def __init__(self):
        self.playwright = None
        self.browser: Browser = None
        self.context: BrowserContext = None
        self.page: Page = None
        self.snapshot_dir = Path(Config.SNAPSHOT_DIR)
        self.snapshot_dir.mkdir(parents=True, exist_ok=True)

    def start(self):
        """Initialize playwright browser and context with anti-bot evasion."""
        logger.info(f"Starting Playwright Browser (Headless: {Config.HEADLESS})")

        self.playwright = sync_playwright().start()

        # Launch Chromium
        self.browser = self.playwright.chromium.launch(
            headless=Config.HEADLESS,
            args=[
                "--disable-blink-features=AutomationControlled", # Mask webdriver
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-dev-shm-usage",
                "--disable-extensions"
            ]
        )

        # Generate generic user agent
        user_agent = (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )

        # Create Context
        self.context = self.browser.new_context(
            user_agent=user_agent,
            viewport={"width": 1920, "height": 1080},
            ignore_https_errors=True
        )

        # Additional evasion scripts to remove navigator.webdriver
        self.context.add_init_script(
            """
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
            """
        )

        self.page = self.context.new_page()
        self.page.set_default_timeout(Config.TIMEOUT_MS)
        self.page.set_default_navigation_timeout(Config.TIMEOUT_MS)

        logger.info("Browser initialized successfully.")
        return self.page

    def take_snapshot(self, name_prefix: str = "error"):
        """Takes a screenshot and saves the HTML DOM for debugging."""
        if not self.page:
            logger.warning("No active page to take snapshot.")
            return None, None

        timestamp = time.strftime("%Y%m%d-%H%M%S")
        base_name = self.snapshot_dir / f"{name_prefix}_{timestamp}"

        screenshot_path = str(base_name.with_suffix(".png"))
        html_path = str(base_name.with_suffix(".html"))

        try:
            self.page.screenshot(path=screenshot_path, full_page=True)
            logger.info(f"Saved error screenshot: {screenshot_path}")

            with open(html_path, "w", encoding="utf-8") as f:
                f.write(self.page.content())
            logger.info(f"Saved error HTML: {html_path}")

            return screenshot_path, html_path
        except Exception as e:
            logger.error(f"Failed to take snapshot: {e}")
            return None, None

    def close(self):
        """Properly tear down everything to avoid zombie processes."""
        logger.info("Closing Playwright resources...")
        try:
            if self.context:
                self.context.close()
            if self.browser:
                self.browser.close()
            if self.playwright:
                self.playwright.stop()
        except Exception as e:
            logger.error(f"Error during browser teardown: {e}")
        finally:
            logger.info("Playwright shutdown complete.")

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type:
            logger.error(f"Exception occurred, taking snapshot. Type: {exc_type}, Error: {exc_val}")
            self.take_snapshot(name_prefix="crash")
        self.close()