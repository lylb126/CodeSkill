import {useEffect,useMemo,useRef,useState} from 'react';
import {createRoot} from 'react-dom/client';
import {Button,Icon,SelectField,SearchField,Chip,Empty} from './ui';
import {Person,Scenario,newData,scenarios,ordered,match,valid,locText,scenarioMessage} from './data';
import {MapPage,MapHandle} from './map';
import {Detail} from './detail';
import './style.css';
type Tab='map'|'people'|'alarm'|'devices';
type ListTab='people'|'devices';
type ListState={query:string;status:string;zone:string;page:number};
const tabs:{id:Tab;label:string;icon:string}[]=[{id:'map',label:'现场地图',icon:'map'},{id:'people',label:'人员监测',icon:'person'},{id:'alarm',label:'告警记录',icon:'bell'},{id:'devices',label:'设备台账',icon:'helmet'}];
const initialList=():ListState=>({query:'',status:'all',zone:'all',page:1});
const peopleOptions=[{value:'all',label:'全部状态'},{value:'danger',label:'SOS 求助'},{value:'warn',label:'关注'},{value:'good',label:'无告警'},{value:'offline',label:'离线'}];
const deviceOptions=[{value:'all',label:'全部连接'},{value:'online',label:'在线'},{value:'offline',label:'离线'}];
const zoneOptions=[{value:'all',label:'全部区域'},{value:'A',label:'A区'},{value:'B',label:'B区'},{value:'C',label:'C区'}];
function App(){
 const [scenario,setScenario]=useState<Scenario>('normal');const people=useMemo(()=>newData(scenario),[scenario]);const [tab,setTab]=useState<Tab>('map');const [listStates,setListStates]=useState<Record<ListTab,ListState>>({people:initialList(),devices:initialList()});const [read,setRead]=useState<Set<string>>(new Set());const [alarmId,setAlarmId]=useState<string|null>('SH-003');const [alarmFilter,setAlarmFilter]=useState('all');const [drawer,setDrawer]=useState<{id:string;kind:'person'|'device'}|null>(null);const [returnTo,setReturnTo]=useState<Tab|null>(null);const [toast,setToast]=useState('');const toastTimer=useRef<number>(0);const mapRef=useRef<MapHandle>(null);const drawerTrigger=useRef<HTMLElement|null>(null);const drawerClose=useRef<HTMLDivElement>(null);
 const alerts=useMemo(()=>ordered(people.filter(p=>p.event)),[people]),sos=alerts.filter(p=>p.state==='danger');const msg=scenarioMessage(scenario);
 function notify(s:string){setToast(s);clearTimeout(toastTimer.current);toastTimer.current=window.setTimeout(()=>setToast(''),3000)}
 function changeScenario(s:Scenario){if(s===scenario)return;setScenario(s);setRead(new Set());setDrawer(null);setListStates({people:initialList(),devices:initialList()});setAlarmFilter('all');setAlarmId(null);setReturnTo(null)}
 function changeTab(t:Tab){setDrawer(null);setTab(t);setReturnTo(null)}
 function toMap(id:string){setReturnTo(tab==='map'?returnTo:tab);setDrawer(null);setTab('map');requestAnimationFrame(()=>mapRef.current?.select(id))}
 function fromMap(){if(returnTo){setTab(returnTo);setReturnTo(null)}}
 function openAlarm(id:string){setAlarmId(id);setAlarmFilter('all');setTab('alarm');setDrawer(null);setReturnTo(null)}
 function urgent(){if(!sos.length)return;setReturnTo(tab==='map'?returnTo:tab);setDrawer(null);setTab('map');requestAnimationFrame(()=>mapRef.current?.showSOS())}
 function ack(p:Person){if(!p.event||read.has(p.id))return;setRead(old=>new Set([...old,p.id]));notify('已标记为已读，事件仍保留。')}
 function updateList(t:ListTab,patch:Partial<ListState>){setListStates(old=>({...old,[t]:{...old[t],...patch}}))}
 function openDrawer(p:Person,kind:'person'|'device'){drawerTrigger.current=document.activeElement as HTMLElement;setDrawer({id:p.id,kind})}
 function closeDrawer(){setDrawer(null);requestAnimationFrame(()=>drawerTrigger.current?.isConnected&&drawerTrigger.current.focus({preventScroll:true}))}
 useEffect(()=>{if(drawer){drawerClose.current?.querySelector<HTMLElement>('[aria-label="关闭详情"]')?.focus({preventScroll:true})}},[drawer]);
 useEffect(()=>()=>clearTimeout(toastTimer.current),[]);
 const drawerPerson=drawer&&people.find(p=>p.id===drawer.id);
 const visibleAlarms=alerts.filter(p=>alarmFilter==='all'||alarmFilter==='unread'&&!read.has(p.id)||alarmFilter==='sos'&&p.state==='danger');
 const chosenAlarm=visibleAlarms.find(p=>p.id===alarmId)||visibleAlarms[0];
 const alarmCounts=[{id:'all',label:'全部',count:alerts.length},{id:'unread',label:'未读',count:alerts.filter(p=>!read.has(p.id)).length},{id:'sos',label:'SOS',count:sos.length}];
 return <>
  <header className="top glass"><Button className="brand" aria-label="蓝域 首页" onClick={()=>changeTab('map')}><span className="brandmark"><i/><i/></span><strong>蓝域</strong></Button>
   <nav aria-label="主导航">{tabs.map(t=><Button key={t.id} className={tab===t.id?'active':''} aria-current={tab===t.id?'page':undefined} onClick={()=>changeTab(t.id)}><span>{t.label}</span></Button>)}</nav>
   <div className="top-right"><span className="demo">演示数据</span>{msg&&scenario!=='empty'?<span className="global-unknown">状态未知</span>:sos.length>0?<Button className="urgent" aria-label={'查看 '+sos.length+' 起 SOS 求助'} onClick={urgent}>SOS {sos.length}</Button>:null}</div>
  </header>
  <main>
   <MapPage ref={mapRef} people={people} scenario={scenario} active={tab==='map'} read={read} ack={ack} onReset={()=>changeScenario('normal')} openPeople={()=>changeTab('people')} openAlarm={openAlarm} notify={notify} onReturn={returnTo&&tab==='map'?fromMap:undefined}/>
   {(tab==='people'||tab==='devices')&&<ListPage key={tab} kind={tab} people={people} scenario={scenario} state={listStates[tab]} update={patch=>updateList(tab,patch)} onOpen={openDrawer} onReset={()=>changeScenario('normal')}/>}
   {tab==='alarm'&&<section className="work-page" aria-label="告警记录"><header className="page-heading"><h1>告警记录</h1><p>选择事件并核查详情，已读与事件处理状态分开</p></header>
    {msg?<div className="surface"><Empty message={msg} action={()=>changeScenario('normal')}/></div>:!alerts.length?<div className="surface"><Empty message={['暂无告警记录','当前演示数据没有事件。']}/></div>:
    <div className="alarm-layout"><section className="alarm-list glass" aria-label="事件清单"><h2>事件</h2><div className="segmented" aria-label="事件筛选">{alarmCounts.map(f=><Button key={f.id} aria-pressed={alarmFilter===f.id} className={alarmFilter===f.id?'active':''} onClick={()=>setAlarmFilter(f.id)}>{f.label} {f.count}</Button>)}</div>
      <div className="alarm-rows">{visibleAlarms.length?visibleAlarms.map(p=><Button key={p.id} className={'alarm-row '+(chosenAlarm?.id===p.id?'active':'')} aria-pressed={chosenAlarm?.id===p.id} aria-label={p.name+' '+p.event} onClick={()=>setAlarmId(p.id)}><span className="identity"><strong>{p.name}</strong><small>{p.id} · {p.eventTime}</small></span><Chip person={p}/></Button>):<Empty message={['没有匹配事件','切换筛选查看其他事件。']}/>}</div>
     </section>
     <section className="alarm-detail glass" aria-label="事件详情">{chosenAlarm?<div className="detail-entrance" key={chosenAlarm.id}><Detail person={chosenAlarm} read={read.has(chosenAlarm.id)} ack={()=>ack(chosenAlarm)} kind="alarm" onLocate={()=>toMap(chosenAlarm.id)}/></div>:<Empty message={['没有选中的事件','选择清单中的事件查看详情。']}/>}</section>
    </div>}
   </section>}
  </main>
  {drawerPerson&&drawer&&<div className="object-drawer glass" ref={drawerClose} role="region" aria-label={drawer.kind==='device'?'设备详情':'人员详情'} onKeyDown={e=>{if(e.key==='Escape'){e.stopPropagation();closeDrawer()}}}><Detail person={drawerPerson} read={read.has(drawerPerson.id)} ack={()=>ack(drawerPerson)} kind={drawer.kind} onClose={closeDrawer} onLocate={()=>toMap(drawerPerson.id)} onEvent={drawerPerson.event?()=>openAlarm(drawerPerson.id):undefined}/></div>}
  <div className="scenario-control glass"><span>演示场景</span><SelectField<Scenario> label="演示场景" items={scenarios} value={scenario} onChange={changeScenario}/></div>
  {toast&&<div role="status" className="toast">{toast}</div>}
 </>
}
function ListPage({kind,people,scenario,state,update,onOpen,onReset}:{kind:ListTab;people:Person[];scenario:Scenario;state:ListState;update:(p:Partial<ListState>)=>void;onOpen:(p:Person,k:'person'|'device')=>void;onReset:()=>void}){
 const device=kind==='devices',msg=scenarioMessage(scenario);
 const filtered=useMemo(()=>{const arr=people.filter(p=>match(p,state.query)&&(state.status==='all'||p.state===state.status||state.status==='online'&&p.state!=='offline')&&(device||state.zone==='all'||p.zone===state.zone));return device?arr:ordered(arr)},[people,state,device]);
 const pageSize=10,pages=Math.max(1,Math.ceil(filtered.length/pageSize)),page=Math.max(1,Math.min(pages,state.page)),shown=filtered.slice((page-1)*pageSize,page*pageSize);
 const heads=device?['设备 / 人员','作业区域','连接','剩余电量','最后上报']:['人员 / 设备','作业区域','事件状态','心率 bpm','血氧 %','定位时间 / 状态','最后上报'];
 const count=msg?(scenario==='empty'?'0 '+(device?'台':'人'):'状态未知'):device&&state.status==='all'&&!state.query?people.length+' 台 · '+people.filter(p=>p.state!=='offline').length+' 在线 · '+people.filter(p=>p.state==='offline').length+' 离线':'共 '+filtered.length+' '+(device?'台':'人');
 return <section className="work-page" aria-label={device?'设备台账':'人员监测'}>
  <header className="page-heading"><h1>{device?'设备台账':'人员监测'}</h1><p>{device?'设备连接、电量与最新上报':'快速核查生命指标与定位状态'}</p></header>
  <section className="surface data-sheet">
   <div className="toolbar"><SearchField label={device?'设备搜索':'人员搜索'} placeholder={device?'搜索设备编号 / 人员':'搜索姓名 / 编号 / 区域'} value={state.query} onChange={q=>update({query:q,page:1})} disabled={!!msg}/><SelectField label={device?'连接状态筛选':'事件状态筛选'} items={device?deviceOptions:peopleOptions} value={state.status} onChange={status=>update({status,page:1})} disabled={!!msg}/>{!device&&<SelectField label="区域筛选" items={zoneOptions} value={state.zone} onChange={zone=>update({zone,page:1})} disabled={!!msg}/>}<span className="result-count" aria-live="polite">{count}</span></div>
   {msg?<Empty message={msg} action={onReset}/>:!filtered.length?<Empty message={['无匹配结果','可调整搜索与筛选。','清除筛选']} action={()=>update(initialList())}/>:<>
    <div className="table-scroll" tabIndex={0} aria-label={device?'设备数据表格':'人员数据表格'}><table className={device?'device-table':'people-table'}><thead><tr>{heads.map(h=><th key={h} scope="col">{h}</th>)}</tr></thead><tbody>{shown.map(p=><tr key={p.id} data-row={p.id} className={!device&&p.state==='danger'?'danger-row':''}>
      <td><Button className="identity-button" aria-label={'查看 '+(device?p.id+' '+p.name:p.name+' '+p.id)} onClick={()=>onOpen(p,device?'device':'person')}><strong title={device?p.id:p.name}>{device?p.id:p.name}</strong><small title={device?p.name:p.id}>{device?p.name:p.id}</small></Button></td><td>{p.zone}区</td><td><Chip person={p} device={device}/></td>
      {device?<td>{p.bat==null?'—':<span className="battery"><span className="battery-track"><i style={{width:p.bat+'%'}}/></span><strong>{p.bat}%</strong></span>}</td>:<><td className="vital">{p.hr??'—'}</td><td className="vital">{p.spo??'—'}</td><td className="time" title={locText(p)}>{locText(p)}</td></>}
      <td className="time">{p.time}</td>
     </tr>)}</tbody></table></div>
    {pages>1&&<footer className="pagination"><span>{(page-1)*pageSize+1}–{Math.min(page*pageSize,filtered.length)} / {filtered.length} 条</span><div><Button className="secondary" disabled={page===1} onClick={()=>update({page:page-1})}>上一页</Button><Button className="secondary" disabled={page===pages} onClick={()=>update({page:page+1})}>下一页</Button></div></footer>}
   </>}
  </section>
 </section>
}
createRoot(document.getElementById('root')!).render(<App/>);
