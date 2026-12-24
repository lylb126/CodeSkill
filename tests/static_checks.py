"""Validate declared routing/file integrity, not actual AI reading or user experience."""
from pathlib import Path
import re,json
import yaml
root=Path(__file__).resolve().parents[1]
skilldir=root/'.agents/skills'
ui_names={'ux-design','ui-design','ui-design-system','ui-audit'}
entries=sorted(p for p in skilldir.glob('*/SKILL.md') if p.parent.name in ui_names)
assert {p.parent.name for p in entries}=={'ux-design','ui-design','ui-design-system','ui-audit'}
docs={p.resolve() for name in ui_names for p in (skilldir/name).rglob('*.md')}
visited=set()
def follow(p):
    p=p.resolve()
    if p in visited:return
    visited.add(p)
    for link in re.findall(r'\]\(([^)]+\.md)(?:#[^)]*)?\)',p.read_text()):
        if '://' in link:continue
        q=(p.parent/link).resolve()
        assert q in docs and q.is_file(),(p,link)
        follow(q)
for p in entries:
    info=yaml.safe_load(p.read_text().split('---',2)[1])
    assert re.fullmatch(r'[a-z0-9-]+',info['name']) and info['name']==p.parent.name
    assert info['description']
    follow(p)
assert visited==docs,(docs-visited)
print(f'{len(entries)} skill frontmatters; {len(docs)-len(entries)} reference files reachable; no orphaned references')
cases=json.loads((root/'tests/routing-cases.json').read_text())
assert not cases['backend-only']
assert 'ui-audit/references/optimization.md' in cases['ui-optimize-open-scope']
assert all('ui-audit/references/optimization.md' not in cases[k] for k in ('backend-only','ui-border-only','ui-spacing-only','ui-component-contract'))
for case in ['ui-border-only','ui-spacing-only','ui-imagery-only','ui-component-contract','ui-extract-system']:
    assert not any(p.startswith('ux-design/') for p in cases[case]),case
assert all(not x.startswith('ui-') or x=='ui-audit/references/semantics.md' for x in cases['ux-only']+cases['ux-research'])
assert all('ui-audit/references/semantics.md' not in cases[k] for k in ('backend-only','ui-border-only','ui-spacing-only','ui-optimize-visual-material'))
assert 'ui-audit/references/semantics.md' in cases['ui-new-page-reuse'] and 'ui-audit/references/semantics.md' in cases['ui-optimize-open-scope']
assert 'ux-design/references/ux-dimensions.md' in cases['ui-new-page-reuse'] and 'ux-design/references/ux-dimensions.md' in cases['ui-audit-only']
union=lambda files:sum(p.stat().st_size for p in files)
all_bytes=union(docs|{root/'AGENTS.md'})
out=[]
for case,paths in cases.items():
    assert len(paths)==len(set(paths)),case
    files={root/'AGENTS.md'}|{(skilldir/p).resolve() for p in paths}
    assert files-{root/'AGENTS.md'}<=docs
    selected=union(files)
    out.append({'case':case,'expected_files':len(files),'utf8_bytes':selected,'all_bytes':all_bytes,'reduction_pct':round((1-selected/all_bytes)*100,1)})
print(json.dumps(out,ensure_ascii=False,indent=2))
