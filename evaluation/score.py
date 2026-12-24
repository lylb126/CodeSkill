"""Independent evaluator arithmetic. This does not generate designs or judge arbitrary UI by itself."""
from pathlib import Path
import argparse, json, statistics, math

def load(p): return json.loads(Path(p).read_text(encoding='utf-8'))

def fail(msg): raise ValueError(msg)
def score(rubric, profile, review):
    weights={c['id']:c['weight'] for d in rubric['dimensions'] for c in d['criteria']}
    if sum(weights.values())!=100: fail('rubric weights must total 100')
    applicable=set(profile['applicable']);excluded=profile.get('excluded',{})
    if not applicable or applicable & set(excluded) or applicable|set(excluded)!=set(weights): fail('freeze applicable and excluded criteria with rationale')
    if any(not isinstance(s,str) or not s.strip() for s in excluded.values()): fail('exclusion requires rationale')
    gset={g['id'] for g in rubric['gates']}
    if set(profile['gates'])!=gset: fail('predeclare all gate applicability')
    if any(v!='required' and (not isinstance(v,str) or not v.startswith('N/A: ')) for v in profile['gates'].values()): fail('predeclare gate requirement or reason')
    gates=review.get('gates',{})
    if any(k not in gset or profile['gates'][k]!='required' for k in gates): fail('unexpected gate')
    if any(v.get('status') not in ('pass','fail','untested') for v in gates.values()): fail('invalid gate status')
    if any(v['status']!='untested' and not v.get('evidence') for v in gates.values()): fail('gate evidence required')
    criteria=review.get('criteria',{})
    if not set(criteria)<=applicable: fail('review cannot change applicability after output')
    issues=set();earned=0;tested=0;dimensions={}
    dimension_for={c['id']:d['id'] for d in rubric['dimensions'] for c in d['criteria']}
    for k in applicable:
        w=weights[k];d=dimensions.setdefault(dimension_for[k],{'possible':0,'tested':0,'earned':0})
        d['possible']+=w
        r=criteria.get(k,{'status':'untested'});st=r.get('status')
        if st not in ('pass','partial','fail','untested'):fail('invalid criterion status')
        if st=='untested':continue
        if r.get('level') not in ('A','B','C') or not r.get('evidence'):fail('evidence and grade mandatory')
        if st in ('partial','fail'):
            reported=r.get('issue_ids',[])
            if not reported:fail('partial/fail requires concrete issue IDs')
            if len(set(reported))!=len(reported) or issues.intersection(reported):fail('double-counted issue across criteria')
            issues.update(reported)
        v=w*{'pass':1,'partial':.5,'fail':0}[st];earned+=v;tested+=w;d['tested']+=w;d['earned']+=v
    possible=sum(weights[k] for k in applicable)
    lo=round(100*earned/possible,2);hi=round(100*(earned+possible-tested)/possible,2)
    gate_status={g:gates.get(g,{'status':'untested'})['status'] for g,v in profile['gates'].items() if v=='required'}
    # Score interval when evidence is incomplete; not a final quality score.
    final=lo if tested==possible else None
    if 'fail' in gate_status.values():decision='rejected-hard-gate'
    elif final is None or 'untested' in gate_status.values():decision='incomplete'
    elif final<rubric['threshold']:decision='rejected-quality'
    else:decision='accepted'
    return {'quality_score':final,'score_range':[lo,hi],'evidence_coverage_pct':round(100*tested/possible,2),'test_weight':tested,'applicable_weight':possible,'decision':decision,'gates':gate_status,'dimensions':dimensions,'evidence_note':'A: actual target user; B: runtime or artifact objective evidence; C: expert/design heuristic. Evidence class is distinct from points.'}

def aggregate(rubric,profile,attempts):
    if not attempts: fail('no attempts')
    tasks=set(x['task_id'] for x in attempts)
    if len(tasks)!=1: fail('compare only same pre-frozen task per aggregate; separate task types')
    scores=[score(rubric,profile,a['review']) for a in attempts]
    accepted=sum(x['decision']=='accepted' for x in scores)
    usage=[]
    for a in attempts:
        u=a.get('usage')
        if u is None:continue
        if not all(type(u.get(k)) is int and u[k]>=0 for k in ('input_tokens','cached_input_tokens','output_tokens')) or u['cached_input_tokens']>u['input_tokens']:fail('invalid usage')
        usage.append(u)
    totals={k:sum(u[k] for u in usage) for k in ('input_tokens','cached_input_tokens','output_tokens')}
    complete=len(usage)==len(attempts)
    # cached input is a subset of input, not extra input.
    total=totals['input_tokens']+totals['output_tokens']
    costs=[a.get('actual_cost') for a in attempts]
    if any(c is not None and (not isinstance(c,(int,float)) or not math.isfinite(c) or c<0) for c in costs):fail('invalid costs')
    full_cost=all(c is not None for c in costs)
    final_scores=[x['quality_score'] for x in scores if x['quality_score'] is not None]
    return {'attempts':len(attempts),'accepted':accepted,'accept_rate':accepted/len(attempts),'complete_quality_evaluations':len(final_scores),'incomplete':sum(x['decision']=='incomplete' for x in scores),'rejected':sum(x['decision'].startswith('rejected') for x in scores),'mean_quality_complete_observations':statistics.mean(final_scores) if final_scores else None,'usage_coverage':f'{len(usage)}/{len(attempts)}','observed_usage_totals':totals,'total_usage_complete':complete,'tokens_per_accepted_task':total/accepted if complete and accepted else None,'accepted_per_1000_tokens':1000*accepted/total if complete and total>0 else None,'actual_cost_per_accepted_task':sum(costs)/accepted if full_cost and accepted else None,'attempt_results':scores}

def main():
    p=argparse.ArgumentParser();p.add_argument('profile');p.add_argument('review');p.add_argument('--group',action='store_true');args=p.parse_args()
    rubric=load(Path(__file__).parent/'rubric.json')
    result=(aggregate if args.group else score)(rubric,load(args.profile),load(args.review))
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
