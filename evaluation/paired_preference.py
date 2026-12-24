"""Separate preference diagnostic. Blind presentation A/B, reverse order, preserve ties/disagreement.
Does not make an unqualified candidate eligible, and does not add aesthetic votes to quality Q."""
import argparse,json
from score import fail,load

def preference(votes):
    groups={}
    seen=set()
    for v in votes:
        if v['presentation'] not in (['A','B'],['B','A']) or v['choice'] not in ('left','right','tie','uncertain'):fail('invalid presentation or choice')
        if v['judge_kind'] not in ('human','model'):fail('judge kind is required')
        if not v.get('evidence'):fail('preference reason required')
        k=(v['pair_id'],v['judge_id'],tuple(v['presentation']))
        if k in seen:fail('duplicate judgment')
        seen.add(k)
        actual=v['presentation'][0] if v['choice']=='left' else v['presentation'][1] if v['choice']=='right' else v['choice']
        groups.setdefault(v['pair_id'],{}).setdefault(v['judge_id'],[]).append((v,actual))
    out=[]
    for pair,judges in groups.items():
        stable=[];unresolved=[]
        for judge,records in judges.items():
            if len(records)!=2 or {tuple(v['presentation']) for v,a in records}!={('A','B'),('B','A')}:
                unresolved.append({'judge':judge,'reason':'missing reversal'});continue
            (v,a),(w,b)=records
            if v['judge_kind']!=w['judge_kind']:fail('judge kind changed')
            if a!=b or a=='uncertain':
                unresolved.append({'judge':judge,'reason':'order-sensitive or uncertain','choices':[a,b]});continue
            stable.append({'judge':judge,'kind':v['judge_kind'],'choice':a})
        labels={r['choice'] for r in stable}
        consensus=next(iter(labels)) if len(labels)==1 and not unresolved and len(stable)>=2 else None
        out.append({'pair_id':pair,'order_stable_judges':stable,'unresolved':unresolved,'consensus':consensus,'human_consensus':consensus if consensus and sum(r['kind']=='human' for r in stable)>=2 else None,'note':'diagnostic only; judge calibration, task quality gates and actual user evidence remain separate'})
    return out
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('votes');a=p.parse_args();print(json.dumps(preference(load(a.votes)),ensure_ascii=False,indent=2))
