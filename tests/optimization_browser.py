"""Independent synthetic defect fixture. Real measurements, not an AI audit."""
from pathlib import Path
import json, os
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parent/'optimization-fixture'
with sync_playwright() as p:
    executable=os.getenv('CHROMIUM_EXECUTABLE')
    b=p.chromium.launch(headless=True,**({'executable_path':executable} if executable else {}))
    observations=[]
    for width in (1280,320):
        for bad in (False,True):
            page=b.new_page(viewport={'width':width,'height':800},reduced_motion='reduce')
            page.goto((root/'index.html').as_uri()+('?bad=1' if bad else ''))
            colors=page.locator('.summary').evaluate("e=>[getComputedStyle(e).color,getComputedStyle(document.body).backgroundColor]")
            def luma(rgb):
                a=[int(t)/255 for t in rgb.removeprefix('rgb(').removesuffix(')').split(', ')]
                return sum(k*(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4) for k,v in zip((.2126,.7152,.0722),a))
            lum=sorted(map(luma,colors));ratio=(lum[1]+.05)/(lum[0]+.05)
            height=page.locator('#detail').bounding_box()['height']
            page.locator('#detail').focus();page.keyboard.press('Enter')
            result=page.locator('#result')
            visible=result.is_visible() and 'SH-003' in result.inner_text()
            page.locator('#read').click()
            status_preserved='SOS 仍在发生' in result.text_content()
            overflow=page.evaluate('document.documentElement.scrollWidth>innerWidth')
            o=dict(bad=bad,width=width,contrast=round(ratio,2),height=height,feedback_visible=visible,status_preserved=status_preserved,overflow=overflow)
            assert (ratio>=4.5)==(not bad),o
            assert (height>=24)==(not bad),o
            assert visible==(not bad),o
            assert status_preserved and not overflow,o
            observations.append(o);page.close()
    b.close()
print(json.dumps(observations,ensure_ascii=False,indent=2))
