/* schedule.js — Eastern day/week grouping for the truck schedule board. */
(function(root){
'use strict';
const TZ='America/New_York';

function parts(iso){
  return Object.fromEntries(new Intl.DateTimeFormat('en-US',{timeZone:TZ,year:'numeric',month:'2-digit',day:'2-digit',weekday:'short',hour:'2-digit',minute:'2-digit',hourCycle:'h23'}).formatToParts(new Date(iso)).map(x=>[x.type,x.value]));
}
function dayKey(iso){const p=parts(iso);return `${p.year}-${p.month}-${p.day}`;}
function weekStart(iso){
  const key=dayKey(iso);
  const [y,m,d]=key.split('-').map(Number);
  const utc=Date.UTC(y,m-1,d);
  const weekday=new Date(utc).getUTCDay();
  const mondayOffset=(weekday+6)%7;
  const start=new Date(utc-mondayOffset*86400000);
  return start.toISOString().slice(0,10);
}
function addDays(key, days){
  const [y,m,d]=key.split('-').map(Number);
  return new Date(Date.UTC(y,m-1,d+days)).toISOString().slice(0,10);
}
function hoursLabel(iso){
  const p=parts(iso);
  const hour=Number(p.hour)%12||12;
  return `${hour}:${p.minute} ${Number(p.hour)>=12?'PM':'AM'}`;
}
function groupByDay(appointments, staffId){
  const groups=new Map();
  for(const a of appointments||[]){
    if(staffId && a.assigned_to!==staffId) continue;
    const key=dayKey(a.scheduled_start);
    if(!groups.has(key)) groups.set(key,[]);
    groups.get(key).push(a);
  }
  for(const rows of groups.values()) rows.sort((a,b)=>a.scheduled_start.localeCompare(b.scheduled_start));
  return groups;
}
function weekDays(anchorIso){
  const start=weekStart(anchorIso);
  return Array.from({length:7},(_,i)=>addDays(start,i));
}
function filterAppointments(appointments, {staffId='', day='', weekAnchor=''}={}){
  return (appointments||[]).filter(a=>{
    if(staffId && a.assigned_to!==staffId) return false;
    if(day && dayKey(a.scheduled_start)!==day) return false;
    if(weekAnchor){
      const days=new Set(weekDays(weekAnchor));
      if(!days.has(dayKey(a.scheduled_start))) return false;
    }
    return true;
  }).sort((a,b)=>a.scheduled_start.localeCompare(b.scheduled_start));
}

const api={dayKey,weekStart,weekDays,addDays,hoursLabel,groupByDay,filterAppointments,parts};
if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.PP911Schedule=api;
})(typeof window==='undefined'?globalThis:window);
