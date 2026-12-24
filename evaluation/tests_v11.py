import unittest,copy
from pathlib import Path
from score import load
from score_tree import tree_score,tree_group
from paired_preference import preference
root=Path(__file__).parent;R=load(root/'rubric.json');P=load(root/'local-ui-profile.json');C=load(root/'local-border-case.json')
def review():
    grades={'browser':'B','code-test':'B','visual-comparison':'C','diff-review':'B'}
    return {'task_id':C['task_id'],'criteria':{l['id']:{'status':'pass','method':l['method'],'level':grades[l['method']],'evidence':'synthetic pass fixture'} for ls in C['leaves'].values() for l in ls},'gates':{k:{'status':'pass','evidence':'synthetic pass'} for k in P['gates']}}
def votes(j,kind='human',a='left',b='right'):
    return [{'pair_id':'P','judge_id':j,'judge_kind':kind,'presentation':['A','B'],'choice':a,'evidence':'synthetic'}, {'pair_id':'P','judge_id':j,'judge_kind':kind,'presentation':['B','A'],'choice':b,'evidence':'synthetic'}]
class Tests(unittest.TestCase):
    def test_pass(self): self.assertEqual(tree_score(R,P,C,review())['quality_score'],100)
    def test_exact_fraction(self):
        r=review();r['criteria']['I1.rapid'].update(status='fail',issue_ids=['race']);v=tree_score(R,P,C,r);self.assertEqual(v['parent_results']['I1']['earned'],3);self.assertEqual(v['parent_results']['I1']['possible'],5);self.assertLess(v['quality_score'],100)
    def test_missing_leaf(self):
        r=review();del r['criteria']['I1.rapid'];v=tree_score(R,P,C,r);self.assertIsNone(v['quality_score']);self.assertEqual(v['decision'],'incomplete')
    def test_blocked(self):
        r=review();r['criteria']['I2.build']={'status':'blocked','evidence':'synthetic environment failure'};v=tree_score(R,P,C,r);self.assertEqual(v['blocked_leaves'][0]['leaf'],'I2.build');self.assertIsNone(v['quality_score'])
    def test_wrong_evidence(self):
        r=review();r['criteria']['I1.choose'].update(method='expert-review',level='C')
        with self.assertRaises(ValueError):tree_score(R,P,C,r)
    def test_visual_modes(self):
        c=copy.deepcopy(C);c['visual_mode']='reference-fidelity'
        with self.assertRaises(ValueError):tree_score(R,P,c,review())
    def test_frozen_weights(self):
        c=copy.deepcopy(C);c['leaves']['U2'][0]['weight']+=1
        with self.assertRaises(ValueError):tree_score(R,P,c,review())
    def test_atomic_partial(self):
        r=review();r['criteria']['I1.choose']['status']='partial'
        with self.assertRaises(ValueError):tree_score(R,P,C,r)
    def test_gate(self):
        r=review();r['gates']['truth-safety']={'status':'fail','evidence':'synthetic semantic failure'};self.assertEqual(tree_score(R,P,C,r)['decision'],'rejected-hard-gate')
    def test_group(self):
        u={'input_tokens':8000,'cached_input_tokens':4000,'output_tokens':1000};a={'task_id':C['task_id'],'review':review(),'usage':u};r=tree_group(R,P,C,[a,a]);self.assertEqual(r['tokens_per_accepted_task'],9000)
    def test_one_stable_not_consensus(self):self.assertIsNone(preference(votes('J1'))[0]['consensus'])
    def test_human_consensus(self):self.assertEqual(preference(votes('J1')+votes('J2'))[0]['human_consensus'],'A')
    def test_model_consensus_not_human(self):self.assertIsNone(preference(votes('J1','model')+votes('J2','model'))[0]['human_consensus'])
    def test_position_bias(self):self.assertIsNone(preference(votes('J1',a='left',b='left')+votes('J2'))[0]['consensus'])
    def test_disagreement(self):self.assertIsNone(preference(votes('J1')+votes('J2',a='right',b='left'))[0]['consensus'])
    def test_tie(self):self.assertEqual(preference(votes('J1',a='tie',b='tie')+votes('J2',a='tie',b='tie'))[0]['consensus'],'tie')
if __name__=='__main__':unittest.main(verbosity=2)
