"""Independent delivery-efficiency sidecar; not a quality score or bill estimator."""
import argparse
import json
from pathlib import Path
from collections import defaultdict

USAGE = ('input_tokens','cached_input_tokens','output_tokens','tool_calls')
KINDS = {'avoidable','preference','authorization','environment','unknown'}


def label(value):
    return isinstance(value,str) and bool(value.strip())


def nat(value):
    return type(value) is int and value>=0


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def subtotal(attempts):
    totals = {}
    for key in USAGE:
        vals=[a.get('usage',{}).get(key) if isinstance(a.get('usage'),dict) else None for a in attempts]
        require(all(v is None or nat(v) for v in vals), f'invalid {key}')
        totals[key]=sum(vals) if vals and all(v is not None for v in vals) else None
    for a in attempts:
        u=a.get('usage')
        if u is not None:
            require(isinstance(u,dict), 'usage must be object or null')
            i,c=u.get('input_tokens'),u.get('cached_input_tokens')
            if i is not None and c is not None:
                require(c<=i,'cached tokens cannot exceed input')
    i,c=totals['input_tokens'],totals['cached_input_tokens']
    totals['uncached_input_tokens']=i-c if i is not None and c is not None else None
    return totals


def evaluate(run):
    require(isinstance(run,dict),'run must be an object')
    for key in ('case_id','protocol_id','arm','run_id'):
        require(label(run.get(key)),f'{key} required')
    attempts=run.get('attempts')
    require(isinstance(attempts,list) and bool(attempts),'attempts required')
    require(all(isinstance(a,dict) for a in attempts),'invalid attempt')
    # Attempts are successive, non-overlapping delivery/rework periods; all
    # calls within a period, including subagents, belong to that period once.
    previous=0
    first=None
    unique_attempts=set()
    for idx,a in enumerate(attempts):
        aid=a.get('id')
        require(label(aid) and aid not in unique_attempts,'duplicate/invalid attempt id')
        unique_attempts.add(aid)
        start,end=a.get('start_ms'),a.get('end_ms')
        require(nat(start) and nat(end) and start>=previous and end>=start,'invalid/overlapping attempt timing')
        previous=end
        outcome=a.get('outcome')
        require(outcome in ('qualified','failed','unknown','blocked'),'invalid independent outcome')
        require(label(a.get('evidence')),'independent reviewer/test evidence required')
        if outcome=='qualified' and first is None:
            first=idx
    # Always validate telemetry for all attempts, including after a qualified delivery.
    spent=subtotal(attempts)
    limit=first+1 if first is not None else len(attempts)
    prefix=attempts[:limit]
    before=subtotal(prefix)
    interventions=run.get('interventions')
    require(isinstance(interventions,list),'interventions array required (empty is explicit)')
    until_time=prefix[-1]['end_ms']
    ids=set()
    counted={kind:set() for kind in KINDS}
    avoided_rounds=set()
    for event in interventions:
        require(isinstance(event,dict),'invalid intervention entry')
        message,issue,kind,ts=(event.get(k) for k in ('message_id','issue_id','kind','time_ms'))
        require(label(message) and label(issue) and kind in KINDS and nat(ts) and ts<=attempts[-1]['end_ms'] and label(event.get('evidence')),'invalid intervention or missing evidence')
        require((message,issue) not in ids,'duplicate intervention for message + issue')
        ids.add((message,issue))
        if ts<=until_time:
            counted[kind].add(issue)
            if kind=='avoidable':
                avoided_rounds.add(message)
    # A repeated issue in one or multiple messages is one independent gap.
    # Its correction rounds are reported separately; preference/authorization
    # and environment retries never become avoidable defects by default.
    require(not any(counted['avoidable'] & counted[k] for k in KINDS-{'avoidable'}),'conflicting intervention classification')
    observed=run.get('interventions_complete')
    require(type(observed) is bool,'explicit intervention evidence coverage required')
    first_delivery=next((a['outcome'] for a in attempts if a['outcome']!='blocked'),'unknown')
    return {
        'case_id':run['case_id'],'protocol_id':run['protocol_id'],'arm':run['arm'],'run_id':run['run_id'],
        'first_attempt':first_delivery,'first_qualified_attempt':first+1 if first is not None else None,
        'rework_attempts_before_qualified':sum(a['outcome']!='blocked' for a in attempts[:first]) if first is not None else None,
        'blocked_attempts':sum(a['outcome']=='blocked' for a in attempts),
        'attempts_spent':len(attempts),'elapsed_spent_ms':attempts[-1]['end_ms'],
        'to_first_qualified_ms':until_time if first is not None else None,
        'usage_spent':spent,'usage_to_first_qualified':before if first is not None else None,
        'interventions_complete':observed,
        'avoidable_gaps_observed':len(counted['avoidable']),
        'avoidable_gaps_until_qualified':len(counted['avoidable']) if first is not None and observed and not counted['unknown'] else None,
        'avoidable_message_rounds_observed':len(avoided_rounds),
        'other_interventions_observed':{k:len(counted[k]) for k in sorted(KINDS-{'avoidable'})},
        'quality_note':'Independent qualification is frozen before evaluation; efficiency never overrides quality gates.'
    }


def summarize(runs):
    require(isinstance(runs,list) and bool(runs),'nonempty report array required')
    results=[evaluate(r) for r in runs]
    require(len({r['run_id'] for r in results})==len(results),'duplicate run id')
    groups=defaultdict(list)
    for r in results:
        groups[r['case_id'],r['protocol_id'],r['arm']].append(r)
    rows=[]
    for (case,protocol,arm),rs in sorted(groups.items()):
        passed=sum(r['first_attempt']=='qualified' for r in rs)
        failed=sum(r['first_attempt']=='failed' for r in rs)
        unknown=len(rs)-passed-failed
        qualified=sum(r['first_qualified_attempt'] is not None for r in rs)
        rows.append({'case_id':case,'protocol_id':protocol,'arm':arm,'n':len(rs),
                     'first_pass_verified':passed,'first_fail_verified':failed,'first_unknown':unknown,
                     'first_pass_rate_among_observed':passed/(passed+failed) if passed+failed else None,
                     'first_pass_rate_lower_bound':passed/len(rs),
                     'eventually_qualified':qualified})
    return {'kind':'delivery-efficiency-not-quality-score','runs':results,'groups':rows}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('report',type=Path)
    a=p.parse_args()
    try:
        result=summarize(json.loads(a.report.read_text(encoding='utf-8')))
    except (ValueError,TypeError,KeyError,OSError) as exc:
        p.exit(1,'invalid report: '+str(exc)+'\n')
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
