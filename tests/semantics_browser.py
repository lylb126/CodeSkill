"""Independent synthetic business, visual and role/name oracle. No live AI model."""
from pathlib import Path
from urllib.parse import urlencode
import json,os
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parent/'semantics-fixture'
axe=Path(os.environ['AXE_SCRIPT'])
assert axe.is_file()
expected={
 'good':set(),
 'business':{'unknown-location','ack-does-not-resolve','active-count','feedback'},
 'visual':{'danger-visual-token'},
 'role':{'detail-role'},
 'name':{'refresh-name','axe-button-name'}
}
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,**({'executable_path':os.environ['CHROMIUM_EXECUTABLE']} if os.getenv('CHROMIUM_EXECUTABLE') else {}))
    results=[]
    for variant,bugs in expected.items():
        page=browser.new_page(viewport={'width':960,'height':700},reduced_motion='reduce')
        page.goto((root/'index.html').as_uri()+'?'+urlencode({'variant':variant}))
        failures=set()
        if page.locator('#location').inner_text()!='位置未知': failures.add('unknown-location')
        # Compare computed style with the authoritative visual token (not merely presence of a CSS class).
        color=page.locator('#event').evaluate('e=>getComputedStyle(e).color')
        if color!='rgb(152, 37, 38)':failures.add('danger-visual-token')
        if page.get_by_role('button',name='查看定位详情',exact=True).count()!=1:failures.add('detail-role')
        if page.get_by_role('button',name='刷新告警',exact=True).count()!=1:failures.add('refresh-name')
        page.add_script_tag(path=str(axe))
        axe_result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'rule',values:['button-name','aria-allowed-attr','label']}})")
        axe_ids=sorted(v['id'] for v in axe_result['violations'])
        if 'button-name' in axe_ids:failures.add('axe-button-name')
        page.locator('#ack').focus();page.keyboard.press('Enter')
        state=page.evaluate('window.fixtureState()')
        if not state['active'] or not state['read'] or 'SOS 正在发生' not in page.locator('#event').inner_text():failures.add('ack-does-not-resolve')
        if page.locator('#count').inner_text()!='1 条 SOS 正在发生':failures.add('active-count')
        if page.locator('#feedback').inner_text()!='标记已读，SOS 仍在发生':failures.add('feedback')
        assert failures==bugs,(variant,failures,bugs)
        results.append(dict(variant=variant,failures=sorted(failures),axe_selected_rule_violations=axe_ids,after_ack=state,status=page.locator('#event').inner_text(),contrast_color=color))
        page.close()
    browser.close()
print(json.dumps(results,ensure_ascii=False,indent=2))
