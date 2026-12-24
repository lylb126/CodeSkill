/* Optional offline file-token estimates after installing js-tiktoken separately.
   Usage: node tests/token_counts.cjs [path to extracted V1.12 directory].
   Excludes chat/preamble/tool output/cache/directory listing/framing; not a billable Codex token meter.
*/
const fs=require('fs'),path=require('path'),{getEncoding}=require('js-tiktoken');
const root=path.resolve(__dirname,'..'), enc=getEncoding('o200k_base'), secondary=getEncoding('cl100k_base');
const mdFiles=dir=>fs.readdirSync(dir,{recursive:true,withFileTypes:true}).filter(x=>x.isFile()&&x.name.endsWith('.md')).map(x=>path.join(x.parentPath||x.path,x.name));
const read=(p)=>fs.readFileSync(p,'utf8'),measure=(p)=>{const s=read(p);return {bytes:Buffer.byteLength(s),o200k:enc.encode(s).length,cl100k:secondary.encode(s).length}};
const sum=ps=>ps.reduce((a,p)=>{let m=measure(p);return {bytes:a.bytes+m.bytes,o200k:a.o200k+m.o200k,cl100k:a.cl100k+m.cl100k}},{bytes:0,o200k:0,cl100k:0});
const files=r=>[path.join(r,'AGENTS.md'),...['ux-design','ui-design','ui-design-system','ui-audit'].flatMap(n=>{const d=path.join(r,'.agents/skills',n);return fs.existsSync(d)?mdFiles(d):[]})];
const core=(r)=>files(r).filter(x=>x.endsWith('/SKILL.md')||x.endsWith('/AGENTS.md'));
const route=(r,ps)=>sum([path.join(r,'AGENTS.md'),...ps.map(p=>path.join(r,'.agents/skills',p))]);
const cases=JSON.parse(read(path.join(root,'tests/routing-cases.json'))), baseline=process.argv[2];
const oldCases=baseline?JSON.parse(read(path.join(baseline,'tests/routing-cases.json'))):{};
let results={measure:'UTF-8 bytes and file content token estimates (not actual model reads or billing)',v113:{total:sum(files(root)),allEntrypoints:sum(core(root)),files:files(root).map(p=>({file:path.relative(root,p),...measure(p)}))}};
if(baseline)results.v112={total:sum(files(baseline)),allEntrypoints:sum(core(baseline)),files:files(baseline).map(p=>({file:path.relative(baseline,p),...measure(p)}))};
results.routes=Object.entries(cases).map(([name,ps])=>{const v113=route(root,ps),v112=baseline&&oldCases[name]?route(baseline,oldCases[name]):null;return {name,v112,v113,reductionO200kPct:v112?Math.round((1-v113.o200k/v112.o200k)*1000)/10:null}});
console.log(JSON.stringify(results,null,2));
