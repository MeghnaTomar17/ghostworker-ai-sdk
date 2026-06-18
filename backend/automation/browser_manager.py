import asyncio

from playwright.async_api import Browser, BrowserContext, Playwright, async_playwright

_playwright: Playwright | None = None
_browser: Browser | None = None
_browser_loop: asyncio.AbstractEventLoop | None = None


async def get_browser() -> Browser:
    """Return one Playwright browser for the current event loop."""
    global _browser, _browser_loop, _playwright

    loop = asyncio.get_running_loop()
    if _browser and _browser.is_connected() and _browser_loop is loop:
        return _browser

    await shutdown_browser()
    _playwright = await async_playwright().start()
    _browser = await _playwright.chromium.launch(
        headless=True,
        args=["--disable-dev-shm-usage", "--no-sandbox"],
    )
    _browser_loop = loop
    return _browser


async def new_context() -> BrowserContext:
    browser = await get_browser()
    return await browser.new_context(
        viewport={"width": 1280, "height": 900},
        device_scale_factor=1,
    )


async def shutdown_browser() -> None:
    global _browser, _browser_loop, _playwright

    if _browser:
        await _browser.close()
    if _playwright:
        await _playwright.stop()
    _browser = None
    _browser_loop = None
    _playwright = None
