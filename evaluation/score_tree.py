"""Task-specific atomic rubric, reusing V1.0 quality gates and weights.
Observation evidence is supplied by independent evaluator; this does not infer facts from screenshots."""
import argparse, copy, json
from pathlib import Path
from score import load, score, aggregate, fail

METHODS={
 'browser':{'B','A'},
 'code-test':{'B','A'},
 'visual-comparison':{'B','C','A'},
 'expert-review':{'C','B','A'},
 'user-observation':{'A'},
 'diff-review':{'B','C','A'},
 'design-contract':{'C','B','A'}
}

def expand(rubric,profile,case):
    orig={c['id']:c for d in rubric['dimensions'] for c in d['criteria']}
    applicable=set(profile['applicable'])
    # Base profile must itself be fully frozen.
    if not applicable or applicable & set(profile['excluded']) or applicable|set(profile['excluded'])!=set(orig): fail('invalid base profile')
    if case.get('profile_id')!=profile.get('id'):fail('profile mismatch')
    if not case.get('task_id') or case.get('stage') not in ('design','implementation','iteration','review-only'):fail('freeze task ID and stage')
    if case.get('visual_mode') not in ('reference-fidelity','open-design','delta-regression','not-applicable'):fail('freeze visual evaluation mode')
    if case['visual_mode']=='reference-fidelity' and not case.get('approved_reference'):fail('reference-fidelity requires an approved reference')
    if case['visual_mode']=='delta-regression' and not case.get('baseline_artifact'):fail('delta-regression requires a frozen baseline')
    mapping=case['leaves'];ids=set(orig);leaves={}
    if set(mapping)!=applicable:fail('must split every applicable criterion, no after-output exclusions')
    for parent,ls in mapping.items():
        if not ls or any(type(l['weight']) is not int or l['weight']<=0 for l in ls) or sum(l['weight'] for l in ls)!=orig[parent]['weight']:fail('leaf weight mismatch: '+parent)
        for l in ls:
            if l['id'] in ids or not l['id'].startswith(parent+'.'):fail('unique leaf ids must identify parent')
            if not l.get('expected') or l.get('method') not in METHODS:fail('missing expected result or evidence method')
            ids.add(l['id']);leaves[l['id']]=l
    expanded=copy.deepcopy(rubric)
    for d in expanded['dimensions']:
        cs=[]
        for c in d['criteria']:
            if c['id'] not in applicable:cs.append(c);continue
            for l in mapping[c['id']]:cs.append(dict(id=l['id'],weight=l['weight'],criterion=l['expected']))
        d['criteria']=cs
    new_profile=copy.deepcopy(profile);new_profile['applicable']=list(leaves)
    return expanded,new_profile,leaves

def normalize(review,leaves,case):
    r=copy.deepcopy(review)
    if r.get('task_id')!=case['task_id']:fail('observation belongs to another task')
    if not set(r.get('criteria',{}))<=set(leaves):fail('unknown leaf')
    blocked=[]
    for k,ob in r.get('criteria',{}).items():
        st=ob.get('status')
        if st=='blocked':
            if not ob.get('evidence'):fail('blocked reason required')
            blocked.append({'leaf':k,'reason':ob['evidence']})
            ob['status']='untested'
        elif st=='partial':fail('atomic leaf must be pass/fail/untested/blocked; split tests before comparing outputs')
        elif st in ('pass','fail'):
            if ob.get('method')!=leaves[k]['method'] or ob.get('level') not in METHODS[leaves[k]['method']]:fail('wrong evidence method or level for '+k)
            if not ob.get('evidence'):fail('missing evidence')
    return r,blocked

def tree_score(rubric,profile,case,review):
    rr,pp,leaves=expand(rubric,profile,case);r,blocked=normalize(review,leaves,case)
    result=score(rr,pp,r)
    result['blocked_leaves']=blocked
    result['leaf_results']=[{'id':k,'weight':l['weight'],'method':l['method'],'expected':l['expected'],'status':review.get('criteria',{}).get(k,{}).get('status','untested'),'evidence':review.get('criteria',{}).get(k,{}).get('evidence')} for k,l in leaves.items()]
    result['visual_mode']=case['visual_mode'];result['task_id']=case['task_id']
    result['parent_results']={}
    for parent,ls in case['leaves'].items():
        statuses=[r.get('criteria',{}).get(l['id'],{}).get('status','untested') for l in ls]
        result['parent_results'][parent]={'earned':sum(l['weight'] for l,st in zip(ls,statuses) if st=='pass'),'tested':sum(l['weight'] for l,st in zip(ls,statuses) if st in ('pass','fail')),'possible':sum(l['weight'] for l in ls)}
    return result

def tree_group(rubric,profile,case,attempts):
    rr,pp,leaves=expand(rubric,profile,case);arr=[]
    for a in attempts:
        if a['task_id']!=case['task_id']:fail('case mismatch')
        x=copy.deepcopy(a);x['review'],_=normalize(x['review'],leaves,case);arr.append(x)
    result=aggregate(rr,pp,arr)
    result['attempt_results']=[tree_score(rubric,profile,case,a['review']) for a in attempts]
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('profile');p.add_argument('case');p.add_argument('review');p.add_argument('--group',action='store_true');a=p.parse_args();r=load(Path(__file__).parent/'rubric.json')
    print(json.dumps((tree_group if a.group else tree_score)(r,load(a.profile),load(a.case),load(a.review)),ensure_ascii=False,indent=2))
