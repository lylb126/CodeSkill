"""Synthetic browser regression for stable batch feedback, not model-output scoring."""
from pathlib import Path
import json, os, tempfile
from playwright.sync_api import sync_playwright

HTML = """<!doctype html><meta charset=utf-8><title>Selection feedback fixture</title>
<style>
*{box-sizing:border-box}body{margin:0;font:14px sans-serif}
header{height:60px}main{margin:100px 16px 16px;display:grid;grid-template-columns:1fr 80px;gap:12px}
#card,#aside{border:1px solid #aaa;padding:8px;min-width:0}#bar{height:40px}
#table{width:100%;border-collapse:collapse}td{height:40px;border-top:1px solid #ddd}
#pager{height:40px}#layer{position:fixed;top:68px;left:50%;transform:translateX(-50%);max-width:calc(100vw - 16px);display:flex;flex-direction:column;align-items:center;gap:4px;pointer-events:none}
#batch,#notice{background:white;border:1px solid #aaa;border-radius:12px;padding:8px;white-space:nowrap;pointer-events:auto}
#batch button{margin-left:4px}#notice{pointer-events:none}
[hidden]{display:none!important}
</style><header>Directory</header><main><section id=card><div id=bar><button id=all>Select all</button> <button id=done>Save</button></div><table id=table><tbody>
<tr><td><input id=one type=checkbox aria-label="One"></td><td>Person one</td></tr>
<tr><td><input id=two type=checkbox aria-label="Two"></td><td>Person two</td></tr></tbody></table><div id=pager>Page 1</div></section><aside id=aside>Details</aside></main>
<div id=layer><div id=batch hidden><span id=count></span><button id=clear>Clear</button></div><div id=notice role=status hidden>Saved</div></div>
<script>
const $=id=>document.getElementById(id);
const fault=new URLSearchParams(location.search).get('fault');
if(fault==='inline')$('card').insertBefore($('batch'),$('table'));
if(fault==='offcenter')$('layer').style.left='30%';
if(fault==='occlusion'){$('layer').style.top='160px';$('batch').style.width='calc(100vw - 10px)'}
function refresh(){let count=Number($('one').checked)+Number($('two').checked);$('count').textContent=count+' selected';$('batch').hidden=!count}
$('one').onchange=refresh;$('two').onchange=refresh;
$('all').onclick=()=>{$('one').checked=$('two').checked=true;refresh()};
$('clear').onclick=()=>{$('one').checked=$('two').checked=false;refresh()};
$('done').onclick=()=>{$('notice').hidden=false;if(fault==='duplicate'){$('layer').insertAdjacentHTML('beforeend','<div role=status>Saved</div>')}};
</script>"""

def measure(page):
    return page.evaluate("""() => ({scroll:[scrollX,scrollY],rects:Object.fromEntries(
    ['card','bar','table','pager','aside'].map(id=>{let r=document.getElementById(id).getBoundingClientRect();return [id,[r.x+scrollX,r.y+scrollY,r.width,r.height]]}))})""")

def same(a,b):
    return a['scroll']==b['scroll'] and all(abs(x-y)<=1 for k,v in a['rects'].items() for x,y in zip(v,b['rects'][k]))

def assess(browser, path, fault, width):
    page=browser.new_page(viewport={'width':width,'height':700},reduced_motion='reduce')
    page.goto(path.as_uri()+'?fault='+fault)
    base=measure(page)
    page.get_by_role('checkbox',name='One').click()
    after_one=measure(page)
    batch=page.locator('#batch').bounding_box()
    center=abs(batch['x']+batch['width']/2-page.evaluate('document.documentElement.clientWidth/2'))<=1
    # A foreground overlay can preserve geometry yet prevent the original operation.
    hit=page.locator('#all').evaluate("""el=>{let r=el.getBoundingClientRect();return el.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))}""")
    if hit:
        page.locator('#all').click()
        after_all=measure(page)
        assert page.locator('#count').inner_text()=='2 selected'
        page.locator('#clear').click()
        after_clear=measure(page)
        page.locator('#all').click()
        after_repeat=measure(page)
        page.locator('#clear').click()
        page.locator('#done').click()
        after_notice=measure(page)
        unique=page.get_by_role('status').count()==1
    else:
        after_all=after_clear=after_repeat=after_notice=after_one
        unique=False
    stable=all(same(base,x) for x in (after_one,after_all,after_clear,after_repeat,after_notice))
    page.close()
    return {'width':width,'fault':fault,'stable':stable,'center':center,'hit':hit,'unique':unique,'pass':stable and center and hit and unique}

def main():
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'fixture.html';p.write_text(HTML,encoding='utf-8')
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True,**({'executable_path':os.environ['CHROMIUM_EXECUTABLE']} if os.getenv('CHROMIUM_EXECUTABLE') else {}))
            rows=[assess(browser,p,fault,w) for w in (1280,390) for fault in ('good','inline','offcenter','occlusion','duplicate')]
            browser.close()
    assert all(r['pass']==(r['fault']=='good') for r in rows),rows
    assert all(not r['stable'] for r in rows if r['fault']=='inline'),rows
    assert all(not r['center'] for r in rows if r['fault']=='offcenter'),rows
    assert all(not r['hit'] for r in rows if r['fault']=='occlusion'),rows
    assert all(not r['unique'] for r in rows if r['fault']=='duplicate'),rows
    print(json.dumps(rows,indent=2))

if __name__=='__main__': main()
