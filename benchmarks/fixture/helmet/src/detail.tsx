import {Button,Chip,Icon} from './ui';
import {Person,valid,locText,zones} from './data';
import type {Ref} from 'react';
export function Detail({person:p,read,ack,kind,onClose,onLocate,onEvent,titleRef}:{person:Person;read:boolean;ack:()=>void;kind:'map'|'person'|'alarm'|'device';onClose?:()=>void;onLocate?:()=>void;onEvent?:()=>void;titleRef?:Ref<HTMLHeadingElement>}){
 const alarm=kind==='alarm',device=kind==='device';
 return <div className={'detail-content '+kind}>
  <header className="detail-heading"><div><h2 ref={titleRef} className={alarm&&p.state==='danger'?'event-title':''}>{alarm?p.event:device?p.id:p.name}</h2><p>{alarm?p.name+' · '+p.id+' · '+p.eventTime:device?p.name+' · '+zones[p.zone]:p.id+' · '+p.zone+'区'}</p></div><div className="detail-heading-end">{alarm?<span className={'event-state '+(p.state==='danger'?'danger':'warn')}>{read?'已读':'待核实 · 未读'}</span>:<Chip person={p} device={device}/>} {onClose&&<Button className="text-button" aria-label="关闭详情" onClick={onClose}>关闭</Button>}</div></header>
  {!device&&<><div className="metric-heading">{alarm?<><strong>最新生命指标</strong><span>{p.time}{p.state==='offline'?' · 最后上报':''}</span></>:null}</div><div className="metrics"><div><span>心率</span><strong>{p.hr??'—'}<small>bpm</small></strong></div><div><span>血氧</span><strong>{p.spo??'—'}<small>%</small></strong></div></div></>}
  <dl className="kv">
   {!alarm&&<div><dt>{device||p.state==='offline'?'最后上报':'生命指标时间'}</dt><dd>{p.time}</dd></div>}
   <div><dt>{alarm?'定位':'定位时间 / 状态'}</dt><dd>{alarm?p.zone+'区 · ':''}{locText(p)}</dd>{onLocate&&valid(p)&&<Button className="secondary locate" onClick={onLocate}>查看地图</Button>}</div>
   <div><dt>{alarm?'设备':device?'剩余电量':'电量'}</dt><dd>{alarm?(p.state==='offline'?'离线':'在线')+' · ':''}{p.bat==null?'未知':p.bat+'%'}</dd></div>
   {!alarm&&!device&&p.event&&<div><dt>事件时间</dt><dd>{p.eventTime} · {read?'已读':'未读'}</dd></div>}
  </dl>
  {!device&&p.event&&<div className="detail-actions"><Button className="primary" disabled={read} onClick={ack}>{read?'已标记已读':'标记已读（演示）'}</Button>{onEvent&&<Button className="secondary event-link" onClick={onEvent}>事件详情</Button>}<small>已读不表示事件解除或发送现场指令。</small></div>}
 </div>
}
