import {useRef,useState,type ReactNode,type FormEvent} from 'react';
import {Select} from '@base-ui/react/select';
import {Input} from '@base-ui/react/input';
import {Button} from '@base-ui/react/button';
import type {Person} from './data';
import {statusLabels} from './data';
const paths:Record<string,ReactNode>={
 search:<><circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/></>,
 close:<path d="m6 6 12 12M18 6 6 18"/>,chevron:<path d="m6 9 6 6 6-6"/>,
 check:<path d="m5 12 4 4 10-10"/>,plus:<path d="M12 5v14M5 12h14"/>,minus:<path d="M5 12h14"/>,
 target:<><circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3"/></>,
 map:<><path d="M20 10c0 6-8 11-8 11s-8-5-8-11a8 8 0 1 1 16 0Z"/><circle cx="12" cy="10" r="2.6"/></>,
 person:<><circle cx="12" cy="8" r="4"/><path d="M4 21v-2a8 8 0 0 1 16 0v2"/></>,
 bell:<path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9M9 21h6"/>,
 helmet:<path d="M4 16v-3a8 8 0 0 1 16 0v3M2 16h20v3H2zM12 4v7"/>,
 arrow:<path d="m14 5-7 7 7 7"/>,layer:<path d="m12 3 10 5-10 5L2 8zM2 12l10 5 10-5M2 16l10 5 10-5"/>,
};
export function Icon({name}:{name:string}){return <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">{paths[name]}</svg>}
export {Button};
export function SelectField<T extends string>({label,items,value,onChange,disabled,className=''}:{label:string;items:{value:T;label:string}[];value:T;onChange:(v:T)=>void;disabled?:boolean;className?:string}){
 const trigger=useRef<HTMLButtonElement>(null);const escape=useRef(false);
 return <Select.Root onOpenChange={(open,detail)=>{if(open)escape.current=false;else if(detail.reason==="escape-key"){escape.current=true;trigger.current?.focus({preventScroll:true})}}} onOpenChangeComplete={open=>{if(!open&&escape.current){trigger.current?.focus({preventScroll:true});escape.current=false}}} items={items} value={value} onValueChange={v=>{if(v!==null)onChange(v)}} disabled={disabled} modal={false}>
  <Select.Trigger ref={trigger} aria-label={label} className={'field select-trigger '+className}><Select.Value/><Select.Icon><Icon name="chevron"/></Select.Icon></Select.Trigger>
  <Select.Portal><Select.Positioner className="select-positioner" sideOffset={6} align="start" alignItemWithTrigger={false}>
   <Select.Popup finalFocus={type=>type==='keyboard'?trigger.current:true} className="select-popup"><Select.List className="select-list">{items.map(item=><Select.Item key={item.value} value={item.value} className="select-item"><Select.ItemText>{item.label}</Select.ItemText><Select.ItemIndicator className="select-check"><Icon name="check"/></Select.ItemIndicator></Select.Item>)}</Select.List></Select.Popup>
  </Select.Positioner></Select.Portal>
 </Select.Root>
}
export function SearchField({label,placeholder,value,onChange,onSubmit,disabled,glass=false}:{label:string;placeholder:string;value:string;onChange:(v:string)=>void;onSubmit?:()=>void;disabled?:boolean;glass?:boolean}){
 const input=useRef<HTMLInputElement>(null);const [composing,setComposing]=useState(false);
 const submit=(e:FormEvent)=>{e.preventDefault();if(!composing)onSubmit?.()};
 return <form className={'field search-field '+(glass?'glass':'')} onSubmit={submit}><Icon name="search"/><Input ref={input} aria-label={label} placeholder={placeholder} value={value} disabled={disabled} onChange={e=>onChange(e.target.value)} onCompositionStart={()=>setComposing(true)} onCompositionEnd={()=>setComposing(false)}/>{value&&<Button type="button" className="clear" aria-label={'清除'+label} onClick={()=>{onChange('');input.current?.focus()}}><Icon name="close"/></Button>}{onSubmit&&<Button type="submit" className="search-submit" disabled={disabled}>搜索</Button>}</form>
}
export function Chip({person,device=false}:{person:Person;device?:boolean}){let key=device?(person.state==='offline'?'offline':'good'):person.state;return <span className={'chip '+key}>{device?(key==='offline'?'离线':'在线'):statusLabels[person.state]}</span>}
export function Empty({message,action}:{message:string[];action?:()=>void}){return <div className="empty" role="status"><strong>{message[0]}</strong><p>{message[1]}</p>{action&&<Button className="secondary" onClick={action}>{message[2]||'重试'}</Button>}</div>}
