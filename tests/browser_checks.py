"""Browser acceptance test, requires Playwright Chromium installed. Run in disposable local fixture only."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
from urllib.parse import urlencode
root=Path(__file__).resolve().parent
with sync_playwright() as p:
  b=p.chromium.launch(headless=True,**({'executable_path':os.environ['CHROMIUM_EXECUTABLE']} if os.getenv('CHROMIUM_EXECUTABLE') else {}))
  for scene,target in [('data','add-member'),('space','task-next'),('learn','AP03-confirm-v1')]:
    for width in [320,1280]:
      page=b.new_page(viewport={'width':width,'height':900},reduced_motion='reduce')
      page.goto((root/'index.html').as_uri()+'?'+urlencode({'scene':scene}))
      cta=page.locator('#primary')
      cta.scroll_into_view_if_needed()
      assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),scene
      assert cta.evaluate("(e)=>{const r=e.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&r.top>=0&&r.bottom<=innerHeight&&Number(getComputedStyle(e).opacity)>0}"),scene
      assert cta.evaluate("(e)=>getComputedStyle(e).transitionDuration === '0s'")
      cta.click()
      assert page.locator('#result').get_attribute('data-task-id')==target
      cta.focus();page.keyboard.press('Enter')
      assert page.locator('#result').get_attribute('data-task-id')==target
      page.screenshot(path=str(root/f'{scene}-{width}.png'),full_page=True)
      print(scene,width,'positive control passed')
      page.goto((root/'index.html').as_uri()+'?'+urlencode({'scene':scene,'bad':1}))
      assert page.evaluate("document.documentElement.scrollWidth > innerWidth") if width==320 else True
      assert float(page.locator('#primary').evaluate("(e)=>getComputedStyle(e).opacity"))==0
      print(scene,width,'negative controls detected')
      page.close()
  b.close()
