import unittest,copy
from pathlib import Path
from score import load, score, aggregate
R=load(Path(__file__).parent/'rubric.json');P=load(Path(__file__).parent/'full-implementation-profile.json')
def complete():
    return {'criteria':{k:{'status':'pass','level':'B','evidence':'synthetic exact test passed'} for k in P['applicable']},'gates':{k:{'status':'pass','evidence':'synthetic gate passed'} for k in P['gates']}}
def a(review,u=8000,c=0,o=1000):return {'task_id':'fixture','review':review,'usage':{'input_tokens':u,'cached_input_tokens':c,'output_tokens':o}}
class ScoreTests(unittest.TestCase):
    def test_perfect(self):self.assertEqual(score(R,P,complete())['quality_score'],100)
    def test_hard_failure(self):
        r=complete();r['gates']['truth-safety']={'status':'fail','evidence':'synthetic wrong status'};z=score(R,P,r);self.assertEqual(z['quality_score'],100);self.assertEqual(z['decision'],'rejected-hard-gate')
    def test_uncertain(self):
        r=complete();del r['criteria']['B1'];z=score(R,P,r);self.assertEqual(z['quality_score'],None);self.assertEqual(z['score_range'],[85,100]);self.assertEqual(z['decision'],'incomplete')
    def test_unknown_gate(self):
        r=complete();del r['gates']['truth-safety'];self.assertEqual(score(R,P,r)['decision'],'incomplete')
    def test_low_quality(self):
        r=complete();r['criteria']['B1'].update(status='fail',issue_ids=['B1-defect']);r['criteria']['B2'].update(status='partial',issue_ids=['B2-defect']);self.assertEqual(score(R,P,r)['decision'],'rejected-quality')
    def test_duplicate_failure(self):
        r=complete();r['criteria']['B1'].update(status='fail',issue_ids=['shared']);r['criteria']['S1'].update(status='fail',issue_ids=['shared'])
        with self.assertRaises(ValueError):score(R,P,r)
    def test_cached_not_double(self):
        z=aggregate(R,P,[a(complete(),8000,6000,1000)]);self.assertEqual(z['tokens_per_accepted_task'],9000)
    def test_include_failed_usage(self):
        r=complete();r['gates']['truth-safety']={'status':'fail','evidence':'synthetic fail'};z=aggregate(R,P,[a(complete(),5000,0,1000),a(r,5000,0,1000)]);self.assertEqual(z['tokens_per_accepted_task'],12000)
    def test_missing_usage(self):
        b=a(complete());b['usage']=None;z=aggregate(R,P,[a(complete()),b]);self.assertIsNone(z['tokens_per_accepted_task'])
    def test_no_accepted(self):
        r=complete();r['gates']['truth-safety']={'status':'fail','evidence':'synthetic fail'};self.assertIsNone(aggregate(R,P,[a(r)])['tokens_per_accepted_task'])
    def test_design_predeclare_excluded(self):
        q=load(Path(__file__).parent/'design-only-profile.json');r=complete()
        for k in q['excluded']:del r['criteria'][k]
        z=score(R,q,r);self.assertEqual(z['applicable_weight'],90);self.assertEqual(z['quality_score'],100)
    def test_cannot_skip_posthoc(self):
        q=copy.deepcopy(P);q['applicable'].remove('B1')
        with self.assertRaises(ValueError): score(R,q,complete())
if __name__=='__main__':unittest.main(verbosity=2)
