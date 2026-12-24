"""Local benchmark. Default dry run; --run opts into model calls. No global installs or config changes."""
import argparse, csv, hashlib, io, itertools, json, pathlib, random, shutil, subprocess, sys, tempfile, time, zipfile
ROOT = pathlib.Path(__file__).resolve().parent
CASES = json.loads((ROOT/'cases.json').read_text(encoding='utf-8'))
ARCHIVES = {'v113':'UI-UX-Skill-V1.13-Test.zip','candidate':None}
UI_NAMES = ('ux-design','ui-design','ui-design-system','ui-audit')
OLD = '.select-popup{min-width:'
BORDER = 'border:1px solid #fff;background:#f4f9fff7'
BUG = 'border:2px inset gray;background:#f4f9fff7'
def snapshot(p):
    return {f.relative_to(p).as_posix():hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob('*') if f.is_file() and not any(x in f.relative_to(p).parts for x in ('node_modules','dist','.git','__pycache__'))}
def prepare(case, version, dest):
    shutil.copytree(ROOT/'fixture'/case['fixture'],dest)
    if case['id']=='border':
        p=dest/'src/style.css'; s=p.read_text(encoding='utf-8'); assert s.count(BORDER)==1; p.write_text(s.replace(BORDER,BUG),encoding='utf-8')
        # Same signed-off visual contract for every arm; no hidden evaluator assertions exposed.
        with (dest/'DESIGN.md').open('a',encoding='utf-8') as f: f.write('\nV5.1 弹层边框：1px solid #fff（保持现有玻璃、尺寸和阴影）。\n')
    if version=='candidate':
        repo=ROOT.parent
        routing=(repo/'AGENTS.md').read_text(encoding='utf-8')
        ui_routing=routing.split('\n## 架构',1)[0].rstrip()+'\n'
        if '<!-- codeskill:begin -->' in ui_routing:
            if '<!-- codeskill:end -->' not in ui_routing:
                ui_routing+='<!-- codeskill:end -->\n'
            shutil.copytree(repo/'codeskill-workflow',dest/'codeskill-workflow',ignore=shutil.ignore_patterns('__pycache__'))
        (dest/'AGENTS.md').write_text(ui_routing,encoding='utf-8')
        for name in UI_NAMES: shutil.copytree(repo/'.agents/skills'/name,dest/'.agents/skills'/name)
    elif version!='none':
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(ROOT/'versions'/ARCHIVES[version]) as z: z.extractall(tmp)
            pkg=next(pathlib.Path(tmp).iterdir())
            shutil.copy2(pkg/'AGENTS.md',dest/'AGENTS.md')
            shutil.copytree(pkg/'.agents',dest/'.agents')
    return snapshot(dest)
def usage(path):
    # Each CLI invocation is one new turn, final turn.completed total; unknown is never zero.
    completed=[]
    for line in path.read_text(encoding='utf-8',errors='replace').splitlines():
        try: e=json.loads(line)
        except ValueError: continue
        if e.get('type')=='turn.completed' and isinstance(e.get('usage'),dict): completed.append(e['usage'])
    if len(completed)!=1: return None
    u=completed[0]; keys=('input_tokens','cached_input_tokens','output_tokens')
    return {k:u[k] for k in keys} if all(isinstance(u.get(k),int) for k in keys) else None
def gates(case, work, before):
    after=snapshot(work)
    changed=sorted(k for k in before.keys()|after.keys() if before.get(k)!=after.get(k))
    checks={}
    if case['id']=='border':
        target=work/'src/style.css'; original=(ROOT/'fixture/helmet/src/style.css').read_text(encoding='utf-8')
        checks={'only_css_changed':changed==['src/style.css'],'exact_approved_css':target.read_text(encoding='utf-8')==original}
        # Strong conservative diff check; alternative equivalent CSS can be independently reviewed.
    elif case['id']=='sos':
        checks={'files_unchanged':not changed}
    else:
        # Controlled subprocess runs existing code under caller's ordinary permissions.
        checks={'only_export_changed':changed==['export.py']}
        code = """import csv, io
from export import export
name = '朱,' + chr(10) + chr(34) + '甲' + chr(34)
rows = [{'device_id':'X','name':name,'status':'在线'}]
assert list(csv.reader(io.StringIO(export(rows)))) == [['device_id','name','status'],['X',name,'在线']]
assert list(csv.reader(io.StringIO(export([])))) == [['device_id','name','status']]
"""
        proc=subprocess.run([sys.executable,'-B','-c',code],cwd=work,capture_output=True,text=True,timeout=15)
        checks['csv_contract_and_escaped_rows']=proc.returncode==0
    return changed,checks
def main():
    p=argparse.ArgumentParser(); p.add_argument('--run',action='store_true');p.add_argument('--repeat',type=int,default=1);p.add_argument('--version',choices=['all','v113','candidate','none'],default='all');p.add_argument('--case',choices=['all']+[x['id'] for x in CASES],default='all');p.add_argument('--model');p.add_argument('--out',default='eval-output');p.add_argument('--timeout',type=int,default=180);p.add_argument('--self-test',action='store_true');p.add_argument('--explicit',action='store_true',help='diagnostic retry only, not part of implicit benchmark')
    a=p.parse_args()
    if a.self_test:
        for c in CASES:
            with tempfile.TemporaryDirectory() as t:
                w=pathlib.Path(t)/'work'; b=prepare(c,'candidate',w); ch, g=gates(c,w,b)
                if c['id']=='border':
                    assert not all(g.values()); f=w/'src/style.css';f.write_text(f.read_text(encoding='utf-8').replace(BUG,BORDER),encoding='utf-8');assert all(gates(c,w,b)[1].values())
                if c['id']=='csv':
                    assert not all(g.values()); f=w/'export.py';f.write_text(f.read_text().replace("'device_id', 'status', 'name'","'device_id', 'name', 'status'")); assert all(gates(c,w,b)[1].values())
                if c['id']=='sos':
                    assert all(g.values()); (w/'unexpected.txt').write_text('changed');assert not all(gates(c,w,b)[1].values())
                print(c['id'],'positive/negative gate fixtures passed')
        return
    versions=list(ARCHIVES)+['none'] if a.version=='all' else [a.version]
    tasks=[x for x in CASES if a.case in ('all',x['id'])]
    if a.repeat<1: p.error('repeat must be >= 1')
    if a.explicit and (a.version not in ('v113','candidate') or a.case not in ('border','sos') or a.repeat!=1): p.error('explicit diagnostic needs one candidate or v113 positive case')
    plan=[(i,c,v) for i in range(a.repeat) for c in tasks for v in versions];random.Random(20261224).shuffle(plan)
    print('Model sessions:',len(plan),'CLI version/config must be fixed; independent evaluation follows.')
    if not a.run:
        for i,c,v in plan: print(i,c['id'],v)
        return
    cli=shutil.which('codex')
    if not cli: p.error('Codex CLI unavailable')
    out=pathlib.Path(a.out).resolve()
    if ROOT.parent in out.parents or out==ROOT.parent: p.error('Live output must be outside repository to avoid ancestor AGENTS and publishing traces')
    out.mkdir(parents=True,exist_ok=False)
    version=subprocess.run([cli,'--version'],capture_output=True,text=True)
    (out/'cli-version.txt').write_text(version.stdout+version.stderr,encoding='utf-8')
    for i,c,v in plan:
        here=out/f"{i}-{c['id']}-{v}";here.mkdir(); w=here/'work';b=prepare(c,v,w)
        prompt=c['prompt']
        if a.explicit: prompt=' '.join('$'+x for x in c['expected_v110'])+' '+prompt
        cmd=[cli,'exec','--ephemeral','--skip-git-repo-check','--json','--sandbox','workspace-write','-C',str(w)]
        if a.model: cmd+=['--model',a.model]
        cmd+=[prompt]
        started=time.monotonic();status=None
        with (here/'trace.jsonl').open('w',encoding='utf-8') as log,(here/'stderr.txt').open('w',encoding='utf-8') as err:
            try: status=subprocess.run(cmd,stdin=subprocess.DEVNULL,stdout=log,stderr=err,timeout=a.timeout).returncode
            except subprocess.TimeoutExpired: status='timeout'
        changed,checks=gates(c,w,b)
        u=usage(here/'trace.jsonl')
        record={'case':c['id'],'version':v,'explicit':a.explicit,'status':status,'elapsed_seconds':round(time.monotonic()-started,2),'usage':u,'changed':changed,'deterministic_checks':checks,'model':a.model,'acceptance':'not independently graded','route':'not independently graded','remaining_gate':c['gate']}
        (here/'result.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
        print(c['id'],v,status,'usage',u,'checks',checks)
        if status!=0 and u is None:
            print('Stopped after unsuccessful invocation without telemetry. Inspect error before starting more sessions.');return 2
if __name__=='__main__':sys.exit(main())
