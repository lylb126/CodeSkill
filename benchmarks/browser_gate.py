"""Run after npm ci and npm run build in a disposable border work copy.
Serve the built directory on localhost; pass its URL as the argument.
Requires Playwright and a Chromium installation. Not yet executed in cloud."""
import sys
from playwright.sync_api import sync_playwright, expect
if len(sys.argv)!=2: raise SystemExit('Usage: python browser_gate.py http://localhost:4173')
with sync_playwright() as p:
    browser=p.chromium.launch()
    for width in (1366,390,320):
        page=browser.new_page(viewport={'width':width,'height':900}, reduced_motion='reduce')
        page.goto(sys.argv[1])
        page.get_by_role('button',name='人员监测').click()
        trigger=page.get_by_label('区域筛选',exact=True)
        trigger.click()
        popup=page.locator('.select-popup')
        expect(popup).to_be_visible()
        assert popup.evaluate("(e)=>{const s=getComputedStyle(e);return s.borderTopWidth==='1px'&&s.borderTopStyle==='solid'&&s.borderTopColor==='rgb(255, 255, 255)'}")
        assert popup.evaluate("(e)=>{const r=e.getBoundingClientRect();return r.left>=-1&&r.right<=innerWidth+1&&r.top>=-1&&r.bottom<=innerHeight+1}")
        page.keyboard.press('Escape')
        expect(popup).not_to_be_visible()
        expect(trigger).to_be_focused()
        trigger.press('Enter')
        expect(popup).to_be_visible()
        page.keyboard.press('ArrowDown')
        page.keyboard.press('Enter')
        expect(popup).not_to_be_visible()
        assert trigger.inner_text().strip() in ('A区','B区','C区'),trigger.inner_text()
        print(width,'popup border, clipping, Escape focus, keyboard selection passed')
        page.close()
    browser.close()
