import os
from pathlib import Path

from playwright.sync_api import sync_playwright

artifacts = Path(__file__).resolve().parents[1] / "docs/screenshots"
artifacts.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path="/usr/bin/chromium", headless=True, args=["--no-sandbox"]
    )
    page = browser.new_page(viewport={"width": 1440, "height": 1100}, device_scale_factor=1)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(os.getenv("PORTFOLIO_URL", "http://127.0.0.1:8000"))
    page.locator(".project-card").first.wait_for()
    assert page.locator(".project-card").count() == 3
    page.locator("canvas").first.wait_for()
    page.screenshot(path=str(artifacts / "desktop.png"), full_page=True)
    page.get_by_label("Filtrer par compétence", exact=True).select_option(
        "https://example.org/portfolio/skill/react"
    )
    assert page.locator(".project-card").count() == 1
    page.get_by_role("button", name="Voir le projet").click()
    assert page.get_by_role("dialog").is_visible()
    assert page.get_by_role("heading", name="Semantic Portfolio", exact=True).count() == 2
    page.keyboard.press("Escape")
    assert page.get_by_role("dialog").count() == 0
    page.get_by_label("Filtrer par compétence", exact=True).select_option("")
    assert page.locator(".project-card").count() == 3
    page.set_viewport_size({"width": 390, "height": 844})
    page.screenshot(path=str(artifacts / "mobile.png"), full_page=True)
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    page.get_by_role("button", name="Voir le projet").first.click()
    assert page.get_by_role("dialog").is_visible()
    page.get_by_role("button", name="Fermer").click()
    assert page.get_by_role("dialog").count() == 0
    # Exercise the recoverable error state.
    page.route("**/api/**", lambda route: route.fulfill(status=503, body="unavailable"))
    page.reload()
    page.get_by_role("alert").wait_for()
    page.unroute("**/api/**")
    page.get_by_role("button", name="Réessayer").click()
    page.locator(".project-card").first.wait_for()
    assert page.locator(".project-card").count() == 3
    assert not errors, errors
    browser.close()
print("Browser checks passed: graph, filters, details, mobile, error recovery; no JS errors.")
