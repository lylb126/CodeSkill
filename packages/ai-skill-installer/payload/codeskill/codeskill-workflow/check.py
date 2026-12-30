"""Read-only CodeSkill governance checks. Structural consistency, not trusted runtime evidence."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
BEGIN, END = '<!-- codeskill:begin -->', '<!-- codeskill:end -->'
NAMES = ('ux-design', 'ui-design', 'ui-design-system', 'ui-audit')
EFFECTS = {'visual': {'visual'}, 'task': {'functional', 'ux'},
           'semantic': {'functional', 'semantic'}, 'functional': {'functional'},
           'accessibility': {'accessibility'}}


def nonempty(s):
    return isinstance(s, str) and bool(s.strip())


def managed_block(text):
    if text.count(BEGIN) != 1 or text.count(END) != 1 or text.index(BEGIN) >= text.index(END):
        raise ValueError('invalid source routing markers')
    return text[text.index(BEGIN):text.index(END)+len(END)]+'\n'


def routing_proposal(existing, canonical, legacy):
    if existing.count(BEGIN) or existing.count(END):
        if existing.count(BEGIN) != 1 or existing.count(END) != 1:
            raise ValueError('ambiguous managed routing markers')
        start = existing.index(BEGIN)
        stop = existing.index(END) + len(END)
        if start >= stop - len(END):
            raise ValueError('reversed managed routing markers')
        outside = existing[:start] + existing[stop:]
        if '# UI / UX V1.' in outside or '# CodeSkill V' in outside:
            raise ValueError('stale unmarked routing alongside managed block; reconcile manually')
        return existing[:start] + canonical.rstrip('\r\n') + existing[stop:]
    if legacy and legacy in existing:
        if existing.count(legacy) != 1:
            raise ValueError('multiple legacy routing blocks')
        return existing.replace(legacy, canonical, 1)
    if '# UI / UX V1.' in existing or '# CodeSkill V' in existing:
        raise ValueError('edited/unmarked CodeSkill routing; reconcile manually')
    separator = '' if not existing or existing.endswith('\n\n') else ('\n' if existing.endswith('\n') else '\n\n')
    return existing + separator + canonical


def read_text(path):
    return path.read_bytes().decode('utf-8')


def file_hash(path):
    return hashlib.sha256(path.read_bytes().replace(b'\r\n', b'\n') if path.suffix in {'.md', '.py', '.json', '.txt'} else path.read_bytes()).hexdigest()


def runtime_files(root):
    files = [p for n in NAMES for p in (root / '.agents/skills' / n).rglob('*') if p.is_file() and '__pycache__' not in p.parts]
    files += [root / 'codeskill-workflow' / name for name in ('GUIDE.md', 'check.py', 'example.json', 'routing-v113.txt')]
    return sorted(files)


def install_check(project, cwd, source=ROOT):
    errors, notes = [], []
    canonical = managed_block(read_text(source / 'AGENTS.md').replace('\r\n', '\n')).rstrip('\n')
    root_file = project / 'AGENTS.md'
    if not root_file.is_file():
        errors.append('missing project AGENTS.md')
    else:
        s = read_text(root_file).replace('\r\n', '\n')
        if s.count(BEGIN) != 1 or s.count(END) != 1 or canonical not in s:
            errors.append('missing/stale/ambiguous managed routing block')
        elif '# UI / UX V1.' in s.replace(canonical, '') or '# CodeSkill V' in s.replace(canonical, ''):
            errors.append('stale unmarked routing alongside managed block')
    if (project / 'AGENTS.override.md').exists():
        errors.append('root AGENTS.override.md present: resolve effective routing manually before passing')
    for p in runtime_files(source):
        rel = p.relative_to(source)
        dst = project / rel
        if not dst.is_file() or file_hash(dst) != file_hash(p):
            errors.append(f'missing or changed runtime file: {rel.as_posix()}')
    for n in NAMES:
        if not (source / '.agents/skills' / n / 'SKILL.md').is_file():
            errors.append(f'incomplete source bundle: {n}')
        base = project / '.agents/skills' / n
        expected = {p.relative_to(source / '.agents/skills' / n) for p in runtime_files(source) if (source / '.agents/skills' / n) in p.parents}
        for p in base.rglob('*'):
            if p.is_file() and p.suffix == '.md' and p.relative_to(base) not in expected:
                errors.append(f'unexpected old runtime rule: {p.relative_to(project)}')
    if not cwd.is_dir() or not cwd.is_relative_to(project):
        errors.append('cwd must be a directory within project')
    else:
        current = cwd
        while current != project:
            for name in ('AGENTS.md', 'AGENTS.override.md'):
                p = current / name
                if p.is_file():
                    notes.append(f'review applicable nested instruction: {p.relative_to(project)}')
            current = current.parent
    return {'status': 'BLOCKED' if errors else 'STATIC_PASS', 'activation': 'UNVERIFIED',
            'errors': errors, 'notes': notes + ['Inspect applicable instructions and fresh-session evidence; static checks cannot establish activation.']}


WHOLE_CHECKS = {"full-viewport", "brand", "semantic", "overlay-open", "failure-state"}


def check_delivery(d, stage):
    errors = []
    def require(condition, msg):
        if not condition:
            errors.append(msg)
    def objects(value, key, label):
        result = {}
        if not isinstance(value, list):
            errors.append(f'{label}: expected list')
            return result
        for item in value:
            if not isinstance(item, dict) or not nonempty(item.get(key)):
                errors.append(f'{label}: invalid {key}')
                continue
            k = item[key]
            if k in result:
                errors.append(f'{label}: duplicate {k}')
            result[k] = item
        return result
    def strings(value, label):
        if not isinstance(value, list) or any(not nonempty(i) for i in value):
            errors.append(f'{label}: expected string list')
            return set()
        if len(set(value)) != len(value):
            errors.append(f'{label}: duplicate entries')
        return set(value)
    if not isinstance(d, dict):
        return {'status': 'BLOCKED', 'errors': ['expected object']}
    baseline, rules = d.get('baseline'), d.get('ruleset')
    require(nonempty(baseline) and nonempty(rules), 'freeze baseline and ruleset')
    require(d.get('inventory_complete') is True and nonempty(d.get('inventory_source')), 'independent inventory source/completeness required')
    require(type(d.get('level')) is int and 0 <= d['level'] <= 4, 'invalid change level')
    inventory = objects(d.get('inventory'), 'id', 'inventory')
    require(bool(inventory), 'empty inventory')
    affected, required, whole, business, critical = set(), {}, set(), set(), set()
    for k, item in inventory.items():
        require(nonempty(item.get('evidence')), f'{k}: missing impact evidence')
        state = item.get('impact')
        if state == 'unaffected':
            continue
        if state != 'affected':
            errors.append(f'{k}: unknown impact')
            continue
        affected.add(k)
        effects = strings(item.get('effects'), f'{k}: effects')
        require(bool(effects) and effects <= EFFECTS.keys(), f'{k}: invalid effects')
        require(type(item.get('critical')) is bool, f'{k}: explicit critical flag required')
        required[k] = set().union(*(EFFECTS.get(e, set()) for e in effects))
        if item.get('critical') is True:
            critical.add(k)
            required[k].update(('critical-positive', 'critical-negative'))
        if effects & {'task', 'semantic', 'functional'}:
            business.add(k)
        if 'visual' in effects:
            require(item.get('visual_scope') in ('local', 'whole') and nonempty(item.get('scope_evidence')), f'{k}: visual scope/impact evidence required')
            if item.get('visual_scope') == 'whole':
                whole.add(k)
                vp=item.get('review_viewport')
                require(nonempty(item.get('route')) and isinstance(vp,list) and len(vp)==2 and all(type(x) is int and x>0 for x in vp), f'{k}: freeze review route/viewport')
                required[k].update(WHOLE_CHECKS)
        required[k].update(strings(item.get('extra_checks', []), f'{k}: extra_checks'))
    require(bool(affected), 'no affected target: ordinary no-op uses no delivery ledger')
    # Same-data cross-entry assertions are declared before work, not retrofitted after a failed result.
    cross = d.get('cross_entry')
    cases = {}
    if (type(d.get('level')) is int and d['level'] >= 3 and business and len(affected) > 1) or cross is not None:
        if not isinstance(cross, dict):
            errors.append('cross-entry applicability not assessed')
        elif cross.get('applicability') == 'none':
            require(nonempty(cross.get('reason')) and not cross.get('cases'), 'no cross-entry relationship requires independent reason')
        elif cross.get('applicability') == 'related':
            cases = objects(cross.get('cases'), 'id', 'cross-entry cases')
            require(bool(cases), 'related cross-entry cases required')
            covered = {}
            for cid, case in cases.items():
                require(nonempty(case.get('dataset')) and nonempty(case.get('source')), f'{cid}: frozen dataset/source required')
                kind = case.get('kind')
                require(kind in ('positive','negative'), f'{cid}: case kind required')
                targets = case.get('expected')
                if not isinstance(targets, dict) or len(targets) < 2:
                    errors.append(f'{cid}: at least two related entries required')
                    continue
                require(set(targets) <= affected, f'{cid}: unexpected entry')
                for target, expected in targets.items():
                    if not isinstance(expected, dict) or 'object_ids' not in expected:
                        errors.append(f'{cid}/{target}: stable object IDs required')
                        continue
                    strings(expected['object_ids'], f'{cid}/{target}: object_ids')
                    require(len(expected) > 1, f'{cid}/{target}: state/action assertion beyond identity required')
                    covered.setdefault(target,set()).add(kind)
            independent = cross.get('independent', {})
            require(isinstance(independent,dict) and set(independent) <= business-set(covered) and all(nonempty(v) for v in independent.values()), 'unrelated business consumers require evidence')
            require(business <= set(covered) | (set(independent) if isinstance(independent,dict) else set()), 'related business consumers absent from journey cases')
            for target in critical & set(covered):
                require({'positive','negative'} <= covered[target], f'{target}: cross-entry critical positive/negative cases required')
        else:
            errors.append('cross-entry applicability must be related or none')
    assignments = objects(d.get('assignments'), 'target', 'assignments')
    require(set(assignments) == affected, f'assignment coverage: missing {sorted(affected-set(assignments))}, unexpected {sorted(set(assignments)-affected)}')
    for k, item in assignments.items():
        require(nonempty(item.get('owner')), f'{k}: missing owner')
    if stage == 'plan':
        return {'status': 'BLOCKED' if errors else 'PASS', 'errors': errors}
    reports = objects(d.get('reports'), 'target', 'reports')
    require(set(reports) <= affected, 'unplanned work report')
    included = affected
    partial = False
    release = d.get('release')
    if stage in ('audit', 'release', 'delivered'):
        if not isinstance(release, dict):
            errors.append('missing release record')
            release = {}
        included = strings(release.get('included'), 'release included')
        excluded = objects(release.get('excluded', []), 'target', 'release exclusions')
        require(included <= affected and set(excluded) == affected-included, 'actual release scope does not reconcile with affected inventory')
        require(bool(included), 'empty release scope')
        require(nonempty(release.get('source')), 'actual release scope evidence required')
        require(nonempty(release.get('revision')), 'missing integrated candidate revision')
        partial = bool(affected-included)
        for k, ex in excluded.items():
            require(nonempty(ex.get('reason')) and nonempty(ex.get('approval')), f'{k}: exclusion needs reason and actual approval reference')
        checks_by_target = objects(release.get('acceptance'), 'target', 'release acceptance')
        require(set(checks_by_target) == included, 'release acceptance coverage mismatch')
        for k, entry in checks_by_target.items():
            checks = objects(entry.get('checks'), 'name', f'{k}: checks')
            require(required.get(k, set()) <= set(checks), f'{k}: missing checks {sorted(required.get(k,set())-set(checks))}')
            for name, check in checks.items():
                na = (k in whole and name in {'overlay-open','failure-state'} and check.get('status') == 'not_applicable')
                require((check.get('status') == 'passed' or (na and nonempty(check.get('reason')))) and nonempty(check.get('evidence')), f'{k}/{name}: not verified as passed or reasoned N/A')
                require(check.get('revision') == release.get('revision'), f'{k}/{name}: stale candidate evidence')
                if k in whole and name in {'full-viewport','overlay-open','failure-state'} and not na:
                    vp = check.get('viewport')
                    require(nonempty(check.get('route')) and nonempty(check.get('state')) and isinstance(vp,list) and len(vp)==2 and all(type(x) is int and x>0 for x in vp), f'{k}/{name}: actual route, viewport and state required')
                    require(check.get('route')==inventory.get(k,{}).get('route') and vp==inventory.get(k,{}).get('review_viewport'), f'{k}/{name}: wrong page or viewport for frozen evidence')
        expected_results = {}
        for cid, case in cases.items():
            targets = case.get('expected')
            if not isinstance(targets,dict):
                continue
            case_targets = set(targets)
            if not case_targets & included:
                continue
            require(case_targets <= included, f'{cid}: related entries split across partial release; re-plan with compatibility evidence')
            for target in sorted(case_targets & included):
                expected_results[cid,target] = (case.get('dataset'), targets[target])
        found = {}
        if cases:
            values = release.get('journey_results')
            if not isinstance(values,list):
                errors.append('journey results required')
                values=[]
            for item in values:
                if not isinstance(item,dict) or not nonempty(item.get('case')) or not nonempty(item.get('target')):
                    errors.append('invalid journey result')
                    continue
                key = (item['case'],item['target'])
                require(key not in found, f'{key}: duplicate journey result')
                found[key]=item
            require(set(found)==set(expected_results), 'cross-entry observation coverage mismatch')
            for key,(dataset,expected) in expected_results.items():
                item=found.get(key,{})
                require(item.get('dataset')==dataset and item.get('revision')==release.get('revision') and nonempty(item.get('evidence')), f'{key}: dataset/candidate/evidence mismatch')
                require(json.dumps(item.get('actual'),sort_keys=True,ensure_ascii=False)==json.dumps(expected,sort_keys=True,ensure_ascii=False), f'{key}: identity/state/action result differs from frozen expectation')
        if stage != 'audit':
            changes = release.get('changes')
            require(isinstance(changes,dict) and set(changes)==included and all(nonempty(v) for v in changes.values()), 'user-visible change summary must match included scope')
            components = objects(release.get('components'), 'name', 'release components')
            require(bool(components), 'artifact/component boundary required')
            for name,c in components.items():
                require(c.get('status') in ('changed','unchanged','unknown') and nonempty(c.get('evidence')), f'{name}: version boundary and evidence needed')
                if c.get('status') != 'unknown':
                    require(nonempty(c.get('version')), f'{name}: candidate version required')
                else:
                    partial=True
                    require(c.get('version') is None, f'{name}: unknown version must be null')
            caps=objects(release.get('capabilities'), 'id', 'release capabilities')
            require(not (business & included) or bool(caps), 'affected business capabilities must be declared')
            for cid,c in caps.items():
                deps=strings(c.get('components'), f'{cid}: capability dependencies')
                require(bool(deps) and deps<=set(components), f'{cid}: invalid dependency boundary')
                require(nonempty(c.get('description')), f'{cid}: capability description required')
            if stage == 'delivered':
                deployed=d.get('deployment')
                if not isinstance(deployed,dict):
                    errors.append('deployment record missing')
                    deployed={}
                require(deployed.get('revision')==release.get('revision') and nonempty(deployed.get('evidence')), 'actual deployment evidence/revision required')
                require(strings(deployed.get('included'), 'deployed scope')==included, 'actual deployment scope differs from release scope')
                deployed_components=objects(deployed.get('components'), 'name', 'deployed components')
                require(set(deployed_components)==set(components), 'component deployment coverage mismatch')
                for name,c in deployed_components.items():
                    status=c.get('status')
                    require(status in ('verified','unverified') and nonempty(c.get('evidence')), f'{name}: deployment verification evidence/status required')
                    if status=='verified':
                        require(nonempty(c.get('version')) and c.get('version')==components.get(name,{}).get('version'), f'{name}: deployed version differs from candidate boundary')
                    else:
                        partial=True
                deployed_caps=objects(deployed.get('capabilities'), 'id', 'deployed capabilities')
                require(set(deployed_caps)==set(caps), 'capability verification coverage mismatch')
                for cid,c in deployed_caps.items():
                    status=c.get('status')
                    require(status in ('verified','unverified') and nonempty(c.get('evidence')), f'{cid}: actual outcome evidence or unverified reason required')
                    if status=='verified':
                        deps=caps.get(cid,{}).get('components',[])
                        require(isinstance(deps,list) and all(isinstance(name,str) and deployed_components.get(name,{}).get('status')=='verified' for name in deps), f'{cid}: capability cannot be verified with unverified component')
                    else:
                        partial=True
    require(included <= set(reports), f'missing work reports: {sorted(included-set(reports))}')
    for k in included & set(reports):
        item = reports[k]
        require(item.get('owner') == assignments.get(k, {}).get('owner'), f'{k}: owner mismatch')
        require(item.get('baseline') == baseline and item.get('ruleset') == rules, f'{k}: stale baseline/ruleset')
        require(item.get('status') == 'complete' and nonempty(item.get('artifact')), f'{k}: incomplete work report')
    return {'status': 'BLOCKED' if errors else ('PARTIAL' if partial else 'PASS'), 'errors': errors,
            'affected': sorted(affected), 'included': sorted(included)}



def observe_trace(project, trace, mode):
    """Evidence from caller-exported JSONL only; no access to session stores."""
    events = [json.loads(line) for line in read_text(trace).splitlines() if line.strip()]
    if any(not isinstance(e, dict) for e in events):
        raise ValueError('invalid trace event')
    started = [e for e in events if e.get('type') == 'thread.started']
    turns = [e for e in events if e.get('type') == 'turn.completed']
    errors = []
    if len(started) != 1 or len(turns) != 1 or not isinstance(turns[0].get('usage'), dict):
        errors.append('one fresh completed turn with usage not observed')
    if any(e.get('type') in ('turn.failed', 'error') for e in events):
        errors.append('trace contains failure')
    reads = set()
    for event in events:
        item = event.get('item')
        if (event.get('type') != 'item.completed' or not isinstance(item, dict)
                or item.get('type') != 'command_execution' or item.get('exit_code') != 0):
            continue
        command, output = item.get('command', ''), item.get('aggregated_output', '')
        if not isinstance(command, str) or not isinstance(output, str):
            continue
        for src in runtime_files(ROOT):
            rel = src.relative_to(ROOT).as_posix()
            if src.suffix != '.md' or rel not in command.replace(chr(92), '/'):
                continue
            actual = project / rel
            if not actual.is_file():
                continue
            # A filename or self-report alone cannot count as a read.
            markers = [line.strip() for line in read_text(actual).splitlines()
                       if len(line.strip()) >= 30]
            if markers and any(marker in output for marker in markers):
                reads.add(rel)
    prefix = '.agents/skills/'
    shared = {prefix+'ui-design/references/iteration.md', prefix+'ui-design-system/SKILL.md',
              prefix+'ui-audit/SKILL.md', 'codeskill-workflow/GUIDE.md'}
    local_required = {prefix+'ui-audit/SKILL.md'}
    local_choices = {prefix+'ui-design/SKILL.md', prefix+'ui-design-system/SKILL.md'}
    if mode == 'shared':
        if shared-reads:
            errors.append('required shared reads not observed: '+', '.join(sorted(shared-reads)))
    elif mode == 'local':
        if local_required-reads or not local_choices & reads:
            errors.append('local design and audit reads not both observed')
        if {prefix+'ui-design/references/iteration.md', 'codeskill-workflow/GUIDE.md'} & reads or any(x.startswith(prefix+'ux-design/') for x in reads):
            errors.append('unnecessary shared/UX references observed for isolated probe')
    else:
        if reads:
            errors.append('UI/workflow reads observed for pure backend probe')
    return {'status': 'UNVERIFIED' if errors else 'OBSERVED', 'errors': errors,
            'observed_reads': sorted(reads),
            'activation': 'UNVERIFIED',
            'note': 'Caller must check fresh cwd, actual task outcome and non-shell/preloaded reads. Trace observation does not certify activation.'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='cmd', required=True)
    for name in ('routing', 'install'):
        a = sub.add_parser(name)
        a.add_argument('--project', required=True, type=Path)
        if name == 'install':
            a.add_argument('--cwd', type=Path)
    a = sub.add_parser('probe')
    a.add_argument('--project', required=True, type=Path)
    a.add_argument('--trace', required=True, type=Path)
    a.add_argument('--mode', choices=('shared', 'local', 'backend'), required=True)
    a = sub.add_parser('delivery')
    a.add_argument('manifest', type=Path)
    a.add_argument('--stage', choices=('plan', 'merge', 'audit', 'release', 'delivered'), required=True)
    a = p.parse_args()
    try:
        if a.cmd == 'routing':
            dst = a.project / 'AGENTS.md'
            old = read_text(dst) if dst.exists() else ''
            # Preserve the project's newline convention and unrelated contents.
            canonical = managed_block(read_text(ROOT / 'AGENTS.md').replace('\r\n', '\n'))
            legacy = read_text(ROOT / 'codeskill-workflow/routing-v113.txt')
            if '\r\n' in old:
                canonical, legacy = (s.replace('\n', '\r\n') for s in (canonical, legacy))
            proposed = routing_proposal(old, canonical, legacy)
            sys.stdout.writelines(difflib.unified_diff(old.splitlines(True), proposed.splitlines(True), fromfile='AGENTS.md', tofile='AGENTS.md (proposed)'))
            return 0
        if a.cmd == 'install':
            project = a.project.resolve()
            result = install_check(project, (a.cwd or project).resolve())
        elif a.cmd == 'probe':
            project = a.project.resolve()
            static = install_check(project, project)
            result = observe_trace(project, a.trace, a.mode) if static['status'] == 'STATIC_PASS' else static
        else:
            result = check_delivery(json.loads(read_text(a.manifest)), a.stage)
    except (OSError, ValueError, TypeError) as exc:
        result = {'status': 'BLOCKED', 'errors': [str(exc)]}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['status'] in ('PASS', 'STATIC_PASS', 'OBSERVED') else 2 if result['status'] == 'PARTIAL' else 1


if __name__ == '__main__':
    sys.exit(main())
