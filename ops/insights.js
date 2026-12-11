/* PP911 Insights dashboard. Aggregation is pure so tests can run it without a database. */
(function(root){
  'use strict';
  const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const money=v=>Number(v||0).toLocaleString('en-US',{style:'currency',currency:'USD'});
  const dayKey=iso=>new Intl.DateTimeFormat('en-CA',{timeZone:'America/New_York',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date(iso));
  function inRange(iso, from, to){const t=new Date(iso).getTime(); return !Number.isNaN(t)&&t>=from.getTime()&&t<to.getTime()}
  function daysBetween(from, to){
    const keys=[], seen=new Set();
    const end=to.getTime();
    for(let t=from.getTime(); t<end&&keys.length<400; t+=12*3600*1000){
      const key=dayKey(new Date(t).toISOString());
      if(!seen.has(key)){seen.add(key); keys.push(key)}
    }
    // A 12-hour step can stop the evening before today. Events this morning
    // still belong on today's Eastern date.
    if(end>from.getTime()){
      const last=dayKey(new Date(end-1).toISOString());
      if(!seen.has(last)&&keys.length<400) keys.push(last);
    }
    return keys;
  }
  function unique(rows, field){return new Set(rows.map(r=>r[field]).filter(Boolean)).size}
  function sourceOf(event){
    if(event.utm_source) return String(event.utm_source);
    if(event.referrer){try{return new URL(event.referrer).hostname.replace(/^www\./,'')}catch(e){return 'referral'}}
    return 'direct';
  }
  function tally(map, key, amount){const row=map.get(key)||{key, count:0, extra:0}; row.count+=1; row.extra+=amount||0; map.set(key, row)}
  function top(map, limit){return [...map.values()].sort((a,b)=>b.count-a.count||String(a.key).localeCompare(String(b.key))).slice(0, limit)}
  function buildReport(input){
    input=input||{};
    const from=new Date(input.from), to=new Date(input.to);
    const events=(input.events||[]).filter(e=>inRange(e.created_at, from, to));
    const leads=(input.leads||[]).filter(l=>inRange(l.created_at, from, to)&&l.status!=='spam'&&!l.is_test);
    const appointments=(input.appointments||[]).filter(a=>inRange(a.created_at, from, to)&&!['cancelled','no_show'].includes(a.status));
    const jobs=(input.work_orders||[]).filter(w=>inRange(w.created_at, from, to)&&w.status!=='cancelled');
    const windowInvoices=(input.invoices||[]).filter(i=>inRange(i.created_at, from, to)&&!['void','draft'].includes(i.status));
    const suppliedRevenue=input.window_revenue&&typeof input.window_revenue==='object'?input.window_revenue:null;
    const views=events.filter(e=>e.event_name==='page_view');
    const visitors=unique(views, 'visitor_id');
    const calculator=unique(events.filter(e=>e.event_name==='calculator_use'), 'visitor_id');
    const contact=unique(events.filter(e=>['form_start','form_submit','call_click','contact_click'].includes(e.event_name)), 'visitor_id');
    const linked=leads.filter(l=>l.analytics_visitor_id).length;
    const bookedIds=new Set(appointments.map(a=>a.lead_id).filter(Boolean));
    const booked=appointments.length+leads.filter(l=>l.status==='booked'&&!bookedIds.has(l.id)).length;
    const revenue=suppliedRevenue?Number(suppliedRevenue.total)||0:windowInvoices.reduce((sum,row)=>sum+Number(row.total||0),0);
    const invoiceCount=suppliedRevenue?Number(suppliedRevenue.count)||0:windowInvoices.length;
    const byDay=new Map();
    views.forEach(e=>{const key=dayKey(e.created_at); const row=byDay.get(key)||{day:key, views:0, visitors:new Set()}; row.views++; row.visitors.add(e.visitor_id); byDay.set(key, row)});
    const traffic=daysBetween(from, to).map(day=>{const row=byDay.get(day); return {day, views:row?row.views:0, visitors:row?row.visitors.size:0}});
    const pages=new Map(), sources=new Map(), devices=new Map(), cities=new Map();
    views.forEach(e=>{
      tally(pages, e.page||'/');
      const source=sourceOf(e);
      const row=sources.get(source)||{key:source, visitors:new Set()};
      if(e.visitor_id) row.visitors.add(e.visitor_id);
      sources.set(source, row);
      tally(devices, e.device||'desktop');
      if(e.city) tally(cities, e.city);
    });
    const leadSources=new Map();
    leads.forEach(l=>{const key=l.source||'not set'; const row=leadSources.get(key)||{source:key, leads:0, booked:0}; row.leads++; if(l.status==='booked') row.booked++; leadSources.set(key, row)});
    const firstView=new Map();
    views.slice().sort((a,b)=>String(a.created_at).localeCompare(String(b.created_at))).forEach(e=>{if(e.visitor_id&&!firstView.has(e.visitor_id)) firstView.set(e.visitor_id, e)});
    const campaigns=new Map();
    leads.forEach(l=>{
      if(!l.analytics_visitor_id) return;
      const view=firstView.get(l.analytics_visitor_id);
      tally(campaigns, view?sourceOf(view):'unknown');
    });
    let retention;
    if(input.retention&&typeof input.retention==='object'){
      const customers=Number(input.retention.invoicedCustomers)||0;
      const repeat=Number(input.retention.repeatCustomers)||0;
      retention={invoicedCustomers:customers, repeatCustomers:repeat, repeatRate:customers?repeat/customers:0, repeatRevenue:Number(input.retention.repeatRevenue)||0, firstRevenue:Number(input.retention.firstRevenue)||0};
    }else{
      const kept=(input.invoices||[]).filter(i=>!['void','draft'].includes(i.status));
      const byCustomer=new Map();
      kept.forEach(i=>{const row=byCustomer.get(i.customer_id)||{count:0, revenue:0}; row.count++; row.revenue+=Number(i.total||0); byCustomer.set(i.customer_id, row)});
      let repeatCustomers=0, repeatRevenue=0, firstRevenue=0;
      byCustomer.forEach(row=>{if(row.count>=2){repeatCustomers++; repeatRevenue+=row.revenue}else firstRevenue+=row.revenue});
      const invoicedCustomers=byCustomer.size;
      retention={invoicedCustomers, repeatCustomers, repeatRate:invoicedCustomers?repeatCustomers/invoicedCustomers:0, repeatRevenue, firstRevenue};
    }
    const experiments=new Map();
    events.filter(e=>e.event_name==='experiment_exposure').forEach(e=>{
      const props=e.properties||{};
      if(!props.experiment||!props.variant||!e.visitor_id) return;
      const key=props.experiment+'|'+props.variant;
      const row=experiments.get(key)||{experiment:props.experiment, variant:props.variant, exposed:new Set(), converted:new Set()};
      row.exposed.add(e.visitor_id);
      experiments.set(key, row);
    });
    events.filter(e=>e.event_name==='experiment_conversion').forEach(e=>{
      const props=e.properties||{};
      if(!props.experiment||!props.variant||!e.visitor_id) return;
      const row=experiments.get(props.experiment+'|'+props.variant);
      if(row&&row.exposed.has(e.visitor_id)) row.converted.add(e.visitor_id);
    });
    return {
      from:from.toISOString(), to:to.toISOString(), truncated:!!input.truncated, invoicesTruncated:!!input.invoices_truncated,
      kpis:{visitors, leads:leads.length, booked, revenue, jobs:jobs.length},
      traffic, pages:top(pages, 8).map(r=>({page:r.key, views:r.count})),
      sources:[...sources.values()].map(r=>({source:r.key, visitors:r.visitors.size})).sort((a,b)=>b.visitors-a.visitors||a.source.localeCompare(b.source)).slice(0,8),
      devices:[...devices.values()].sort((a,b)=>b.count-a.count).map(r=>({device:r.key, views:r.count})),
      cities:top(cities, 8).map(r=>({city:r.key, views:r.count})),
      funnel:[
        {key:'visits', label:'Site visits', value:visitors, bar:visitors, detail:'Unique visitors with a page view'},
        {key:'calculator', label:'Pricing calculator', value:calculator, bar:calculator, detail:'Visitors who used the calculator'},
        {key:'contact', label:'Call or form', value:contact, bar:contact, detail:'Visitors who called, opened contact, or used a form'},
        {key:'leads', label:'Leads', value:leads.length, bar:leads.length, detail:linked+' linked to a site visitor'},
        {key:'booked', label:'Booked jobs', value:booked, bar:booked, detail:'Appointments kept, plus booked leads with no appointment yet'},
        {key:'revenue', label:'Invoiced revenue', value:revenue, bar:invoiceCount, format:'money', detail:invoiceCount+' invoices. Drafts and voids are excluded'}
      ],
      leadSources:[...leadSources.values()].sort((a,b)=>b.leads-a.leads),
      campaigns:top(campaigns, 8).map(r=>({source:r.key, leads:r.count})),
      retention,
      experiments:[...experiments.values()].map(r=>({experiment:r.experiment, variant:r.variant, exposures:r.exposed.size, conversions:r.converted.size, rate:r.exposed.size?r.converted.size/r.exposed.size:0})).sort((a,b)=>a.experiment.localeCompare(b.experiment)||a.variant.localeCompare(b.variant)),
      jobs:jobs.length
    };
  }
  function sampleInput(days, nowIso){
    const to=new Date(nowIso||'2026-12-11T05:00:00.000Z');
    const from=new Date(to.getTime()-(Number(days)||30)*86400000);
    const stamp=offset=>new Date(to.getTime()-offset*86400000).toISOString();
    const events=[], pages=['/','/pricing/','/contact/','/services/drain-cleaning/','/specials/whole-home-repipe/','/financing/','/membership/','/shop/'];
    for(let i=0;i<30;i++){
      const id='vis-'+i, offset=[1,5,9][i%3], page=pages[i%pages.length];
      const utm=i%4===0?'google':i%4===1?'facebook':'';
      const base=(name, props)=>({event_name:name, visitor_id:id, session_id:'ses-'+i, page, referrer:utm?'https://'+utm+'.com/':'', utm_source:utm, utm_medium:utm?'cpc':'', device:i%3===0?'mobile':i%3===1?'tablet':'desktop', city:i%2?'Greenwood':'Abbeville', created_at:stamp(offset), properties:props||{}});
      events.push(base('page_view'));
      if(page.startsWith('/specials')) events.push(base('special_view',{page_kind:'special'}));
      if(page.startsWith('/financing')) events.push(base('financing_view',{page_kind:'financing'}));
      if(page.startsWith('/membership')) events.push(base('membership_view',{page_kind:'membership'}));
      if(page.startsWith('/shop')) events.push(base('shop_view',{page_kind:'shop'}));
      if(page.startsWith('/shop')) events.push(base('product_click',{surface:'waterdrop-g3p800', link_kind:'amazon', page_kind:'shop'}));
      if(i<10) events.push(base('calculator_use',{surface:'pricing_calculator'}));
      if(i<6) events.push(base(i%2?'call_click':'form_submit', i%2?{link_kind:'phone'}:{form_id:'contact'}));
      const variant=apiAssign(id);
      events.push(base('experiment_exposure',{experiment:'dispatch-promise', variant}));
      if(i<6) events.push(base('experiment_conversion',{experiment:'dispatch-promise', variant}));
    }
    const leads=[];
    for(let i=0;i<6;i++) leads.push({id:'lead-'+i, source:i<4?'website':'phone', status:i<3?'booked':'new', created_at:stamp(2), analytics_visitor_id:'vis-'+i, customer_id:'cust-'+i, is_test:false});
    leads.push({id:'lead-office', source:'office_manual', status:'new', created_at:stamp(2), analytics_visitor_id:null, customer_id:'cust-office', is_test:false});
    leads.push({id:'lead-spam', source:'website', status:'spam', created_at:stamp(2), analytics_visitor_id:'vis-9', customer_id:null, is_test:false});
    return {
      from:from.toISOString(), to:to.toISOString(), truncated:false, events, leads,
      appointments:[
        {id:'a1', lead_id:'lead-0', customer_id:'cust-0', status:'scheduled', created_at:stamp(2)},
        {id:'a2', lead_id:'lead-1', customer_id:'cust-1', status:'completed', created_at:stamp(2)},
        {id:'a3', lead_id:'lead-2', customer_id:'cust-2', status:'cancelled', created_at:stamp(2)}
      ],
      work_orders:[
        {id:'w1', customer_id:'cust-0', status:'completed', created_at:stamp(1)},
        {id:'w2', customer_id:'cust-1', status:'open', created_at:stamp(1)}
      ],
      invoices:[
        {id:'i1', customer_id:'cust-0', status:'paid', total:420, created_at:stamp(1)},
        {id:'i2', customer_id:'cust-1', status:'draft', total:80, created_at:stamp(1)},
        {id:'r2', customer_id:'cust-0', status:'paid', total:260, created_at:stamp(40)},
        {id:'r3', customer_id:'cust-1', status:'paid', total:180, created_at:stamp(10)},
        {id:'r4', customer_id:'cust-2', status:'void', total:50, created_at:stamp(10)},
        {id:'r5', customer_id:'cust-3', status:'sent', total:90, created_at:stamp(3)}
      ]
    };
  }
  function apiAssign(visitorId){
    let h=2166136261, text=String(visitorId)+'|dispatch-promise';
    for(let i=0;i<text.length;i++){h^=text.charCodeAt(i); h=Math.imul(h,16777619)}
    return (h>>>0)%2===0?'control':'plain';
  }
  function lineChart(points){
    const w=640, h=180, pad=28, max=Math.max(1, ...points.map(p=>p.views));
    const coords=points.map((p,i)=>{
      const x=pad+(points.length<2?(w-pad*2)/2:i*(w-pad*2)/(points.length-1));
      const y=h-pad-(p.views/max)*(h-pad*2);
      return [x,y];
    });
    const line=coords.map((c,i)=>(i?'L':'M')+c[0].toFixed(1)+','+c[1].toFixed(1)).join(' ');
    const area=coords.length?line+' L'+coords[coords.length-1][0].toFixed(1)+','+(h-pad)+' L'+coords[0][0].toFixed(1)+','+(h-pad)+' Z':'';
    const labels=points.filter((_,i)=>points.length<=8||i===0||i===points.length-1||i===Math.floor(points.length/2)).map(p=>{
      const i=points.indexOf(p);
      const x=pad+(points.length<2?(w-pad*2)/2:i*(w-pad*2)/(points.length-1));
      return `<text x="${x.toFixed(1)}" y="${h-6}" text-anchor="middle" font-size="11" fill="#78828e">${esc(p.day.slice(5))}</text>`;
    }).join('');
    return `<svg class="insights-chart" viewBox="0 0 ${w} ${h}" role="img" aria-label="Page views by day"><title>Page views by day</title><path d="${area}" fill="#e8effb"></path><path d="${line}" fill="none" stroke="#0d47a1" stroke-width="2.5"></path>${labels}</svg>`;
  }
  function barList(rows, labelKey, valueKey){
    const max=Math.max(1, ...rows.map(r=>r[valueKey]));
    if(!rows.length) return '<p class="empty">Nothing in this range.</p>';
    return rows.map(r=>`<div class="bar-row"><div class="bar-meta"><span>${esc(r[labelKey])}</span><strong>${esc(r[valueKey])}</strong></div><div class="funnel-track"><div class="funnel-bar" style="width:${Math.max(2, Math.round(r[valueKey]/max*100))}%"></div></div></div>`).join('');
  }
  function funnelChart(steps){
    const base=Math.max(1, steps[0]?steps[0].bar:1);
    return steps.map(step=>{
      const shown=step.format==='money'?money(step.value):String(step.value);
      const width=Math.max(step.bar?4:0, Math.round((step.bar/base)*100));
      return `<div class="funnel-row"><div class="bar-meta"><strong>${esc(step.label)}</strong><span>${esc(shown)}</span></div><div class="funnel-track"><div class="funnel-bar" style="width:${width}%"></div></div><p class="insights-note">${esc(step.detail)}</p></div>`;
    }).join('');
  }
  function table(headers, rows){
    if(!rows.length) return '<p class="empty">Nothing in this range.</p>';
    const body=rows.map(cells=>`<tr>${cells.map((cell,i)=>`<td data-label="${esc(headers[i])}">${cell}</td>`).join('')}</tr>`).join('');
    return `<div class="table-wrap"><table class="data-table"><thead><tr>${headers.map(h=>`<th scope="col">${esc(h)}</th>`).join('')}</tr></thead><tbody>${body}</tbody></table></div>`;
  }
  function render(report, options){
    options=options||{};
    const banner=options.sample?'<p class="insights-banner" role="status">Sample data for layout preview. These are not your customers or your invoices.</p>':'';
    const notes=[];
    if(report.truncated) notes.push('This range was capped at the newest events. Narrow the dates if a total looks short.');
    if(report.invoicesTruncated) notes.push('More than 2,000 invoices were in the last 12 months. Repeat-customer and invoiced totals still count every invoice; only the raw list is shortened.');
    const note=notes.map(text=>`<p class="insights-note">${esc(text)}</p>`).join('');
    const rate=report.retention.repeatRate;
    return banner+note+`<div class="stats">
      <div class="stat"><div class="num">${esc(report.kpis.visitors)}</div><div class="label">Visitors</div></div>
      <div class="stat"><div class="num">${esc(report.kpis.leads)}</div><div class="label">Leads</div></div>
      <div class="stat"><div class="num">${esc(report.kpis.booked)}</div><div class="label">Booked</div></div>
      <div class="stat"><div class="num">${esc(money(report.kpis.revenue))}</div><div class="label">Invoiced</div></div>
    </div>
    <section class="panel"><div class="panel-head"><h3>Traffic</h3><p class="insights-note">Page views by day, Eastern time. ${esc(report.jobs)} jobs were opened in this range.</p></div>${report.traffic.some(p=>p.views)?lineChart(report.traffic):'<p class="empty">No page views in this range yet.</p>'}</section>
    <div class="grid2">
      <section class="panel"><div class="panel-head"><h3>Top pages</h3></div>${barList(report.pages,'page','views')}</section>
      <section class="panel"><div class="panel-head"><h3>Traffic sources</h3></div>${barList(report.sources,'source','visitors')}</section>
    </div>
    <section class="panel"><div class="panel-head"><h3>Conversion funnel</h3><p class="insights-note">Visits, calculator use, and calls or forms count site visitors. Leads, bookings, and revenue come from the office records for the same dates.</p></div>${funnelChart(report.funnel)}</section>
    <div class="grid2">
      <section class="panel"><div class="panel-head"><h3>Lead record source</h3></div>${table(['Source','Leads','Booked'], report.leadSources.map(r=>[esc(r.source), esc(r.leads), esc(r.booked)]))}</section>
      <section class="panel"><div class="panel-head"><h3>Website campaign on linked leads</h3><p class="insights-note">Filled in when a form stores the anonymous visitor id.</p></div>${table(['Campaign','Linked leads'], report.campaigns.map(r=>[esc(r.source), esc(r.leads)]))}</section>
    </div>
    <section class="panel"><div class="panel-head"><h3>Repeat customers</h3><p class="insights-note">Last 12 months of invoices on this login's organization. A repeat customer has two or more invoices that are not drafts or voids.</p></div>
      <div class="stats">
        <div class="stat"><div class="num">${esc(report.retention.invoicedCustomers)}</div><div class="label">Customers invoiced</div></div>
        <div class="stat"><div class="num">${esc(report.retention.repeatCustomers)}</div><div class="label">Repeat customers</div></div>
        <div class="stat"><div class="num">${esc((rate*100).toFixed(1)+'%')}</div><div class="label">Repeat rate</div></div>
        <div class="stat"><div class="num">${esc(money(report.retention.repeatRevenue))}</div><div class="label">Repeat revenue</div></div>
      </div>
      <p class="insights-note">First-invoice revenue in that year: ${esc(money(report.retention.firstRevenue))}.</p>
    </section>
    <section class="panel"><div class="panel-head"><h3>Experiments</h3><p class="insights-note">Exposure and conversion are counted once per visitor. No experiment is changing the public site until you call the helper.</p></div>${table(['Experiment','Variant','Exposed','Converted','Rate'], report.experiments.map(r=>[esc(r.experiment), esc(r.variant), esc(r.exposures), esc(r.conversions), esc((r.rate*100).toFixed(1)+'%')]))}</section>
    <div class="grid2">
      <section class="panel"><div class="panel-head"><h3>Devices</h3></div>${barList(report.devices,'device','views')}</section>
      <section class="panel"><div class="panel-head"><h3>Cities</h3><p class="insights-note">City names appear only when the host already sends one. Street addresses are not collected.</p></div>${report.cities.length?barList(report.cities,'city','views'):'<p class="empty">No city names in this range.</p>'}</section>
    </div>`;
  }
  let client=null, days=30, sample=false, mounted=false, requestSerial=0;
  function setPressed(){
    document.querySelectorAll('#insightsRange [data-days]').forEach(b=>b.setAttribute('aria-pressed', String(Number(b.dataset.days)===days&&!sample)));
    const preview=document.getElementById('insightsSample');
    if(preview){preview.setAttribute('aria-pressed', String(sample)); preview.textContent=sample?'Back to live data':'Preview sample data'}
  }
  function explain(error){
    const text=error&&error.message?error.message:'Insights could not load.';
    if(/insights_bundle|schema cache|could not find the function|PGRST202/i.test(text)) return 'Insights is not turned on in the database yet. Apply docs/insights.sql in the Supabase SQL editor, then deploy the insights-ingest function. Tracking on the public site can start before this tab has data.';
    return text;
  }
  async function refresh(){
    const host=document.getElementById('insightsBody');
    if(!host) return;
    const serial=++requestSerial;
    const requestedDays=days, requestedSample=sample;
    setPressed();
    if(requestedSample){host.innerHTML=render(buildReport(sampleInput(requestedDays, new Date().toISOString())),{sample:true}); return}
    if(!client){host.innerHTML='<p class="empty">Sign in to load Insights.</p>'; return}
    host.innerHTML='<p class="muted">Loading insights…</p>';
    try{
      const {data, error}=await client.rpc('insights_bundle',{p_days:requestedDays});
      if(serial!==requestSerial||requestedDays!==days||sample) return;
      if(error) throw error;
      host.innerHTML=render(buildReport(data||{}));
    }catch(error){
      if(serial!==requestSerial) return;
      host.innerHTML=`<div class="msg error" role="alert">${esc(explain(error))}</div>`;
    }
  }
  function mount(sb){
    client=sb;
    if(mounted) return;
    mounted=true;
    const bar=document.getElementById('insightsRange');
    if(bar) bar.addEventListener('click',event=>{
      const choice=event.target.closest('[data-days]');
      if(choice){days=Number(choice.dataset.days); sample=false; refresh()}
      if(event.target.closest('#insightsSample')){sample=!sample; refresh()}
    });
    document.querySelector('#tabs [data-view="insights"]')?.addEventListener('click',()=>refresh());
    setPressed();
  }
  const api={buildReport, sampleInput, render, mount, refresh};
  if(typeof module==='object'&&module.exports) module.exports=api;
  else root.PP911InsightsDash=api;
})(typeof window==='object'?window:globalThis);
