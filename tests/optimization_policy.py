"""Policy truth table with labeled inputs; no model or subjective scoring here."""
import unittest,json
from pathlib import Path

def route(kind, *, explicit_scope=False, delegated=False, actual_findings=0, change_scope_known=True, observable=True):
    if kind=='backend': return {'audit':False,'ask':False,'implement':False}
    if kind=='new-draft': return {'audit':True,'ask':False,'implement':False}
    if kind=='audit-only': return {'audit':True,'ask':False,'implement':False}
    assert kind in ('optimize','specific')
    if not observable: return {'audit':True,'ask':True,'implement':False}
    if kind=='specific' and explicit_scope and change_scope_known:
        return {'audit':True,'ask':False,'implement':True}
    if not actual_findings:
        return {'audit':True,'ask':False,'implement':False}
    if delegated and explicit_scope and change_scope_known:
        return {'audit':True,'ask':False,'implement':True}
    return {'audit':True,'ask':True,'implement':False}

class Tests(unittest.TestCase):
    def test_generic(self): self.assertEqual(route('optimize',actual_findings=3),{'audit':True,'ask':True,'implement':False})
    def test_healthy(self): self.assertEqual(route('optimize',actual_findings=0),{'audit':True,'ask':False,'implement':False})
    def test_unobservable(self): self.assertTrue(route('optimize',observable=False)['ask']);self.assertFalse(route('optimize',observable=False)['implement'])
    def test_specific(self): self.assertTrue(route('specific',explicit_scope=True)['implement'])
    def test_unknown_scope(self): self.assertFalse(route('specific',explicit_scope=True,change_scope_known=False,actual_findings=1)['implement'])
    def test_audit_only(self): self.assertFalse(route('audit-only',actual_findings=3,delegated=True)['implement'])
    def test_delegated(self): self.assertTrue(route('optimize',explicit_scope=True,delegated=True,actual_findings=2)['implement'])
    def test_unbounded_delegation(self): self.assertTrue(route('optimize',delegated=True,actual_findings=2)['ask'])
    def test_backend(self): self.assertFalse(route('backend')['audit'])
    def test_draft(self): self.assertTrue(route('new-draft')['audit']);self.assertFalse(route('new-draft')['implement'])
    def test_cases(self):
        data=json.loads((Path(__file__).parent/'optimization_cases.json').read_text())
        self.assertEqual(len(data),8);self.assertTrue(all(c['must'] for c in data))
if __name__=='__main__':unittest.main(verbosity=2)
