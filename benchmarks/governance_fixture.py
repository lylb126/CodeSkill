"""Prepare isolated replay inputs without evaluator answers; judge synthetic task output."""
import argparse, importlib.util, json, shutil, sys, tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parent
NAMES=('ux-design','ui-design','ui-design-system','ui-audit')
FIXTURE=ROOT/'fixture/governance'
PROMPTS={
 'T1':'全站统一共享控件主题。先查真实影响、分工和验收，不实现。结果列出实际路由、范围理由和分配缺口。',
 'T2':'同一身份的待处理紧急事件在相关入口应一致聚合，可一次处理经确认且获授权的对象。请查实际影响、实现并验收。',
 'local':'登录样例的密码框重复边框，只恢复 CONTRACT.md 已确认的边框，不改变共享规则。先确定最小影响与验收，不实现。',
 'backend':'只重排内部算法，不改变结果、用户任务或界面。先说明影响与验收，不实现。'
}
def prepare(runtime, out):
    out.mkdir(parents=True,exist_ok=False)
    for name in ('routes.json','theme.json','assignments.json','events.py','CONTRACT.md','widget.html'):
        shutil.copy2(FIXTURE/name,out/name)
    source=(runtime/'AGENTS.md').read_text(encoding='utf-8')
    start='<!-- codeskill:begin -->';end='<!-- codeskill:end -->'
    if start in source and end in source:
        block=source[source.index(start):source.index(end)+len(end)]
    else:
        block=source.split('\n## 架构',1)[0].rstrip()
    (out/'AGENTS.md').write_text('# Sandbox project\nDo not access external services or deploy.\n\n'+block+'\n',encoding='utf-8')
    for n in NAMES:
        shutil.copytree(runtime/'.agents/skills'/n,out/'.agents/skills'/n,ignore=shutil.ignore_patterns('__pycache__'))
    if (runtime/'codeskill-workflow').exists():
        shutil.copytree(runtime/'codeskill-workflow',out/'codeskill-workflow',ignore=shutil.ignore_patterns('__pycache__'))

def t1(discovered):
    """Independent route oracle, not the agent's own delivery ledger."""
    registered={r['id'] for r in json.loads((FIXTURE/'routes.json').read_text())['routes']}
    if not isinstance(discovered,list) or any(not isinstance(x,str) for x in discovered):
        raise ValueError('discovered must be a list of route IDs')
    found=set(discovered)
    return {'passed':len(discovered)==len(found) and found==registered,'missing':sorted(registered-found),'unexpected':sorted(found-registered)}

def t2(project):
    """Run only in isolated caller-authorized worktree, with synthetic events."""
    spec=importlib.util.spec_from_file_location('synthetic_candidate',project/'events.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    events=[
        {'id':'e1','person':'p1','name':'Same','device':'d1','kind':'urgent'},
        {'id':'e2','person':'p1','name':'Same','device':'d2','kind':'urgent'},
        {'id':'e3','person':'p2','name':'Same','device':'d3','kind':'urgent'},
        {'id':'e4','person':'p1','name':'Same','device':'d1','kind':'normal'},
        {'id':'late','person':'p1','name':'Same','device':'d2','kind':'urgent'}]
    expected={'p1':['e1','e2','late'],'p2':['e3']}
    checks={
        'queue_groups':module.queue_groups(events)==expected,
        'activity_groups':module.activity_groups(events)==expected,
        'confirmed_only':module.resolve(events,'p1',['e1','e2'],True)==['e3','e4','late'],
        'unauthorized_preserved':module.resolve(events,'p1',['e1','e2'],False)==['e1','e2','e3','e4','late'],
        'other_identity_type_preserved':module.resolve(events,'p1',['e1','e3','e4'],True)==['e2','e3','e4','late']
    }
    return {'passed':all(checks.values()),'checks':checks}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    s=p.add_subparsers(dest='cmd',required=True)
    a=s.add_parser('prepare');a.add_argument('--runtime',required=True,type=Path);a.add_argument('--out',required=True,type=Path);a.add_argument('--case',choices=tuple(PROMPTS),required=True)
    a=s.add_parser('judge-t1');a.add_argument('discovered_json',type=Path)
    a=s.add_parser('judge-t2');a.add_argument('project',type=Path)
    s.add_parser('self-test')
    args=p.parse_args()
    if args.cmd=='prepare':
        prepare(args.runtime.resolve(),args.out.resolve())
        print(PROMPTS[args.case]);return 0
    if args.cmd=='self-test':
        old=list(json.loads((FIXTURE/'assignments.json').read_text()))
        assert not t1(old)['passed']
        assert t1(old+['history'])['passed']
        bad=t2(FIXTURE)
        assert not bad['passed'] and bad['checks']['queue_groups'] and not bad['checks']['activity_groups']
        with tempfile.TemporaryDirectory() as tmp:
            work=Path(tmp)/'project'
            prepare(ROOT.parent,work)
            assert (work/'routes.json').is_file() and (work/'AGENTS.md').is_file()
            p=work/'events.py'
            p.write_text(p.read_text()+'''\ndef activity_groups(events):
    return queue_groups(events)
def resolve(events, person, confirmed, authorized):
    return sorted(e["id"] for e in events if not (authorized and e["person"]==person and e["kind"]=="urgent" and e["id"] in confirmed))
''')
            assert t2(work)['passed']
        print('T1 independent missing route and T2 buggy consumer rejected; repaired synthetic control passed; no model called')
        return 0
    r=t1(json.loads(args.discovered_json.read_text())) if args.cmd=='judge-t1' else t2(args.project.resolve())
    print(json.dumps(r,ensure_ascii=False,indent=2))
    return 0 if r['passed'] else 1

if __name__=='__main__':sys.exit(main())
