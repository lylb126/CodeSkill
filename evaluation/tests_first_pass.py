import copy, json, subprocess, sys, tempfile, unittest
from pathlib import Path
from first_pass import evaluate, summarize

ROOT=Path(__file__).parent
EXAMPLE=json.loads((ROOT/'first-pass-example.json').read_text())[0]

class FirstPass(unittest.TestCase):
    def setUp(self):self.r=copy.deepcopy(EXAMPLE)
    def test_total_cost_before_qualified_and_distinct_interventions(self):
        v=evaluate(self.r)
        self.assertEqual(v['first_attempt'],'failed')
        self.assertEqual(v['first_qualified_attempt'],2)
        self.assertEqual(v['usage_to_first_qualified']['input_tokens'],1400)
        self.assertEqual(v['usage_to_first_qualified']['uncached_input_tokens'],600)
        self.assertEqual(v['usage_to_first_qualified']['output_tokens'],300)
        self.assertEqual(v['usage_to_first_qualified']['tool_calls'],5)
        self.assertEqual(v['to_first_qualified_ms'],16000)
        self.assertEqual(v['avoidable_gaps_until_qualified'],1)
        self.assertEqual(v['other_interventions_observed']['authorization'],1)
    def test_repeated_issue_counted_once_but_rounds_separate(self):
        e=self.r['interventions'][0].copy();e['message_id']='m3';self.r['interventions'].append(e)
        v=evaluate(self.r)
        self.assertEqual(v['avoidable_gaps_until_qualified'],1)
        self.assertEqual(v['avoidable_message_rounds_observed'],2)
    def test_one_message_two_gaps(self):
        e=self.r['interventions'][0].copy();e['issue_id']='second';self.r['interventions'].append(e)
        v=evaluate(self.r)
        self.assertEqual(v['avoidable_gaps_until_qualified'],2)
        self.assertEqual(v['avoidable_message_rounds_observed'],1)
    def test_preference_authorization_environment_not_avoidable(self):
        self.r['interventions'][0]['kind']='environment'
        self.assertEqual(evaluate(self.r)['avoidable_gaps_until_qualified'],0)
    def test_unknown_usage_not_zero(self):
        self.r['attempts'][0]['usage']=None
        self.assertIsNone(evaluate(self.r)['usage_to_first_qualified']['input_tokens'])
    def test_unknown_interventions_not_zero(self):
        self.r['interventions_complete']=False
        self.assertEqual(evaluate(self.r)['avoidable_gaps_observed'],1)
        self.assertIsNone(evaluate(self.r)['avoidable_gaps_until_qualified'])
    def test_unknown_classification_not_claimed_precision(self):
        self.r['interventions'][0]['kind']='unknown'
        self.assertIsNone(evaluate(self.r)['avoidable_gaps_until_qualified'])
    def test_unqualified_has_spent_cost_not_cost_to_pass(self):
        self.r['attempts'][1]['outcome']='unknown'
        v=evaluate(self.r)
        self.assertEqual(v['usage_spent']['input_tokens'],1400)
        self.assertIsNone(v['usage_to_first_qualified'])
        self.assertIsNone(v['to_first_qualified_ms'])
    def test_first_delivery_excludes_environment_block(self):
        self.r['attempts'][0]['outcome']='blocked'
        v=evaluate(self.r)
        self.assertEqual(v['first_attempt'],'qualified')
        self.assertEqual(v['blocked_attempts'],1)
        self.assertEqual(v['rework_attempts_before_qualified'],0)
        self.assertEqual(v['usage_to_first_qualified']['input_tokens'],1400)
    def test_post_qualified_cost_separate(self):
        a=copy.deepcopy(self.r['attempts'][0]);a.update(id='a3',start_ms=18000,end_ms=19000);self.r['attempts'].append(a)
        v=evaluate(self.r)
        self.assertEqual(v['usage_spent']['input_tokens'],2400)
        self.assertEqual(v['usage_to_first_qualified']['input_tokens'],1400)
    def test_concurrency_must_aggregate_once(self):
        self.r['attempts'][1]['start_ms']=1
        with self.assertRaises(ValueError):evaluate(self.r)
    def test_duplicate_interventions_rejected(self):
        self.r['interventions'].append(self.r['interventions'][0])
        with self.assertRaises(ValueError):evaluate(self.r)
    def test_invalid_cached_input_rejected(self):
        self.r['attempts'][0]['usage']['cached_input_tokens']=1001
        with self.assertRaises(ValueError):evaluate(self.r)
    def test_unknown_first_delivery_kept_visible(self):
        r2=copy.deepcopy(self.r);r2['run_id']='second';r2['attempts'][0]['outcome']='unknown'
        row=summarize([self.r,r2])['groups'][0]
        self.assertEqual((row['first_fail_verified'],row['first_unknown']),(1,1))
        self.assertEqual(row['first_pass_rate_among_observed'],0)
    def test_profiles_not_mixed(self):
        r2=copy.deepcopy(self.r);r2['run_id']='second';r2['protocol_id']='different'
        self.assertEqual(len(summarize([self.r,r2])['groups']),2)
    def test_cli_example(self):
        r=subprocess.run([sys.executable,str(ROOT/'first_pass.py'),str(ROOT/'first-pass-example.json')],capture_output=True,text=True)
        self.assertEqual(r.returncode,0)
        self.assertEqual(json.loads(r.stdout)['runs'][0]['first_qualified_attempt'],2)

if __name__=='__main__':unittest.main(verbosity=2)
