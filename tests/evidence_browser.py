"""Actual Chromium synthetic page-state regression, not an AI output benchmark."""
import copy
import json
from pathlib import Path
import os
import struct
import tempfile
from playwright.sync_api import sync_playwright
from evidence_checks import whole,G

HTML='''<!doctype html><html lang="en"><head><title>Overview</title>
<style>
body{margin:0;background:#edf3f8;color:#142d45;font:18px sans-serif}
header{height:64px;padding:16px;box-sizing:border-box} main{margin:32px}
dialog{width:400px;height:240px} #toast{position:fixed;top:16px;left:40%;background:white;padding:8px}
</style></head><body>
<header id="head"><span data-brand="approved">Approved brand</span></header>
<main><h1>Overview</h1><button id="open">Open details</button><button id="fail">Retry action</button></main>
<dialog id="details"><span id="modalbrand" data-brand="approved">Approved brand</span><p>Object details</p>
<button id="switch">Switch details</button><button id="close">Close</button></dialog>
<div id="feedback"></div>
<script>
const fault=new URLSearchParams(location.search).get("fault");
const el=id=>document.getElementById(id);
if(fault==="brand")el("modalbrand").dataset.brand="wrong";
el("open").onclick=()=>{if(fault!=="overlay")el("details").showModal()};
el("close").onclick=()=>el("details").close();
el("switch").onclick=()=>{if(fault==="resize")el("details").style.width="480px"};
el("fail").onclick=()=>{
el("feedback").innerHTML='<div role="alert" id="toast">Action failed</div>';
if(fault==="duplicate")el("feedback").insertAdjacentHTML('beforeend','<div role="alert">Action failed</div>');
if(fault==="shift")el("head").style.marginTop="70px";
};
</script></body></html>'''

def evaluate(browser,path,fault):
    page=browser.new_page(viewport={'width':1280,'height':720})
    url=path.as_uri()+'?fault='+fault
    page.goto(url)
    png=page.screenshot()
    vp=list(struct.unpack('>II',png[16:24]))
    full=vp==[1280,720] and page.url==url and page.title()=='Overview'
    semantics=page.get_by_role('heading',name='Overview').count()==1 and page.get_by_role('button',name='Open details').count()==1
    head_before=page.locator('#head').bounding_box()['y']
    page.locator('#open').click()
    overlay=page.locator('#details').is_visible()
    if overlay:
        a=page.locator('#details').bounding_box()
        page.locator('#switch').click()
        b=page.locator('#details').bounding_box()
        overlay=a['width']==b['width'] and a['height']==b['height']
        brand=(page.locator('#modalbrand').get_attribute('data-brand')==page.locator('header [data-brand]').get_attribute('data-brand')=='approved')
        page.locator('#close').click()
    else:
        brand=False
    page.locator('#fail').click()
    alerts=page.get_by_role('alert').count()
    head_after=page.locator('#head').bounding_box()['y']
    failure=alerts==1 and head_before==head_after
    d=whole()
    d['level']=2
    d['inventory'][1]={'id':'page-b','impact':'unaffected','evidence':'separate synthetic page'}
    d['inventory'][0].update(route=url,review_viewport=[1280,720])
    d['assignments'].pop();d['reports'].pop()
    d['release']['included']=['page-a'];d['release']['acceptance'].pop()
    d['cross_entry']={'applicability':'none','reason':'isolated page'}
    observations={'full-viewport':full,'brand':brand,'semantic':semantics,
                  'overlay-open':overlay,'failure-state':failure,'visual':full}
    for c in d['release']['acceptance'][0]['checks']:
        c.update(status='passed' if observations[c['name']] else 'failed',
                 route=page.url,viewport=vp,evidence='synthetic Chromium actual observation: '+c['name'])
    result=G.check_delivery(d,'audit')
    page.close()
    return {'fault':fault,'observations':observations,'status':result['status']}

def main():
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'overview.html';path.write_text(HTML,encoding='utf-8')
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True,**({'executable_path':os.environ['CHROMIUM_EXECUTABLE']} if os.getenv('CHROMIUM_EXECUTABLE') else {}))
            rows=[evaluate(browser,path,fault) for fault in ('good','brand','overlay','resize','duplicate','shift')]
            browser.close()
    assert rows[0]['status']=='PASS',rows[0]
    assert all(x['status']=='BLOCKED' for x in rows[1:]),rows
    print(json.dumps(rows,indent=2))

if __name__=='__main__':main()
