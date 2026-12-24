"""Synthetic execution-governance regression; not actual model compliance."""
import copy
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("gov", ROOT/"codeskill-workflow/check.py")
G = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(G)
EXAMPLE = json.loads((ROOT/"codeskill-workflow/example.json").read_text())
CANON = G.managed_block((ROOT/"AGENTS.md").read_text())
LEGACY = (ROOT/"codeskill-workflow/routing-v113.txt").read_text()


class Governance(unittest.TestCase):
    def setUp(self):
        self.d = copy.deepcopy(EXAMPLE)

    def status(self, stage="release"):
        return G.check_delivery(self.d, stage)["status"]

    def test_skill_change_scope_only_three_layout_and_interaction_refs(self):
        with zipfile.ZipFile(ROOT/"benchmarks/versions/UI-UX-Skill-V1.13-Test.zip") as z:
            expected = {n.removeprefix("UI-Skill-V1.13/"): z.read(n) for n in z.namelist() if "/.agents/skills/" in n and not n.endswith("/")}
        actual = {p.relative_to(ROOT).as_posix(): p.read_bytes() for n in G.NAMES for p in (ROOT/".agents/skills"/n).rglob("*") if p.is_file()}
        self.assertEqual(set(actual), set(expected))
        changed={key for key in actual if actual[key]!=expected[key]}
        self.assertEqual(changed, {".agents/skills/ui-design/references/interaction.md",
                                   ".agents/skills/ui-audit/references/interaction.md",
                                   ".agents/skills/ui-design/references/layout.md"})
        self.assertIn("布局稳定契约".encode(), actual[".agents/skills/ui-design/references/interaction.md"])
        self.assertIn("顶部水平居中".encode(), actual[".agents/skills/ui-design/references/interaction.md"])
        self.assertIn("0→1→全选→取消".encode(), actual[".agents/skills/ui-audit/references/interaction.md"])
        self.assertIn("短末页".encode(), actual[".agents/skills/ui-design/references/layout.md"])

    def test_local_route_does_not_load_workflow(self):
        cases = json.loads((ROOT/"tests/routing-cases.json").read_text())
        for name in ("backend-only","ui-border-only","ui-spacing-only"):
            self.assertNotIn("codeskill-workflow", " ".join(cases[name]))
        self.assertIn("L3/L4、安装/升级、跨会话、发布、整页优化：必读", CANON)
        self.assertIn("L0 UI、用户任务与决策语义均不变", CANON)

    def test_install_preserves_existing_rules(self):
        old = "# Project custom rule\nUse existing theme.\n"
        merged = G.routing_proposal(old, CANON, LEGACY)
        self.assertTrue(merged.startswith(old))
        self.assertNotIn("architecture-boundary", merged)
        self.assertEqual(G.routing_proposal(merged,CANON,LEGACY), merged)

    def test_upgrade_exact_old_router(self):
        old = "# Company\n\n"+LEGACY+"\n# More\n"
        new = G.routing_proposal(old,CANON,LEGACY)
        self.assertEqual(new, "# Company\n\n"+CANON+"\n# More\n")
        self.assertEqual(G.routing_proposal(LEGACY+"\n## 架构\nCustom policy\n",CANON,LEGACY), CANON+"\n## 架构\nCustom policy\n")

    def test_edited_legacy_needs_reconcile(self):
        with self.assertRaises(ValueError):
            G.routing_proposal("# UI / UX V1.11\ncustom changed\n", CANON, LEGACY)

    def test_duplicate_markers_rejected(self):
        with self.assertRaises(ValueError):
            G.routing_proposal(CANON+CANON,CANON,LEGACY)

    def test_windows_crlf_idempotent(self):
        c=CANON.replace("\n","\r\n")
        old="Existing\r\n"+c
        self.assertEqual(G.routing_proposal(old,c,LEGACY.replace("\n","\r\n")),old)

    def fixture(self, root):
        for p in G.runtime_files(ROOT):
            dst=root/p.relative_to(ROOT)
            dst.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(p,dst)
        (root/"AGENTS.md").write_text(CANON,encoding="utf-8")

    def test_install_real_files_without_router_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            self.fixture(root)
            (root/"AGENTS.md").write_text("# Existing project only")
            self.assertEqual(G.install_check(root,root)["status"],"BLOCKED")

    def test_install_pass_does_not_claim_activation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.fixture(root)
            r=G.install_check(root,root)
            self.assertEqual((r["status"],r["activation"]),("STATIC_PASS","UNVERIFIED"))

    def test_install_override_blocked(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.fixture(root)
            (root/"AGENTS.override.md").write_text("override")
            self.assertEqual(G.install_check(root,root)["status"],"BLOCKED")

    def test_missing_stale_or_extra_rule(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.fixture(root)
            p=root/".agents/skills/ui-audit/SKILL.md"
            p.unlink()
            self.assertEqual(G.install_check(root,root)["status"],"BLOCKED")
            p.write_text("stale")
            self.assertEqual(G.install_check(root,root)["status"],"BLOCKED")
            shutil.copy2(ROOT/".agents/skills/ui-audit/SKILL.md",p)
            (p.parent/"old.md").write_text("stale reference")
            self.assertEqual(G.install_check(root,root)["status"],"BLOCKED")

    def test_nested_instruction_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.fixture(root)
            sub=root/"module";sub.mkdir();(sub/"AGENTS.md").write_text("local rule")
            self.assertIn("module/AGENTS.md"," ".join(G.install_check(root,sub)["notes"]))

    def test_self_report_not_activation(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"trace.jsonl"
            p.write_text("\n".join(map(json.dumps,[{"type":"thread.started"},{"type":"item.completed","item":{"type":"agent_message","text":"all skills loaded"}},{"type":"turn.completed","usage":{}}])))
            self.assertEqual(G.observe_trace(ROOT,p,"shared")["status"],"UNVERIFIED")

    def test_observed_trace_not_certification(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"trace.jsonl"
            refs=[".agents/skills/ui-design/references/iteration.md",".agents/skills/ui-design-system/SKILL.md",".agents/skills/ui-audit/SKILL.md","codeskill-workflow/GUIDE.md"]
            ev=[{"type":"thread.started"}]+[{"type":"item.completed","item":{"type":"command_execution","exit_code":0,"command":"cat "+f,"aggregated_output":(ROOT/f).read_text()}} for f in refs]+[{"type":"turn.completed","usage":{}}]
            p.write_text("\n".join(map(json.dumps,ev)))
            r=G.observe_trace(ROOT,p,"shared")
            self.assertEqual((r["status"],r["activation"]),("OBSERVED","UNVERIFIED"))
            self.assertEqual(G.observe_trace(ROOT,p,"backend")["status"],"UNVERIFIED")

    def test_cli_routing_is_non_destructive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); p=root/"AGENTS.md"; p.write_bytes(b"custom\n")
            proc=subprocess.run([sys.executable,str(ROOT/"codeskill-workflow/check.py"),"routing","--project",str(root)],capture_output=True,text=True)
            self.assertEqual(proc.returncode,0)
            self.assertIn("codeskill:begin",proc.stdout)
            self.assertEqual(p.read_bytes(),b"custom\n")

    def test_cli_release_exit_distinguishes_partial(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"scope.json"
            self.d["release"]["changes"].pop(self.d["release"]["included"].pop())
            self.d["release"]["acceptance"].pop()
            self.d["release"]["excluded"]=[{"target":"page-b","reason":"deferred","approval":"explicit decision"}]
            p.write_text(json.dumps(self.d))
            proc=subprocess.run([sys.executable,str(ROOT/"codeskill-workflow/check.py"),"delivery",str(p),"--stage","release"],capture_output=True,text=True)
            self.assertEqual(proc.returncode,2)
            self.assertEqual(json.loads(proc.stdout)["status"],"PARTIAL")

    def test_stale_unmarked_router_with_managed_block(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.fixture(root)
            (root/"AGENTS.md").write_text(LEGACY+CANON)
            self.assertEqual(G.install_check(root,root)["status"],"BLOCKED")

    def test_valid_all_stages(self):
        for stage in ("plan","merge","release"):
            self.assertEqual(self.status(stage),"PASS")

    def test_global_route_omission_detected(self):
        self.d["inventory"].append(dict(id="log",impact="affected",evidence="theme consumer",effects=["visual"],critical=False))
        self.assertEqual(self.status("plan"),"BLOCKED")

    def test_unknown_impact_blocks(self):
        self.d["inventory"][2]["impact"]="unknown"
        self.assertEqual(self.status("plan"),"BLOCKED")

    def test_inventory_cannot_be_empty_or_unverified(self):
        self.d["inventory_complete"]=False
        self.assertEqual(self.status("plan"),"BLOCKED")

    def test_duplicate_assignment_blocked(self):
        self.d["assignments"].append(self.d["assignments"][0].copy())
        self.assertEqual(self.status("plan"),"BLOCKED")

    def test_cross_session_missing_report(self):
        self.d["reports"].pop()
        self.assertEqual(self.status("merge"),"BLOCKED")

    def test_cross_session_stale_rules(self):
        self.d["reports"][1]["ruleset"]="old"
        self.assertEqual(self.status("merge"),"BLOCKED")

    def test_cross_session_wrong_owner(self):
        self.d["reports"][1]["owner"]="other"
        self.assertEqual(self.status("merge"),"BLOCKED")

    def test_release_silent_omission(self):
        self.d["release"]["changes"].pop(self.d["release"]["included"].pop())
        self.d["release"]["acceptance"].pop()
        self.assertEqual(self.status(),"BLOCKED")

    def test_partial_requires_approval_and_no_full_pass(self):
        self.d["release"]["changes"].pop(self.d["release"]["included"].pop())
        self.d["release"]["acceptance"].pop()
        self.d["release"]["excluded"]=[{"target":"page-b","reason":"deferred"}]
        self.assertEqual(self.status(),"BLOCKED")
        self.d["release"]["excluded"][0]["approval"]="explicit release decision"
        self.assertEqual(self.status(),"PARTIAL")

    def test_republish_function_only_fails_visual(self):
        self.d["release"]["acceptance"][1]["checks"]=[c for c in self.d["release"]["acceptance"][1]["checks"] if c["name"]!="visual"]
        self.assertEqual(self.status(),"BLOCKED")

    def test_critical_cross_consumer_missing_semantic(self):
        self.d["release"]["acceptance"][1]["checks"]=[c for c in self.d["release"]["acceptance"][1]["checks"] if c["name"]!="semantic"]
        self.assertEqual(self.status(),"BLOCKED")

    def test_critical_negative_required(self):
        self.d["release"]["acceptance"][1]["checks"].pop()
        self.assertEqual(self.status(),"BLOCKED")

    def test_stale_integrated_revision(self):
        self.d["release"]["revision"]="new candidate"
        self.assertEqual(self.status(),"BLOCKED")

    def test_untested_not_pass(self):
        self.d["release"]["acceptance"][0]["checks"][0]["status"]="unobserved"
        self.assertEqual(self.status(),"BLOCKED")

    def test_local_no_accidental_global_scope(self):
        self.d["level"]=1
        del self.d["cross_entry"]
        self.d["inventory"][1]={"id":"page-b","impact":"unaffected","evidence":"isolated border no shared token"}
        self.d["assignments"].pop();self.d["reports"].pop()
        self.d["release"]["changes"].pop(self.d["release"]["included"].pop());self.d["release"]["acceptance"].pop();self.d["release"]["capabilities"]=[]
        self.assertEqual(self.status(),"PASS")


if __name__ == "__main__":
    unittest.main(verbosity=2)
