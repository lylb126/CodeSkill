"""Synthetic regression: actual nested scroll ownership and adjacent focus/selection."""
import json, os, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

HTML="""<!doctype html><meta charset=utf-8><title>List states</title><style>
*{box-sizing:border-box}body{margin:0;font:14px sans-serif}
#work{height:calc(100dvh - 25px);display:grid;grid-template-columns:160px minmax(0,1fr);gap:8px;margin:10px}
#nav,#content{border:1px solid #aaa;min-height:0;overflow:hidden}
#nav{display:flex;flex-direction:column;gap:4px;padding:6px}
#nav button{height:40px;flex:none;border:0;border-radius:8px;background:white;text-align:left;padding:8px}
#nav button[aria-pressed=true]{background:#d9eaff}
#nav button:focus-visible{outline:2px solid #005fb8;outline-offset:-2px}
#content{display:flex;flex-direction:column;gap:10px;padding:10px}
#main-title{margin:0;height:38px;flex:none}
.group{display:flex;flex-direction:column;min-height:0;flex:1;gap:6px}
.group h2{height:24px;margin:0;flex:none}
.list{flex:1;min-height:0;overflow:auto;overscroll-behavior:contain;scrollbar-gutter:stable}
.row{height:40px;display:flex;align-items:center;border-bottom:1px solid #ddd}
</style><div id=work><nav id=nav><button id=one aria-pressed=true>Selected</button><button id=two aria-pressed=false>Next row</button><button id=three aria-pressed=false>Last row</button></nav><main id=content><h1 id=main-title>Department</h1><section class=group><h2 id=first-title>Children</h2><div id=first class=list tabindex=0></div></section><section class=group><h2 id=second-title>Members</h2><div id=second class=list tabindex=0></div></section></main></div><script>
const $=id=>document.getElementById(id);
const fault=new URLSearchParams(location.search).get('fault');
for(let id of ['first','second'])$(id).innerHTML=Array.from({length:30},(_,i)=>'<div class=row>'+id+' '+(i+1)+'</div>').join('');
if(fault==='parent-scroll'){$('content').style.overflow='auto';document.querySelectorAll('.group').forEach(el=>{el.style.flex='0 0 auto';el.querySelector('.list').style.overflow='visible'})}
if(fault==='linked-scroll')$('first').addEventListener('scroll',()=>{$('second').scrollTop=$('first').scrollTop});
if(fault==='ring-overlap'){$('nav').style.gap='0';document.querySelector('#two').style.outlineOffset='4px'}
if(fault==='hidden-focus')document.querySelector('#two').style.outline='none';
</script>"""

def observe(page):
    return page.evaluate("""() => ({scroll:[...['content','first','second'].map(id=>document.getElementById(id).scrollTop),scrollY],
    title:[...['main-title','first-title','second-title'].map(id=>document.getElementById(id).getBoundingClientRect().top)]})""")

def settle(page):
    page.evaluate("""async () => {
    let prior='',n=0;
    for(let i=0;i<30;i++){await new Promise(requestAnimationFrame);
    let value=['content','first','second'].map(id=>document.getElementById(id).scrollTop).join(',');
    n=value===prior?n+1:0;prior=value;if(n>=3)return;}
    }""")

def run(browser,path,fault,width):
    page=browser.new_page(viewport={'width':width,'height':720},reduced_motion='reduce')
    page.goto(path.as_uri()+'?fault='+fault)
    baseline=observe(page)
    first=page.locator('#first').bounding_box()
    page.mouse.move(first['x']+20,first['y']+30)
    page.mouse.wheel(0,400)
    page.wait_for_function("""() => document.getElementById('first').scrollTop>0 || document.getElementById('content').scrollTop>0 || scrollY>0""")
    # Wheel animation can finish on the next compositor frame; wait for actual content movement, then verify.
    if fault=='linked-scroll':
        page.wait_for_function("document.getElementById('second').scrollTop>0")
    settle(page)
    later=observe(page)
    correct= later['scroll'][1]>0 and later['scroll'][0]==0 and later['scroll'][2]==0 and later['scroll'][3]==0 and later['title']==baseline['title']
    second_ok=False
    if correct:
        second=page.locator('#second').bounding_box()
        page.mouse.move(second['x']+20,second['y']+30)
        page.mouse.wheel(0,400)
        page.wait_for_function("document.getElementById('second').scrollTop>0")
        settle(page)
        second_state=observe(page)
        second_ok=second_state['scroll'][0]==0 and second_state['scroll'][1]==later['scroll'][1] and second_state['scroll'][3]==0 and second_state['title']==baseline['title']
    page.locator('#one').focus();page.keyboard.press('Tab')
    focus=page.evaluate("""()=>{let a=document.getElementById('one'),b=document.activeElement,r=a.getBoundingClientRect(),s=b.getBoundingClientRect(),c=getComputedStyle(b);
      return {selected:a.getAttribute('aria-pressed')==='true',next:b.id==='two',visible:b.matches(':focus-visible')&&c.outlineStyle!=='none'&&parseFloat(c.outlineWidth)>0,
      clearance:s.top-Math.max(0,parseFloat(c.outlineWidth)+parseFloat(c.outlineOffset))-r.bottom}}""")
    independent=focus['selected'] and focus['next'] and focus['visible'] and focus['clearance']>=-0.5
    page.close()
    return {'fault':fault,'width':width,'scroll_owned':correct,'second_owned':second_ok,'focus':focus,'independent':independent,'pass':correct and second_ok and independent}

def main():
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'fixture.html';p.write_text(HTML,encoding='utf-8')
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True,**({'executable_path':os.environ['CHROMIUM_EXECUTABLE']} if os.getenv('CHROMIUM_EXECUTABLE') else {}))
            rows=[run(browser,p,fault,w) for w in (1280,820) for fault in ('good','parent-scroll','linked-scroll','ring-overlap','hidden-focus')]
            browser.close()
    assert all(x['pass']==(x['fault']=='good') for x in rows),rows
    assert all(not x['scroll_owned'] for x in rows if x['fault'] in ('parent-scroll','linked-scroll')),rows
    assert all(not x['independent'] for x in rows if x['fault'] in ('ring-overlap','hidden-focus')),rows
    print(json.dumps(rows,indent=2))
if __name__=='__main__':main()
