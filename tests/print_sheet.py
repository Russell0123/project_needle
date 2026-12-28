from pathlib import Path
from playwright.sync_api import sync_playwright
import shutil

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which("chromium"))
    page = browser.new_page()
    for name in "AB":
        src = Path("example/production", name + ".html")
        page.set_content(src.read_text(encoding="utf8"))
        assert page.locator("img").evaluate("img=>img.naturalWidth") == 1300
        assert page.locator("tbody tr").count() == 4
        page.pdf(
            path=str(src.with_suffix(".pdf")),
            prefer_css_page_size=True,
            print_background=True,
        )
        print("PASS Chromium", name, "image and four rows")
    browser.close()
