import {forwardRef,useImperativeHandle,useRef,useLayoutEffect,useEffect,useState,useMemo,type PointerEvent,type KeyboardEvent} from 'react';
import {Button,Icon,SearchField,Chip,Empty} from './ui';
import {Person,Scenario,valid,ordered,match,scenarioMessage,locText} from './data';
import {Detail} from './detail';
import mapUrl from './map.webp?inline';
type View={x:number;y:number;zoom:number;scale:number};
type Size={w:number;h:number};
type Mode='detail'|'collapsed'|'issues'|'search'|'cluster'|'sos'|'all';
export type MapHandle={select:(id:string,center?:boolean)=>void;showSOS:()=>void;reset:()=>void};
const base=(s:Size)=>Math.max(s.w/1600,s.h/1000);
const clamp=(v:View,s:Size):View=>{const scale=base(s)*v.zoom;return {...v,scale,x:Math.min(0,Math.max(s.w-1600*scale,v.x)),y:Math.min(0,Math.max(s.h-1000*scale,v.y))}};
const initial=(s:Size):View=>{const scale=base(s);return clamp({zoom:1,scale,x:(s.w-1600*scale)/2,y:(s.h-1000*scale)/2},s)};
export const MapPage=forwardRef<MapHandle,{people:Person[];scenario:Scenario;active:boolean;read:Set<string>;ack:(p:Person)=>void;onReset:()=>void;openPeople:()=>void;openAlarm:(id:string)=>void;notify:(s:string)=>void;onReturn?:()=>void}>(function MapPage({people,scenario,active,read,ack,onReset,openPeople,openAlarm,notify,onReturn},ref){
 const viewport=useRef<HTMLDivElement>(null);const size=useRef<Size>({w:1440,h:900});const [view,setView]=useState(initial(size.current));const cur=useRef(view);const motion=useRef(0);
 const [selected,setSelected]=useState<string|null>('SH-003');const [mode,setMode]=useState<Mode>('detail');const [query,setQuery]=useState('');const [searchTerm,setSearchTerm]=useState('');const [cluster,setCluster]=useState<string[]>([]);
 const drag=useRef<{x:number;y:number;tx:number;ty:number;id:number}|null>(null);const [dragging,setDragging]=useState(false);const closeFocus=useRef<HTMLElement|null>(null);const detailTitle=useRef<HTMLHeadingElement>(null);
 const reduced=()=>window.matchMedia('(prefers-reduced-motion: reduce)').matches;
 function apply(v:View){cur.current=clamp(v,size.current);setView(cur.current)}
 function stop(){cancelAnimationFrame(motion.current);motion.current=0}
 function animate(target:View,ms=360){stop();target=clamp(target,size.current);if(reduced()){apply(target);return};const start=cur.current,t=performance.now();function tick(now:number){const a=Math.min(1,(now-t)/ms),p=1-Math.pow(1-a,3);apply({zoom:start.zoom+(target.zoom-start.zoom)*p,x:start.x+(target.x-start.x)*p,y:start.y+(target.y-start.y)*p,scale:0});motion.current=a<1?requestAnimationFrame(tick):0}motion.current=requestAnimationFrame(tick)}
 function reset(){animate(initial(size.current),280)}
 function center(p:Person){if(!valid(p))return;const s=size.current,z=1.45,sc=base(s)*z;animate({zoom:z,scale:sc,x:s.w*(s.w<710?.50:.42)-p.location.u*1600*sc,y:s.h*(s.w<710?.34:.46)-p.location.v*1000*sc})}
 function select(id:string,move=true){const p=people.find(x=>x.id===id);if(!p)return;stop();closeFocus.current=document.activeElement as HTMLElement;setSelected(id);setMode('detail');if(move&&valid(p))center(p);if(!valid(p))notify('位置未知，未在地图上添加点位');}
 function showSOS(){const ps=ordered(people.filter(p=>p.state==='danger'));if(ps.length===1)select(ps[0].id);else if(ps.length){stop();setSelected(null);setMode('sos')}}
 useImperativeHandle(ref,()=>({select,showSOS,reset}));
 useLayoutEffect(()=>{if(!active||!viewport.current)return;const e=viewport.current;function resize(){const r=e.getBoundingClientRect();if(!r.width||!r.height)return;const next={w:r.width,h:r.height};if(next.w===size.current.w&&next.h===size.current.h)return;const old=size.current,v=cur.current,u=(old.w/2-v.x)/v.scale,w=(old.h/2-v.y)/v.scale;stop();size.current=next;const sc=base(next)*v.zoom;apply({...v,scale:sc,x:next.w/2-u*sc,y:next.h/2-w*sc})}resize();const ro=new ResizeObserver(resize);ro.observe(e);return()=>ro.disconnect()},[active]);
 useEffect(()=>()=>stop(),[]);
 useEffect(()=>{stop();const p=people.find(p=>p.id==='SH-003'&&p.event);setSelected(p?.id??null);setMode(p?'detail':'collapsed');setQuery('');setSearchTerm('');apply(initial(size.current))},[scenario]);
 function zoom(z:number,x=size.current.w/2,y=size.current.h/2,animated=true){stop();const v=cur.current,z2=Math.min(3,Math.max(1,z)),sc=base(size.current)*z2,ux=(x-v.x)/v.scale,uy=(y-v.y)/v.scale,next={zoom:z2,scale:sc,x:x-ux*sc,y:y-uy*sc};animated?animate(next,220):apply(next)}
 useEffect(()=>{const e=viewport.current;if(!e)return;const wheel=(event:WheelEvent)=>{event.preventDefault();const r=e.getBoundingClientRect();zoom(cur.current.zoom*(event.deltaY<0?1.12:.89),event.clientX-r.left,event.clientY-r.top,false)};e.addEventListener('wheel',wheel,{passive:false});return()=>e.removeEventListener('wheel',wheel)},[]);
 const pointerDown=(e:PointerEvent<HTMLDivElement>)=>{if(e.target instanceof Element&&e.target.closest('button'))return;stop();drag.current={x:e.clientX,y:e.clientY,tx:cur.current.x,ty:cur.current.y,id:e.pointerId};e.currentTarget.setPointerCapture(e.pointerId);setDragging(true)};
 const pointerMove=(e:PointerEvent<HTMLDivElement>)=>{const d=drag.current;if(!d||d.id!==e.pointerId)return;apply({...cur.current,x:d.tx+e.clientX-d.x,y:d.ty+e.clientY-d.y})};
 const pointerEnd=()=>{drag.current=null;setDragging(false)};
 function keys(e:KeyboardEvent<HTMLDivElement>){if(e.currentTarget!==e.target)return;const v=cur.current;switch(e.key){case '+':case '=':zoom(v.zoom*1.35);break;case '-':zoom(v.zoom/1.35);break;case 'Home':reset();break;case 'ArrowLeft':stop();apply({...v,x:v.x+64});break;case 'ArrowRight':stop();apply({...v,x:v.x-64});break;case 'ArrowUp':stop();apply({...v,y:v.y+64});break;case 'ArrowDown':stop();apply({...v,y:v.y-64});break;default:return}e.preventDefault()}
 const markers=useMemo(()=>{const all=people.filter(valid);if(people.length<=25)return {single:all,groups:[] as typeof all[]};const buckets=new Map<string,typeof all>(),single:typeof all=[];const cell=view.zoom>2.3?.055:view.zoom>1.5?.10:.16;for(const p of all){if(p.state==='danger'||p.location.kind==='stale'||p.id===selected){single.push(p);continue}const k=Math.floor(p.location.u/cell)+'_'+Math.floor(p.location.v/cell);const list=buckets.get(k)||[];list.push(p);buckets.set(k,list)}const groups:typeof all[]=[];for(const g of buckets.values())g.length===1?single.push(g[0]):groups.push(g);return {single,groups}},[people,selected,view.zoom>2.3,view.zoom>1.5]);
 const p=people.find(p=>p.id===selected),message=scenarioMessage(scenario),current=people.filter(p=>p.location.kind==='current').length,stale=people.filter(p=>p.location.kind==='stale').length,unknown=people.length-current-stale;
 const issues=ordered(people.filter(p=>p.event||p.state==='offline'||p.location.kind!=='current'));
 const list=mode==='search'?ordered(people.filter(p=>match(p,searchTerm))):mode==='cluster'?ordered(people.filter(p=>cluster.includes(p.id))):mode==='sos'?ordered(people.filter(p=>p.state==='danger')):mode==='all'?ordered(people):issues;
 const title=mode==='search'?'搜索结果':mode==='sos'?'SOS 求助':mode==='cluster'?'聚合点':mode==='all'?'监测人员':'待关注';
 function close(){stop();setSelected(null);setMode('collapsed');requestAnimationFrame(()=>{if(closeFocus.current?.isConnected&&closeFocus.current!==document.body)closeFocus.current.focus({preventScroll:true});else document.querySelector<HTMLElement>('.map-search input')?.focus({preventScroll:true})})}
 return <section className="map-page" aria-label="现场地图" hidden={!active}>
  <div ref={viewport} className={'map-viewport '+(dragging?'dragging':'')} tabIndex={0} aria-label="模拟地图，方向键平移，加减号缩放" onPointerDown={pointerDown} onPointerMove={pointerMove} onPointerUp={pointerEnd} onPointerCancel={pointerEnd} onLostPointerCapture={pointerEnd} onKeyDown={keys}>
   <div className="map-plane" data-zoom={view.zoom.toFixed(3)} style={{transform:'translate('+view.x+'px,'+view.y+'px) scale('+view.scale+')','--inv':1/view.scale} as React.CSSProperties}>
    <img className="map-image" src={mapUrl} alt="" draggable={false}/>
    <div className="marker-layer">{!message&&markers.groups.map(g=>{const u=g.reduce((s,p)=>s+p.location.u,0)/g.length,v=g.reduce((s,p)=>s+p.location.v,0)/g.length;return <Button key={g.map(p=>p.id).join(',')} className="marker cluster" style={{left:u*100+'%',top:v*100+'%'}} aria-label={'查看聚合点 '+g.length+' 人'} onClick={()=>{setSelected(null);setCluster(g.map(p=>p.id));setMode('cluster');const s=size.current,z=Math.min(3,cur.current.zoom*1.3),sc=base(s)*z;animate({zoom:z,scale:sc,x:s.w*.42-u*1600*sc,y:s.h*.42-v*1000*sc})}}><span className="pin">{g.length}</span></Button>})}
    {!message&&markers.single.map(p=><Button key={p.id} data-pin={p.id} className={'marker '+(p.location.kind==='stale'?'stale':p.state)+(p.id===selected?' selected':'')} style={{left:p.location.u*100+'%',top:p.location.v*100+'%'}} aria-pressed={p.id===selected} aria-label={p.name+' '+p.id+(p.state==='danger'?' SOS':'')+(p.location.kind==='stale'?' 最后已知位置':'')} title={locText(p)} onClick={()=>select(p.id,false)}><span className="pin">{<span aria-hidden="true"/>}</span><span className="marker-label">{p.name}{p.state==='danger'?' · SOS':p.location.kind==='stale'?' · 最后位置':''}</span></Button>)}</div>
   </div>
  </div>
  <div className="map-top"><div className="map-summary glass">{message?(scenario==='empty'?'暂无人员':'状态未知'):scenario==='offline'?'8 人 · 全部离线 · 位置未知':people.length+' 人 · '+current+' 个当前定位'+(stale?' · '+stale+' 最后已知':'')+(unknown?' · '+unknown+' 未知':'')}</div><div className="map-badge glass"><Icon name="layer"/>模拟底图 · 地图源待定</div></div>
  <div className="map-tools glass"><Button aria-label="放大" disabled={view.zoom>=2.999} onClick={()=>zoom(cur.current.zoom*1.35)}><Icon name="plus"/></Button><Button aria-label="缩小" disabled={view.zoom<=1.001} onClick={()=>zoom(cur.current.zoom/1.35)}><Icon name="minus"/></Button><Button aria-label="回到全图" onClick={reset}><Icon name="target"/></Button></div>
  {message?<div className="map-state glass"><Empty message={message} action={onReset}/></div>:!people.some(valid)&&<div className="map-state glass"><Empty message={['没有可用位置','定位不可用不代表人员不在场。','查看人员']} action={openPeople}/></div>}
  <div className="map-bottom">
   <div className="map-search"><SearchField label="地图搜索" placeholder="搜索人员 / 设备 / 区域" value={query} glass disabled={!!message} onChange={v=>{setQuery(v);if(mode==='search')setSearchTerm(v)}} onSubmit={()=>{setSearchTerm(query);setSelected(null);setMode('search')}}/>{onReturn&&<Button className="glass back-context" onClick={onReturn}><Icon name="arrow"/>返回原工作台</Button>}</div>
   {!message&&<aside className={'map-dock glass '+(mode==='collapsed'?'collapsed':'')} aria-label="地图详情与事件" onKeyDown={e=>{if(e.key==='Escape'&&mode!=='collapsed'){e.stopPropagation();close()}}}>
    {mode==='collapsed'?<Button className="dock-toggle" onClick={()=>setMode('issues')}>待关注 · {issues.length}<Icon name="plus"/></Button>:
    mode==='detail'&&p?<div key={p.id} className="detail-entrance"><Detail person={p} read={read.has(p.id)} ack={()=>ack(p)} kind="map" onClose={close} onEvent={p.event?()=>openAlarm(p.id):undefined} titleRef={detailTitle}/></div>:
    <><header className="dock-heading"><h2>{title} · {list.length}</h2><Button className="icon-button" aria-label="收起详情" onClick={close}><Icon name="close"/></Button></header><div className="dock-list">{list.length?list.map(p=><Button key={p.id} className="list-row" aria-label={'查看 '+p.name+' '+p.id} onClick={()=>select(p.id)}><span className="identity"><strong>{p.name}</strong><small>{p.id} · {p.zone}区</small></span><Chip person={p}/></Button>):<Empty message={['无匹配结果','可修改搜索内容。']}/>}</div>{mode==='issues'&&<Button className="secondary full" onClick={()=>setMode('all')}>查看全部人员</Button>}</>}
   </aside>}
  </div>
 </section>
});
