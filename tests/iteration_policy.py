"""Executable reference truth table for expected policy. No AI or repo scanner.
Inputs are evidence labels supplied by the caller, not inferred facts about a codebase.
Not automatically loaded by UI/UX Skills; use in evaluation only."""
import unittest

def plan(*,experience_affected=True, scope='local', scope_known=True, task_changed=False,
         direction_changed=False, critical=False, restore=False, contract_delta=False,
         approved=False, verified=False, phase='implementation', shared_visual=False,
         component_changed=False):
    # A UI-invisible change might still alter UX; actual task semantics outrank file type.
    if not scope_known:
        level='unknown'
    elif not experience_affected and not task_changed and not shared_visual and not direction_changed:
        level=0
    else:
        level={'local':1,'page':2,'journey':3,'shared':4}[scope]
        if shared_visual: level=4
        elif task_changed: level=max(2,level)
    checks=set()
    if level==0:
        checks.add('business')
        if critical: checks.add('critical-positive-negative')
    elif level=='unknown':
        checks.add('trace-then-classify')
    else:
        checks.add('affected-render')
        if component_changed or level==4: checks.add('component-states')
        if level>=2: checks.add('affected-page')
        if level==3 or (level==4 and task_changed): checks.add('journey')
        if level==4: checks.add('consumer-regression')
        if critical: checks.add('critical-positive-negative')
    review=level not in (0,'unknown') and (task_changed or direction_changed)
    confirm=direction_changed
    # Only accepted, verified and actual changed durable contracts promote to baseline.
    writeback=bool(level not in (0,'unknown') and not restore and contract_delta and approved and verified and phase=='implementation')
    return dict(level=level,checks=checks,ux_review=review,confirm_direction=confirm,writeback=writeback)

class TestIterationPolicy(unittest.TestCase):
    def test_backend_no_ui(self):
        x=plan(experience_affected=False);self.assertEqual(x['level'],0);self.assertEqual(x['checks'],{'business'});self.assertIn('critical-positive-negative',plan(experience_affected=False,critical=True)['checks'])
    def test_local_border_restore(self):
        x=plan(restore=True,contract_delta=True,approved=True,verified=True);self.assertEqual(x['level'],1);self.assertFalse(x['writeback']);self.assertFalse(x['ux_review'])
    def test_shared_border_same_task(self):
        x=plan(scope='shared',shared_visual=True,component_changed=True,restore=True);self.assertEqual(x['level'],4);self.assertIn('consumer-regression',x['checks']);self.assertFalse(x['ux_review'])
    def test_server_changes_user_task(self):
        x=plan(experience_affected=False,task_changed=True,scope='page');self.assertEqual(x['level'],2);self.assertTrue(x['ux_review'])
    def test_new_page_inherits_direction(self):
        x=plan(scope='page',task_changed=True,approved=True);self.assertEqual(x['level'],2);self.assertTrue(x['ux_review']);self.assertFalse(x['confirm_direction'])
    def test_new_direction(self):
        x=plan(scope='page',direction_changed=True);self.assertTrue(x['confirm_direction']);self.assertFalse(x['writeback'])
    def test_sos_journey(self):
        x=plan(scope='journey',task_changed=True,critical=True);self.assertEqual(x['level'],3);self.assertIn('journey',x['checks']);self.assertIn('critical-positive-negative',x['checks'])
    def test_risk_single_page(self):
        x=plan(scope='local',critical=True,component_changed=True);self.assertEqual(x['level'],1);self.assertIn('critical-positive-negative',x['checks'])
    def test_shared_event_semantic(self):
        x=plan(scope='shared',task_changed=True,critical=True);self.assertEqual(x['level'],4);self.assertTrue({'journey','consumer-regression','critical-positive-negative'}<=x['checks'])
    def test_unknown_not_local(self):
        x=plan(scope_known=False,approved=True,verified=True,contract_delta=True);self.assertEqual(x['level'],'unknown');self.assertEqual(plan(experience_affected=False,scope_known=False)['level'],'unknown');self.assertFalse(x['writeback'])
    def test_pending_and_unapproved(self):
        for kwargs in ({'approved':False,'verified':True},{'approved':True,'verified':False},{'approved':True,'verified':True,'phase':'design'}):
            self.assertFalse(plan(scope='page',contract_delta=True,**kwargs)['writeback'])
    def test_durable_delta(self):
        self.assertTrue(plan(scope='local',contract_delta=True,approved=True,verified=True)['writeback'])
        self.assertTrue(plan(scope='page',contract_delta=True,approved=True,verified=True)['writeback'])
        self.assertFalse(plan(scope='page',contract_delta=False,approved=True,verified=True)['writeback'])
if __name__=='__main__':unittest.main(verbosity=2)
