"""Synthetic business and acceptance evidence; no production or live model calls."""
import copy
import importlib.util
import json
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
SPEC=importlib.util.spec_from_file_location('gov15',ROOT/'codeskill-workflow/check.py')
G=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(G)
BASE=json.loads((ROOT/'codeskill-workflow/example.json').read_text())

# Independent synthetic object set: two devices per identity, names may collide,
# nonurgent objects and arrivals after the frozen confirmation must survive.
EVENTS=[
    {'id':'e1','person':'p1','name':'Same','device':'d1','kind':'urgent'},
    {'id':'e2','person':'p1','name':'Same','device':'d2','kind':'urgent'},
    {'id':'e3','person':'p2','name':'Same','device':'d3','kind':'urgent'},
    {'id':'e4','person':'p1','name':'Same','device':'d1','kind':'normal'},
    {'id':'late','person':'p1','name':'Same','device':'d2','kind':'urgent'},
]
EXPECTED={
    'positive':{
        'page-a':{'object_ids':['e1','e2'], 'group_count':1,'eligible':['e1','e2']},
        'page-b':{'object_ids':['e1','e2'], 'group_count':1,'remaining':['e3','e4','late']},
    },
    'negative':{
        'page-a':{'object_ids':['e1','e2'], 'group_count':1,'eligible':[]},
        'page-b':{'object_ids':['e1','e2'], 'group_count':1,'remaining':['e1','e2','e3','e4','late']},
    },
}
def actual(kind, fault=None):
    candidate = [e for e in EVENTS if e['person']=='p1' and e['kind']=='urgent' and e['id']!='late']
    selected = sorted(e['id'] for e in candidate)
    eligible = selected if kind=='positive' else []
    remaining = sorted(e['id'] for e in EVENTS if e['id'] not in eligible)
    views = {
        'page-a':{'object_ids':selected,'group_count':len({e['person'] for e in candidate}),'eligible':eligible},
        'page-b':{'object_ids':selected,'group_count':len({e['person'] for e in candidate}),'remaining':remaining},
    }
    if fault=='same_count_wrong_identity':
        views['page-b']['object_ids']=['e1','e3']
    elif fault=='unmerged':
        views['page-b']['group_count']=len(selected)
    elif fault=='late_cleared':
        views['page-b']['remaining']=[x for x in remaining if x!='late']
    elif fault=='normal_cleared':
        views['page-b']['remaining']=[x for x in remaining if x!='e4']
    elif fault=='unauthorized' and kind=='negative':
        views['page-b']['remaining']=[x for x in remaining if x!='e1']
    return views

def journey(fault=None):
    d=copy.deepcopy(BASE)
    d['level']=3
    d['inventory'][0]['effects'].append('semantic')
    d['release']['acceptance'][0]['checks'].extend(dict(name=n,status='passed',revision='candidate-2',evidence='synthetic checked') for n in ('semantic','functional'))
    d['cross_entry']={'applicability':'related','cases':[
        {'id':kind,'kind':kind,'dataset':'fixture-frozen-'+kind,'source':'fixed independent synthetic expected oracle','expected':copy.deepcopy(EXPECTED[kind])}
        for kind in ('positive','negative')]}
    d['release']['journey_results']=[
        {'case':kind,'target':target,'dataset':'fixture-frozen-'+kind,'revision':'candidate-2','actual':value,'evidence':'synthetic fixture run'}
        for kind in ('positive','negative') for target,value in actual(kind,fault).items()]
    return d

def whole():
    d=copy.deepcopy(BASE)
    a=d['inventory'][0]
    a.update(visual_scope='whole',scope_evidence='full page optimization',route='/overview',review_viewport=[1280,720])
    for name in sorted(G.WHOLE_CHECKS):
        d['release']['acceptance'][0]['checks'].append(dict(name=name,status='passed',revision='candidate-2',evidence='synthetic measured state',route='/overview',viewport=[1280,720],state=name))
    return d


class Evidence(unittest.TestCase):
    def check(self,d,stage='release'):
        return G.check_delivery(d,stage)['status']

    def test_cross_entry_valid(self):
        for stage in ('plan','merge','audit','release','delivered'):
            self.assertEqual(self.check(journey(),stage),'PASS')

    def test_equal_count_wrong_objects(self):
        self.assertEqual(self.check(journey('same_count_wrong_identity')),'BLOCKED')

    def test_one_entry_still_unmerged(self):
        self.assertEqual(self.check(journey('unmerged')),'BLOCKED')

    def test_late_arrival_removed(self):
        self.assertEqual(self.check(journey('late_cleared')),'BLOCKED')

    def test_unrelated_normal_removed(self):
        self.assertEqual(self.check(journey('normal_cleared')),'BLOCKED')

    def test_unauthorized_result(self):
        self.assertEqual(self.check(journey('unauthorized')),'BLOCKED')

    def test_missing_cross_assessment(self):
        d=journey();del d['cross_entry']
        self.assertEqual(self.check(d,'plan'),'BLOCKED')

    def test_missing_result(self):
        d=journey();d['release']['journey_results'].pop()
        self.assertEqual(self.check(d),'BLOCKED')

    def test_wrong_dataset(self):
        d=journey();d['release']['journey_results'][0]['dataset']='other'
        self.assertEqual(self.check(d),'BLOCKED')

    def test_wrong_journey_revision(self):
        d=journey();d['release']['journey_results'][0]['revision']='old'
        self.assertEqual(self.check(d),'BLOCKED')

    def test_missing_negative(self):
        d=journey();d['cross_entry']['cases'].pop()
        self.assertEqual(self.check(d,'plan'),'BLOCKED')

    def test_count_alone_insufficient(self):
        d=journey();d['cross_entry']['cases'][0]['expected']['page-a']={'group_count':1}
        self.assertEqual(self.check(d,'plan'),'BLOCKED')

    def test_partial_related_release_not_silent(self):
        d=journey();d['release']['changes'].pop(d['release']['included'].pop());d['release']['acceptance'].pop()
        d['release']['excluded']=[{'target':'page-b','reason':'deferred','approval':'approved partial'}]
        d['release']['journey_results']=[r for r in d['release']['journey_results'] if r['target']=='page-a']
        self.assertEqual(self.check(d),'BLOCKED')

    def test_full_page_candidate_audit_not_release(self):
        d=whole();del d['release']['components'];del d['release']['changes'];del d['deployment']
        self.assertEqual(self.check(d,'audit'),'PASS')
        self.assertEqual(self.check(d,'release'),'BLOCKED')

    def test_missing_full_window_review(self):
        d=whole();d['release']['acceptance'][0]['checks']=[x for x in d['release']['acceptance'][0]['checks'] if x['name']!='full-viewport']
        self.assertEqual(self.check(d,'audit'),'BLOCKED')

    def test_wrong_page_or_crop_viewport(self):
        for field,value in [('route','/other'),('viewport',[440,720])]:
            d=whole()
            c=next(x for x in d['release']['acceptance'][0]['checks'] if x['name']=='full-viewport')
            c[field]=value
            self.assertEqual(self.check(d,'audit'),'BLOCKED')

    def test_missing_open_state(self):
        d=whole();d['release']['acceptance'][0]['checks']=[x for x in d['release']['acceptance'][0]['checks'] if x['name']!='overlay-open']
        self.assertEqual(self.check(d,'audit'),'BLOCKED')

    def test_justified_not_applicable(self):
        d=whole();c=next(x for x in d['release']['acceptance'][0]['checks'] if x['name']=='overlay-open')
        c.update(status='not_applicable',reason='synthetic route has no overlay',evidence='fixture route inventory')
        self.assertEqual(self.check(d,'audit'),'PASS')
        del c['reason']
        self.assertEqual(self.check(d,'audit'),'BLOCKED')

    def test_visual_inspection_cannot_mark_brand_na(self):
        d=whole();c=next(x for x in d['release']['acceptance'][0]['checks'] if x['name']=='brand')
        c.update(status='not_applicable',reason='unknown')
        self.assertEqual(self.check(d,'audit'),'BLOCKED')

    def test_scope_missing_visual_review(self):
        d=whole();del d['inventory'][0]['visual_scope']
        self.assertEqual(self.check(d,'plan'),'BLOCKED')

    def test_release_missing_user_visible_changes(self):
        d=copy.deepcopy(BASE);del d['release']['changes']['page-b']
        self.assertEqual(self.check(d),'BLOCKED')

    def test_missing_backend_boundary(self):
        d=copy.deepcopy(BASE);d['release']['components'].pop()
        self.assertEqual(self.check(d),'BLOCKED')

    def test_candidate_not_deployment(self):
        d=copy.deepcopy(BASE);del d['deployment']
        self.assertEqual(self.check(d),'PASS')
        self.assertEqual(self.check(d,'delivered'),'BLOCKED')

    def test_actual_scope_differs(self):
        d=copy.deepcopy(BASE);d['deployment']['included'].pop()
        self.assertEqual(self.check(d,'delivered'),'BLOCKED')

    def test_actual_version_differs(self):
        d=copy.deepcopy(BASE);d['deployment']['components'][0]['version']='old'
        self.assertEqual(self.check(d,'delivered'),'BLOCKED')

    def test_static_artifacts_not_verified_backend(self):
        d=copy.deepcopy(BASE);d['deployment']['components'][1]['status']='unverified'
        self.assertEqual(self.check(d,'delivered'),'BLOCKED')  # still claiming E2E is verified
        d['deployment']['capabilities'][0]['status']='unverified'
        self.assertEqual(self.check(d,'delivered'),'PARTIAL')

    def test_undeclared_capability_cannot_disappear(self):
        d=copy.deepcopy(BASE);d['deployment']['capabilities']=[]
        self.assertEqual(self.check(d,'delivered'),'BLOCKED')

if __name__=='__main__':unittest.main(verbosity=2)
