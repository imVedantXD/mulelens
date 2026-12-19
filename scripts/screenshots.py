"""Screenshot helper; requires Playwright and a running web app."""
from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(headless=True);page=b.new_page(viewport={"width":1440,"height":900});page.goto('http://127.0.0.1:5173',wait_until='networkidle');out=Path(__file__).resolve().parents[1]/'submission/screenshots';out.mkdir(parents=True,exist_ok=True);page.screenshot(path=str(out/'overview.png'),full_page=True);page.get_by_role('button',name='Network').click();page.screenshot(path=str(out/'network.png'),full_page=True);b.close()
