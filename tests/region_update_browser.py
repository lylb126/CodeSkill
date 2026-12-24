"""Synthetic regression: local motion, stable nodes, async latest-wins and reduced motion."""
import json, os, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

HTML="""<!doctype html><meta charset=utf-8><title>Details motion</title>
<style>body{font:14px sans-serif;margin:0}#workspace{display:grid;grid-template-columns:1fr 280px;gap:10px;margin:20px}#list,#pane{border:1px solid #aaa;height:360px;padding:12px}#detail{height:230px}#detail[data-phase=pending]{background:#edf4fa}button{margin:4px}#pane h2{margin:0 0 15px}#other{width:100px}</style>
<label><input id=async type=checkbox>Simulated network</label><main id=workspace>
<section id=list><button data-id=A>A</button><button data-id=B>B</button><button data-id=C>C</button><input id=other aria-label=Other></section>
<aside id=pane><h2>Details</h2><div id=detail data-phase=ready data-id=A>Person A</div><button id=edit>Edit</button></aside></main>
<script>
const $=id=>document.getElementById(id);
const fault=new URLSearchParams(location.search).get('fault');
let selected='A',gen=0,animation=null;window.inFlight=0;
function show(id){let el=$('detail');el.dataset.id=id;el.dataset.phase='ready';el.textContent='Person '+id;$('edit').disabled=false;
if(!matchMedia('(prefers-reduced-motion: reduce)').matches||fault==='ignore-reduced'){
animation?.cancel();let target=fault==='global-motion'?$('workspace'):el;
animation=target.animate([{opacity:.94,transform:'translateY(4px)'},{opacity:1,transform:'none'}],{duration:190});
}}
function select(id){selected=id;const seq=++gen;if(fault==='remount')$('workspace').replaceWith($('workspace').cloneNode(true));
if(!$('async').checked&&fault!=='fake-delay'){show(id);return}
animation?.cancel();let el=$('detail');el.dataset.id=id;el.dataset.phase='pending';el.textContent='Loading '+id;$('edit').disabled=true;
window.inFlight++;setTimeout(()=>{window.inFlight--;if(fault==='stale'||(seq===gen&&selected===id))show(id)}, {A:700,B:450,C:250}[id])}
document.addEventListener('click',e=>{let b=e.target.closest('#list button[data-id]');if(b)select(b.dataset.id)});
</script>"""

def check(browser,path,fault):
    page=browser.new_page(viewport={'width':1120,'height':700},reduced_motion='no-preference')
    page.goto(path.as_uri()+'?fault='+fault)
    page.locator('#other').fill('unchanged')
    page.evaluate("""() => {window.original=[...['workspace','list','pane','other','edit'].map(id=>document.getElementById(id))];
    window.before=document.getElementById('pane').getBoundingClientRect().toJSON()}""")
    page.locator('#list [data-id=B]').click()
    sync=page.evaluate("""() => {let d=document.getElementById('detail'),a=d.getAnimations();return {
        ready:d.dataset.phase==='ready'&&d.dataset.id==='B'&&d.textContent==='Person B',
        nodes:window.original.every(el=>el===document.getElementById(el.id)),
        outerSame:JSON.stringify(window.before)===JSON.stringify(document.getElementById('pane').getBoundingClientRect().toJSON()),
        local:a.some(x=>x.effect.getTiming().duration===190)&&document.getElementById('workspace').getAnimations().length===0,
        value:document.getElementById('other').value==='unchanged'}}""")
    page.wait_for_function('window.inFlight===0')
    page.locator('#async').check()
    for id in ('A','B','C'):
        page.locator('#list [data-id='+id+']').click()
    pending=page.evaluate("""() => {let d=document.getElementById('detail');return d.dataset.phase==='pending'&&d.dataset.id==='C'&&d.textContent==='Loading C'&&document.getElementById('edit').disabled}""")
    page.wait_for_function('window.inFlight===0')
    latest=page.evaluate("""() => {let d=document.getElementById('detail');return d.dataset.phase==='ready'&&d.dataset.id==='C'&&d.textContent==='Person C'&&!document.getElementById('edit').disabled}""")
    page.locator('#async').uncheck()
    page.emulate_media(reduced_motion='reduce')
    page.locator('#list [data-id=A]').click()
    # Existing animation from earlier selection is not relevant, so allow its own duration to finish
    # before reduced-motion test if still running. The next actual selection must create no animation.
    page.wait_for_function("document.getAnimations().length===0")
    page.locator('#list [data-id=C]').click()
    reduced=page.evaluate("""() => document.getAnimations().length===0&&document.getElementById('detail').dataset.phase==='ready'""")
    page.close()
    return {'fault':fault,'sync':sync,'pending':pending,'latest':latest,'reduced':reduced,'pass':all(sync.values()) and pending and latest and reduced}

def main():
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'fixture.html';p.write_text(HTML,encoding='utf-8')
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True,**({'executable_path':os.environ['CHROMIUM_EXECUTABLE']} if os.getenv('CHROMIUM_EXECUTABLE') else {}))
            rows=[check(browser,p,fault) for fault in ('good','remount','global-motion','fake-delay','stale','ignore-reduced')]
            browser.close()
    assert rows[0]['pass'] and all(not x['pass'] for x in rows[1:]),rows
    expected={'remount':('sync','nodes'),'global-motion':('sync','local'),'fake-delay':('sync','ready'),'stale':('latest',),'ignore-reduced':('reduced',)}
    for r in rows[1:]:
        value=r
        for k in expected[r['fault']]:value=value[k]
        assert not value,r
    print(json.dumps(rows,indent=2))
if __name__=='__main__':main()
