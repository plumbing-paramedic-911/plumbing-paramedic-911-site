/* fieldkit.js — technician job helpers for status, photos, and signatures. */
(function(root){
'use strict';
const PROGRESS=[
  ['en_route','En Route'],
  ['on_site','On Site'],
  ['completed','Completed']
];
function isToday(iso, now=new Date()){
  if(!iso)return false;
  const fmt=d=>new Intl.DateTimeFormat('en-CA',{timeZone:'America/New_York',year:'numeric',month:'2-digit',day:'2-digit'}).format(d);
  return fmt(new Date(iso))===fmt(now);
}
function assignedJobs(jobs, appointments, staffId, now=new Date()){
  const apptById=new Map((appointments||[]).map(a=>[a.id,a]));
  return (jobs||[]).filter(j=>{
    if(['completed','cancelled'].includes(j.status) && !isToday(j.completed_at||j.updated_at, now)) return false;
    if(staffId && j.technician_id && j.technician_id!==staffId) return false;
    const appt=j.appointment_id?apptById.get(j.appointment_id):null;
    if(appt && isToday(appt.scheduled_start, now)) return true;
    if(staffId && j.technician_id===staffId) return true;
    return !staffId;
  }).sort((a,b)=>{
    const as=(apptById.get(a.appointment_id)||{}).scheduled_start||a.created_at||'';
    const bs=(apptById.get(b.appointment_id)||{}).scheduled_start||b.created_at||'';
    return as.localeCompare(bs);
  });
}
function storagePath(jobId, fileName){
  const safe=String(fileName||'photo.jpg').replace(/[^A-Za-z0-9._-]+/g,'-').slice(-80);
  return `${jobId}/${Date.now()}-${safe}`;
}
function signatureBlank(canvas){
  if(!canvas)return true;
  const ctx=canvas.getContext('2d');
  const data=ctx.getImageData(0,0,canvas.width,canvas.height).data;
  for(let i=3;i<data.length;i+=4) if(data[i]!==0) return false;
  return true;
}

const api={PROGRESS,isToday,assignedJobs,storagePath,signatureBlank};
if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.PP911FieldKit=api;
})(typeof window==='undefined'?globalThis:window);
