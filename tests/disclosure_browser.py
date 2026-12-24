"""Synthetic progressive-disclosure contract: core status, complete details, keyboard and scope."""
import json, os, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

HTML="""<!doctype html><meta charset=utf-8><title>Permission details</title>
<style>body{font:14px sans-serif}#pane{width:300px;height:480px;display:flex;flex-direction:column;border:1px solid #aaa;padding:12px}#body{flex:1;min-height:0;overflow:auto}#footer{flex:none}#summary{padding:10px;width:100%;text-align:left}#advanced[hidden]{display:none}</style>
<button id=select-a>Person A</button><button id=select-b>Person B</button><aside id=pane data-selected=A><h2 id=name>Person A</h2><div id=body>
<p id=status>Suspended account</p><p id=risk>Manage access: denied</p><button id=summary aria-expanded=false aria-controls=advanced>Advanced <span id=count>3</span> fields</button>
<div id=advanced hidden><label>Item 1 <input id=change type=checkbox></label><p>Item 2</p><button id=last>Item 3</button></div></div><div id=footer><p id=dirty hidden>Unsaved change</p><button id=save>Save</button></div></aside>
<script>
const $=id=>document.getElementById(id);const fault=new URLSearchParams(location.search).get('fault');
if(fault==='hidden-core')$('status').hidden=true;
if(fault==='wrong-count')$('count').textContent='4';
function toggle(set){$('advanced').hidden=!set;$('summary').setAttribute('aria-expanded',fault==='wrong-aria'?'false':String(set));
if(fault==='selection-change')$('pane').dataset.selected='B';if(fault==='hidden-dirty'&&!set)$('dirty').hidden=true}
$('summary').onclick=()=>toggle($('advanced').hidden);
$('change').onchange=()=>{$('dirty').hidden=false};
function select(id){$('pane').dataset.selected=id;$('name').textContent='Person '+id;if(fault==='lost-choice')toggle(false)}
$('select-a').onclick=()=>select('A');$('select-b').onclick=()=>select('B');
</script>"""

def run(browser,path,fault,width):
    page=browser.new_page(viewport={'width':width,'height':720},reduced_motion='reduce')
    page.goto(path.as_uri()+'?fault='+fault)
    core=all(page.locator('#'+x).is_visible() for x in ('status','risk','save'))
    initial=not page.locator('#advanced').is_visible() and page.locator('#summary').get_attribute('aria-expanded')=='false'
    base=page.locator('#pane').bounding_box()
    page.locator('#summary').focus()
    page.keyboard.press('Tab')
    no_hidden_focus=page.evaluate("document.activeElement.id==='save'")
    page.locator('#summary').press('Enter')
    complete=page.locator('#advanced').is_visible() and all(page.get_by_text(t,exact=True).is_visible() for t in ('Item 1','Item 2','Item 3'))
    count=int(page.locator('#count').inner_text())==page.locator('#advanced > *').count()
    aria=page.locator('#summary').get_attribute('aria-expanded')=='true'
    independent=page.locator('#pane').get_attribute('data-selected')=='A'
    page.locator('#change').check()
    page.locator('#summary').click()
    dirty=page.locator('#dirty').is_visible() and page.locator('#save').is_visible()
    collapsed=not page.locator('#advanced').is_visible() and page.locator('#summary').get_attribute('aria-expanded')=='false'
    page.locator('#summary').click()
    page.locator('#select-b').click()
    retained=page.locator('#summary').get_attribute('aria-expanded')=='true' and page.locator('#advanced').is_visible() and page.locator('#pane').get_attribute('data-selected')=='B'
    stable=page.locator('#pane').bounding_box()==base
    page.close()
    observations={'core':core,'initial':initial,'no_hidden_focus':no_hidden_focus,'complete':complete,'count':count,'aria':aria,'independent':independent,'dirty':dirty,'collapsed':collapsed,'retained':retained,'stable':stable}
    return {'fault':fault,'width':width,**observations,'pass':all(observations.values())}

def main():
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'fixture.html';p.write_text(HTML,encoding='utf-8')
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True,**({'executable_path':os.environ['CHROMIUM_EXECUTABLE']} if os.getenv('CHROMIUM_EXECUTABLE') else {}))
            faults=('good','hidden-core','wrong-count','wrong-aria','selection-change','hidden-dirty','lost-choice')
            rows=[run(browser,p,fault,850) for fault in faults]
            rows.append(run(browser,p,'good',390));browser.close()
    assert all(r['pass']==(r['fault']=='good') for r in rows),rows
    expected={'hidden-core':'core','wrong-count':'count','wrong-aria':'aria','selection-change':'independent','hidden-dirty':'dirty','lost-choice':'retained'}
    for r in rows:
        if r['fault'] in expected:assert not r[expected[r['fault']]],r
    print(json.dumps(rows,indent=2))
if __name__=='__main__':main()
