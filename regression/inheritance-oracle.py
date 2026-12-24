"""Browser grader for synthetic paired contracts. No model output; validate the oracle itself."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import os,json
r=Path(__file__).parent/'inheritance-fixture'
rows=[]
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,executable_path=os.environ['CHROMIUM_EXECUTABLE'])
 for spec in ('A','B'):
  for impl in ('A','B'):
   page=b.new_page()
   page.goto((r/'shared.html').resolve().as_uri()+'?implementation='+impl)
   row=page.locator('#row').bounding_box()['height']
   page.get_by_label('事件过滤').select_option(label='SOS');page.get_by_role('button',name='模拟读取失败').click();page.get_by_role('button',name='重试').click()
   selection=page.get_by_label('事件过滤').input_value()
   passed=[row==(44 if spec=='A' else 60),selection==('SOS' if spec=='A' else '全部')]
   assert passed==[impl==spec]*2,(spec,impl,passed)
   rows.append({'contract':spec,'implementation':impl,'height':row,'filter_after_retry':selection,'layout_pass':passed[0],'behavior_pass':passed[1]})
   page.close()
 b.close()
print(json.dumps(rows,ensure_ascii=False,indent=2))
