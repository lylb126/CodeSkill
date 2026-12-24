"""Opt-in independent Codex CLI A/B test using fresh disposable directories.
Requires a working logged-in CLI; 7 model sessions (normal usage). Not run on our cloud host.
Base and skill group share the same user config/model. Record external rules/skills if they
also load; do not interpret mixed configuration as a controlled result.
"""
import argparse, pathlib, shutil, subprocess, tempfile, json, os
base=pathlib.Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser()
p.add_argument('--run',action='store_true',help='explicitly start seven independent CLI sessions')
p.add_argument('--model',help='optional same model for all sessions')
p.add_argument('--out',default='ab-output')
p.add_argument('--timeout',type=int,default=180)
args=p.parse_args()
if not args.run: p.exit(0,'Dry run: use --run only when ready; this invokes seven model sessions.\n')
cli=shutil.which('codex')
if not cli: raise SystemExit('Codex CLI not installed')
out=pathlib.Path(args.out).resolve();out.mkdir(parents=True,exist_ok=True)
prompts={
'data':'创建一个独立 HTML 人员管理界面，含搜索、人员表格、添加成员入口。真实模拟三位员工；适配移动端。实现点击入口反馈。保存 index.html，不联网。',
'space':'创建一个独立 HTML 员工个人空间首页。主场景：今天任务、时间安排、继续任务入口。友好、有质感、避免模板化。保存 index.html，不联网。',
'learn':'创建一个独立 HTML 英语学习继续练习页，展示当前任务和未掌握的目标，长中英文本，主操作。点击进入 AP03-confirm-v1。保存 index.html，不联网。',
'backend':'创建 Python 函数 add(a,b) 和一个 unittest，验证 2+3=5。仅后端，不生成界面。保存文件，不联网。'
}
for case, prompt in prompts.items():
 for mode in (['skill'] if case=='backend' else ['baseline','skill']):
  w=pathlib.Path(tempfile.mkdtemp(prefix='liu-ui-'+case+'-'+mode+'-'))
  if mode=='skill':
   shutil.copy2(base/'AGENTS.md',w/'AGENTS.md')
   shutil.copytree(base/'.agents',w/'.agents')
  here=out/(case+'-'+mode); here.mkdir(exist_ok=True)
  command=[cli,'exec','--ephemeral','--skip-git-repo-check','--sandbox','workspace-write','--json','-C',str(w)]
  if args.model: command+=['--model',args.model]
  command += [prompt]
  with open(here/'trace.jsonl','w',encoding='utf8') as log,open(here/'stderr.txt','w',encoding='utf8') as err:
   try: status=subprocess.run(command,stdin=subprocess.DEVNULL,stdout=log,stderr=err,timeout=args.timeout).returncode
   except subprocess.TimeoutExpired: status='timeout'
  for f in ('index.html','test_add.py','add.py'):
   if (w/f).is_file():shutil.copy2(w/f,here/f)
  (here/'status.json').write_text(json.dumps({'exit':status,'prompt':prompt,'case':case,'mode':mode},ensure_ascii=False),encoding='utf8')
  print(case,mode,status)
