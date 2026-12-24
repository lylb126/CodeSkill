export type Scenario='normal'|'empty'|'one'|'large'|'loading'|'error'|'offline'|'noloc'|'stale';
export type Status='good'|'warn'|'danger'|'offline';
export type Zone='A'|'B'|'C';
export type Location={kind:'unknown'}|{kind:'current'|'stale';spaceId:'mock-space-v1';u:number;v:number;time:string};
export type Person={id:string;name:string;zone:Zone;state:Status;hr:number|null;spo:number|null;bat:number|null;time:string;event?:string;eventTime?:string;location:Location};
export const scenarios: {value:Scenario;label:string}[]=[{value:'normal',label:'8 人 · 典型'},{value:'empty',label:'0 人 · 无数据'},{value:'one',label:'1 人'},{value:'large',label:'120 人 · 压力样例'},{value:'loading',label:'数据加载中'},{value:'error',label:'读取失败'},{value:'offline',label:'全部离线'},{value:'noloc',label:'定位不可用'},{value:'stale',label:'最后已知位置'}];
export const zones={A:'A区 · 装配车间',B:'B区 · 高空作业',C:'C区 · 物料通道'};
export const statusLabels={good:'无告警',warn:'关注',danger:'SOS 求助',offline:'离线'};
const rank={danger:0,warn:1,offline:2,good:3};
type Row=[string,string,Zone,Status,number|null,number|null,number|null,string,number|null,number|null,string?,string?];
const fixture:Row[]=[
 ['001','陈浩','A','good',82,98,88,'14:32:08',.24,.26],['002','周宁','A','good',76,99,74,'14:32:07',.15,.44],
 ['003','赵峰','B','danger',118,94,68,'14:32:08',.55,.44,'主动 SOS 求助','14:31:56'],
 ['004','李明','B','good',89,97,83,'14:32:07',.7,.28],['005','孙悦','C','warn',102,96,42,'14:32:06',.60,.67,'设备状态关注','14:29:17'],
 ['006','王磊','C','good',80,98,92,'14:32:08',.45,.72],['007','刘洋','B','good',84,98,56,'14:32:07',.65,.52],
 ['008','徐晨','A','offline',null,null,null,'14:28:13',null,null]];
function fromRow(a:Row):Person{const [id,name,zone,state,hr,spo,bat,time,u,v,event,eventTime]=a;return {id:'SH-'+id,name,zone,state,hr,spo,bat,time,event,eventTime,location:u==null||v==null?{kind:'unknown'}:{kind:'current',spaceId:'mock-space-v1',u,v,time:'14:32:07'}}}
export function newData(kind:Scenario):Person[]{
 if(['empty','loading','error'].includes(kind))return [];
 let ps=fixture.map(fromRow);
 if(kind==='one')return ps.slice(0,1);
 if(kind==='offline')return ps.map(p=>({...p,state:'offline',hr:null,spo:null,bat:null,time:'14:28:13',event:undefined,eventTime:undefined,location:{kind:'unknown'}}));
 if(kind==='noloc')return ps.map(p=>({...p,location:{kind:'unknown'}}));
 if(kind==='stale')ps[7].location={kind:'stale',spaceId:'mock-space-v1',u:.32,v:.31,time:'14:28:01'};
 if(kind==='large')for(let i=9;i<=120;i++){const z=(['A','B','C'] as const)[i%3],c={A:[.23,.30],B:[.62,.39],C:[.58,.69]}[z],off=i%19===0,danger=i===113,warn=!off&&i%17===0,state=danger?'danger':off?'offline':warn?'warn':'good';ps.push(fromRow([String(i).padStart(3,'0'),i===120?'演示长名称现场工作人员 Test-120':'演示人员 '+String(i).padStart(3,'0'),z,state,off?null:72+i%32,off?null:96+i%4,off?null:50+i%45,off?'14:28:13':'14:32:08',off?null:Math.max(.08,Math.min(.92,c[0]+(((i*79)%31)-15)/110)),off?null:Math.max(.13,Math.min(.86,c[1]+(((i*41)%27)-13)/115)),danger?'主动 SOS 求助':warn?'设备状态关注':undefined,danger||warn?'14:31:02':undefined]));}return ps;
}
export const ordered=(ps:Person[])=>[...ps].sort((a,b)=>rank[a.state]-rank[b.state]||a.id.localeCompare(b.id));
export const valid=(p:Person):p is Person&{location:Exclude<Location,{kind:'unknown'}>}=>p.location.kind!=='unknown';
export const match=(p:Person,t:string)=>!t.trim()||[p.name,p.id,zones[p.zone]].some(x=>x.toLowerCase().includes(t.trim().toLowerCase()));
export const locText=(p:Person)=>p.location.kind==='current'?p.location.time+' · 示例':p.location.kind==='stale'?'最后已知 '+p.location.time:'位置未知';
export const scenarioMessage=(s:Scenario)=>s==='loading'?['正在读取数据','当前无法确认人员、定位或设备状态。','切回典型示例']:s==='error'?['数据读取失败','当前状态未知，不能视为无告警。','重试示例']:s==='empty'?['暂无监测对象','有监测人员后将显示位置及状态。','切回典型示例']:null;
