"""Regression tests for structural gate; synthetic fixtures, not visual scores."""
import unittest
import tempfile
from pathlib import Path
from validate_design import validate, verify_animatic_file

def dims():
    return {
        "story_continuity": {"status":"pass","evidence":"0–4 s question and action; 4–8 s result"},
        "pacing_budget": {"status":"pass","evidence":"8 s selected, no purposeless waiting"},
        "video_language": {"status":"pass","evidence":"object/action continuity across the cut"},
        "speech_visual_design": {"status":"pass","evidence":"speech and visual beats aligned by trial"}
    }

def shot(i, start, end):
    return {
        "id":str(i),"start_frame":start,"end_frame_exclusive":end,
        "purpose":"show user intent" if i==1 else "show resulting state",
        "new_information":"selection" if i==1 else "matching result",
        "visual_evidence":"cursor selects filter" if i==1 else "filtered records",
        "link_from_previous":"opening problem" if i==1 else "same filter state",
        "motivation_to_next":"preview expected result" if i==1 else "conclusion",
        "segments":[{"start_frame":start,"end_frame_exclusive":end,"kind":"progress",
                     "purpose":"show cause/result","observable_change":"visible records update",
                     "hold_justification":"","long_hold_review":"","long_hold_evidence":""}]
    }

def good():
    return {"fps":30,"duration_seconds":8,"shots":[shot(1,0,120),shot(2,120,240)]},{
        "profile":{"max_duration_seconds":9,"long_hold_review_frames":45,"long_progress_review_frames":120,"threshold_rationale":"short demo test fixture","planned_audio":"speech"},
        "plan":dims(),"animatic":{"artifact":"synthetic-fixture.mp4","duration_seconds":8,"continuous_playback_observed":True,"reviewer":"fixture",**dims()}
    }

class GateTests(unittest.TestCase):
    def setUp(self):
        self.book,self.gate=good()
    def blocked(self, needle, stage="production"):
        self.assertTrue(any(needle in e for e in validate(self.book,self.gate,stage)))
    def test_valid_design(self):
        self.assertEqual(validate(self.book,self.gate,"production"),[])
    def test_plan_does_not_require_animatic(self):
        self.gate["animatic"]={}
        self.assertEqual(validate(self.book,self.gate,"plan"),[])
        self.blocked("animatic missing")
    def test_unconnected_content(self):
        self.book["shots"][1]["link_from_previous"]=""
        self.blocked("missing link_from_previous","plan")
    def test_dead_time(self):
        self.book["shots"][0]["segments"][0]["kind"]="idle"
        self.blocked("idle/decorative-only","plan")
    def test_overlong_action_without_comparison(self):
        self.gate["profile"]["long_progress_review_frames"]=60
        self.blocked("long action/transition not reviewed","plan")
    def test_deliberate_long_action_with_comparison(self):
        self.gate["profile"]["long_progress_review_frames"]=60
        for shot in self.book["shots"]:
            shot["segments"][0].update(long_progress_review="pass",long_progress_evidence="shorter alternative obscures meaningful state change")
        self.assertEqual(validate(self.book,self.gate,"plan"),[])
    def test_hold_without_reason(self):
        self.book["shots"][0]["segments"][0]["kind"]="hold"
        self.blocked("no reading/meaning/emotion reason","plan")
    def test_long_reading_hold_with_justification(self):
        s=self.book["shots"][0]["segments"][0]
        s.update(kind="hold",hold_justification="read evidence",long_hold_review="pass",long_hold_evidence="reading tested in fixture")
        self.assertEqual(validate(self.book,self.gate,"production"),[])
    def test_long_hold_unreviewed(self):
        s=self.book["shots"][0]["segments"][0]
        s.update(kind="hold",hold_justification="read evidence")
        self.blocked("long hold not reviewed","plan")
    def test_ppt_design_rejected(self):
        self.gate["plan"]["video_language"]={"status":"fail","evidence":"unrelated screen cards pan/zoom only"}
        self.blocked("plan: video_language","plan")
    def test_ppt_preview_rejected_even_if_plan_passed(self):
        self.gate["animatic"]["video_language"]={"status":"fail","evidence":"no visible cause/result"}
        self.blocked("animatic: video_language")
    def test_keyframes_do_not_establish_continuity(self):
        self.gate["animatic"]["continuous_playback_observed"]=False
        self.blocked("continuous playback not observed")
    def test_timeline_gap(self):
        self.book["shots"][1]["segments"][0]["start_frame"]=125
        self.blocked("gap/overlap","plan")
    def test_over_budget(self):
        self.gate["profile"]["max_duration_seconds"]=7
        self.blocked("duration over cap","plan")
    def test_audio_unobserved(self):
        self.gate["animatic"]["speech_visual_design"]={"status":"unreviewed","evidence":""}
        self.blocked("animatic: speech_visual_design")
    def test_silent_video_valid(self):
        self.gate["profile"]["planned_audio"]="none"
        for section in ("plan","animatic"):
            self.gate[section]["speech_visual_design"]={"status":"not_applicable","evidence":"silent by design"}
        self.assertEqual(validate(self.book,self.gate,"production"),[])
    def test_lying_pass_without_evidence(self):
        self.gate["plan"]["story_continuity"]["evidence"]=""
        self.blocked("plan: story_continuity","plan")
    def test_intro_outro_not_automatically_invalid(self):
        self.book["shots"][0]["link_from_previous"]="opening endpoint"
        self.book["shots"][-1]["motivation_to_next"]="closing endpoint"
        self.assertEqual(validate(self.book,self.gate,"production"),[])
    def test_missing_rendered_animatic_blocked(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIn("animatic file missing or empty",verify_animatic_file(Path(tmp)/"gate.json",self.gate,self.book))
    def test_speedup_cannot_mask_duration_difference(self):
        self.gate["animatic"]["duration_seconds"]=6.5
        self.blocked("animatic duration not aligned")

if __name__=="__main__":
    unittest.main(verbosity=2)
