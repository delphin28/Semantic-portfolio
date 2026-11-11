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
    url = os.getenv("PORTFOLIO_URL", "http://127.0.0.1:8000")
    projects = page.request.get(url + "/api/projects").json()
    assert projects, "Publish portfolio data before running the browser checks."
    count = len(projects)
    react_projects = [p for p in projects if any(s["label"] == "React" for s in p["skills"])]
    assert len(react_projects) == 1, "The curated fixture has one React project."
    selected = react_projects[0]
    page.goto(url)
    page.locator(".project-card").first.wait_for()
    assert page.locator(".project-card").count() == count
    page.locator("canvas").first.wait_for()
    page.screenshot(path=str(artifacts / "desktop.png"), full_page=True)
    page.get_by_label("Filtrer par compétence", exact=True).select_option(
        "https://example.org/portfolio/skill/react"
    )
    assert page.locator(".project-card").count() == 1
    page.get_by_role("button", name="Voir le projet").click()
    assert page.get_by_role("dialog").is_visible()
    assert page.get_by_role("heading", name=selected["label"], exact=True).count() == 2
    if selected.get("repository"):
        assert (
            page.get_by_role("link", name="Voir le dépôt GitHub").get_attribute("href")
            == selected["repository"]
        )
        assert page.get_by_role("dialog").get_by_text("Non renseignée", exact=True).count() == 2
        assert (
            page.get_by_role("dialog").get_by_text("Statut non renseigné", exact=True).is_visible()
        )
        page.keyboard.press("Tab")
        assert page.evaluate("document.activeElement.textContent").startswith(
            "Voir le dépôt GitHub"
        )
    page.keyboard.press("Escape")
    assert page.get_by_role("dialog").count() == 0
    page.get_by_label("Filtrer par compétence", exact=True).select_option("")
    assert page.locator(".project-card").count() == count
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
    assert page.locator(".project-card").count() == count
    assert not errors, errors
    browser.close()
print("Browser checks passed: graph, filters, details, mobile, error recovery; no JS errors.")
