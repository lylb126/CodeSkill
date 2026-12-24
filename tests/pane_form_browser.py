"""Synthetic viewport-owned panes and semantic grouped forms: positive and negative controls."""
import json, os, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

HTML = """<!doctype html><meta charset=utf-8><title>Workspace and form</title>
<style>
*{box-sizing:border-box}body{margin:0;height:100dvh;display:flex;flex-direction:column;overflow:hidden;font:14px sans-serif}
header{height:64px;flex:none;display:flex;gap:6px;align-items:center;padding:8px}
#workspace{flex:1;min-height:0;display:grid;grid-template-columns:150px minmax(0,1fr) 200px;gap:12px;margin:10px 12px 12px}
.pane{min-width:0;min-height:0;border:1px solid #aaa;display:flex;flex-direction:column;overflow:hidden}
.pane h2,.foot{height:42px;flex:none;margin:0;padding:10px;font-size:15px}
.inner{flex:1;min-height:0;overflow:auto;scrollbar-gutter:stable}
.row{min-height:45px;padding:10px;border-bottom:1px solid #ddd}
dialog{padding:0;width:min(560px,calc(100vw - 20px));max-height:calc(100dvh - 30px);border:1px solid #aaa;border-radius:16px;overflow:hidden}
dialog[open]{display:flex;flex-direction:column}dialog h2,dialog footer{flex:none;margin:0;padding:12px}
#form-body{min-height:0;overflow:auto;padding:12px}
.form-group{margin:0 0 12px}.form-group h3{margin:0 0 7px}
.field{display:grid;grid-template-columns:100px minmax(0,1fr);align-items:start;gap:8px;min-height:54px;border:1px solid #ddd;padding:8px}
.field label{line-height:36px}.field input{width:100%;height:36px;min-width:0}.error{color:#a22}
@media(max-width:500px){#workspace{grid-template-columns:1fr}#directory,#inspector{display:none}.field{grid-template-columns:1fr}.field label{line-height:1.3}}
</style><header><button id=empty>Empty</button><button id=few>Few</button><button id=many>Many</button><button id=open>Open form</button></header>
<main id=workspace>
<aside id=directory class=pane><h2>Directory</h2><div class=inner>Groups</div><div class=foot>Scope</div></aside>
<section id=list class=pane><h2>Members</h2><div id=rows class=inner></div><div class=foot id=pager>Pagination</div></section>
<aside id=inspector class=pane><h2>Details</h2><div id=detail class=inner></div><div class=foot id=actions><button>Edit</button></div></aside>
</main><dialog id=form><h2>Manage person</h2><div id=form-body>
<section class=form-group><h3>Identity</h3><div class=field><label for=name>Name</label><div><input id=name><div id=err class=error hidden>Required</div></div></div><div class=field><label for=email>Email</label><div><input id=email></div></div></section>
<section class=form-group><h3>Access</h3><div class=field><label for=team>Team</label><div><input id=team></div></div><div class=field><label for=role>Role</label><div><input id=role></div></div></section>
</div><footer><button id=cancel>Cancel</button><button id=save>Save</button></footer></dialog>
<script>
const $=id=>document.getElementById(id);
const fault=new URLSearchParams(location.search).get('fault');
if(fault==='content-driven'){$('workspace').style.alignItems='start';for(let el of [$('list'),$('inspector')]){el.style.height='auto';el.style.maxHeight='none'}}
if(fault==='fixed-height'){$('workspace').style.flex='none';$('workspace').style.height='500px'}
if(fault==='flat-form')document.querySelectorAll('.form-group').forEach(el=>{el.className='';el.querySelector('h3').remove()});
if(fault==='misaligned')document.querySelectorAll('.field')[2].style.gridTemplateColumns='145px minmax(0,1fr)';
if(fault==='no-reflow')document.querySelectorAll('.field').forEach(el=>el.style.gridTemplateColumns='100px minmax(0,1fr)');
function render(n){$('rows').innerHTML=Array.from({length:n},(_,i)=>'<div class=row>Member '+(i+1)+'</div>').join('');
$('detail').innerHTML=n?Array.from({length:n},(_,i)=>'<div class=row>Permission '+(i+1)+'</div>').join(''):'No selection';
if(fault==='neighbor-shift')$('inspector').style.transform=n===1?'translateY(12px)':'none'}
$('empty').onclick=()=>render(0);$('few').onclick=()=>render(1);$('many').onclick=()=>render(60);render(12);
$('open').onclick=()=>$('form').showModal();$('cancel').onclick=()=>$('form').close();$('save').onclick=()=>{$('err').hidden=!!$('name').value};
</script>"""

def dimensions(page):
    return page.evaluate("""() => Object.fromEntries(['directory','list','inspector','pager','actions'].map(id=>{
    let r=document.getElementById(id).getBoundingClientRect();return [id,[r.x,r.y,r.width,r.height]]}))""")

def same(a,b):
    return all(abs(x-y)<=1 for k,v in a.items() for x,y in zip(v,b[k]))

def pane_case(browser,path,fault,w,h):
    page=browser.new_page(viewport={'width':w,'height':h},reduced_motion='reduce')
    page.goto(path.as_uri()+'?fault='+fault)
    baseline=dimensions(page)
    observed=[]
    for state in ('empty','few','many','few'):
        page.locator('#'+state).click()
        observed.append(dimensions(page))
    stable=all(same(baseline,x) for x in observed)
    page.locator('#many').click()
    # Scroll actual content, not the outer page; the last row must remain reachable.
    page.locator('#rows .row').last.scroll_into_view_if_needed()
    inner_scroll=page.locator('#rows').evaluate('el=>el.scrollTop>0 && el.scrollHeight>el.clientHeight')
    fixed_actions=same(baseline, dimensions(page)) and page.evaluate('scrollY===0')
    page.set_viewport_size({'width':w,'height':h+150})
    grown=dimensions(page)
    relative=all(abs(grown[k][3]-baseline[k][3]-150)<=1 for k in ['directory','list','inspector'])
    page.close()
    return {'fault':fault,'viewport':[w,h],'stable':stable,'inner_scroll':inner_scroll,'fixed_actions':fixed_actions,'relative':relative,
            'pass':stable and inner_scroll and fixed_actions and relative}

def form_case(browser,path,fault,w):
    page=browser.new_page(viewport={'width':w,'height':760},reduced_motion='reduce')
    page.goto(path.as_uri()+'?fault='+fault);page.locator('#open').click()
    grouped=page.locator('#form-body .form-group h3').all_text_contents()==['Identity','Access']
    boxes=page.evaluate("""() => [...document.querySelectorAll('.field')].map(row=>{
      const a=row.querySelector('label').getBoundingClientRect(), b=row.querySelector('input').getBoundingClientRect();
      return {ax:a.x,ay:a.y,ab:a.bottom,bx:b.x,by:b.y,bw:b.width}})""")
    if w<=500:
        aligned=all(abs(v['ax']-v['bx'])<=1 and v['by']>=v['ab'] for v in boxes)
    else:
        aligned=all(abs(v['ax']-boxes[0]['ax'])<=1 and abs(v['bx']-boxes[0]['bx'])<=1 and abs(v['bw']-boxes[0]['bw'])<=1 and v['bx']>v['ax'] for v in boxes)
    page.locator('#email').fill('a@example.test');page.locator('#save').click()
    error=page.locator('#err').is_visible() and page.locator('#email').input_value()=='a@example.test'
    page.locator('#cancel').click()
    exit_ok=not page.locator('#form').is_visible()
    page.close()
    return {'fault':fault,'width':w,'grouped':grouped,'aligned':aligned,'error_preserved':error,'exit':exit_ok,
            'pass':grouped and aligned and error and exit_ok}

def main():
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'fixture.html';p.write_text(HTML,encoding='utf-8')
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True,**({'executable_path':os.environ['CHROMIUM_EXECUTABLE']} if os.getenv('CHROMIUM_EXECUTABLE') else {}))
            panes=[pane_case(browser,p,fault,w,h) for w,h in [(1280,720),(1440,900)] for fault in ('good','content-driven','neighbor-shift','fixed-height')]
            forms=[form_case(browser,p,fault,w) for w,fault in [(900,'good'),(390,'good'),(900,'flat-form'),(900,'misaligned'),(390,'no-reflow')]]
            browser.close()
    assert all(r['pass']==(r['fault']=='good') for r in panes+forms),[panes,forms]
    assert all(not r['stable'] for r in panes if r['fault'] in ('content-driven','neighbor-shift')),panes
    assert all(not r['relative'] for r in panes if r['fault']=='fixed-height'),panes
    assert all(not r['grouped'] for r in forms if r['fault']=='flat-form'),forms
    assert all(not r['aligned'] for r in forms if r['fault'] in ('misaligned','no-reflow')),forms
    print(json.dumps({'panes':panes,'forms':forms},indent=2))
if __name__=='__main__':main()
