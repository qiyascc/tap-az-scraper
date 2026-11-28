from __future__ import annotations

import asyncio
from typing import Optional
from urllib.parse import urlparse

from .client import USER_AGENT


def _proxy_config(proxy: Optional[str]) -> Optional[dict]:
    if not proxy:
        return None
    if "://" not in proxy and proxy.count(":") == 3:
        host, port, user, password = proxy.split(":", 3)
        return {"server": f"http://{host}:{port}", "username": user, "password": password}
    u = urlparse(proxy if "://" in proxy else "http://" + proxy)
    cfg = {"server": f"{u.scheme}://{u.hostname}:{u.port}"}
    if u.username:
        cfg["username"] = u.username
        cfg["password"] = u.password or ""
    return cfg


async def _mint(proxy: Optional[str], headless: bool, wait_ms: int, user_agent: str, insecure: bool) -> str:
    from playwright.async_api import async_playwright

    async with async_playwright() as pw:
        launch = {"headless": headless, "args": ["--no-sandbox", "--disable-dev-shm-usage"]}
        cfg = _proxy_config(proxy)
        if cfg:
            launch["proxy"] = cfg
        browser = await pw.chromium.launch(**launch)
        try:
            ctx = await browser.new_context(
                user_agent=user_agent, locale="az-AZ", is_mobile=True, has_touch=True,
                viewport={"width": 412, "height": 900}, ignore_https_errors=insecure,
            )
            page = await ctx.new_page()
            await page.goto("https://tap.az/", wait_until="domcontentloaded", timeout=120000)
            await page.wait_for_timeout(wait_ms)
            cookies = {c["name"]: c["value"] for c in await ctx.cookies() if "tap.az" in c["domain"]}
        finally:
            await browser.close()
    return cookies.get("_tapaz_session", "")


def mint_session(
    proxy: Optional[str] = None,
    headless: bool = True,
    wait_ms: int = 3500,
    user_agent: str = USER_AGENT,
    insecure: bool = False,
) -> str:
    try:
        import playwright
    except ImportError as exc:
        raise RuntimeError("mint-session needs Playwright: pip install 'tap-az-scraper[browser]' && playwright install chromium") from exc
    return asyncio.run(_mint(proxy, headless, wait_ms, user_agent, insecure))
