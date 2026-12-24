"""Synthetic browser regression: selection commands, alerts and paginated workspace."""
from pathlib import Path
import json, os, tempfile
from playwright.sync_api import sync_playwright

HTML = """<!doctype html><meta charset=utf-8><title>Selection feedback fixture</title>
<style>
*{box-sizing:border-box}body{margin:0;font:14px sans-serif}
header{height:60px}main{margin:100px 16px 16px;display:grid;grid-template-columns:1fr 72px;gap:12px}
#card,#aside{border:1px solid #aaa;padding:8px;min-width:0}#bar{height:44px;display:flex;align-items:center;gap:4px}
#table-area{min-height:80px}#table{width:100%;border-collapse:collapse}td{height:40px;border-top:1px solid #ddd}
#pager{height:40px}#layer{position:fixed;top:68px;left:50%;transform:translateX(-50%);max-width:calc(100vw - 16px);display:flex;flex-direction:column;align-items:center;gap:4px;pointer-events:none}
#batch,#notice{background:white;border:1px solid #aaa;border-radius:12px;padding:5px;white-space:nowrap;pointer-events:auto}
#batch{margin-left:auto}#batch button{margin-left:4px}#notice{pointer-events:none}
[hidden]{display:none!important}
</style><header>Directory</header><main><section id=card><div id=bar><button id=all>All</button> <button id=done>Save</button><div id=batch hidden><span id=count></span><button id=clear>Clear</button></div></div><div id=table-area><table id=table><tbody>
<tr><td><input id=one type=checkbox aria-label="One"></td><td id=name-one>Person one</td></tr>
<tr id=second-row><td><input id=two type=checkbox aria-label="Two"></td><td>Person two</td></tr></tbody></table></div><div id=pager><button id=prev disabled>Previous</button> <button id=next>Next</button></div></section><aside id=aside>Details</aside></main>
<div id=layer><div id=notice role=status hidden>Saved</div></div>
<script>
const $=id=>document.getElementById(id);
const fault=new URLSearchParams(location.search).get('fault');
if(fault==='inline')$('card').insertBefore($('batch'),$('table-area'));
if(fault==='global-command')$('layer').append($('batch'));
if(fault==='offcenter')$('layer').style.left='30%';
if(fault==='occlusion'){$('layer').style.top='160px';$('notice').style.width='calc(100vw - 10px)';$('notice').style.height='80px';$('notice').style.pointerEvents='auto'}
if(fault==='last-page-shrink')$('table-area').style.minHeight='0';
function refresh(){let count=Number($('one').checked)+Number(!$('second-row').hidden&&$('two').checked);$('count').textContent=count+' selected';$('batch').hidden=!count}
function clear(){ $('one').checked=$('two').checked=false;refresh() }
function page(last){clear();$('second-row').hidden=last;$('name-one').textContent=last?'Person three':'Person one';$('next').disabled=last;$('prev').disabled=!last}
$('one').onchange=refresh;$('two').onchange=refresh;
$('all').onclick=()=>{$('one').checked=true;$('two').checked=!$('second-row').hidden;refresh()};
$('clear').onclick=clear;$('next').onclick=()=>page(true);$('prev').onclick=()=>page(false);
$('done').onclick=()=>{$('notice').hidden=false;if(fault==='duplicate'){$('layer').insertAdjacentHTML('beforeend','<div role=status>Saved</div>')}};
</script>"""

def measure(page):
    return page.evaluate("""() => ({scroll:[scrollX,scrollY],rects:Object.fromEntries(
    ['card','bar','table-area','pager','aside'].map(id=>{let r=document.getElementById(id).getBoundingClientRect();return [id,[r.x+scrollX,r.y+scrollY,r.width,r.height]]}))})""")

def same(a,b):
    return a['scroll']==b['scroll'] and all(abs(x-y)<=1 for k,v in a['rects'].items() for x,y in zip(v,b['rects'][k]))

def assess(browser, path, fault, width):
    page=browser.new_page(viewport={'width':width,'height':700},reduced_motion='reduce')
    page.goto(path.as_uri()+'?fault='+fault)
    base=measure(page)
    page.get_by_role('checkbox',name='One').click()
    one=measure(page)
    context=page.locator('#bar #batch').is_visible()
    page.locator('#all').click()
    all_selected=measure(page)
    assert page.locator('#count').inner_text()=='2 selected'
    page.locator('#clear').click()
    cancel=measure(page)
    page.locator('#all').click()
    repeat=measure(page)
    page.locator('#clear').click()
    page.locator('#next').click()
    last=measure(page)
    real_rows=page.locator('#table tr:visible').count()==1 and page.locator('#name-one').inner_text()=='Person three'
    page.locator('#prev').click()
    returned=measure(page)
    page.locator('#done').click()
    notice=measure(page)
    b=page.locator('#notice').bounding_box()
    center=abs(b['x']+b['width']/2-page.evaluate('document.documentElement.clientWidth/2'))<=1
    hit=page.locator('#all').evaluate("""el=>{let r=el.getBoundingClientRect();return el.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))}""")
    unique=page.get_by_role('status').count()==1
    choice_stable=all(same(base,x) for x in (one,all_selected,cancel,repeat,notice))
    pagination_stable=all(same(base,x) for x in (last,returned))
    page.close()
    return {'width':width,'fault':fault,'choice_stable':choice_stable,'pagination_stable':pagination_stable,'real_rows':real_rows,'context':context,'center':center,'hit':hit,'unique':unique,
            'pass':choice_stable and pagination_stable and real_rows and context and center and hit and unique}

def main():
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'fixture.html';p.write_text(HTML,encoding='utf-8')
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True,**({'executable_path':os.environ['CHROMIUM_EXECUTABLE']} if os.getenv('CHROMIUM_EXECUTABLE') else {}))
            faults=('good','inline','global-command','last-page-shrink','offcenter','occlusion','duplicate')
            rows=[assess(browser,p,fault,w) for w in (1280,390) for fault in faults]
            browser.close()
    assert all(r['pass']==(r['fault']=='good') for r in rows),rows
    for fault,key in {'inline':'choice_stable','global-command':'context','last-page-shrink':'pagination_stable','offcenter':'center','occlusion':'hit','duplicate':'unique'}.items():
        assert all(not r[key] for r in rows if r['fault']==fault),rows
    print(json.dumps(rows,indent=2))

if __name__=='__main__': main()
