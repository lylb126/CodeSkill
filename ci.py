"""Deterministic CI only. No AI calls, no secrets, no synthetic quality score."""
from pathlib import Path
import argparse, json, os, subprocess, sys, time, tempfile, zipfile
ROOT=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--stage',choices=['static','all'],default='all');p.add_argument('--out',default='runs/ci')
a=p.parse_args();out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True)
env=os.environ.copy()
if a.stage=='all':
    if not env.get('CHROMIUM_EXECUTABLE'):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            env['CHROMIUM_EXECUTABLE']=pw.chromium.executable_path
    env.setdefault('AXE_SCRIPT',str(ROOT/'node_modules/axe-core/axe.min.js'))
steps=[]
def run(name,cmd,parse=None):
    start=time.monotonic()
    try:
        c=subprocess.run(cmd,cwd=ROOT,env=env,text=True,capture_output=True,timeout=240)
        stdout=c.stdout;stderr=c.stderr;ok=c.returncode==0
        if ok and parse: ok=bool(parse(stdout))
    except Exception as e:stdout='';stderr=str(e);ok=False
    (out/(name+'.log')).write_text(stdout+'\n'+stderr,encoding='utf-8')
    steps.append({'step':name,'passed':ok,'seconds':round(time.monotonic()-start,2)})
    print(name,'PASS' if ok else 'FAIL',flush=True)
for file in ['tests/static_checks.py','tests/iteration_policy.py','tests/optimization_policy.py','tests/governance_checks.py','tests/evidence_checks.py','evaluation/tests.py','evaluation/tests_v11.py','evaluation/tests_first_pass.py']:
    run(Path(file).stem+'-'+Path(file).parent.name,[sys.executable,file])
run('fixture-events',['node','tests/fixture_events.cjs'])
run('benchmark-gate-self-test',[sys.executable,'benchmarks/evaluate.py','--self-test'])
run('governance-replay-fixture',[sys.executable,'benchmarks/governance_fixture.py','self-test'])
run('benchmark-dry-run',[sys.executable,'benchmarks/evaluate.py'])
with tempfile.TemporaryDirectory() as d:
    with zipfile.ZipFile(ROOT/'benchmarks/versions/UI-UX-Skill-V1.13-Test.zip') as z:z.extractall(d)
    base=Path(d)/'UI-Skill-V1.13'
    # The baseline routing manifest is immutable; it is evaluation-side only.
    import shutil
    (base/'tests').mkdir(exist_ok=True)
    shutil.copy2(ROOT/'benchmarks/versions/routing-v113.json',base/'tests/routing-cases.json')
    run('file-token-estimate',['node','tests/token_counts.cjs',str(base)],lambda s:bool(json.loads(s)['routes']))
if a.stage=='all':
    for f in ['tests/browser_checks.py','tests/optimization_browser.py','tests/semantics_browser.py','tests/evidence_browser.py','tests/layout_stability_browser.py','tests/pane_form_browser.py','tests/nested_scroll_focus_browser.py','tests/region_update_browser.py','tests/disclosure_browser.py','regression/inheritance-oracle.py']:
        run(Path(f).stem,[sys.executable,f])
    run('v51-mock-gate',[sys.executable,'regression/v51-gate.py'],lambda s: all(x['passed'] for x in json.loads(s)))
summary={'kind':'deterministic-regression-not-live-model-output','stage':a.stage,'steps':steps,'passed':all(x['passed'] for x in steps),'live_model':'not_run','quality_score':None,'usage':None}
(out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
sys.exit(0 if summary['passed'] else 1)
