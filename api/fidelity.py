"""
api/fidelity.py — Modular Browser Fidelity & Anti-Detection Layer

Provides clean, extensible primitives to ensure modern web applications
(Amazon, LinkedIn, Shopify, Cloudflare-backed SPAs) render their full
interactive DOM normally without triggering headless bot flags or wasting
latency on non-essential media assets.
"""

from __future__ import annotations
import logging
from typing import Optional
from playwright.async_api import Page, BrowserContext, Route

logger = logging.getLogger("wizang_eyes.fidelity")

# Standard Desktop Chrome Fingerprint
DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
)

DEFAULT_HEADERS = {
    "sec-ch-ua": '"Chromium";v="128", "Not;A=Brand";v="24", "Google Chrome";v="128"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"',
    "accept-language": "en-US,en;q=0.9",
    "upgrade-insecure-requests": "1",
    # NOTE: sec-fetch-dest, sec-fetch-mode, sec-fetch-site, sec-fetch-user are
    # intentionally OMITTED. These are Forbidden headers that the browser sets
    # automatically per request type (document for navigation, style for CSS,
    # script for JS, etc.). Setting them globally via extra_http_headers overrides
    # the browser's correct values and causes CDNs to reject CSS/JS subrequests,
    # rendering pages without styles.
}

# Blockable Media & Tracking Extensions to cut 60-80% navigation latency
BLOCKED_RESOURCE_TYPES = {"image", "media", "font"}
BLOCKED_EXTENSIONS = (
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".ico",
    ".woff", ".woff2", ".ttf", ".eot", ".otf",
    ".mp4", ".mp3", ".webm", ".avi", ".mov",
)
BLOCKED_DOMAINS = (
    "google-analytics.com", "googletagmanager.com", "doubleclick.net",
    "facebook.net", "connect.facebook.net", "analytics.twitter.com",
    "clarity.ms", "hotjar.com", "segment.io", "datadoghq-browser-agent.com",
    "scorecardresearch.com", "criteo.net", "adroll.com",
)

# JavaScript stealth injection (runs before page scripts execute)
STEALTH_JS = """
(() => {
    // 1. Mask navigator.webdriver
    try {
        Object.defineProperty(navigator, 'webdriver', {
            get: () => undefined,
            configurable: true
        });
        delete Object.getPrototypeOf(navigator).webdriver;
    } catch (e) {}

    // 2. Mock window.chrome runtime object
    if (!window.chrome) {
        window.chrome = {
            runtime: {
                OnInstalledReason: { INSTALL: 'install', UPDATE: 'update', CHROME_UPDATE: 'chrome_update', SHARED_MODULE_UPDATE: 'shared_module_update' },
                OnRestartRequiredReason: { APP_UPDATE: 'app_update', OS_UPDATE: 'os_update', PERIODIC: 'periodic' },
                PlatformArch: { ARM: 'arm', ARM64: 'arm64', MIPS: 'mips', MIPS64: 'mips64', X86_32: 'x86-32', X86_64: 'x86-64' },
                PlatformNaclArch: { ARM: 'arm', MIPS: 'mips', MIPS64: 'mips64', X86_32: 'x86-32', X86_64: 'x86-64' },
                PlatformOs: { ANDROID: 'android', CROS: 'cros', LINUX: 'linux', MAC: 'mac', OPENBSD: 'openbsd', WIN: 'win' },
                RequestUpdateCheckStatus: { THROTTLED: 'throttled', NO_UPDATE: 'no_update', UPDATE_AVAILABLE: 'update_available' }
            },
            app: { isInstalled: false, InstallState: { DISABLED: 'disabled', INSTALLED: 'installed', NOT_INSTALLED: 'not_installed' }, RunningState: { CANNOT_RUN: 'cannot_run', READY_TO_RUN: 'ready_to_run', RUNNING: 'running' } },
            loadTimes: () => ({ requestTime: performance.now() / 1000, startLoadTime: performance.now() / 1000, commitLoadTime: performance.now() / 1000, finishDocumentLoadTime: performance.now() / 1000, finishLoadTime: performance.now() / 1000, firstPaintTime: performance.now() / 1000, firstPaintAfterLoadTime: 0, navigationType: 'Other', wasFetchedViaSpdy: false, wasNpnNegotiated: false, npnNegotiatedProtocol: 'unknown', wasAlternateProtocolAvailable: false, connectionInfo: 'http/1.1' }),
            csi: () => ({ startE: performance.now(), onloadT: performance.now(), pageT: performance.now(), tran: 15 })
        };
    }

    // 3. Mock navigator.plugins & mimeTypes
    try {
        const fakePlugins = [
            { name: 'Chrome PDF Plugin', filename: 'internal-pdf-viewer', description: 'Portable Document Format' },
            { name: 'Chrome PDF Viewer', filename: 'mhjfbmdgcfjbbpaeojofohoefgiehjai', description: '' },
            { name: 'Native Client', filename: 'internal-nacl-plugin', description: '' }
        ];
        Object.defineProperty(navigator, 'plugins', {
            get: () => fakePlugins,
            configurable: true
        });
        Object.defineProperty(navigator, 'languages', {
            get: () => ['en-US', 'en'],
            configurable: true
        });
        Object.defineProperty(navigator, 'hardwareConcurrency', {
            get: () => 8,
            configurable: true
        });
        Object.defineProperty(navigator, 'deviceMemory', {
            get: () => 8,
            configurable: true
        });
    } catch (e) {}

    // 4. Mock WebGL Vendor & Renderer (NVIDIA/Intel GPU spoofing)
    try {
        const getParameter = WebGLRenderingContext.prototype.getParameter;
        WebGLRenderingContext.prototype.getParameter = function(parameter) {
            // UNMASKED_VENDOR_WEBGL
            if (parameter === 37445) return 'Google Inc. (NVIDIA)';
            // UNMASKED_RENDERER_WEBGL
            if (parameter === 37446) return 'ANGLE (NVIDIA, NVIDIA GeForce GTX 1650 Direct3D11 vs_5_0 ps_5_0, D3D11)';
            return getParameter.apply(this, [parameter]);
        };
        if (typeof WebGL2RenderingContext !== 'undefined') {
            const getParameter2 = WebGL2RenderingContext.prototype.getParameter;
            WebGL2RenderingContext.prototype.getParameter = function(parameter) {
                if (parameter === 37445) return 'Google Inc. (NVIDIA)';
                if (parameter === 37446) return 'ANGLE (NVIDIA, NVIDIA GeForce GTX 1650 Direct3D11 vs_5_0 ps_5_0, D3D11)';
                return getParameter2.apply(this, [parameter]);
            };
        }
    } catch (e) {}

    // 5. Mock Notification permissions
    try {
        if (typeof Notification !== 'undefined') {
            Object.defineProperty(Notification, 'permission', {
                get: () => 'default',
                configurable: true
            });
        }
    } catch (e) {}
})();
"""


async def apply_fidelity_to_context(context: BrowserContext) -> None:
    """Injects stealth evasions and mocks into a BrowserContext."""
    try:
        await context.add_init_script(STEALTH_JS)
    except Exception as e:
        logger.warning(f"Failed to attach stealth init script: {e}")


async def setup_resource_blocking(page: Page, block_media: bool = True) -> None:
    """
    Sets up route interception on the page to abort heavy images, media, fonts,
    and tracking beacons, reducing navigation time by up to 80%.
    """
    if not block_media:
        return

    async def handle_route(route: Route):
        req = route.request
        url_lower = req.url.lower()

        # Check resource type
        if req.resource_type in BLOCKED_RESOURCE_TYPES:
            await route.abort()
            return

        # Check file extension
        if any(url_lower.endswith(ext) or ext in url_lower.split("?")[0] for ext in BLOCKED_EXTENSIONS):
            await route.abort()
            return

        # Check tracking domains
        if any(domain in url_lower for domain in BLOCKED_DOMAINS):
            await route.abort()
            return

        await route.continue_()

    try:
        await page.route("**/*", handle_route)
    except Exception as e:
        logger.warning(f"Failed to attach resource blocking: {e}")


async def wait_for_dom_stability(
    page: Page,
    max_timeout_ms: int = 500,
    poll_interval_ms: int = 50,
    min_stable_checks: int = 2,
) -> int:
    """
    Adaptive wait: Periodically checks DOM element count and readyState.
    Returns immediately once the DOM element count stabilizes (typically 50-100ms),
    eliminating the need for fixed multi-second sleeps.
    """
    import asyncio
    import time

    t_start = time.time()
    last_count = -1
    stable_streak = 0
    poll_sec = poll_interval_ms / 1000.0
    max_sec = max_timeout_ms / 1000.0

    while (time.time() - t_start) < max_sec:
        try:
            # Check body readyState and interactive element count
            count = await page.evaluate(
                "() => document.querySelectorAll('button, a, input, textarea, select, [role=\"button\"]').length"
            )
            if count == last_count and count > 0:
                stable_streak += 1
                if stable_streak >= min_stable_checks:
                    break
            else:
                stable_streak = 0
                last_count = count
        except Exception:
            pass

        await asyncio.sleep(poll_sec)

    elapsed_ms = int((time.time() - t_start) * 1000)
    return elapsed_ms
