import asyncio
import logging
from typing import Dict
from playwright.async_api import async_playwright, Browser, BrowserContext

logger = logging.getLogger("wizang_eyes.browser_pool")

MAX_CONTEXT_REUSE = 50  # Recycle context after 50 uses to prevent memory drift


class BrowserPool:
    def __init__(self, size: int):
        self.size = size
        self.pool: asyncio.Queue[BrowserContext] = asyncio.Queue(maxsize=size)
        self.usage_counts: Dict[BrowserContext, int] = {}
        self.playwright = None
        self.browser: Browser | None = None
        self._started = False

    async def start(self):
        if self._started:
            return
        logger.info(f"Starting BrowserPool with size={self.size}")
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-dev-shm-usage",
                "--disable-gpu",
            ]
        )
        for _ in range(self.size):
            ctx = await self._create_stealth_context()
            self.usage_counts[ctx] = 0
            await self.pool.put(ctx)
        self._started = True

    async def _create_stealth_context(self, viewport: dict | None = None) -> BrowserContext:
        from api.fidelity import DEFAULT_USER_AGENT, DEFAULT_HEADERS, apply_fidelity_to_context
        vp = viewport or {"width": 1280, "height": 800}
        ctx = await self.browser.new_context(
            viewport=vp,
            user_agent=DEFAULT_USER_AGENT,
            locale="en-US",
            timezone_id="America/New_York",
            extra_http_headers=DEFAULT_HEADERS,
            has_touch=False,
            is_mobile=False,
            device_scale_factor=1,
        )
        await apply_fidelity_to_context(ctx)
        return ctx


    async def _ensure_healthy_browser(self):
        """Restarts Chromium browser instance if it disconnected or crashed."""
        if not self.browser or not self.browser.is_connected():
            logger.warning("Browser instance disconnected or crashed. Restarting Chromium...")
            try:
                await self.stop()
            except Exception:
                pass
            await self.start()

    async def stop(self):
        if not self._started:
            return
        logger.info("Stopping BrowserPool...")
        while not self.pool.empty():
            try:
                ctx = await self.pool.get()
                await ctx.close()
            except Exception:
                pass
        self.usage_counts.clear()
        if self.browser:
            try:
                await self.browser.close()
            except Exception:
                pass
        if self.playwright:
            try:
                await self.playwright.stop()
            except Exception:
                pass
        self._started = False

    async def acquire(self, timeout: float = 10.0, viewport: dict | None = None) -> BrowserContext:
        await self._ensure_healthy_browser()
        try:
            ctx = await asyncio.wait_for(self.pool.get(), timeout)
            self.usage_counts[ctx] = self.usage_counts.get(ctx, 0) + 1
            return ctx
        except asyncio.TimeoutError:
            logger.error(f"Timeout ({timeout}s) waiting for browser context from pool")
            raise Exception("Timeout waiting for available browser context from pool")

    async def release(self, ctx: BrowserContext):
        # Close open pages
        if ctx.pages:
            for page in ctx.pages:
                try:
                    await page.close()
                except Exception:
                    pass

        uses = self.usage_counts.get(ctx, 0)

        # Recycle context if it reached max reuse or is broken
        if uses >= MAX_CONTEXT_REUSE or not self.browser or not self.browser.is_connected():
            logger.info(f"Recycling browser context after {uses} uses")
            try:
                await ctx.close()
            except Exception:
                pass
            self.usage_counts.pop(ctx, None)
            try:
                new_ctx = await self._create_stealth_context()
                self.usage_counts[new_ctx] = 0
                await self.pool.put(new_ctx)
            except Exception as e:
                logger.error(f"Failed to create new context during recycling: {e}")
        else:
            try:
                await self.pool.put(ctx)
            except Exception:
                pass

    @property
    def available(self) -> int:
        return self.pool.qsize()

    async def health_check(self) -> bool:
        """Pings browser by opening a temporary page and verifying DOM context."""
        if not self._started or not self.browser or not self.browser.is_connected():
            return False
        try:
            ctx = await self.acquire(timeout=3.0)
            try:
                page = await ctx.new_page()
                await page.evaluate("1 + 1")
                await page.close()
                return True
            finally:
                await self.release(ctx)
        except Exception as e:
            logger.error(f"Browser pool health check failed: {e}")
            return False

    async def status(self) -> dict:
        is_healthy = await self.health_check()
        return {
            "pool_size": self.size,
            "available": self.available,
            "started": self._started,
            "browser_connected": self.browser.is_connected() if self.browser else False,
            "healthy": is_healthy
        }


