"""Record a brief browser demo; requires Playwright and running frontend."""
from pathlib import Path
from playwright.sync_api import sync_playwright
out=Path(__file__).resolve().parents[1]/'submission'
with sync_playwright() as p:
 b=p.chromium.launch(headless=True);ctx=b.new_context(record_video_dir=str(out),viewport={"width":1440,"height":900});page=ctx.new_page();page.goto('http://127.0.0.1:5173');page.wait_for_timeout(3000);page.get_by_role('button',name='Network').click();page.wait_for_timeout(3000);ctx.close();b.close()
