import asyncio
from playwright.async_api import async_playwright, Browser, BrowserContext

class BrowserPool:
    def __init__(self, size: int):
        self.size = size
        self.pool: asyncio.Queue[BrowserContext] = asyncio.Queue(maxsize=size)
        self.playwright = None
        self.browser: Browser | None = None
        self._started = False

    async def start(self):
        if self._started:
            return
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(headless=True)
        for _ in range(self.size):
            ctx = await self.browser.new_context()
            await self.pool.put(ctx)
        self._started = True

    async def stop(self):
        if not self._started:
            return
        while not self.pool.empty():
            ctx = await self.pool.get()
            await ctx.close()
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
        self._started = False

    async def acquire(self, timeout: float = 10.0, viewport: dict | None = None) -> BrowserContext:
        try:
            ctx = await asyncio.wait_for(self.pool.get(), timeout)
            return ctx
        except asyncio.TimeoutError:
            raise Exception("Timeout waiting for browser context from pool")

    async def release(self, ctx: BrowserContext):
        if ctx.pages:
            for page in ctx.pages:
                try:
                    await page.close()
                except Exception:
                    pass
        try:
            page = await ctx.new_page()
            await page.close()
            await self.pool.put(ctx)
        except Exception:
            if self.browser:
                new_ctx = await self.browser.new_context()
                await self.pool.put(new_ctx)

    @property
    def available(self) -> int:
        return self.pool.qsize()

    async def status(self) -> dict:
        return {
            "pool_size": self.size,
            "available": self.available,
            "started": self._started
        }

